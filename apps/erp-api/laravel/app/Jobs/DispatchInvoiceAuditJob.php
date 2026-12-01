<?php

namespace App\Jobs;

use App\Models\Invoice;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;

class DispatchInvoiceAuditJob implements ShouldQueue
{
    use Queueable;

    public int $tries = 3;
    public array $backoff = [10, 30, 60];

    public function __construct(public Invoice $invoice)
    {
    }

    public function handle(): void
    {
        $baseUrl = rtrim((string) config('services.ai_engine.url'), '/');
        $secret = (string) config('services.ai_engine.hmac_secret');
        $payload = [
            'invoice_id'    => $this->invoice->id,
            'file_path'     => Storage::path($this->invoice->file_path),
            'callback_url'  => url('/api/webhooks/audit-completed'),
        ];

        $rawBody = json_encode($payload, JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
        $signature = hash_hmac('sha256', $rawBody, $secret);

        Http::timeout(15)
            ->withHeaders([
                'X-Signature'           => $signature,
                'X-Idempotency-Key'     => $this->invoice->idempotency_key,
                'Accept'                => 'application/json',
            ])
            ->withBody($rawBody, 'application/json')
            ->post("{$baseUrl}/v1/audits/process")
            ->throw();
    }
}
