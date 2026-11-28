<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;

class PurchaseOrder extends Model
{
    protected $fillable = [
        'po_number',
        'vendor_id',
        'currency',
        'total_amount',
        'status',
        'expected_delivery_date',
    ];

    protected function casts(): array
    {
        return [
            'total_amount'           => 'decimal:2',
            'expected_delivery_date' => 'date',
        ];
    }

    public function vendor(): BelongsTo {
        return $this->belongsTo(Vendor::class);
    }

    public function items(): HasMany {
        return $this->hasMany(PurchaseOrderItem::class);
    }

    public function invoices(): HasMany {
        return $this->hasMany(Invoice::class);
    }
    
}
