import re
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


CANONICAL_ROLE_PATTERNS = {
    "spend_amount": [
        r"(?:total_invoice_usd|net_spend_usd|total_spend|spend_amount|invoice_amount|po_value|line_amount|net_amount|total_amount|billed_amount|paid_amount|total_invoice|net_spend|spend|amount|total_cost|cost_amount)",
    ],
    "po_date": [
        r"(?:po_date|order_date|purchase_date|creation_date|doc_date|transaction_date|txn_date)",
    ],
    "invoice_date": [
        r"(?:invoice_date|bill_date|payment_date|inv_date|due_date|paid_date|date)",
    ],
    "supplier": [
        r"(?:supplier_name|vendor_name|supplier|vendor|seller|merchant|payee|supplier_id|vendor_id)",
    ],
    "category": [
        r"(?:category_l1|category|commodity|sub_category|family|group|spend_category|unspsc|gl_category)",
    ],
    "item": [
        r"(?:item_description|item|sku|part_num|material|product_id|part_no|material_id|item_id|item_code)",
    ],
    "item_description": [
        r"(?:item_desc|description|desc|material_name|product_name|material_desc)",
    ],
    "quantity": [
        r"(?:qty|quantity|units|volume|ordered_qty|billed_qty|po_qty)",
    ],
    "unit_price": [
        r"(?:unit_price_local|unit_price|rate|price_per_unit|unit_cost|price|item_price)",
    ],
    "uom": [
        r"(?:uom|unit_of_measure|unit|measure)",
    ],
    "contract": [
        r"(?:on_contract|contract|contracted|is_contract|contract_flag|contract_id|agreement_id)",
    ],
    "payment_terms": [
        r"(?:terms|payment_terms|pay_terms|net_terms|credit_terms)",
    ],
    "currency": [
        r"(?:currency|curr|iso_curr|curr_code)",
    ]
}


class ColumnRoleAssignment(BaseModel):
    canonical_role: str
    column_name: Optional[str] = None
    confidence: float = 0.0
    sample_values: List[Any] = Field(default_factory=list)


class SpendCapabilities(BaseModel):
    has_spend: bool = False
    has_dates: bool = False
    has_supplier: bool = False
    has_category: bool = False
    has_item: bool = False
    has_pvm_capability: bool = False
    has_price_dispersion_capability: bool = False
    has_contract_leakage_capability: bool = False
    has_duplicate_capability: bool = False
    has_tail_spend_capability: bool = False
    has_payment_terms_capability: bool = False


class SpendSchemaMapper:
    """Heuristically maps uploaded dataset columns to canonical procurement roles."""

    def auto_map(self, columns_metadata: List[Dict[str, Any]]) -> Dict[str, ColumnRoleAssignment]:
        mapping: Dict[str, ColumnRoleAssignment] = {}
        assigned_cols = set()

        for role, patterns in CANONICAL_ROLE_PATTERNS.items():
            best_col = None
            best_score = 0.0
            sample_vals = []

            for col in columns_metadata:
                c_name = str(col.get("name", "")).strip()
                c_clean = re.sub(r"[_\s\-]+", "_", c_name).lower()

                if c_name in assigned_cols:
                    continue

                # Reject organizational or identifier columns from matching monetary spend_amount
                if role == "spend_amount":
                    if any(neg in c_clean for neg in ["center", "centre", "code", "id", "type", "status", "desc", "name", "bucket", "category", "flag", "date"]):
                        continue

                data_type = str(col.get("data_type", "")).upper()
                is_numeric = any(t in data_type for t in ["INT", "DOUBLE", "FLOAT", "NUMERIC", "DECIMAL", "REAL"])

                for pat in patterns:
                    if re.fullmatch(pat, c_clean, re.IGNORECASE):
                        score = 1.0
                    elif re.search(rf"\b{pat}\b", c_clean, re.IGNORECASE):
                        score = 0.85
                    elif re.search(pat, c_clean, re.IGNORECASE):
                        score = 0.65
                    else:
                        score = 0.0

                    if score > 0:
                        if role in ("spend_amount", "quantity", "unit_price"):
                            if is_numeric:
                                score += 0.15
                            else:
                                score -= 0.35

                    if score > best_score:
                        best_score = score
                        best_col = c_name
                        sample_vals = col.get("sample_values", [])

            if best_col and best_score >= 0.5:
                assigned_cols.add(best_col)
                mapping[role] = ColumnRoleAssignment(
                    canonical_role=role,
                    column_name=best_col,
                    confidence=best_score,
                    sample_values=sample_vals[:5]
                )
            else:
                mapping[role] = ColumnRoleAssignment(
                    canonical_role=role,
                    column_name=None,
                    confidence=0.0,
                    sample_values=[]
                )

        return mapping

    def detect_capabilities(self, mapping: Dict[str, Any]) -> SpendCapabilities:
        def has_role(role: str) -> bool:
            val = mapping.get(role)
            if not val:
                return False
            if isinstance(val, dict):
                return bool(val.get("column_name"))
            if hasattr(val, "column_name"):
                return bool(val.column_name)
            return bool(val)

        has_spend = has_role("spend_amount") or has_role("spend") or has_role("amount")
        has_dates = has_role("po_date") or has_role("invoice_date") or has_role("date")
        has_supplier = has_role("supplier") or has_role("vendor")
        has_category = has_role("category")
        has_item = has_role("item") or has_role("item_id") or has_role("item_description") or has_role("sku") or has_role("material")
        has_qty = has_role("quantity") or has_role("qty")
        has_price = has_role("unit_price") or has_role("price")
        has_contract = has_role("contract") or has_role("is_contracted")
        has_terms = has_role("payment_terms")

        return SpendCapabilities(
            has_spend=has_spend,
            has_dates=has_dates,
            has_supplier=has_supplier,
            has_category=has_category,
            has_item=has_item,
            has_pvm_capability=bool(has_spend and has_dates and has_qty and has_price and has_item),
            has_price_dispersion_capability=bool(has_price and has_item and has_supplier),
            has_contract_leakage_capability=bool(has_contract and has_spend and has_supplier),
            has_duplicate_capability=bool(has_spend and has_supplier and has_dates),
            has_tail_spend_capability=bool(has_spend and has_supplier),
            has_payment_terms_capability=bool(has_terms and has_spend)
        )


spend_schema_mapper = SpendSchemaMapper()
