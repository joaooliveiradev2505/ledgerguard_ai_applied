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
        Schema::create('audit_discrepancies', function (Blueprint $table){
            $table->id();
            $table->foreignId('audit_run_id')->constrained('audit_runs')->cascadeOnDelete();
            $table->string('type', 40)->index();
            $table->string('severity', 20)->index();
            $table->string('expected_value', 255)->nullable();
            $table->string('found_value', 255)->nullable();
            $table->decimal('financial_impact', 15, 2)->default(0);
            $table->text('evidence_quote');
            $table->timestamps();

        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('audit_discrepancies');
    }
};
