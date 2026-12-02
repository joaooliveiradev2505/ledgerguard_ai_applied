import json
from pathlib import Path
from unittest.mock import patch
import httpx
import pymupdf
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import app
from app.security import sign_payload, verify_signature
from app.services.llm_auditor import AuditOrchestrator
from app.tools.erp_client import ErpToolClient


SAMPLE_PO = {
    "id": 1,
    "po_number": "PO-2026-0001",
    "currency": "BRL",
    "total_amount": "3750.00",
    "status": "open",
    "vendor": {"id": 1, "name": "Acme Cloud", "tax_id": "12345678000190", "risk_tier": "low"},
    "items": [
        {
            "id": 1,
            "sku": "SRV-CLD-01",
            "description": "Managed Kubernetes Cluster (Monthly)",
            "quantity": 3,
            "unit_price": "1250.00",
            "tax_rate": "5.00",
        }
    ],
}


def _mock_erp_transport(duplicate: bool = False) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("X-Internal-Token") == "test-token"
        if "/invoices/check-duplicate" in str(request.url):
            return httpx.Response(200, json={"duplicate": duplicate, "existing_invoice_id": 99 if duplicate else None})
        if "/purchase-orders/PO-2026-0001" in str(request.url):
            return httpx.Response(200, json=SAMPLE_PO)
        return httpx.Response(404, json={"message": "Not found"})

    return httpx.MockTransport(handler)


def test_clean_invoice_triggers_auto_approve() -> None:
    settings = Settings(internal_api_token="test-token", openai_api_key="", anthropic_api_key="")
    erp = ErpToolClient(settings=settings, transport=_mock_erp_transport(duplicate=False))
    orch = AuditOrchestrator(erp_client=erp, settings=settings)

    invoice_text = (
        "INVOICE #: NF-1001\n"
        "CNPJ: 12.345.678/0001-90\n"
        "PO: PO-2026-0001\n"
        "SRV-CLD-01 | Managed Kubernetes Cluster (Monthly) | Qty: 3 | Unit: 1250.00 | Tax: 5.00% | Total: 3750.00\n"
        "TOTAL AMOUNT: R$ 3750.00\n"
    )
    result, extracted = orch.run_audit(invoice_text)

    assert extracted.invoice_number == "NF-1001"
    assert result.decision == "auto_approve"
    assert result.discrepancies == []


def test_inflated_price_over_10_percent_triggers_auto_reject() -> None:
    settings = Settings(internal_api_token="test-token", openai_api_key="", anthropic_api_key="")
    erp = ErpToolClient(settings=settings, transport=_mock_erp_transport(duplicate=False))
    orch = AuditOrchestrator(erp_client=erp, settings=settings)

    invoice_text = (
        "INVOICE #: NF-1002\n"
        "CNPJ: 12.345.678/0001-90\n"
        "PO: PO-2026-0001\n"
        "SRV-CLD-01 | Managed Kubernetes Cluster (Monthly) | Qty: 3 | Unit: 1600.00 | Tax: 5.00% | Total: 4800.00\n"
        "TOTAL AMOUNT: R$ 4800.00\n"
    )
    result, _ = orch.run_audit(invoice_text)

    assert result.decision == "auto_reject"
    assert len(result.discrepancies) == 1
    assert result.discrepancies[0].type == "price_mismatch"
    assert result.discrepancies[0].financial_impact == 1050.0


def test_duplicate_invoice_triggers_immediate_auto_reject() -> None:
    settings = Settings(internal_api_token="test-token", openai_api_key="", anthropic_api_key="")
    erp = ErpToolClient(settings=settings, transport=_mock_erp_transport(duplicate=True))
    orch = AuditOrchestrator(erp_client=erp, settings=settings)

    invoice_text = (
        "INVOICE #: NF-1001\n"
        "CNPJ: 12.345.678/0001-90\n"
        "PO: PO-2026-0001\n"
        "SRV-CLD-01 | Managed Kubernetes Cluster (Monthly) | Qty: 3 | Unit: 1250.00 | Tax: 5.00%\n"
        "TOTAL AMOUNT: R$ 3750.00\n"
    )
    result, _ = orch.run_audit(invoice_text)

    assert result.decision == "auto_reject"
    assert result.discrepancies[0].type == "duplicate_invoice"


