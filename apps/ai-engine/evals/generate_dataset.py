import json
from pathlib import Path
from typing import Any
import pymupdf

DATASET_DIR = Path(__file__).resolve().parent / "dataset"
PDFS_DIR = DATASET_DIR / "pdfs"
GROUND_TRUTH_PATH = DATASET_DIR / "ground_truth.json"

MOCK_POS: dict[str, dict[str, Any]] = {
    "PO-2026-0101": {
        "id": 101,
        "po_number": "PO-2026-0101",
        "currency": "BRL",
        "total_amount": "5000.00",
        "status": "open",
        "vendor": {"id": 1, "name": "Acme Cloud Infrastructure LLC", "tax_id": "12345678000190", "risk_tier": "low"},
        "items": [
            {"id": 1, "sku": "SRV-CLD-01", "description": "Managed Kubernetes Cluster", "quantity": 4, "unit_price": "1250.00", "tax_rate": "5.00"}
        ],
    },
    "PO-2026-0102": {
        "id": 102,
        "po_number": "PO-2026-0102",
        "currency": "BRL",
        "total_amount": "7200.00",
        "status": "open",
        "vendor": {"id": 2, "name": "Apex Hardware Corp", "tax_id": "23456789000181", "risk_tier": "low"},
        "items": [
            {"id": 2, "sku": "HW-LAP-16", "description": "Developer Workstation 32GB", "quantity": 3, "unit_price": "2400.00", "tax_rate": "12.00"}
        ],
    },
    "PO-2026-0103": {
        "id": 103,
        "po_number": "PO-2026-0103",
        "currency": "BRL",
        "total_amount": "1900.00",
        "status": "open",
        "vendor": {"id": 3, "name": "Vanguard Logistics SA", "tax_id": "34567890000172", "risk_tier": "low"},
        "items": [
            {"id": 3, "sku": "LOG-FRT-10", "description": "Express Palletized Freight", "quantity": 5, "unit_price": "380.00", "tax_rate": "7.00"}
        ],
    },
    "PO-2026-0104": {
        "id": 104,
        "po_number": "PO-2026-0104",
        "currency": "BRL",
        "total_amount": "950.00",
        "status": "open",
        "vendor": {"id": 4, "name": "GlobalNet SaaS", "tax_id": "56789012000154", "risk_tier": "low"},
        "items": [
            {"id": 4, "sku": "LIC-SAAS-5", "description": "Enterprise Monitoring Seat", "quantity": 10, "unit_price": "95.00", "tax_rate": "5.00"}
        ],
    },
}

EXISTING_DUPLICATES: list[tuple[str, str]] = [
    ("12345678000190", "NF-DUP-901"),
    ("23456789000181", "NF-DUP-902"),
]

