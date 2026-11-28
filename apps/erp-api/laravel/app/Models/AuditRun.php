<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;


class AuditRun extends Model
{
    protected $fillable = [
        'invoice_id',
        'idempotency_key',
        'model_used',
        'fallback_triggered',
        'prompt_version',
        'input_tokens',
        'output_tokens',
        'estimated_cost_usd',
        'latency_ms',
        'confidence_score',
        'decision',
        'reasoning_summary',
    ];

    protected function casts(): array {
        return [
            'fallback_triggered' => 'boolean',
            'estimated_cost_usd' => 'decimal:6',
            'confidence_score'   => 'decimal:2',
        ];
    }

    public function invoice(): BelongsTo {
        return $this->belongsTo(Invoice::class);
    }

    public function discrepancies(): HasMany {
        return $this->hasMany(AuditDiscrepancy::class);
    }
}
