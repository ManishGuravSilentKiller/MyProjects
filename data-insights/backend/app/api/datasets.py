import uuid
from typing import List
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.dataset import Dataset
from app.schemas.dataset import (
    DatasetSummaryResponse,
    DatasetDetailResponse,
    DatasetPreviewResponse,
    DatasetMappingUpdateRequest,
    ColumnMetadata
)
from app.storage.file_manager import file_manager
from app.engine.profiler import dataset_profiler
from app.engine.duckdb_client import duckdb_client
from app.engine.spend_mapper import spend_schema_mapper

router = APIRouter(prefix="/datasets", tags=["Datasets Management & Ingestion"])


@router.post(
    "/upload",
    response_model=DatasetDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload dataset (.csv, .xlsx, .parquet) and convert to Parquet"
)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str = Form(None),
    currency: str = Form("INR"),
    db: AsyncSession = Depends(get_db)
):
    dataset_id = str(uuid.uuid4())
    display_name = name or (file.filename or "Uploaded Dataset")

    # 1. Save and convert to Parquet
    parquet_path, fmt, file_size = await file_manager.save_and_convert_to_parquet(file, dataset_id)

    # 2. Profile with DuckDB
    try:
        profile_data = dataset_profiler.profile_parquet(str(parquet_path))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"DuckDB profiling failed: {str(e)}"
        )

    # 3. Detect canonical spend role mappings & capabilities
    auto_mapping = spend_schema_mapper.auto_map(profile_data["columns_metadata"])
    serialized_mapping = {k: v.model_dump() for k, v in auto_mapping.items()}
    capabilities = spend_schema_mapper.detect_capabilities(serialized_mapping).model_dump()

    # 4. Store record in PostgreSQL
    dataset_record = Dataset(
        id=dataset_id,
        name=display_name,
        original_filename=file.filename or "unknown",
        file_format=fmt,
        file_size_bytes=file_size,
        parquet_path=str(parquet_path),
        row_count=profile_data["row_count"],
        column_count=profile_data["column_count"],
        columns_metadata=profile_data["columns_metadata"],
        summary_statistics=profile_data["summary_statistics"],
        canonical_mapping=serialized_mapping,
        capabilities=capabilities,
        base_currency=currency or "INR"
    )

    try:
        db.add(dataset_record)
        await db.commit()
        await db.refresh(dataset_record)
    except Exception as e:
        await db.rollback()
        err_str = str(e).lower()
        if "canonical_mapping" in err_str or "does not exist" in err_str:
            try:
                from app.db.migrate import run_migrations
                await run_migrations()
                db.add(dataset_record)
                await db.commit()
                await db.refresh(dataset_record)
            except Exception as retry_err:
                await db.rollback()
                parquet_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=500,
                    detail=f"Database error while saving dataset record: {str(retry_err)}"
                )
        else:
            parquet_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=500,
                detail=f"Database error while saving dataset record: {str(e)}"
            )

    return DatasetDetailResponse(
        id=dataset_id,
        name=display_name,
        original_filename=file.filename or "unknown",
        file_format=fmt,
        file_size_bytes=file_size,
        parquet_path=str(parquet_path),
        row_count=profile_data["row_count"],
        column_count=profile_data["column_count"],
        columns_metadata=[ColumnMetadata(**c) for c in profile_data["columns_metadata"]],
        summary_statistics=profile_data["summary_statistics"],
        canonical_mapping=serialized_mapping,
        capabilities=capabilities,
        base_currency=dataset_record.base_currency or "INR",
        created_at=dataset_record.created_at
    )


@router.get(
    "",
    response_model=List[DatasetSummaryResponse],
    summary="List all uploaded datasets"
)
async def list_datasets(db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(Dataset).order_by(Dataset.created_at.desc()))
        datasets = result.scalars().all()
        return [
            DatasetSummaryResponse(
                id=d.id,
                name=d.name,
                original_filename=d.original_filename,
                file_format=d.file_format,
                file_size_bytes=d.file_size_bytes,
                row_count=d.row_count or 0,
                column_count=d.column_count or 0,
                base_currency=d.base_currency or "INR",
                created_at=d.created_at
            )
            for d in datasets
        ]
    except Exception:
        return []


@router.get(
    "/{dataset_id}",
    response_model=DatasetDetailResponse,
    summary="Get dataset details & column statistics"
)
async def get_dataset(dataset_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    d = result.scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    return DatasetDetailResponse(
        id=d.id,
        name=d.name,
        original_filename=d.original_filename,
        file_format=d.file_format,
        file_size_bytes=d.file_size_bytes,
        parquet_path=d.parquet_path,
        row_count=d.row_count,
        column_count=d.column_count,
        columns_metadata=[ColumnMetadata(**c) for c in (d.columns_metadata or [])],
        summary_statistics=d.summary_statistics or {},
        canonical_mapping=d.canonical_mapping or {},
        capabilities=d.capabilities or {},
        base_currency=d.base_currency or "INR",
        created_at=d.created_at,
        updated_at=d.updated_at
    )


@router.put(
    "/{dataset_id}/mapping",
    response_model=DatasetDetailResponse,
    summary="Confirm or update canonical column mappings"
)
async def update_dataset_mapping(
    dataset_id: str,
    req: DatasetMappingUpdateRequest,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    d = result.scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    # Update canonical mappings
    current_mapping = dict(d.canonical_mapping or {})
    for role, col_name in req.canonical_mapping.items():
        if role in current_mapping:
            current_mapping[role]["column_name"] = col_name
            current_mapping[role]["confidence"] = 1.0 if col_name else 0.0
        else:
            current_mapping[role] = {
                "canonical_role": role,
                "column_name": col_name,
                "confidence": 1.0 if col_name else 0.0,
                "sample_values": []
            }

    capabilities = spend_schema_mapper.detect_capabilities(current_mapping).model_dump()
    d.canonical_mapping = current_mapping
    d.capabilities = capabilities
    if req.base_currency:
        d.base_currency = req.base_currency

    await db.commit()
    await db.refresh(d)

    return DatasetDetailResponse(
        id=d.id,
        name=d.name,
        original_filename=d.original_filename,
        file_format=d.file_format,
        file_size_bytes=d.file_size_bytes,
        parquet_path=d.parquet_path,
        row_count=d.row_count,
        column_count=d.column_count,
        columns_metadata=[ColumnMetadata(**c) for c in (d.columns_metadata or [])],
        summary_statistics=d.summary_statistics or {},
        canonical_mapping=d.canonical_mapping or {},
        capabilities=d.capabilities or {},
        base_currency=d.base_currency or "INR",
        created_at=d.created_at,
        updated_at=d.updated_at
    )


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    summary="Preview raw rows and columns via DuckDB"
)
async def get_dataset_preview(
    dataset_id: str,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    d = result.scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Dataset not found")

    try:
        columns, rows, total_rows = duckdb_client.get_preview(
            parquet_path=d.parquet_path,
            limit=limit,
            offset=offset
        )
        return DatasetPreviewResponse(
            dataset_id=dataset_id,
            total_rows=total_rows,
            limit=limit,
            offset=offset,
            columns=columns,
            rows=rows
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")
