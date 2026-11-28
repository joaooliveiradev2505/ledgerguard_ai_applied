from fastapi import FastAPI
from app.schemas import AuditRequest, AuditResultSchema

app = FastAPI(title="LedgerGuard AI Engine", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/audits/process", response_model=AuditResultSchema)
def process_audit(payload: AuditRequest) -> AuditResultSchema:
    # TODO: Validar X-Signature (HMAC-SHA256), extrair PDF via PyMuPDF,
    # consultar Tools no Laravel e rodar LLM com Structured Outputs + Fallback.
    raise NotImplementedError("Audit pipeline pending implementation")
