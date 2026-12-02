import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    webhook_hmac_secret: str = os.getenv("WEBHOOK_HMAC_SECRET", "dev-hmac-secret-123")
    internal_api_token: str = os.getenv("INTERNAL_API_TOKEN", "dev-internal-token-123")
    erp_internal_base_url: str = os.getenv("ERP_INTERNAL_BASE_URL", "http://127.0.0.1:8000/api/internal")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    primary_llm_model: str = os.getenv("PRIMARY_LLM_MODEL", "gpt-4o-mini")
    fallback_llm_model: str = os.getenv("FALLBACK_LLM_MODEL", "claude-3-5-haiku-latest")
    prompt_version: str = os.getenv("PROMPT_VERSION", "v1.0.0")


def get_settings() -> Settings:
    return Settings(
        webhook_hmac_secret=os.getenv("WEBHOOK_HMAC_SECRET", "dev-hmac-secret-123"),
        internal_api_token=os.getenv("INTERNAL_API_TOKEN", "dev-internal-token-123"),
        erp_internal_base_url=os.getenv("ERP_INTERNAL_BASE_URL", "http://127.0.0.1:8000/api/internal"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        primary_llm_model=os.getenv("PRIMARY_LLM_MODEL", "gpt-4o-mini"),
        fallback_llm_model=os.getenv("FALLBACK_LLM_MODEL", "claude-3-5-haiku-latest"),
        prompt_version=os.getenv("PROMPT_VERSION", "v1.0.0"),
    )