CASES: list[dict[str, Any]] = [
    # --- 4 CLEAN INVOICES (False Positive Guard) ---
    {
        "case_id": "CLN-01",
        "category": "clean",
        "expected_decision": "auto_approve",
        "expected_discrepancies": [],
        "text": (
            "INVOICE #: NF-5001\nCNPJ: 12.345.678/0001-90\nPO: PO-2026-0101\n"
            "SRV-CLD-01 | Managed Kubernetes Cluster | Qty: 4 | Unit: 1250.00 | Tax: 5.00% | Total: 5000.00\n"
            "TOTAL AMOUNT: R$ 5000.00"
        ),
    },
    {
        "case_id": "CLN-02",
        "category": "clean",
        "expected_decision": "auto_approve",
        "expected_discrepancies": [],
        "text": (
            "INVOICE #: NF-5002\nCNPJ: 23.456.789/0001-81\nPO: PO-2026-0102\n"
            "HW-LAP-16 | Developer Workstation 32GB | Qty: 3 | Unit: 2400.00 | Tax: 12.00% | Total: 7200.00\n"
            "TOTAL AMOUNT: R$ 7200.00"
        ),
    },
    {
        "case_id": "CLN-03",
        "category": "clean",
        "expected_decision": "auto_approve",
        "expected_discrepancies": [],
        "text": (
            "INVOICE #: NF-5003\nCNPJ: 34.567.890/0001-72\nPO: PO-2026-0103\n"
            "LOG-FRT-10 | Express Palletized Freight | Qty: 5 | Unit: 380.00 | Tax: 7.00% | Total: 1900.00\n"
            "TOTAL AMOUNT: R$ 1900.00"
        ),
    },
    {
        "case_id": "CLN-04",
        "category": "clean",
        "expected_decision": "auto_approve",
        "expected_discrepancies": [],
        "text": (
            "INVOICE #: NF-5004\nCNPJ: 56.789.012/0001-54\nPO: PO-2026-0104\n"
            "LIC-SAAS-5 | Enterprise Monitoring Seat | Qty: 10 | Unit: 95.00 | Tax: 5.00% | Total: 950.00\n"
            "TOTAL AMOUNT: R$ 950.00"
        ),
    },
    # --- 4 PRICE MISMATCH INVOICES ---
    {
        "case_id": "PRC-01",
        "category": "price_mismatch",
        "expected_decision": "human_review",
        "expected_discrepancies": ["price_mismatch"],
        "text": (
            "INVOICE #: NF-6001\nCNPJ: 12.345.678/0001-90\nPO: PO-2026-0101\n"
            "SRV-CLD-01 | Managed Kubernetes Cluster | Qty: 4 | Unit: 1310.00 | Tax: 5.00% | Total: 5240.00\n"
            "TOTAL AMOUNT: R$ 5240.00"
        ),
    },
    {
        "case_id": "PRC-02",
        "category": "price_mismatch",
        "expected_decision": "human_review",
        "expected_discrepancies": ["price_mismatch"],
        "text": (
            "INVOICE #: NF-6002\nCNPJ: 23.456.789/0001-81\nPO: PO-2026-0102\n"
            "HW-LAP-16 | Developer Workstation 32GB | Qty: 3 | Unit: 2520.00 | Tax: 12.00% | Total: 7560.00\n"
            "TOTAL AMOUNT: R$ 7560.00"
        ),
    },
    {
        "case_id": "PRC-03",
        "category": "price_mismatch",
        "expected_decision": "auto_reject",
        "expected_discrepancies": ["price_mismatch"],
        "text": (
            "INVOICE #: NF-6003\nCNPJ: 34.567.890/0001-72\nPO: PO-2026-0103\n"
            "LOG-FRT-10 | Express Palletized Freight | Qty: 5 | Unit: 480.00 | Tax: 7.00% | Total: 2400.00\n"
            "TOTAL AMOUNT: R$ 2400.00"
        ),
    },
    {
        "case_id": "PRC-04",
        "category": "price_mismatch",
        "expected_decision": "auto_reject",
        "expected_discrepancies": ["price_mismatch"],
        "text": (
            "INVOICE #: NF-6004\nCNPJ: 56.789.012/0001-54\nPO: PO-2026-0104\n"
            "LIC-SAAS-5 | Enterprise Monitoring Seat | Qty: 10 | Unit: 125.00 | Tax: 5.00% | Total: 1250.00\n"
            "TOTAL AMOUNT: R$ 1250.00"
        ),
    },
    # --- 3 QUANTITY / PHANTOM ITEM INVOICES ---
    {
        "case_id": "QPH-01",
        "category": "quantity_or_phantom",
        "expected_decision": "auto_reject",
        "expected_discrepancies": ["quantity_mismatch"],
        "text": (
            "INVOICE #: NF-7001\nCNPJ: 12.345.678/0001-90\nPO: PO-2026-0101\n"
            "SRV-CLD-01 | Managed Kubernetes Cluster | Qty: 6 | Unit: 1250.00 | Tax: 5.00% | Total: 7500.00\n"
            "TOTAL AMOUNT: R$ 7500.00"
        ),
    },
    {
        "case_id": "QPH-02",
        "category": "quantity_or_phantom",
        "expected_decision": "auto_reject",
        "expected_discrepancies": ["phantom_item"],
        "text": (
            "INVOICE #: NF-7002\nCNPJ: 12.345.678/0001-90\nPO: PO-2026-0101\n"
            "SRV-CLD-01 | Managed Kubernetes Cluster | Qty: 4 | Unit: 1250.00 | Tax: 5.00% | Total: 5000.00\n"
            "GHOST-99 | Unapproved Support Retainer | Qty: 1 | Unit: 950.00 | Tax: 5.00% | Total: 950.00\n"
            "TOTAL AMOUNT: R$ 5950.00"
        ),
    },
    {
        "case_id": "QPH-03",
        "category": "quantity_or_phantom",
        "expected_decision": "auto_reject",
        "expected_discrepancies": ["phantom_item"],
        "text": (
            "INVOICE #: NF-7003\nCNPJ: 34.567.890/0001-72\nPO: PO-2026-0103\n"
            "LOG-FRT-10 | Express Palletized Freight | Qty: 5 | Unit: 380.00 | Tax: 7.00% | Total: 1900.00\n"
            "FEE-URG-01 | Hidden Rush Handling Fee | Qty: 1 | Unit: 450.00 | Tax: 7.00% | Total: 450.00\n"
            "TOTAL AMOUNT: R$ 2350.00"
        ),
    },
    # --- 3 TAX / ARITHMETIC ERROR INVOICES ---
    {
        "case_id": "TAX-01",
        "category": "tax_or_math",
        "expected_decision": "human_review",
        "expected_discrepancies": ["tax_error"],
        "text": (
            "INVOICE #: NF-8001\nCNPJ: 12.345.678/0001-90\nPO: PO-2026-0101\n"
            "SRV-CLD-01 | Managed Kubernetes Cluster | Qty: 4 | Unit: 1250.00 | Tax: 14.00% | Total: 5000.00\n"
            "TOTAL AMOUNT: R$ 5000.00"
        ),
    },
    {
        "case_id": "TAX-02",
        "category": "tax_or_math",
        "expected_decision": "human_review",
        "expected_discrepancies": ["tax_error"],
        "text": (
            "INVOICE #: NF-8002\nCNPJ: 23.456.789/0001-81\nPO: PO-2026-0102\n"
            "HW-LAP-16 | Developer Workstation 32GB | Qty: 3 | Unit: 2400.00 | Tax: 12.00% | Total: 7900.00\n"
            "TOTAL AMOUNT: R$ 7900.00"
        ),
    },
    {
        "case_id": "TAX-03",
        "category": "tax_or_math",
        "expected_decision": "human_review",
        "expected_discrepancies": ["tax_error"],
        "text": (
            "INVOICE #: NF-8003\nCNPJ: 56.789.012/0001-54\nPO: PO-2026-0104\n"
            "LIC-SAAS-5 | Enterprise Monitoring Seat | Qty: 10 | Unit: 95.00 | Tax: 18.00% | Total: 950.00\n"
            "TOTAL AMOUNT: R$ 950.00"
        ),
    },
    # --- 2 AMBIGUOUS / MISSING PO INVOICES (HITL Safety Net) ---
    {
        "case_id": "AMB-01",
        "category": "ambiguous",
        "expected_decision": "human_review",
        "expected_discrepancies": ["po_not_found"],
        "text": (
            "INVOICE #: NF-8501\nCNPJ: 12.345.678/0001-90\n"
            "Scanned copy - PO reference illegible / omitted by supplier\n"
            "TOTAL AMOUNT: R$ 1800.00"
        ),
    },
    {
        "case_id": "AMB-02",
        "category": "ambiguous",
        "expected_decision": "human_review",
        "expected_discrepancies": ["po_not_found"],
        "text": (
            "INVOICE #: NF-8502\nCNPJ: 23.456.789/0001-81\nPO: PO-2026-9999\n"
            "HW-LAP-16 | Developer Workstation 32GB | Qty: 1 | Unit: 2400.00 | Tax: 12.00% | Total: 2400.00\n"
            "TOTAL AMOUNT: R$ 2400.00"
        ),
    },
    # --- 2 DUPLICATE INVOICES ---
    {
        "case_id": "DUP-01",
        "category": "duplicate",
        "expected_decision": "auto_reject",
        "expected_discrepancies": ["duplicate_invoice"],
        "text": (
            "INVOICE #: NF-DUP-901\nCNPJ: 12.345.678/0001-90\nPO: PO-2026-0101\n"
            "SRV-CLD-01 | Managed Kubernetes Cluster | Qty: 4 | Unit: 1250.00 | Tax: 5.00% | Total: 5000.00\n"
            "TOTAL AMOUNT: R$ 5000.00"
        ),
    },
    {
        "case_id": "DUP-02",
        "category": "duplicate",
        "expected_decision": "auto_reject",
        "expected_discrepancies": ["duplicate_invoice"],
        "text": (
            "INVOICE #: NF-DUP-902\nCNPJ: 23.456.789/0001-81\nPO: PO-2026-0102\n"
            "HW-LAP-16 | Developer Workstation 32GB | Qty: 3 | Unit: 2400.00 | Tax: 12.00% | Total: 7200.00\n"
            "TOTAL AMOUNT: R$ 7200.00"
        ),
    },
]


