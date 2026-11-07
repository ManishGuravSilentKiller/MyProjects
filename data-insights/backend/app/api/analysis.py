import uuid
import json
import logging
from typing import List, AsyncGenerator
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.db.session import get_db
from app.models.dataset import Dataset, QueryHistory, ConversationMessage, ProcurementAction
from app.schemas.analysis import (
    QueryRequest,
    QueryResponse,
    ChartSpec,
    KPIMetric,
    ActionStatusUpdateRequest
)
from app.agent.deep_agent import deep_data_agent

logger = logging.getLogger("data_insights.analysis")

router = APIRouter(tags=["AI DeepAgent Data Analysis & Streaming"])


async def _persist_analysis_result(
    db: AsyncSession,
    dataset: Dataset,
    analysis_res: QueryResponse,
    user_prompt: str,
    conversation_id: str = None
):
    """Persists query history, conversation message, and newly identified procurement actions."""
    query_id = analysis_res.query_id or str(uuid.uuid4())

    history_record = QueryHistory(
        id=query_id,
        dataset_id=dataset.id,
        conversation_id=conversation_id,
        user_prompt=user_prompt,
        generated_sql=analysis_res.generated_sql,
        execution_time_ms=analysis_res.execution_time_ms,
        status=analysis_res.status,
        error_message=analysis_res.error_message,
        insights_summary=analysis_res.insights_summary,
        chart_spec=analysis_res.chart_spec.model_dump() if analysis_res.chart_spec else None,
        kpi_metrics=[k.model_dump() for k in analysis_res.kpi_metrics],
        descriptive_payload=analysis_res.descriptive.model_dump() if analysis_res.descriptive else {},
        diagnostic_payload=analysis_res.diagnostic.model_dump() if analysis_res.diagnostic else {},
        prescriptive_payload=analysis_res.prescriptive.model_dump() if analysis_res.prescriptive else {},
        evidence_queries=[e.model_dump() for e in analysis_res.evidence_queries]
    )

    try:
        db.add(history_record)

        # Save to conversation messages if session provided
        if conversation_id:
            user_msg = ConversationMessage(
                id=str(uuid.uuid4()),
                conversation_id=conversation_id,
                query_id=query_id,
                role="user",
                content=user_prompt,
                evidence_payload={}
            )
            asst_msg = ConversationMessage(
                id=str(uuid.uuid4()),
                conversation_id=conversation_id,
                query_id=query_id,
                role="assistant",
                content=analysis_res.insights_summary or "Analysis complete.",
                evidence_payload={
                    "descriptive": analysis_res.descriptive.model_dump() if analysis_res.descriptive else {},
                    "diagnostic": analysis_res.diagnostic.model_dump() if analysis_res.diagnostic else {},
                    "prescriptive": analysis_res.prescriptive.model_dump() if analysis_res.prescriptive else {}
                }
            )
            db.add(user_msg)
            db.add(asst_msg)

        # Flush QueryHistory FIRST so it exists in PostgreSQL before child rows reference it
        await db.flush()

        # Persist prescriptive actions
        if analysis_res.prescriptive and analysis_res.prescriptive.actions:
            for act in analysis_res.prescriptive.actions:
                act_record = ProcurementAction(
                    id=act.get("action_id") or str(uuid.uuid4()),
                    dataset_id=dataset.id,
                    query_id=query_id,
                    lever_id=act.get("lever_id", "LEV-GEN"),
                    title=act.get("title", "Procurement Opportunity"),
                    category=act.get("category"),
                    supplier_id=act.get("supplier_id"),
                    status="IDENTIFIED",
                    addressable_spend=act.get("addressable_spend", 0.0),
                    expected_savings=act.get("expected_savings", 0.0),
                    confidence_score=act.get("confidence_score", 0.8),
                    effort_tier=act.get("effort_tier", "MEDIUM"),
                    action_details=act.get("action_details", {})
                )
                db.add(act_record)

        await db.commit()
    except Exception as e:
        await db.rollback()
        logger.warning(f"Primary history persist encountered: {e}. Attempting safe fallback...")
        # Safe fallback: save query history first, then save actions with query_id=None
        try:
            db.add(history_record)
            if conversation_id:
                db.add(user_msg)
                db.add(asst_msg)
            await db.commit()
        except Exception as h_err:
            await db.rollback()
            logger.warning(f"Could not persist fallback history: {h_err}")

        if analysis_res.prescriptive and analysis_res.prescriptive.actions:
            try:
                for act in analysis_res.prescriptive.actions:
                    act_record = ProcurementAction(
                        id=act.get("action_id") or str(uuid.uuid4()),
                        dataset_id=dataset.id,
                        query_id=None,
                        lever_id=act.get("lever_id", "LEV-GEN"),
                        title=act.get("title", "Procurement Opportunity"),
                        category=act.get("category"),
                        supplier_id=act.get("supplier_id"),
                        status="IDENTIFIED",
                        addressable_spend=act.get("addressable_spend", 0.0),
                        expected_savings=act.get("expected_savings", 0.0),
                        confidence_score=act.get("confidence_score", 0.8),
                        effort_tier=act.get("effort_tier", "MEDIUM"),
                        action_details=act.get("action_details", {})
                    )
                    db.add(act_record)
                await db.commit()
            except Exception as a_err:
                await db.rollback()
                logger.warning(f"Could not persist fallback actions: {a_err}")


