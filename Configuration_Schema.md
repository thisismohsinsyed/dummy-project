# Configuration Schema

Gateway configuration is loaded via `pydantic-settings` from environment variables or `.env` file.

| Field | Type | Default | Required | Description |
|-------|------|---------|----------|-------------|
| `APP_NAME` | `str` | `"Unified Supply Chain API"` | No | Display name for FastAPI docs |
| `APP_VERSION` | `str` | `"1.0.0"` | No | Semantic version surfaced at `/health` |
| `DEBUG` | `bool` | `False` | No | Enables uvicorn reload & verbose logs |
| `HOST` | `str` | `"0.0.0.0"` | No | Gateway bind host |
| `PORT` | `int` | `8000` | No | Gateway listening port |
| `SERVICE_1_URL` | `AnyHttpUrl` | — | **Yes** | Short/long-term service base URL |
| `SERVICE_2_URL` | `AnyHttpUrl` | — | **Yes** | Latent factor service base URL |
| `SERVICE_3_URL` | `AnyHttpUrl` | — | **Yes** | Supply-chain service base URL |
| `SERVICE_TIMEOUT` | `int` | `30` | No | Default downstream timeout (seconds) |
| `LATENT_ADMIN_TOKEN` | `str | None` | `None` | Optional | Bearer token for latent admin calls |
| `SUPPLY_CHAIN_API_KEY` | `str | None` | `None` | Optional | API key injected as `X-API-Key` |
| `ENABLE_RATE_LIMIT` | `bool` | `True` | No | Toggle rate limiting middleware |
| `RATE_LIMIT_REQUESTS` | `int` | `120` | No | Allowed requests per window per client |
| `RATE_LIMIT_WINDOW_SECONDS` | `int` | `60` | No | Rate limit window duration |
| `CORS_ORIGINS` | `List[str]` | `[]` | No | Explicit allowed origins (`[]` ⇒ `*`) |
| `CORS_CREDENTIALS` | `bool` | `True` | No | Allow credentialed requests |
| `CORS_METHODS` | `List[str]` | `["*"]` | No | Allowed HTTP methods |
| `CORS_HEADERS` | `List[str]` | `["*"]` | No | Allowed headers |
| `LOG_LEVEL` | `str` | `"INFO"` | No | Logging level for `logging` config |
| `REQUEST_ID_HEADER` | `str` | `"X-Request-ID"` | No | Header used for trace IDs |
| `ALLOWED_HEALTH_DEGRADATION` | `int` | `1` | No | Number of services allowed to be unhealthy before `/ready` fails |

## Derived / Computed Settings
- `settings.allowed_origins` resolves to `['*']` when `CORS_ORIGINS` empty.
- Rate limiter disabled entirely when `ENABLE_RATE_LIMIT` is false.

## Secrets Management
- Sensitive values (`LATENT_ADMIN_TOKEN`, `SUPPLY_CHAIN_API_KEY`) should be injected via secure secret store (e.g., Azure Key Vault, AWS SM).
- Future support: `SERVICE_1_TOKEN`, `SERVICE_2_TOKEN`, `SERVICE_3_TOKEN` if downstream services add auth.

## Environment File Template
See `Config_Variables.env.example` for starter values.
