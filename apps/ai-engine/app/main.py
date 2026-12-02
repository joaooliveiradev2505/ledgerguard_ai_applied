import uuid
import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, Header
from app.config import get_settings
from app.schemas import AuditRequest, AuditWebhookPayload
from app.security import require_valid_hmac, sign_payload
from app.services.llm_auditor import AuditOrchestrator
from app.services.pdf_extractor import extract_text_from_pdf

app = FastAPI(title="LedgerGuard AI Engine", version="0.2.0")


def execute_audit_and_send_webhook(payload: AuditRequest, idempotency_key: str) -> None:
    """Executa o pipeline completo e devolve o resultado assinado com HMAC-SHA256 ao Laravel."""
    settings = get_settings()
    raw_text = extract_text_from_pdf(payload.file_path)

    orchestrator = AuditOrchestrator(settings=settings)
    result, extracted = orchestrator.run_audit(raw_text)

    webhook_data = AuditWebhookPayload(
        **result.model_dump(),
        invoice_id=payload.invoice_id,
        invoice_number=extracted.invoice_number,
        vendor_tax_id=extracted.vendor_tax_id,
        po_number=extracted.po_number,
        extracted_payload=extracted.model_dump(mode="json"),
    )

    raw_json = webhook_data.model_dump_json().encode("utf-8")
    signature = sign_payload(raw_json, settings.webhook_hmac_secret)

    with httpx.Client(timeout=15.0) as client:
        client.post(
            payload.callback_url,
            content=raw_json,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-Signature": signature,
                "X-Idempotency-Key": idempotency_key,
            },
        ).raise_for_status()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/audits/process", status_code=202)
async def process_audit(
    payload: AuditRequest,
    background_tasks: BackgroundTasks,
    _raw_body: bytes = Depends(require_valid_hmac),
    x_idempotency_key: str = Header(default="", alias="X-Idempotency-Key"),
) -> dict[str, str | int]:
    idem_key = x_idempotency_key or str(uuid.uuid4())
    background_tasks.add_task(execute_audit_and_send_webhook, payload, idem_key)
    return {
        "status": "accepted",
        "invoice_id": payload.invoice_id,
        "idempotency_key": idem_key,
    }