@router.post(
    "/analysis/query",
    response_model=QueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Query dataset with natural language via DeepAgent (JSON)"
)
async def query_dataset(
    req: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dataset).where(Dataset.id == req.dataset_id))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    analysis_res = await deep_data_agent.analyze_query(
        dataset_id=dataset.id,
        parquet_path=dataset.parquet_path,
        user_prompt=req.prompt,
        columns_metadata=dataset.columns_metadata or [],
        canonical_mapping=dataset.canonical_mapping or {},
        base_currency=dataset.base_currency or "INR",
        active_filters=req.active_filters,
        conversation_id=req.conversation_id
    )

    await _persist_analysis_result(db, dataset, analysis_res, req.prompt, req.conversation_id)
    return analysis_res


@router.post(
    "/analysis/query/stream",
    summary="Query dataset with natural language with real-time SSE stage streaming"
)
async def query_dataset_stream(
    req: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Dataset).where(Dataset.id == req.dataset_id))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    async def event_generator() -> AsyncGenerator[str, None]:
        final_result_data = None
        try:
            async for frame in deep_data_agent.analyze_query_stream(
                dataset_id=dataset.id,
                parquet_path=dataset.parquet_path,
                user_prompt=req.prompt,
                columns_metadata=dataset.columns_metadata or [],
                canonical_mapping=dataset.canonical_mapping or {},
                base_currency=dataset.base_currency or "INR",
                active_filters=req.active_filters,
                conversation_id=req.conversation_id
            ):
                event_name = frame.get("event", "message")
                payload = frame.get("data", {})
                if event_name == "final_result":
                    final_result_data = payload

                yield f"event: {event_name}\ndata: {json.dumps(payload)}\n\n"

            if final_result_data:
                try:
                    final_obj = QueryResponse(**final_result_data)
                    await _persist_analysis_result(db, dataset, final_obj, req.prompt, req.conversation_id)
                except Exception as pe:
                    logger.warning(f"Error persisting stream results: {pe}")

        except Exception as e:
            logger.error(f"Stream generation error: {e}")
            err_frame = {"event": "error", "data": {"message": str(e)}}
            yield f"event: error\ndata: {json.dumps(err_frame['data'])}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get(
    "/analysis/history/{dataset_id}",
    response_model=List[QueryResponse],
    summary="Get recent query history for a dataset"
)
async def get_query_history(
    dataset_id: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db)
):
    try:
        result = await db.execute(
            select(QueryHistory)
            .where(QueryHistory.dataset_id == dataset_id)
            .order_by(QueryHistory.created_at.desc())
            .limit(limit)
        )
        records = result.scalars().all()
        responses = []
        for r in records:
            responses.append(QueryResponse(
                query_id=r.id,
                dataset_id=r.dataset_id,
                conversation_id=r.conversation_id,
                user_prompt=r.user_prompt,
                generated_sql=r.generated_sql,
                execution_time_ms=r.execution_time_ms or 0.0,
                status=r.status or "success",
                error_message=r.error_message,
                currency="INR",
                descriptive=r.descriptive_payload or {},
                diagnostic=r.diagnostic_payload or None,
                prescriptive=r.prescriptive_payload or None,
                evidence_queries=r.evidence_queries or [],
                suggested_follow_ups=[],
                insights_summary=r.insights_summary or "",
                chart_spec=r.chart_spec,
                kpi_metrics=r.kpi_metrics or [],
                created_at=r.created_at
            ))
        return responses
    except Exception as e:
        logger.exception("Failed to fetch query history: %s", e)
        return []


@router.get(
    "/actions/{dataset_id}",
    summary="Get all identified procurement actions and savings funnel"
)
async def get_dataset_actions(
    dataset_id: str,
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(ProcurementAction)
        .where(ProcurementAction.dataset_id == dataset_id)
        .order_by(ProcurementAction.expected_savings.desc())
    )
    actions = res.scalars().all()

    tot_addressable = sum(float(a.addressable_spend) for a in actions)
    tot_expected = sum(float(a.expected_savings) for a in actions)
    tot_accepted = sum(float(a.expected_savings) for a in actions if a.status == "ACCEPTED")
    tot_realized = sum(float(a.expected_savings) for a in actions if a.status == "REALIZED")

    return {
        "dataset_id": dataset_id,
        "funnel": {
            "addressable_spend": round(tot_addressable, 2),
            "expected_savings": round(tot_expected, 2),
            "accepted_savings": round(tot_accepted, 2),
            "realized_savings": round(tot_realized, 2),
            "total_actions": len(actions)
        },
        "actions": [
            {
                "id": a.id,
                "lever_id": a.lever_id,
                "title": a.title,
                "category": a.category,
                "supplier_id": a.supplier_id,
                "status": a.status,
                "addressable_spend": float(a.addressable_spend),
                "expected_savings": float(a.expected_savings),
                "confidence_score": float(a.confidence_score),
                "effort_tier": a.effort_tier,
                "action_details": a.action_details or {},
                "created_at": a.created_at
            }
            for a in actions
        ]
    }


@router.post(
    "/actions/{action_id}/status",
    summary="Update status of an identified procurement action (Accept, Dismiss, Realize)"
)
async def update_action_status(
    action_id: str,
    req: ActionStatusUpdateRequest,
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(ProcurementAction).where(ProcurementAction.id == action_id))
    act = res.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Procurement action not found")

    act.status = req.status
    if req.dismissal_reason:
        act.dismissal_reason = req.dismissal_reason

    await db.commit()
    await db.refresh(act)
    return {
        "id": act.id,
        "status": act.status,
        "expected_savings": float(act.expected_savings),
        "dismissal_reason": act.dismissal_reason
    }
