# Middleware Stack

## Execution Order (Top → Bottom)
1. **CORS (Starlette `CORSMiddleware`)**
   - Configured from `settings.CORS_*` values.
2. **Request ID Middleware**
   - Generates UUID4 when header missing, attaches to request state & response header (`X-Request-ID`).
3. **Logging Middleware**
   - Structured JSON logs capturing method, path, status, latency, request ID, downstream service, outcome.
   - Mirrors Bookstaber gateway pattern; optionally ships to file/ELK.
4. **Rate Limit Middleware** (optional)
   - Token bucket keyed by client IP + API key.
   - Config via `settings.ENABLE_RATE_LIMIT`, `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`.
5. **Error Translation Middleware**
   - Catches uncaught exceptions, maps to unified error envelope with codes (`INTERNAL_ERROR`, `BAD_GATEWAY`, `SERVICE_UNAVAILABLE`).

## Additional Hooks
- **Authentication Dependency**
  - Latent admin endpoints: inject bearer token from settings.
  - Supply-chain scenario trace: verify `X-API-Key` unless disabled.
- **Context Propagation**
  - Middleware writes `request.state.trace_id`, `request.state.started_at` for downstream logging.
- **Metrics**
  - Logging middleware emits `process_time_ms`; hook into Prometheus exporter (future).

## Lifespan Actions
- On startup: instantiate async clients, warm caches (scenario list) and log readiness.
- On shutdown: gracefully close clients, flush logs.

## Error Handler Coverage
- `GatewayHTTPException` → direct status code.
- `httpx.TimeoutException` → 504 with message `SERVICE_TIMEOUT`.
- `GatewayServiceError` → 502 with service metadata.
- Fallback Exception → 500 `INTERNAL_ERROR` with request ID reference.
