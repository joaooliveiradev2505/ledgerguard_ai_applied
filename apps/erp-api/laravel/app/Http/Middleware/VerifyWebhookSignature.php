<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class VerifyWebhookSignature
{
    /**
     * Handle an incoming request.
     *
     * @param  Closure(Request): (Response)  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        $secret = (string) config('services.ai_engine.hmac_secret');
        $provided = (string) $request->header('X-Signature', '');

        if ($secret === '' || $provided === '') {
            return response()->json(['message' => 'Missing webhook signature'], 401);
        }

        $rawBody = $request->getContent();
        $expected = hash_hmac('sha256', $rawBody, $secret);

        if (! hash_equals($expected, $provided)) {
            return response()->json(['message' => 'Invalid webhook signature'], 401);
        }
        
        return $next($request);
    }
}
