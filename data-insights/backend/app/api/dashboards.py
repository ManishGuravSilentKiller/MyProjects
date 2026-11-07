import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.db.session import get_db
from app.models.dataset import DashboardWidget
from app.schemas.dashboard import CreateWidgetRequest, DashboardWidgetResponse

router = APIRouter(prefix="/dashboards", tags=["Dashboard Widgets Management"])


@router.post(
    "/widgets",
    response_model=DashboardWidgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Pin a chart or KPI widget to the dashboard"
)
async def create_widget(
    req: CreateWidgetRequest,
    db: AsyncSession = Depends(get_db)
):
    widget_id = str(uuid.uuid4())
    widget = DashboardWidget(
        id=widget_id,
        dataset_id=req.dataset_id,
        query_id=req.query_id,
        title=req.title,
        widget_type=req.widget_type,
        chart_spec=req.chart_spec,
        kpi_data=req.kpi_data,
        grid_position=req.grid_position.model_dump()
    )

    try:
        db.add(widget)
        await db.commit()
        await db.refresh(widget)
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to pin widget: {str(e)}")

    return DashboardWidgetResponse(
        id=widget.id,
        dataset_id=widget.dataset_id,
        query_id=widget.query_id,
        title=widget.title,
        widget_type=widget.widget_type,
        chart_spec=widget.chart_spec,
        kpi_data=widget.kpi_data,
        grid_position=widget.grid_position or {},
        created_at=widget.created_at,
        updated_at=widget.updated_at
    )


@router.get(
    "/widgets/{dataset_id}",
    response_model=List[DashboardWidgetResponse],
    summary="Get all pinned widgets for a dataset"
)
async def list_dataset_widgets(
    dataset_id: str,
    db: AsyncSession = Depends(get_db)
):
    try:
        result = await db.execute(
            select(DashboardWidget)
            .where(DashboardWidget.dataset_id == dataset_id)
            .order_by(DashboardWidget.created_at.asc())
        )
        widgets = result.scalars().all()
        return [
            DashboardWidgetResponse(
                id=w.id,
                dataset_id=w.dataset_id,
                query_id=w.query_id,
                title=w.title,
                widget_type=w.widget_type,
                chart_spec=w.chart_spec,
                kpi_data=w.kpi_data,
                grid_position=w.grid_position or {},
                created_at=w.created_at,
                updated_at=w.updated_at
            )
            for w in widgets
        ]
    except Exception:
        return []


@router.delete(
    "/widgets/{widget_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a pinned widget"
)
async def delete_widget(
    widget_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(DashboardWidget).where(DashboardWidget.id == widget_id))
    widget = result.scalar_one_or_none()
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")

    await db.delete(widget)
    await db.commit()
    return {"status": "success", "message": f"Widget {widget_id} deleted."}
