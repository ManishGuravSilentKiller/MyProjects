import re
import time
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from pydantic import BaseModel, Field
from app.engine.duckdb_client import duckdb_client, DuckDBQueryError


def _resolve_col(mapping: Dict[str, Any], role: str, fallback_patterns: Optional[List[str]] = None) -> Optional[str]:
    """Resolves actual dataset column name for a canonical role using dataset's canonical mapping."""
    if not mapping:
        return None

    def _extract_name(entry: Any) -> Optional[str]:
        if isinstance(entry, dict) and entry.get("column_name"):
            return str(entry["column_name"])
        elif isinstance(entry, str) and entry:
            return entry
        return None

    # Check direct role
    direct_val = _extract_name(mapping.get(role))

    # Reject organizational / non-monetary columns for spend_amount
    if role == "spend_amount" and direct_val:
        v_low = direct_val.lower()
        if any(neg in v_low for neg in ["center", "id", "code", "bucket", "status", "type", "date"]):
            direct_val = None

    if direct_val:
        return direct_val

    # Check known aliases
    aliases = {
        "item": ["item_id", "material", "sku", "item_description", "item_name"],
        "spend_amount": ["spend", "amount", "total_spend", "invoice_amount", "line_amount", "net_amount", "total_cost"],
        "po_date": ["invoice_date", "date", "order_date", "creation_date", "transaction_date"],
        "invoice_date": ["po_date", "date", "bill_date", "payment_date"],
        "supplier": ["vendor", "supplier_name", "vendor_name", "supplier_id", "vendor_id"],
        "category": ["category_l1", "category_l2", "spend_category", "commodity"],
        "contract": ["is_contracted", "contract_flag"]
    }
    for alt in aliases.get(role, []):
        alt_val = _extract_name(mapping.get(alt))
        if alt_val:
            if role == "spend_amount":
                v_low = alt_val.lower()
                if any(neg in v_low for neg in ["center", "id", "code", "bucket", "status", "type", "date"]):
                    continue
            return alt_val

    # Global search across all mapped columns
    for k, entry in mapping.items():
        val = _extract_name(entry)
        if not val:
            continue
        v_low = val.lower()
        if role == "spend_amount":
            if any(s in v_low for s in ["spend", "amount", "total", "value", "net"]) and not any(neg in v_low for neg in ["center", "id", "code", "bucket", "status", "type", "date"]):
                return val
        elif role in ("po_date", "invoice_date"):
            if any(d in v_low for d in ["date", "period", "year", "month"]):
                return val
        elif role == "supplier":
            if any(s in v_low for s in ["supplier", "vendor"]):
                return val
        elif role == "category":
            if any(c in v_low for c in ["category", "commodity"]):
                return val

    return None


def _quote_col(col_name: str) -> str:
    """Escapes column names with double quotes for DuckDB SQL."""
    clean = col_name.replace('"', '""')
    return f'"{clean}"'


def _num_expr(col_name: str) -> str:
    """Safely casts any column (whether VARCHAR, currency string like '$1,200', or numeric) to DOUBLE in DuckDB."""
    quoted = _quote_col(col_name)
    return f"COALESCE(TRY_CAST(REGEXP_REPLACE(CAST({quoted} AS VARCHAR), '[^0-9.-]', '', 'g') AS DOUBLE), 0.0)"