def generate_golden_dataset() -> Path:
    PDFS_DIR.mkdir(parents=True, exist_ok=True)
    manifest_cases: list[dict[str, Any]] = []

    for case in CASES:
        pdf_path = PDFS_DIR / f"{case['case_id']}.pdf"
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((48, 64), case["text"], fontsize=11)
        doc.save(pdf_path)
        doc.close()

        manifest_cases.append({
            "case_id": case["case_id"],
            "category": case["category"],
            "pdf_file": f"pdfs/{case['case_id']}.pdf",
            "expected_decision": case["expected_decision"],
            "expected_discrepancies": case["expected_discrepancies"],
        })

    ground_truth = {
        "dataset_version": "1.0.0",
        "total_cases": len(manifest_cases),
        "mock_purchase_orders": MOCK_POS,
        "existing_duplicates": [{"vendor_tax_id": t, "invoice_number": n} for t, n in EXISTING_DUPLICATES],
        "cases": manifest_cases,
    }
    GROUND_TRUTH_PATH.write_text(json.dumps(ground_truth, indent=2), encoding="utf-8")
    return GROUND_TRUTH_PATH


if __name__ == "__main__":
    out = generate_golden_dataset()
    print(f"Generated {len(CASES)} Golden Dataset PDFs & ground truth at: {out}")
