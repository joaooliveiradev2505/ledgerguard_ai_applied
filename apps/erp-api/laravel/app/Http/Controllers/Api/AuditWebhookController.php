<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\AuditRun;
use App\Models\Invoice;
use App\Models\PurchaseOrder;
use App\Models\Vendor;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\Rule;

class AuditWebhookController extends Controller
{
    public function handle(Request $request): JsonResponse
    {
        $idempotencyKey = (string) ($request->header('X-Idempotency-Key') ?: $request->input('idempotency_key', ''));

        if ($idempotencyKey === '') {
            return response()->json(['message' => 'Missing X-Idempotency-Key'], 422);
        }

        $existingRun = AuditRun::where('idempotency_key', $idempotencyKey)->first();
        if ($existingRun) {
            return response()->json([
                'status'       => 'already_processed',
                'audit_run_id' => $existingRun->id,
            ], 200);
        }

        $data = $request->validate([
            'invoice_id'                       => ['required', 'integer', 'exists:invoices,id'],
            'invoice_number'                   => ['nullable', 'string', 'max:64'],
            'vendor_tax_id'                    => ['nullable', 'string', 'max:32'],
            'po_number'                        => ['nullable', 'string', 'max:50'],
            'extracted_payload'                => ['nullable', 'array'],
            'model_used'                       => ['required', 'string', 'max:64'],
            'fallback_triggered'               => ['sometimes', 'boolean'],
            'prompt_version'                   => ['required', 'string', 'max:32'],
            'input_tokens'                     => ['sometimes', 'integer', 'min:0'],
            'output_tokens'                    => ['sometimes', 'integer', 'min:0'],
            'estimated_cost_usd'               => ['sometimes', 'numeric', 'min:0'],
            'latency_ms'                       => ['sometimes', 'integer', 'min:0'],
            'confidence_score'                 => ['required', 'numeric', 'between:0,1'],
            'decision'                         => ['required', Rule::in(['auto_approve', 'human_review', 'auto_reject'])],
            'reasoning_summary'                => ['required', 'string'],
            'discrepancies'                    => ['present', 'array'],
            'discrepancies.*.type'             => ['required', Rule::in([
                'price_mismatch', 'quantity_mismatch', 'phantom_item',
                'tax_error', 'po_not_found', 'duplicate_invoice',
            ])],
            'discrepancies.*.severity'         => ['required', Rule::in(['low', 'medium', 'critical'])],
            'discrepancies.*.expected_value'   => ['nullable', 'string', 'max:255'],
            'discrepancies.*.found_value'      => ['nullable', 'string', 'max:255'],
            'discrepancies.*.financial_impact' => ['required', 'numeric', 'min:0'],
            'discrepancies.*.evidence_quote'   => ['required', 'string'],
        ]);

        $auditRun = DB::transaction(function () use ($data, $idempotencyKey) {
            $invoice = Invoice::lockForUpdate()->findOrFail($data['invoice_id']);

            $auditRun = AuditRun::create([
                'invoice_id'         => $invoice->id,
                'idempotency_key'    => $idempotencyKey,
                'model_used'         => $data['model_used'],
                'fallback_triggered' => $data['fallback_triggered'] ?? false,
                'prompt_version'     => $data['prompt_version'],
                'input_tokens'       => $data['input_tokens'] ?? 0,
                'output_tokens'      => $data['output_tokens'] ?? 0,
                'estimated_cost_usd' => $data['estimated_cost_usd'] ?? 0,
                'latency_ms'         => $data['latency_ms'] ?? 0,
                'confidence_score'   => $data['confidence_score'],
                'decision'           => $data['decision'],
                'reasoning_summary'  => $data['reasoning_summary'],
            ]);

            if (! empty($data['discrepancies'])) {
                $auditRun->discrepancies()->createMany($data['discrepancies']);
            }

            $nextStatus = match ($data['decision']) {
                'auto_approve' => 'auto_approved',
                'human_review' => 'needs_review',
                'auto_reject'  => 'rejected',
            };

            $vendorId = ! empty($data['vendor_tax_id'])
                ? Vendor::where('tax_id', $data['vendor_tax_id'])->value('id')
                : $invoice->vendor_id;

            $poId = ! empty($data['po_number'])
                ? PurchaseOrder::where('po_number', $data['po_number'])->value('id')
                : $invoice->purchase_order_id;

            $invoice->update([
                'invoice_number'    => $data['invoice_number'] ?? $invoice->invoice_number,
                'vendor_id'         => $vendorId,
                'purchase_order_id' => $poId,
                'extracted_payload' => $data['extracted_payload'] ?? $invoice->extracted_payload,
                'status'            => $invoice->status === 'approved_by_human' ? $invoice->status : $nextStatus,
            ]);

            return $auditRun;
        });

        return response()->json([
            'status'         => 'processed',
            'audit_run_id'   => $auditRun->id,
            'invoice_status' => $auditRun->invoice->status,
        ], 200);
    }
}
