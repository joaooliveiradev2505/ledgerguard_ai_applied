<?php

namespace Database\Seeders;

use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\DB;

class ErpSeeder extends Seeder
{
    public function run(): void
    {
        $now = now();

        $vendors = [
            ['name' => 'Acme Cloud Infrastructure LLC', 'tax_id' => '12345678000190', 'risk_tier' => 'low'],
            ['name' => 'Apex Logistics & Freight SA', 'tax_id' => '23456789000181', 'risk_tier' => 'low'],
            ['name' => 'Vanguard Office Supplies', 'tax_id' => '34567890000172', 'risk_tier' => 'low'],
            ['name' => 'NexGen Hardware Solutions', 'tax_id' => '45678901000163', 'risk_tier' => 'medium'],
            ['name' => 'GlobalNet Telecom Corp', 'tax_id' => '56789012000154', 'risk_tier' => 'low'],
            ['name' => 'IronShield Cybersecurity Ltda', 'tax_id' => '67890123000145', 'risk_tier' => 'medium'],
            ['name' => 'Delta Industrial Components', 'tax_id' => '78901234000136', 'risk_tier' => 'high'],
            ['name' => 'Pulse Marketing & Events', 'tax_id' => '89012345000127', 'risk_tier' => 'medium'],
            ['name' => 'Vertex Consulting Partners', 'tax_id' => '90123456000118', 'risk_tier' => 'low'],
            ['name' => 'Orion Packaging & Materials', 'tax_id' => '01234567000109', 'risk_tier' => 'high'],
        ];

        $vendorIds = [];
        foreach ($vendors as $v) {
            DB::table('vendors')->updateOrInsert(
                ['tax_id' => $v['tax_id']],
                array_merge($v, ['created_at' => $now, 'updated_at' => $now])
            );
            $vendorIds[] = DB::table('vendors')->where('tax_id', $v['tax_id'])->value('id');
        }

        $catalog = [
            ['sku' => 'SRV-CLD-01', 'description' => 'Managed Kubernetes Cluster (Monthly)', 'unit_price' => 1250.00, 'tax_rate' => 5.00],
            ['sku' => 'HW-LAP-16',  'description' => 'Developer Workstation 32GB RAM', 'unit_price' => 2400.00, 'tax_rate' => 12.00],
            ['sku' => 'SEC-AUD-02', 'description' => 'Annual Penetration Testing', 'unit_price' => 4500.00, 'tax_rate' => 9.25],
            ['sku' => 'LOG-FRT-10', 'description' => 'Express Palletized Freight', 'unit_price' => 380.00, 'tax_rate' => 7.00],
            ['sku' => 'LIC-SAAS-5', 'description' => 'Enterprise Monitoring Seat', 'unit_price' => 95.00, 'tax_rate' => 5.00],
        ];

        for ($i = 1; $i <= 25; $i++) {
            $poNumber = sprintf('PO-2026-%04d', $i);
            $vendorId = $vendorIds[($i - 1) % count($vendorIds)];
            $currency = ($i % 4 === 0) ? 'USD' : 'BRL';
            $status = match ($i % 5) {
                0 => 'closed',
                3 => 'partially_billed',
                default => 'open',
            };

            $itemA = $catalog[($i - 1) % count($catalog)];
            $itemB = $catalog[$i % count($catalog)];
            $qtyA = ($i % 4) + 1;
            $qtyB = ($i % 3) + 2;
            $total = ($qtyA * $itemA['unit_price']) + ($qtyB * $itemB['unit_price']);

            DB::table('purchase_orders')->updateOrInsert(
                ['po_number' => $poNumber],
                [
                    'vendor_id' => $vendorId,
                    'currency' => $currency,
                    'total_amount' => $total,
                    'status' => $status,
                    'expected_delivery_date' => now()->addDays(($i % 15) + 3)->toDateString(),
                    'created_at' => $now,
                    'updated_at' => $now,
                ]
            );

            $poId = DB::table('purchase_orders')->where('po_number', $poNumber)->value('id');
            if (DB::table('purchase_order_items')->where('purchase_order_id', $poId)->count() === 0) {
                DB::table('purchase_order_items')->insert([
                    [
                        'purchase_order_id' => $poId,
                        'sku' => $itemA['sku'],
                        'description' => $itemA['description'],
                        'quantity' => $qtyA,
                        'unit_price' => $itemA['unit_price'],
                        'tax_rate' => $itemA['tax_rate'],
                        'created_at' => $now,
                        'updated_at' => $now,
                    ],
                    [
                        'purchase_order_id' => $poId,
                        'sku' => $itemB['sku'],
                        'description' => $itemB['description'],
                        'quantity' => $qtyB,
                        'unit_price' => $itemB['unit_price'],
                        'tax_rate' => $itemB['tax_rate'],
                        'created_at' => $now,
                        'updated_at' => $now,
                    ],
                ]);
            }
        }
    }
}
