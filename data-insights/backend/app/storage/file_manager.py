import uuid
import shutil
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile, HTTPException
import pyarrow.csv as pv
import pyarrow.parquet as pq
import polars as pl
from app.config import settings


class FileManager:
    """Manages file persistence and Parquet conversion."""

    ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".parquet"}

    def __init__(self):
        self.storage_dir = settings.dataset_storage_path

    async def save_and_convert_to_parquet(
        self,
        file: UploadFile,
        dataset_id: str
    ) -> Tuple[Path, str, int]:
        """
        Saves the uploaded file, converts it to Parquet, and returns:
        (parquet_path, format, file_size_bytes)
        """
        filename = file.filename or "uploaded_data"
        suffix = Path(filename).suffix.lower()

        if suffix not in self.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format '{suffix}'. Allowed: {', '.join(self.ALLOWED_EXTENSIONS)}"
            )

        # Temporary raw file save
        temp_raw_path = self.storage_dir / f"{dataset_id}_raw{suffix}"
        with open(temp_raw_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size_bytes = temp_raw_path.stat().st_size
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if file_size_bytes > max_bytes:
            temp_raw_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB."
            )

        parquet_path = self.storage_dir / f"{dataset_id}.parquet"

        try:
            if suffix == ".parquet":
                shutil.move(str(temp_raw_path), str(parquet_path))
            elif suffix == ".csv":
                # Convert CSV to Parquet via PyArrow
                table = pv.read_csv(temp_raw_path)
                pq.write_table(table, parquet_path)
                temp_raw_path.unlink(missing_ok=True)
            elif suffix in [".xlsx", ".xls"]:
                # Convert Excel to Parquet via Polars
                df = pl.read_excel(temp_raw_path)
                df.write_parquet(parquet_path)
                temp_raw_path.unlink(missing_ok=True)
        except Exception as e:
            if temp_raw_path.exists():
                temp_raw_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=500,
                detail=f"Failed to process and convert dataset to Parquet: {str(e)}"
            )

        return parquet_path, suffix.lstrip("."), file_size_bytes


file_manager = FileManager()
