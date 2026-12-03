# External Job Sources Research & Comparison (Phase 2)

Before implementing job retrieval adapters, candidate public APIs and regional job aggregators were evaluated for availability, authentication, free-tier quotas, India geographic coverage, data quality, attribution requirements, and Terms of Service compliance.

## Source Comparison Matrix

| Provider | Endpoint | Auth Required | Live Check | India Coverage | Rate Limits & Freshness | Attribution / ToS | Decision |
|---|---|---|---|---|---|---|---|
| **Remotive** | `GET https://remotive.com/api/remote-jobs` | None (Public JSON) | **200 OK** | Remote global / APAC / India-eligible listings | Max 2 req/min (recommended ≤4 syncs/day); 24h API delay vs web | Must link back to Remotive URL & credit Remotive; no bulk redistribution | **Selected (Zero-key)** |
| **Arbeitnow** | `GET https://www.arbeitnow.com/api/job-board-api` | None (Public JSON) | **200 OK** | Primarily Europe/UK + Remote roles | Informal polite rate limiting; cache responses; paginated (`?page=N`) | Link back to original listing URL; no high-frequency hammering | **Selected (Zero-key)** |
| **Jobicy** | `GET https://jobicy.com/api/v2/remote-jobs` | None (Public JSON) | **200 OK** | Remote worldwide / APAC / India-filtered (`geo`) | Polite rate limiting; returns `pubDate`, `expiryDate`, `jobLevel` | Link back to Jobicy listing URL; credit Jobicy | **Selected (Zero-key)** |
| **Adzuna (India)** | `GET https://api.adzuna.com/v1/api/jobs/in/search/{page}` | Free `app_id` + `app_key` | Official REST | **Strong India coverage (`in` endpoint)** | Free evaluation tier (hundreds of calls/day); non-commercial | Attribution & direct redirect URLs (`redirect_url`) required | **Selected (Keyed India)** |
| **Jooble (India)** | `POST https://in.jooble.org/api/{api_key}` | Free regional `api_key` | Official REST | **Strong India coverage (`in.jooble.org`)** | ~100 req/day on free key; server-side only (no CORS) | Country-specific key required; link to original `link` URL | **Selected (Keyed India)** |
| **The Muse** | `GET https://www.themuse.com/api/public/jobs` | None | **403 Blocked** | Mostly US/Europe | Blocked server-side requests during verification | Not reliably accessible without browser/protection bypass | **Rejected** |

## Integration Policy

1. **Zero-Key Baseline:** Remotive, Arbeitnow, and Jobicy operate immediately without API keys so dynamic real job discovery works out-of-the-box.
2. **India Coverage:** Adzuna (`in`) and Jooble (`in.jooble.org`) adapters activate automatically when `ADZUNA_APP_ID`/`ADZUNA_APP_KEY` or `JOOBLE_API_KEY` are configured in `.env`. If unconfigured, they report `status="unconfigured"` cleanly in source availability tracking without breaking other sources.
3. **Fault Isolation & Caching:** Every adapter is isolated; if one provider fails or rate-limits, remaining sources continue operating. Short-TTL response caching and exponential backoff retries protect upstream rate limits.
4. **Freshness Rule:** A listing is never marked `expired` merely because it was absent from a recent sync batch; `expired` is only set when an upstream API reports an explicit `expiryDate` in the past or a direct verification check returns HTTP `404`/`410`.

