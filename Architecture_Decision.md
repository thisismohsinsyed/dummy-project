# Architecture Decision Record

## Decision
Adopt the **API Gateway + existing microservices** strategy (Option A) for merging the three FastAPI projects into a single entry point.

## Context
- Each service bundles substantial domain-specific logic (financial simulations, sparse-matrix analytics, LLM-driven supply-chain tracing) tightly coupled to local datasets and heavy dependencies (SciPy, SentenceTransformer, yfinance).
- Re-hosting the code inside a single monolith would duplicate data-loading workflows, inflate memory footprint, and complicate future updates to the domain repositories.
- The reference implementation (`richard-bookstaber-fcro-main`) demonstrates a resilient gateway pattern featuring centralized middleware, request logging, and dynamic routing to independent services.

## Rationale
- **Deployment isolation**: Keeps large scientific stacks (SciPy, SentenceTransformer) encapsulated, avoiding cross-contamination of environments and easing scaling per workload.
- **Upgrade agility**: Each service can evolve independently while the gateway enforces shared auth/logging/error policies.
- **Operational safety**: Allows rolling upgrades and health-based traffic shifting; if one service degrades the gateway can fail fast without crashing the rest.
- **Effort focus**: Implementation concentrates on client adapters and normalization instead of costly refactors of mature code bases.

## Trade-offs
- **Pros**:
  - Minimal code churn inside existing repos
  - Aligns with reference gateway middleware patterns (logging, auth, rate limit)
  - Straightforward to add or retire downstream services
- **Cons**:
  - Requires services to remain deployable (need scripts to run FastAPI apps on 8001/8002/8003)
  - Inter-service network calls add latency; caching may be needed
  - Cross-service transactions remain eventual-consistency only

## Implementation Notes
- Gateway will expose `/api/v1/*` prefixes for domain routers (`models`, `latent`, `supply-chain`) and proxy/aggregate to the underlying microservices.
- Shared configuration handled via `pydantic-settings` with `.env` support for service URLs, timeouts, and auth secrets.
- Middleware stack will borrow from the reference project (request ID, structured logging, error normalization) with async HTTP clients (`httpx.AsyncClient`) for downstream calls.
- Health/readiness endpoints will aggregate service status to surface per-service health information at the gateway level.

## Status
Accepted (2025-02-14)

## Consequences
- Integration work focuses on building reliable async client wrappers, router translation layers, and cross-cutting middleware.
- Testing strategy requires service mocks and contract tests to ensure gateway/service parity.
- Need to document operational runbook (ports, env vars, start order) for staging/production.
