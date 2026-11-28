from typing import Literal
from pydantic import BaseModel, Field


class AuditRequest(BaseModel):
    invoice_id: int
    file_path: str
    callback_url: str


class AuditDiscrepancySchema(BaseModel):
    type: Literal[
        "price_mismatch",
        "quantity_mismatch",
        "phantom_item",
        "tax_error",
        "po_not_found",
        "duplicate_invoice",
    ]
    severity: Literal["low", "medium", "critical"]
    expected_value: str
    found_value: str
    financial_impact: float
    evidence_quote: str = Field(..., description="Literal quote from the invoice text")


class AuditResultSchema(BaseModel):
    model_used: str
    fallback_triggered: bool = False
    prompt_version: str = "v1.0.0"
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    decision: Literal["auto_approve", "human_review", "auto_reject"]
    reasoning_summary: str
    discrepancies: list[AuditDiscrepancySchema] = []
