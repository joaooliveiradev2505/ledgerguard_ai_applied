<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Jobs\DispatchInvoiceAuditJob;
use App\Models\Invoice;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Str;

class InvoiceController extends Controller
{
    public function store(Request $request): JsonResponse
    {
        $request->validate([
            'file' => ['required', 'file', 'mimes:pdf', 'max:10240'],
        ]);

        $path = $request->file('file')->store('invoices');

        $invoice = Invoice::create([
            'file_path'       => $path,
            'status'          => 'processing',
            'idempotency_key' => (string) Str::uuid(),
        ]);

        DispatchInvoiceAuditJob::dispatch($invoice);

        return response()->json($invoice, 202);
    }
}
