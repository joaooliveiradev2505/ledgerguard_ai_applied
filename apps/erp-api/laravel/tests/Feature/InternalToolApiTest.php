<?php

namespace Tests\Feature;

use App\Models\Invoice;
use App\Models\PurchaseOrder;
use App\Models\Vendor;
use Database\Seeders\ErpSeeder;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class InternalToolApiTest extends TestCase
{
    use RefreshDatabase;

    private string $token = 'test-internal-secret';

    protected function setUp(): void
    {
        parent::setUp();
        config(['services.internal.token' => $this->token]);
        $this->seed(ErpSeeder::class);
    }

    public function test_rejects_requests_without_valid_internal_token(): void
    {
        $this->getJson('/api/internal/purchase-orders/PO-2026-0001')
            ->assertStatus(401);

        $this->withHeader('X-Internal-Token', 'wrong-token')
            ->getJson('/api/internal/purchase-orders/PO-2026-0001')
            ->assertStatus(401);
    }

    public function test_returns_purchase_order_with_vendor_and_items(): void
    {
        $this->withHeader('X-Internal-Token', $this->token)
            ->getJson('/api/internal/purchase-orders/PO-2026-0001')
            ->assertOk()
            ->assertJsonPath('po_number', 'PO-2026-0001')
            ->assertJsonStructure([
                'id',
                'po_number',
                'total_amount',
                'vendor' => ['id', 'name', 'tax_id', 'risk_tier'],
                'items' => [['id', 'sku', 'quantity', 'unit_price', 'tax_rate']],
            ]);
    }

    public function test_detects_duplicate_invoice_for_same_vendor(): void
    {
        $vendor = Vendor::firstOrFail();

        $this->withHeader('X-Internal-Token', $this->token)
            ->getJson("/api/internal/invoices/check-duplicate?vendor_tax_id={$vendor->tax_id}&invoice_number=NF-9001")
            ->assertOk()
            ->assertJsonPath('duplicate', false);

        $invoice = Invoice::create([
            'invoice_number'  => 'NF-9001',
            'vendor_id'       => $vendor->id,
            'file_path'       => 'invoices/sample.pdf',
            'status'          => 'auto_approved',
            'idempotency_key' => 'idem-9001',
        ]);

        $this->withHeader('X-Internal-Token', $this->token)
            ->getJson("/api/internal/invoices/check-duplicate?vendor_tax_id={$vendor->tax_id}&invoice_number=NF-9001")
            ->assertOk()
            ->assertJson([
                'duplicate'           => true,
                'existing_invoice_id' => $invoice->id,
                'status'              => 'auto_approved',
            ]);
    }

    public function test_returns_vendor_price_history_filtered_by_sku(): void
    {
        $po = PurchaseOrder::with(['vendor', 'items'])->firstOrFail();
        $sku = $po->items->first()->sku;

        $this->withHeader('X-Internal-Token', $this->token)
            ->getJson("/api/internal/vendors/{$po->vendor->tax_id}/history?sku={$sku}")
            ->assertOk()
            ->assertJsonPath('vendor_tax_id', $po->vendor->tax_id)
            ->assertJsonPath('sku', $sku)
            ->assertJsonStructure(['history' => [['id', 'sku', 'unit_price']]]);
    }
}
