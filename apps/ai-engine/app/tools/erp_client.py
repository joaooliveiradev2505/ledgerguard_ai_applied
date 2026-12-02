from typing import Any
import httpx
from app.config import Settings, get_settings


class ErpToolClient:
    """Cliente seguro para consultar as Tools internas do Core ERP (Laravel)."""

    def __init__(self, settings: Settings | None = None, transport: httpx.BaseTransport | None = None):
        self.settings = settings or get_settings()
        self.base_url = self.settings.erp_internal_base_url.rstrip("/")
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        return {
            "X-Internal-Token": self.settings.internal_api_token,
            "Accept": "application/json",
        }

    def get_purchase_order(self, po_number: str) -> dict[str, Any] | None:
        with httpx.Client(timeout=10.0, transport=self._transport) as client:
            resp = client.get(f"{self.base_url}/purchase-orders/{po_number}", headers=self._headers())
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()

    def check_duplicate_invoice(self, vendor_tax_id: str, invoice_number: str) -> dict[str, Any]:
        with httpx.Client(timeout=10.0, transport=self._transport) as client:
            resp = client.get(
                f"{self.base_url}/invoices/check-duplicate",
                params={"vendor_tax_id": vendor_tax_id, "invoice_number": invoice_number},
                headers=self._headers(),
            )
            resp.raise_for_status()
            return resp.json()

    def get_vendor_price_history(self, vendor_tax_id: str, sku: str | None = None) -> dict[str, Any]:
        params = {"sku": sku} if sku else {}
        with httpx.Client(timeout=10.0, transport=self._transport) as client:
            resp = client.get(
                f"{self.base_url}/vendors/{vendor_tax_id}/history",
                params=params,
                headers=self._headers(),
            )
            resp.raise_for_status()
            return resp.json()
