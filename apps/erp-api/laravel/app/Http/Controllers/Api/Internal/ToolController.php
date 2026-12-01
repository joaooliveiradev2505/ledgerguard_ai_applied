<?php

namespace App\Http\Controllers\Api\Internal;

use App\Http\Controllers\Controller;
use App\Models\Invoice;
use App\Models\PurchaseOrder;
use App\Models\PurchaseOrderItem;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;


class ToolController extends Controller
{
    public function showPurchaseOrder(string $poNumber): JsonResponse {
        $po = PurchaseOrder::with(['vendor', 'items'])
            ->where('po_number', $poNumber)
            ->firstOrFail();

        return response()->json($po);
    }

    public function checkDuplicateInvoice(Request $request): JsonResponse {
        $data = $request->validate([
            'vendor_tax_id' => ['required', 'string'],
            'invoice_number' => ['required', 'string'],
        ]);

        $existing = Invoice::where('invoice_number', $data['invoice_number'])
            ->whereHas('vendor', fn ($q) => $q->where('tax_id', $data['vendor_tax_id']))
            ->first(['id', 'status']);

        return response()->json([
            'duplicate'           => (bool) $existing,
            'existing_invoice_id' => $existing?->id,
            'status'              => $existing?->status,
        ]);
    }

    public function vendorPriceHistory(Request $request, string $taxId): JsonResponse {
        $sku = $request->query('sku');

        $history = PurchaseOrderItem::query()
            ->whereHas('purchaseOrder.vendor', fn ($q) => $q->where('tax_id', $taxId))
            ->when($sku, fn ($q) => $q->where('sku', $sku))
            ->with('purchaseOrder:id,po_number,currency,created_at')
            ->latest('id')
            ->limit(10)
            ->get(['id', 'purchase_order_id', 'sku', 'description', 'unit_price', 'tax_rate']);

        return response()->json([
            'vendor_tax_id'  => $taxId,
            'sku'            => $sku,
            'history'        => $history,
        ]);
    }
}