def test_primary_llm_failure_automatically_triggers_fallback() -> None:
    settings = Settings(internal_api_token="test-token", openai_api_key="sk-fake-primary", anthropic_api_key="")
    erp = ErpToolClient(settings=settings, transport=_mock_erp_transport(duplicate=False))
    orch = AuditOrchestrator(erp_client=erp, settings=settings)

    invoice_text = (
        "INVOICE #: NF-1005\n"
        "CNPJ: 12.345.678/0001-90\n"
        "PO: PO-2026-0001\n"
        "SRV-CLD-01 | Managed Kubernetes Cluster (Monthly) | Qty: 3 | Unit: 1250.00 | Tax: 5.00%\n"
    )
    with patch.object(orch, "_extract_with_openai", side_effect=TimeoutError("OpenAI 504 timeout")):
        result, _ = orch.run_audit(invoice_text)

    assert result.fallback_triggered is True
    assert result.decision == "auto_approve"


def test_fastapi_endpoint_enforces_hmac_and_sends_signed_callback(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("WEBHOOK_HMAC_SECRET", "e2e-hmac-secret")
    monkeypatch.setenv("INTERNAL_API_TOKEN", "test-token")

    # Cria um PDF real via PyMuPDF
    pdf_file = tmp_path / "sample_invoice.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (50, 72),
        "INVOICE #: NF-2040\nCNPJ: 12.345.678/0001-90\nPO: PO-2026-0001\n"
        "SRV-CLD-01 | Managed Kubernetes Cluster (Monthly) | Qty: 3 | Unit: 1250.00 | Tax: 5.00%\n"
        "TOTAL AMOUNT: R$ 3750.00",
    )
    doc.save(pdf_file)
    doc.close()

    captured_callbacks: list[tuple[bytes, dict[str, str]]] = []

    def fake_post(self, url, content=None, headers=None, **kwargs):
        captured_callbacks.append((content, dict(headers or {})))
        return httpx.Response(200, json={"status": "processed"}, request=httpx.Request("POST", url))

    client = TestClient(app)
    body_dict = {
        "invoice_id": 7,
        "file_path": str(pdf_file),
        "callback_url": "http://erp.local/api/webhooks/audit-completed",
    }
    raw_body = json.dumps(body_dict).encode("utf-8")

    # 1. Sem assinatura -> 401
    resp_unauth = client.post("/v1/audits/process", content=raw_body, headers={"Content-Type": "application/json"})
    assert resp_unauth.status_code == 401

    # 2. Com assinatura HMAC válida -> 202 + callback assinado enviado ao Laravel
    valid_sig = sign_payload(raw_body, "e2e-hmac-secret")
    erp_stub = ErpToolClient(
        settings=Settings(webhook_hmac_secret="e2e-hmac-secret", internal_api_token="test-token"),
        transport=_mock_erp_transport(duplicate=False),
    )

    with (
        patch("app.main.AuditOrchestrator", lambda settings=None: AuditOrchestrator(erp_client=erp_stub, settings=settings)),
        patch.object(httpx.Client, "post", fake_post),
    ):
        resp_ok = client.post(
            "/v1/audits/process",
            content=raw_body,
            headers={
                "Content-Type": "application/json",
                "X-Signature": valid_sig,
                "X-Idempotency-Key": "idem-e2e-007",
            },
        )

    assert resp_ok.status_code == 202
    assert len(captured_callbacks) == 1
    cb_raw, cb_headers = captured_callbacks[0]
    assert cb_headers["X-Idempotency-Key"] == "idem-e2e-007"
    assert verify_signature(cb_raw, cb_headers["X-Signature"], "e2e-hmac-secret") is True
    cb_json = json.loads(cb_raw.decode("utf-8"))
    assert cb_json["invoice_id"] == 7
    assert cb_json["decision"] == "auto_approve"
