<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        Schema::create('audit_runs', function (Blueprint $table){
            $table->id();
            $table->foreignId('invoice_id')->constrained('invoices')->cascadeOnDelete();
            $table->string('idempotency_key', 64)->unique();
            $table->string('model_used', 64);
            $table->boolean('fallback_triggered')->default(false);
            $table->string('prompt_version', 32);
            $table->unsignedInteger('input_tokens')->default('0');
            $table->unsignedInteger('output_tokens')->default('0');
            $table->decimal('estimated_cost_usd', 10, 6)->default(0);
            $table->unsignedInteger('latency_ms')->default(0);
            $table->decimal('confidence_score', 3, 2);
            $table->string('decision', 32)->index();
            $table->text('reasoning_summary');
            $table->timestamps();

        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('audit_runs');
    }
};
