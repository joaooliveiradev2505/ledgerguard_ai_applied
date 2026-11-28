<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;


class PurchaseOrderItem extends Model
{
    protected $fillable = [
        'purchase_order_id',
        'sku',
        'description',
        'quantity',
        'unit_price',
        'tax_rate',
    ];

    protected function casts(): array {
        return [
            'unit_price' => 'decimal:2',
            'tax_rate' => 'decimal:2',
        ];
    }

    public function purchaseOrder(): BelongsTo {
        return $this->belongsTo(PurchaseOrder::class);
    }
}
