<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use App\Http\Controllers\Api\Internal\ToolController;
use App\Http\Middleware\VerifyInternalToken;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');

Route::prefix('internal')
    ->middleware(VerifyInternalToken::class)
    ->group(function () {
        Route::get('/purchase-orders/{poNumber}', [ToolController::class, 'showPurchaseOrder']);
        Route::get('/invoices/check-duplicate', [ToolController::class, 'checkDuplicateInvoice']);
        Route::get('/vendors/{taxId}/history', [ToolController::class, 'vendorPriceHistory']);
    });