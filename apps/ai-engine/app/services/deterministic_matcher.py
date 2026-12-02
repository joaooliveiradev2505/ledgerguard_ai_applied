from decimal import Decimal
from typing import Any
from app.schemas import AuditDiscrepancySchema, DecisionType, ExtractedInvoice, ExtractedLineItem


def _match_po_item(inv_item: ExtractedLineItem, po_items: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Casa item da nota com item do Pedido de Compra por SKU exato ou sobreposição semântica simples."""
    if inv_item.sku:
        for po_item in po_items:
            if (po_item.get("sku") or "").strip().upper() == inv_item.sku.strip().upper():
                return po_item

    inv_words = {w for w in inv_item.description.lower().split() if len(w) > 2}
    best_match = None
    best_overlap = 0
    for po_item in po_items:
        po_words = {w for w in (po_item.get("description") or "").lower().split() if len(w) > 2}
        overlap = len(inv_words & po_words)
        if overlap > best_overlap:
            best_overlap = overlap
            best_match = po_item
    return best_match if best_overlap >= 2 else None


def evaluate_discrepancies_and_decision(
    extracted: ExtractedInvoice,
    po_data: dict[str, Any] | None,
    duplicate_check: dict[str, Any] | None,
    base_confidence: float,
) -> tuple[list[AuditDiscrepancySchema], DecisionType]:
    """
    Motor matemático determinístico (Decimal):
    Garante que cálculos financeiros, alíquotas e tetos de rejeição nunca dependam de aritmética de LLM.
    """
    discrepancies: list[AuditDiscrepancySchema] = []

    # 1. Duplicidade confirmada no ERP
    if duplicate_check and duplicate_check.get("duplicate"):
        impact = float(extracted.total_amount or Decimal("0"))
        discrepancies.append(
            AuditDiscrepancySchema(
                type="duplicate_invoice",
                severity="critical",
                expected_value="Unique invoice number per vendor",
                found_value=extracted.invoice_number or "UNKNOWN",
                financial_impact=impact,
                evidence_quote=f"Invoice {extracted.invoice_number} already exists (ID #{duplicate_check.get('existing_invoice_id')})",
            )
        )
        return discrepancies, "auto_reject"

    # 2. Pedido de Compra inexistente ou ausente
    if not po_data:
        discrepancies.append(
            AuditDiscrepancySchema(
                type="po_not_found",
                severity="medium",
                expected_value="Valid open Purchase Order in ERP",
                found_value=extracted.po_number or "MISSING",
                financial_impact=float(extracted.total_amount or Decimal("0")),
                evidence_quote=f"PO reference: {extracted.po_number or 'None found in document'}",
            )
        )
        return discrepancies, "human_review"

    po_items: list[dict[str, Any]] = po_data.get("items", [])
    po_total = Decimal(str(po_data.get("total_amount", "0")))
    vendor_risk = (po_data.get("vendor") or {}).get("risk_tier", "medium")

    # 3. Conferência linha a linha (Three-Way / Two-Way Matching)
    for item in extracted.items:
        # Conferência aritmética interna da própria linha da nota
        expected_line = Decimal(item.quantity) * item.unit_price
        if item.line_total is not None and abs(item.line_total - expected_line) > Decimal("0.02"):
            diff = abs(item.line_total - expected_line)
            discrepancies.append(
                AuditDiscrepancySchema(
                    type="tax_error",
                    severity="medium",
                    expected_value=f"{expected_line:.2f}",
                    found_value=f"{item.line_total:.2f}",
                    financial_impact=float(diff),
                    evidence_quote=item.raw_line_quote,
                )
            )

        po_item = _match_po_item(item, po_items)
        if not po_item:
            discrepancies.append(
                AuditDiscrepancySchema(
                    type="phantom_item",
                    severity="critical",
                    expected_value="Item registered in Purchase Order",
                    found_value=f"{item.sku or ''} {item.description}".strip(),
                    financial_impact=float(expected_line),
                    evidence_quote=item.raw_line_quote,
                )
            )
            continue

        po_qty = int(po_item["quantity"])
        po_price = Decimal(str(po_item["unit_price"]))
        po_tax = Decimal(str(po_item.get("tax_rate", "0")))

        if item.quantity > po_qty:
            extra_qty = item.quantity - po_qty
            impact_dec = Decimal(extra_qty) * item.unit_price
            discrepancies.append(
                AuditDiscrepancySchema(
                    type="quantity_mismatch",
                    severity="critical" if extra_qty * 2 >= po_qty else "medium",
                    expected_value=str(po_qty),
                    found_value=str(item.quantity),
                    financial_impact=float(impact_dec),
                    evidence_quote=item.raw_line_quote,
                )
            )

        if item.unit_price > po_price:
            diff_unit = item.unit_price - po_price
            impact_dec = diff_unit * Decimal(item.quantity)
            pct = (diff_unit / po_price) if po_price > 0 else Decimal("1")
            discrepancies.append(
                AuditDiscrepancySchema(
                    type="price_mismatch",
                    severity="critical" if pct > Decimal("0.10") else "medium",
                    expected_value=f"{po_price:.2f}",
                    found_value=f"{item.unit_price:.2f}",
                    financial_impact=float(impact_dec),
                    evidence_quote=item.raw_line_quote,
                )
            )

        if item.tax_rate > Decimal("0") and abs(item.tax_rate - po_tax) > Decimal("0.01"):
            tax_diff = abs(item.tax_rate - po_tax) / Decimal("100") * expected_line
            discrepancies.append(
                AuditDiscrepancySchema(
                    type="tax_error",
                    severity="low" if tax_diff < Decimal("50") else "medium",
                    expected_value=f"{po_tax:.2f}%",
                    found_value=f"{item.tax_rate:.2f}%",
                    financial_impact=float(round(tax_diff, 2)),
                    evidence_quote=item.raw_line_quote,
                )
            )

    # 4. Política de Decisão & Governança Human-in-the-Loop (HITL)
    total_impact = Decimal(str(sum(d.financial_impact for d in discrepancies)))
    has_critical = any(d.severity == "critical" for d in discrepancies)

    if has_critical and po_total > 0 and (total_impact / po_total) > Decimal("0.10"):
        return discrepancies, "auto_reject"

    if not discrepancies and base_confidence >= 0.95 and vendor_risk == "low":
        return discrepancies, "auto_approve"

    return discrepancies, "human_review"
