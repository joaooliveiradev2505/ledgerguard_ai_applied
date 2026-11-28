<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;


class Invoice extends Model
{
    protected $fillable = [
        'invoice_number',
        'vendor_id',
        'purchase_order_id',
        'file_path',
        'status',
        'extracted_payload',
        'idempotency_key',
    ];

    protected function casts(): array {
        return [
            'extracted_payload' => 'array'
        ];
    }

    public function vendor(): BelongsTo {
        return $this->belongsTo(Vendor::class);
    }

    public function purchaseOrder(): BelongsTo {
        return $this->belongsTo(PurchaseOrder::class);
    }

    public function auditRuns(): HasMany {
        return $this->hasMany(AuditRun::class);
    }
}
