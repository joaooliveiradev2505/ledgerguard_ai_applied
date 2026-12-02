import pytest
from pydantic import ValidationError
from app.schemas import AuditDiscrepancySchema, AuditResultSchema
from app.security import sign_payload, verify_signature


def test_hmac_sign_and_verify_matches_php_behavior() -> None:
    raw = b'{"invoice_id":1,"file_path":"/tmp/inv.pdf","callback_url":"http://localhost/cb"}'
    secret = "super-secret-hmac-key"
    sig = sign_payload(raw, secret)

    assert verify_signature(raw, sig, secret) is True
    assert verify_signature(raw + b" ", sig, secret) is False
    assert verify_signature(raw, "tampered", secret) is False


def test_audit_result_schema_enforces_strict_bounds_and_evidence() -> None:
    with pytest.raises(ValidationError):
        AuditResultSchema(
            model_used="gpt-4o-mini",
            confidence_score=1.4,  # fora de 0..1
            decision="auto_approve",
            reasoning_summary="Invalid confidence",
        )

    with pytest.raises(ValidationError):
        AuditDiscrepancySchema(
            type="price_mismatch",
            severity="medium",
            expected_value="100.00",
            found_value="150.00",
            financial_impact=50.0,
            evidence_quote="",  # vazio nao permitido
        )
