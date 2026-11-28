<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;


class AuditDiscrepancy extends Model
{
    protected $fillable = [
        'audit_run_id', 
        'type',
        'severity',
        'expected_value',
        'found_value',
        'financial_impact',
        'evidence_quote',
    ];

    protected function casts(): array {
        return [
            'financial_impact' => 'decimal:2',
        ];
    }

    public function auditRun(): BelongsTo {
        return $this->belongsTo(AuditRun::class);
    }
}