def _build_filter_clause(filters: Optional[Dict[str, Any]], mapping: Dict[str, Any]) -> str:
    if not filters:
        return ""
    clauses = []
    date_col = _resolve_col(mapping, "po_date") or _resolve_col(mapping, "invoice_date")

    for k, v in filters.items():
        if v is None:
            continue

        k_low = str(k).lower()
        if k_low in ("year", "date_year") and date_col:
            clauses.append(f"(CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{v}%' OR CAST({_quote_col(date_col)} AS VARCHAR) LIKE '%{v}')")
            continue
        if k_low in ("date_prefix", "period_prefix") and date_col:
            clauses.append(f"CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{v}%'")
            continue

        col = _resolve_col(mapping, k) or k
        if isinstance(v, (list, tuple)):
            if not v:
                continue
            escaped_vals = ", ".join([f"'{str(x).replace("'", "''")}'" for x in v])
            clauses.append(f'{_quote_col(col)} IN ({escaped_vals})')
        elif isinstance(v, (int, float)):
            clauses.append(f'{_quote_col(col)} = {v}')
        elif isinstance(v, str):
            clauses.append(f"{_quote_col(col)} = '{v.replace("'", "''")}'")
    return f" AND {' AND '.join(clauses)}" if clauses else ""


class SpendOverviewResult(BaseModel):
    total_spend: float = 0.0
    transaction_count: int = 0
    supplier_count: int = 0
    category_count: int = 0
    avg_transaction_value: float = 0.0
    spend_by_category: List[Dict[str, Any]] = Field(default_factory=list)
    spend_by_period: List[Dict[str, Any]] = Field(default_factory=list)
    top_suppliers: List[Dict[str, Any]] = Field(default_factory=list)
    sql_executed: str = ""
    duration_ms: float = 0.0


class ParetoABCResult(BaseModel):
    dimension: str
    tier_summary: Dict[str, Any] = Field(default_factory=dict)
    ranked_entities: List[Dict[str, Any]] = Field(default_factory=list)
    sql_executed: str = ""
    duration_ms: float = 0.0


class TailSpendResult(BaseModel):
    total_spend: float = 0.0
    tail_spend: float = 0.0
    tail_spend_pct: float = 0.0
    total_suppliers: int = 0
    tail_suppliers_count: int = 0
    tail_suppliers_pct: float = 0.0
    avg_spend_per_tail_supplier: float = 0.0
    sample_tail_suppliers: List[Dict[str, Any]] = Field(default_factory=list)
    sql_executed: str = ""
    duration_ms: float = 0.0


class PVMDecompositionResult(BaseModel):
    prior_period_spend: float = 0.0
    current_period_spend: float = 0.0
    total_variance: float = 0.0
    price_effect: float = 0.0
    volume_effect: float = 0.0
    mix_effect: float = 0.0
    unexplained_residual: float = 0.0
    reconciliation_check_pass: bool = True
    matched_items_count: int = 0
    top_price_increase_items: List[Dict[str, Any]] = Field(default_factory=list)
    top_volume_increase_items: List[Dict[str, Any]] = Field(default_factory=list)
    sql_executed: str = ""
    duration_ms: float = 0.0


class PriceDispersionResult(BaseModel):
    items_analyzed_count: int = 0
    high_dispersion_items_count: int = 0
    total_harmonization_opportunity: float = 0.0
    top_dispersed_items: List[Dict[str, Any]] = Field(default_factory=list)
    sql_executed: str = ""
    duration_ms: float = 0.0


class DuplicateCandidatesResult(BaseModel):
    candidate_pairs_count: int = 0
    total_duplicate_risk_amount: float = 0.0
    candidate_pairs: List[Dict[str, Any]] = Field(default_factory=list)
    sql_executed: str = ""
    duration_ms: float = 0.0


class ContractLeakageResult(BaseModel):
    total_spend: float = 0.0
    contracted_spend: float = 0.0
    off_contract_spend: float = 0.0
    contract_compliance_rate_pct: float = 0.0
    leakage_spend_with_contracted_suppliers: float = 0.0
    top_leakage_suppliers: List[Dict[str, Any]] = Field(default_factory=list)
    sql_executed: str = ""
    duration_ms: float = 0.0


class SpendToolsEngine:
    """Deterministic DuckDB-powered analytical tools for procurement & spend analytics."""

    def get_spend_overview(
        self,
        parquet_path: str,
        mapping: Dict[str, Any],
        filters: Optional[Dict[str, Any]] = None
    ) -> SpendOverviewResult:
        spend_col = _resolve_col(mapping, "spend_amount") or "spend_amount"
        supplier_col = _resolve_col(mapping, "supplier") or "supplier"
        cat_col = _resolve_col(mapping, "category") or "category"
        date_col = _resolve_col(mapping, "po_date") or _resolve_col(mapping, "invoice_date")

        filter_clause = _build_filter_clause(filters, mapping)

        sql = f"""
        SELECT
            ROUND(COALESCE(SUM({_num_expr(spend_col)}), 0), 2) AS total_spend,
            COUNT(*) AS transaction_count,
            COUNT(DISTINCT {_quote_col(supplier_col)}) AS supplier_count,
            COUNT(DISTINCT {_quote_col(cat_col)}) AS category_count,
            ROUND(COALESCE(AVG({_num_expr(spend_col)}), 0), 2) AS avg_transaction_value
        FROM dataset
        WHERE 1=1 {filter_clause};
        """
        rows, duration = duckdb_client.execute_query(sql, parquet_path)
        base = rows[0] if rows else {}

        # Spend by Category breakdown
        cat_sql = f"""
        SELECT
            COALESCE(CAST({_quote_col(cat_col)} AS VARCHAR), 'Unassigned') AS category,
            ROUND(SUM({_num_expr(spend_col)}), 2) AS category_spend,
            COUNT(*) AS transaction_count
        FROM dataset
        WHERE 1=1 {filter_clause}
        GROUP BY 1
        ORDER BY category_spend DESC
        LIMIT 10;
        """
        cat_rows, _ = duckdb_client.execute_query(cat_sql, parquet_path)

        # Spend by Period breakdown (monthly or quarterly)
        period_rows = []
        if date_col:
            period_sql = f"""
            SELECT
                SUBSTRING(CAST({_quote_col(date_col)} AS VARCHAR), 1, 7) AS period,
                ROUND(SUM({_num_expr(spend_col)}), 2) AS period_spend,
                COUNT(*) AS count
            FROM dataset
            WHERE 1=1 AND {_quote_col(date_col)} IS NOT NULL {filter_clause}
            GROUP BY 1
            ORDER BY period ASC
            LIMIT 24;
            """
            try:
                period_rows, _ = duckdb_client.execute_query(period_sql, parquet_path)
            except Exception:
                period_rows = []

        # Top Suppliers breakdown
        supp_sql = f"""
        SELECT
            COALESCE(CAST({_quote_col(supplier_col)} AS VARCHAR), 'Unknown') AS supplier,
            ROUND(SUM({_num_expr(spend_col)}), 2) AS supplier_spend,
            COUNT(*) AS transaction_count
        FROM dataset
        WHERE 1=1 {filter_clause}
        GROUP BY 1
        ORDER BY supplier_spend DESC
        LIMIT 10;
        """
        supp_rows, _ = duckdb_client.execute_query(supp_sql, parquet_path)

        return SpendOverviewResult(
            total_spend=float(base.get("total_spend", 0.0)),
            transaction_count=int(base.get("transaction_count", 0)),
            supplier_count=int(base.get("supplier_count", 0)),
            category_count=int(base.get("category_count", 0)),
            avg_transaction_value=float(base.get("avg_transaction_value", 0.0)),
            spend_by_category=cat_rows,
            spend_by_period=period_rows,
            top_suppliers=supp_rows,
            sql_executed=sql.strip(),
            duration_ms=duration
        )

    def get_pareto_abc(
        self,
        parquet_path: str,
        mapping: Dict[str, Any],
        dimension: str = "supplier",
        threshold_a: float = 80.0,
        threshold_b: float = 15.0
    ) -> ParetoABCResult:
        dim_role = "category" if dimension.lower() == "category" else "supplier"
        dim_col = _resolve_col(mapping, dim_role) or dim_role
        spend_col = _resolve_col(mapping, "spend_amount") or "spend_amount"

        sql = f"""
        WITH entity_spend AS (
            SELECT
                COALESCE(CAST({_quote_col(dim_col)} AS VARCHAR), 'Unknown') AS entity,
                ROUND(SUM({_num_expr(spend_col)}), 2) AS spend,
                COUNT(*) AS count
            FROM dataset
            WHERE {_num_expr(spend_col)} > 0
            GROUP BY 1
        ),
        ranked AS (
            SELECT
                entity,
                spend,
                count,
                SUM(spend) OVER () AS total_sum,
                SUM(spend) OVER (ORDER BY spend DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_spend,
                ROUND((SUM(spend) OVER (ORDER BY spend DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / NULLIF(SUM(spend) OVER (), 0)) * 100.0, 2) AS cum_pct
            FROM entity_spend
        )
        SELECT
            entity,
            spend,
            count,
            cum_pct,
            CASE
                WHEN cum_pct <= {threshold_a} THEN 'A'
                WHEN cum_pct <= ({threshold_a} + {threshold_b}) THEN 'B'
                ELSE 'C'
            END AS abc_tier
        FROM ranked
        ORDER BY spend DESC;
        """
        rows, duration = duckdb_client.execute_query(sql, parquet_path)

        tier_counts = {"A": 0, "B": 0, "C": 0}
        tier_spend = {"A": 0.0, "B": 0.0, "C": 0.0}
        total_s = sum(float(r["spend"]) for r in rows) if rows else 0.0

        for r in rows:
            t = r.get("abc_tier", "C")
            tier_counts[t] = tier_counts.get(t, 0) + 1
            tier_spend[t] = tier_spend.get(t, 0.0) + float(r["spend"])

        tier_summary = {
            "tier_A": {
                "count": tier_counts.get("A", 0),
                "spend": round(tier_spend.get("A", 0.0), 2),
                "spend_pct": round((tier_spend.get("A", 0.0) / total_s * 100), 2) if total_s else 0
            },
            "tier_B": {
                "count": tier_counts.get("B", 0),
                "spend": round(tier_spend.get("B", 0.0), 2),
                "spend_pct": round((tier_spend.get("B", 0.0) / total_s * 100), 2) if total_s else 0
            },
            "tier_C": {
                "count": tier_counts.get("C", 0),
                "spend": round(tier_spend.get("C", 0.0), 2),
                "spend_pct": round((tier_spend.get("C", 0.0) / total_s * 100), 2) if total_s else 0
            },
            "total_entities": len(rows),
            "total_spend": round(total_s, 2)
        }

        return ParetoABCResult(
            dimension=dim_role,
            tier_summary=tier_summary,
            ranked_entities=rows[:50],
            sql_executed=sql.strip(),
            duration_ms=duration
        )

    def get_tail_spend(
        self,
        parquet_path: str,
        mapping: Dict[str, Any],
        tail_threshold_pct: float = 20.0
    ) -> TailSpendResult:
        supplier_col = _resolve_col(mapping, "supplier") or "supplier"
        spend_col = _resolve_col(mapping, "spend_amount") or "spend_amount"

        sql = f"""
        WITH supp_spend AS (
            SELECT
                COALESCE(CAST({_quote_col(supplier_col)} AS VARCHAR), 'Unknown') AS supplier,
                ROUND(SUM({_num_expr(spend_col)}), 2) AS spend,
                COUNT(*) AS count
            FROM dataset
            WHERE {_num_expr(spend_col)} > 0
            GROUP BY 1
        ),
        ranked AS (
            SELECT
                supplier,
                spend,
                count,
                SUM(spend) OVER () AS total_sum,
                ROUND((SUM(spend) OVER (ORDER BY spend DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / NULLIF(SUM(spend) OVER (), 0)) * 100.0, 2) AS cum_pct
            FROM supp_spend
        )
        SELECT
            supplier,
            spend,
            count,
            cum_pct,
            (total_sum - spend) AS remaining_spend,
            total_sum
        FROM ranked
        ORDER BY spend ASC;
        """
        rows, duration = duckdb_client.execute_query(sql, parquet_path)
        if not rows:
            return TailSpendResult()

        total_sum = float(rows[0].get("total_sum", 0.0))
        total_suppliers = len(rows)

        # Tail suppliers are those whose cumulative share from the top exceeds (100 - tail_threshold_pct)
        cutoff_cum_pct = 100.0 - tail_threshold_pct
        tail_rows = [r for r in rows if float(r.get("cum_pct", 0.0)) > cutoff_cum_pct]

        tail_spend = sum(float(r["spend"]) for r in tail_rows)
        tail_count = len(tail_rows)
        avg_tail = tail_spend / tail_count if tail_count else 0.0

        return TailSpendResult(
            total_spend=round(total_sum, 2),
            tail_spend=round(tail_spend, 2),
            tail_spend_pct=round((tail_spend / total_sum * 100), 2) if total_sum else 0.0,
            total_suppliers=total_suppliers,
            tail_suppliers_count=tail_count,
            tail_suppliers_pct=round((tail_count / total_suppliers * 100), 2) if total_suppliers else 0.0,
            avg_spend_per_tail_supplier=round(avg_tail, 2),
            sample_tail_suppliers=tail_rows[:15],
            sql_executed=sql.strip(),
            duration_ms=duration
        )

    def get_pvm_decomposition(
        self,
        parquet_path: str,
        mapping: Dict[str, Any],
        prior_period: Optional[str] = None,
        curr_period: Optional[str] = None
    ) -> PVMDecompositionResult:
        item_col = _resolve_col(mapping, "item") or _resolve_col(mapping, "item_description") or "item_id"
        spend_col = _resolve_col(mapping, "spend_amount") or "spend_amount"
        qty_col = _resolve_col(mapping, "quantity") or "quantity"
        date_col = _resolve_col(mapping, "po_date") or _resolve_col(mapping, "invoice_date") or "date"

        # Determine periods if not explicitly provided
        period_query = f"""
        SELECT DISTINCT SUBSTRING(CAST({_quote_col(date_col)} AS VARCHAR), 1, 7) AS p
        FROM dataset
        WHERE {_quote_col(date_col)} IS NOT NULL
        ORDER BY p DESC
        LIMIT 2;
        """
        p_rows, _ = duckdb_client.execute_query(period_query, parquet_path)
        if len(p_rows) >= 2:
            p1 = curr_period or p_rows[0]["p"]
            p0 = prior_period or p_rows[1]["p"]
        else:
            p1 = curr_period or "Period_1"
            p0 = prior_period or "Period_0"

        sql = f"""
        WITH period_stats AS (
            SELECT
                COALESCE(CAST({_quote_col(item_col)} AS VARCHAR), 'Unknown') AS item_id,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p0}%' THEN {_num_expr(spend_col)} ELSE 0 END) AS spend_0,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p0}%' THEN {_num_expr(qty_col)} ELSE 0 END) AS qty_0,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p1}%' THEN {_num_expr(spend_col)} ELSE 0 END) AS spend_1,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p1}%' THEN {_num_expr(qty_col)} ELSE 0 END) AS qty_1
            FROM dataset
            GROUP BY 1
            HAVING qty_0 > 0 AND qty_1 > 0
        ),
        pvm_calc AS (
            SELECT
                item_id,
                spend_0, spend_1,
                (spend_1 - spend_0) AS delta_spend,
                (spend_1 / NULLIF(qty_1, 0)) AS price_1,
                (spend_0 / NULLIF(qty_0, 0)) AS price_0,
                qty_0, qty_1,
                ((spend_1 / NULLIF(qty_1, 0)) - (spend_0 / NULLIF(qty_0, 0))) * qty_1 AS price_effect,
                (qty_1 - qty_0) * (spend_0 / NULLIF(qty_0, 0)) AS volume_effect
            FROM period_stats
        )
        SELECT
            ROUND(SUM(spend_0), 2) AS prior_spend,
            ROUND(SUM(spend_1), 2) AS current_spend,
            ROUND(SUM(delta_spend), 2) AS total_delta,
            ROUND(SUM(price_effect), 2) AS total_price_effect,
            ROUND(SUM(volume_effect), 2) AS total_volume_effect,
            ROUND(SUM(delta_spend) - SUM(price_effect) - SUM(volume_effect), 2) AS total_mix_effect,
            COUNT(DISTINCT item_id) AS matched_items_count
        FROM pvm_calc;
        """
        rows, duration = duckdb_client.execute_query(sql, parquet_path)
        base = rows[0] if rows else {}

        prior_s = float(base.get("prior_spend", 0.0) or 0.0)
        curr_s = float(base.get("current_spend", 0.0) or 0.0)
        tot_var = float(base.get("total_delta", 0.0) or 0.0)
        p_eff = float(base.get("total_price_effect", 0.0) or 0.0)
        v_eff = float(base.get("total_volume_effect", 0.0) or 0.0)
        m_eff = float(base.get("total_mix_effect", 0.0) or 0.0)
        unexplained = round(tot_var - (p_eff + v_eff + m_eff), 2)

        # Top drivers query
        driver_sql = f"""
        WITH period_stats AS (
            SELECT
                COALESCE(CAST({_quote_col(item_col)} AS VARCHAR), 'Unknown') AS item_id,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p0}%' THEN {_num_expr(spend_col)} ELSE 0 END) AS spend_0,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p0}%' THEN {_num_expr(qty_col)} ELSE 0 END) AS qty_0,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p1}%' THEN {_num_expr(spend_col)} ELSE 0 END) AS spend_1,
                SUM(CASE WHEN CAST({_quote_col(date_col)} AS VARCHAR) LIKE '{p1}%' THEN {_num_expr(qty_col)} ELSE 0 END) AS qty_1
            FROM dataset
            GROUP BY 1
            HAVING qty_0 > 0 AND qty_1 > 0
        )
        SELECT
            item_id,
            ROUND(((spend_1 / qty_1) - (spend_0 / qty_0)) * qty_1, 2) AS price_effect,
            ROUND((qty_1 - qty_0) * (spend_0 / qty_0), 2) AS volume_effect,
            ROUND((spend_1 / qty_1), 2) AS price_curr,
            ROUND((spend_0 / qty_0), 2) AS price_prior
        FROM period_stats
        ORDER BY price_effect DESC
        LIMIT 5;
        """
        top_drivers, _ = duckdb_client.execute_query(driver_sql, parquet_path)

        return PVMDecompositionResult(
            prior_period_spend=prior_s,
            current_period_spend=curr_s,
            total_variance=tot_var,
            price_effect=p_eff,
            volume_effect=v_eff,
            mix_effect=m_eff,
            unexplained_residual=unexplained,
            reconciliation_check_pass=bool(abs(unexplained) <= 0.05),
            matched_items_count=int(base.get("matched_items_count", 0) or 0),
            top_price_increase_items=top_drivers,
            sql_executed=sql.strip(),
            duration_ms=duration
        )

    def get_price_dispersion(
        self,
        parquet_path: str,
        mapping: Dict[str, Any],
        min_transactions: int = 2,
        cv_threshold: float = 10.0,
        limit: int = 15
    ) -> PriceDispersionResult:
        item_col = _resolve_col(mapping, "item") or _resolve_col(mapping, "item_description") or "item_id"
        supp_col = _resolve_col(mapping, "supplier") or "supplier"
        price_col = _resolve_col(mapping, "unit_price") or "unit_price"
        qty_col = _resolve_col(mapping, "quantity") or "quantity"
        spend_col = _resolve_col(mapping, "spend_amount") or "spend_amount"

        sql = f"""
        WITH item_pricing AS (
            SELECT
                COALESCE(CAST({_quote_col(item_col)} AS VARCHAR), 'Unknown') AS item_id,
                COUNT(*) AS transaction_count,
                COUNT(DISTINCT {_quote_col(supp_col)}) AS supplier_count,
                SUM({_num_expr(qty_col)}) AS total_volume,
                SUM({_num_expr(spend_col)}) AS total_spend,
                ROUND(SUM({_num_expr(spend_col)}) / NULLIF(SUM({_num_expr(qty_col)}), 0), 2) AS vwap,
                ROUND(MIN({_num_expr(price_col)}), 2) AS min_price,
                ROUND(MAX({_num_expr(price_col)}), 2) AS max_price,
                ROUND(AVG({_num_expr(price_col)}), 2) AS avg_price,
                ROUND((STDDEV_SAMP({_num_expr(price_col)}) / NULLIF(AVG({_num_expr(price_col)}), 0)) * 100.0, 2) AS cv_percent
            FROM dataset
            WHERE {_num_expr(qty_col)} > 0 AND {_num_expr(price_col)} > 0
            GROUP BY 1
            HAVING COUNT(*) >= {min_transactions} AND COUNT(DISTINCT {_quote_col(supp_col)}) >= 2
        )
        SELECT
            item_id,
            transaction_count,
            supplier_count,
            ROUND(total_spend, 2) AS total_spend,
            vwap,
            min_price,
            max_price,
            cv_percent,
            ROUND(total_spend - (total_volume * min_price), 2) AS max_harmonization_opportunity
        FROM item_pricing
        WHERE cv_percent >= {cv_threshold}
        ORDER BY max_harmonization_opportunity DESC
        LIMIT {limit};
        """
        rows, duration = duckdb_client.execute_query(sql, parquet_path)
        tot_opp = sum(float(r["max_harmonization_opportunity"]) for r in rows) if rows else 0.0

        return PriceDispersionResult(
            items_analyzed_count=len(rows),
            high_dispersion_items_count=len([r for r in rows if float(r.get("cv_percent", 0)) >= cv_threshold]),
            total_harmonization_opportunity=round(tot_opp, 2),
            top_dispersed_items=rows,
            sql_executed=sql.strip(),
            duration_ms=duration
        )

    def get_duplicate_candidates(
        self,
        parquet_path: str,
        mapping: Dict[str, Any],
        window_days: int = 7,
        limit: int = 25
    ) -> DuplicateCandidatesResult:
        supp_col = _resolve_col(mapping, "supplier") or "supplier"
        spend_col = _resolve_col(mapping, "spend_amount") or "spend_amount"
        date_col = _resolve_col(mapping, "invoice_date") or _resolve_col(mapping, "po_date") or "date"

        sql = f"""
        SELECT
            COALESCE(CAST(a.{_quote_col(supp_col)} AS VARCHAR), 'Unknown') AS supplier,
            ROUND({_num_expr("a." + supp_col if False else spend_col)}, 2) AS amount,
            CAST(a.{_quote_col(date_col)} AS VARCHAR) AS date_a,
            CAST(b.{_quote_col(date_col)} AS VARCHAR) AS date_b,
            ABS(DATEDIFF('day', CAST(a.{_quote_col(date_col)} AS DATE), CAST(b.{_quote_col(date_col)} AS DATE))) AS days_apart
        FROM dataset a
        JOIN dataset b
          ON a.{_quote_col(supp_col)} = b.{_quote_col(supp_col)}
         AND {_num_expr("a." + spend_col)} = {_num_expr("b." + spend_col)}
         AND CAST(a.{_quote_col(date_col)} AS DATE) < CAST(b.{_quote_col(date_col)} AS DATE)
        WHERE ABS(DATEDIFF('day', CAST(a.{_quote_col(date_col)} AS DATE), CAST(b.{_quote_col(date_col)} AS DATE))) <= {window_days}
        ORDER BY amount DESC
        LIMIT {limit};
        """
        try:
            rows, duration = duckdb_client.execute_query(sql, parquet_path)
        except Exception:
            rows, duration = [], 0.0

        tot_dup = sum(float(r["amount"]) for r in rows) if rows else 0.0

        return DuplicateCandidatesResult(
            candidate_pairs_count=len(rows),
            total_duplicate_risk_amount=round(tot_dup, 2),
            candidate_pairs=rows,
            sql_executed=sql.strip(),
            duration_ms=duration
        )

    def get_contract_leakage(
        self,
        parquet_path: str,
        mapping: Dict[str, Any],
        category: Optional[str] = None
    ) -> ContractLeakageResult:
        supp_col = _resolve_col(mapping, "supplier") or "supplier"
        spend_col = _resolve_col(mapping, "spend_amount") or "spend_amount"
        contract_col = _resolve_col(mapping, "contract") or "contract"

        sql = f"""
        WITH supp_contract_stats AS (
            SELECT
                COALESCE(CAST({_quote_col(supp_col)} AS VARCHAR), 'Unknown') AS supplier,
                SUM(CASE WHEN {_quote_col(contract_col)} IS TRUE OR CAST({_quote_col(contract_col)} AS VARCHAR) IN ('true', 'TRUE', '1', 'Yes', 'YES') THEN {_num_expr(spend_col)} ELSE 0 END) AS contracted_spend,
                SUM(CASE WHEN {_quote_col(contract_col)} IS NOT TRUE AND CAST({_quote_col(contract_col)} AS VARCHAR) NOT IN ('true', 'TRUE', '1', 'Yes', 'YES') THEN {_num_expr(spend_col)} ELSE 0 END) AS off_contract_spend,
                SUM({_num_expr(spend_col)}) AS total_spend
            FROM dataset
            WHERE {_num_expr(spend_col)} > 0
            GROUP BY 1
        )
        SELECT
            supplier,
            ROUND(contracted_spend, 2) AS contracted_spend,
            ROUND(off_contract_spend, 2) AS off_contract_spend,
            ROUND(total_spend, 2) AS total_spend,
            ROUND((off_contract_spend / NULLIF(total_spend, 0)) * 100.0, 2) AS leakage_pct
        FROM supp_contract_stats
        WHERE contracted_spend > 0 AND off_contract_spend > 0
        ORDER BY off_contract_spend DESC
        LIMIT 15;
        """
        try:
            rows, duration = duckdb_client.execute_query(sql, parquet_path)
        except Exception:
            rows, duration = [], 0.0

        total_sql = f"""
        SELECT
            ROUND(SUM({_num_expr(spend_col)}), 2) AS total_spend,
            ROUND(SUM(CASE WHEN {_quote_col(contract_col)} IS TRUE OR CAST({_quote_col(contract_col)} AS VARCHAR) IN ('true', 'TRUE', '1', 'Yes', 'YES') THEN {_num_expr(spend_col)} ELSE 0 END), 2) AS contracted_spend
        FROM dataset;
        """
        try:
            tot_rows, _ = duckdb_client.execute_query(total_sql, parquet_path)
            tot_s = float(tot_rows[0].get("total_spend", 0.0) or 0.0) if tot_rows else 0.0
            con_s = float(tot_rows[0].get("contracted_spend", 0.0) or 0.0) if tot_rows else 0.0
        except Exception:
            tot_s, con_s = 0.0, 0.0

        leak_sum = sum(float(r["off_contract_spend"]) for r in rows) if rows else 0.0
        off_s = tot_s - con_s

        return ContractLeakageResult(
            total_spend=round(tot_s, 2),
            contracted_spend=round(con_s, 2),
            off_contract_spend=round(off_s, 2),
            contract_compliance_rate_pct=round((con_s / tot_s * 100), 2) if tot_s else 0.0,
            leakage_spend_with_contracted_suppliers=round(leak_sum, 2),
            top_leakage_suppliers=rows,
            sql_executed=sql.strip(),
            duration_ms=duration
        )


spend_tools = SpendToolsEngine()
