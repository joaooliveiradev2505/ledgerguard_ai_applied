import hashlib
import hmac
from fastapi import Header, HTTPException, Request
from app.config import get_settings


def sign_payload(raw_body: bytes, secret: str) -> str:
    """Gera o HMAC-SHA256 hexadecimal idêntico ao hash_hmac('sha256', $rawBody, $secret) do PHP."""
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, provided_signature: str, secret: str) -> bool:
    """Compara assinaturas em tempo constante (equivalente ao hash_equals do PHP)."""
    if not secret or not provided_signature:
        return False
    expected = sign_payload(raw_body, secret)
    return hmac.compare_digest(expected, provided_signature)


async def require_valid_hmac(
    request: Request,
    x_signature: str = Header(default="", alias="X-Signature"),
) -> bytes:
    """Dependency do FastAPI que valida o body bruto antes da rota processar o payload."""
    settings = get_settings()
    raw_body = await request.body()
    if not verify_signature(raw_body, x_signature, settings.webhook_hmac_secret):
        raise HTTPException(status_code=401, detail="Invalid or missing HMAC signature")
    return raw_body
