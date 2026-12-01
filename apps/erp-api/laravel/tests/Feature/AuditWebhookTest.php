<?php

namespace Tests\Feature;

use App\Models\Invoice;
use Database\Seeders\ErpSeeder;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class AuditWebhookTest extends TestCase
{
    use RefreshDatabase;

    private string $secret = 'webhook-hmac-test-secret';

    protected function setUp(): void
    {
        parent::setUp();
        config(['services.ai_engine.hmac_secret' => $this->secret]);
        $this->seed(ErpSeeder::class);
    }

    public function test_rejects_webhook_with_missing_or_invalid_hmac_signature(): void
    {
        $invoice = Invoice::create([
            'file_path'       => 'invoices/test.pdf',
            'status'          => 'processing',
            'idempotency_key' => 'inv-idem-1',
        ]);

        $payload = [
            'invoice_id'        => $invoice->id,
            'model_used'        => 'gpt-4o-mini',
            'prompt_version'    => 'v1.0.0',
            'confidence_score'  => 0.98,
            'decision'          => 'auto_approve',
            'reasoning_summary' => 'Clean match.',
            'discrepancies'     => [],
        ];
        $raw = json_encode($payload, JSON_THROW_ON_ERROR);

        $this->call('POST', '/api/webhooks/audit-completed', [], [], [], [
            'CONTENT_TYPE'           => 'application/json',
            'HTTP_ACCEPT'            => 'application/json',
            'HTTP_X_SIGNATURE'       => 'tampered-signature',
            'HTTP_X_IDEMPOTENCY_KEY' => 'run-idem-1',
        ], $raw)->assertStatus(401);

        $this->assertDatabaseCount('audit_runs', 0);
    }

    public function test_persists_audit_run_discrepancies_updates_state_and_handles_idempotent_replays(): void
    {
        $invoice = Invoice::create([
            'file_path'       => 'invoices/test.pdf',
            'status'          => 'processing',
            'idempotency_key' => 'inv-idem-2',
        ]);

        $payload = [
            'invoice_id'         => $invoice->id,
            'invoice_number'     => 'NF-2026-88',
            'vendor_tax_id'      => '12345678000190',
            'po_number'          => 'PO-2026-0001',
            'model_used'         => 'claude-3-5-haiku-latest',
            'fallback_triggered' => true,
            'prompt_version'     => 'v1.0.0',
            'input_tokens'       => 850,
            'output_tokens'      => 210,
            'estimated_cost_usd' => 0.000420,
            'latency_ms'         => 1840,
            'confidence_score'   => 0.91,
            'decision'           => 'human_review',
            'reasoning_summary'  => 'Unit price inflated vs PO.',
            'discrepancies'      => [
                [
                    'type'             => 'price_mismatch',
                    'severity'         => 'medium',
                    'expected_value'   => '1250.00',
                    'found_value'      => '1400.00',
                    'financial_impact' => 300.00,
                    'evidence_quote'   => '2x Managed Kubernetes Cluster @ R$ 1.400,00',
                ],
            ],
        ];

        $raw = json_encode($payload, JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
        $sig = hash_hmac('sha256', $raw, $this->secret);
        $headers = [
            'CONTENT_TYPE'           => 'application/json',
            'HTTP_ACCEPT'            => 'application/json',
            'HTTP_X_SIGNATURE'       => $sig,
            'HTTP_X_IDEMPOTENCY_KEY' => 'run-idem-replay-test',
        ];

        // 1ª entrega
        $this->call('POST', '/api/webhooks/audit-completed', [], [], [], $headers, $raw)
            ->assertOk()
            ->assertJson([
                'status'         => 'processed',
                'invoice_status' => 'needs_review',
            ]);

        // 2ª entrega idêntica (Replay): deve retornar 200 already_processed sem duplicar no banco
        $this->call('POST', '/api/webhooks/audit-completed', [], [], [], $headers, $raw)
            ->assertOk()
            ->assertJsonPath('status', 'already_processed');

        $this->assertDatabaseCount('audit_runs', 1);
        $this->assertDatabaseCount('audit_discrepancies', 1);

        $invoice->refresh();
        $this->assertSame('needs_review', $invoice->status);
        $this->assertSame('NF-2026-88', $invoice->invoice_number);
        $this->assertNotNull($invoice->vendor_id);
        $this->assertNotNull($invoice->purchase_order_id);
    }
}
