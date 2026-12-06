# Tenancy, keys, audit — how to use it

The API works in two modes:

- **No key** — stateless, like the public demo. Nothing stored.
- **Tenant key** — answers persisted, usage metered, audit chain appended.

SQLite file (`SIMBA_DB`, default `data/simba.db`). No external accounts.

## Create a tenant

Admin token comes from `SIMBA_ADMIN_TOKEN`. Generate one:

```bash
export SIMBA_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

Start the API with it set, then:

```bash
curl -s -X POST localhost:8000/v1/tenants \
  -H "X-Admin-Token: $SIMBA_ADMIN_TOKEN" \
  -H 'content-type: application/json' \
  -d '{"name":"Acme Co","states":["OH"],"headcount":40}'
```

Response contains `tenant_id` and `api_key`. The key is shown once; only its
SHA-256 is stored.

## Ask as a tenant

```bash
curl -s -X POST localhost:8000/v1/answers \
  -H "Authorization: Bearer $KEY" \
  -H 'content-type: application/json' \
  -H 'Idempotency-Key: q-2026-12-06-001' \
  -d '{"question":"We have 40 employees in Ohio. Does the FMLA apply to us?"}'
```

Tenant defaults (`states`, `headcount`) fill facts the request omits.
Repeating the same `Idempotency-Key` returns the stored answer, not a new one.

## Read it back

```bash
curl -s localhost:8000/v1/answers -H "Authorization: Bearer $KEY"
curl -s localhost:8000/v1/answers/<id> -H "Authorization: Bearer $KEY"
curl -s localhost:8000/v1/usage -H "Authorization: Bearer $KEY"
curl -s localhost:8000/v1/audit -H "Authorization: Bearer $KEY"
```

`/v1/audit` returns `chain_valid`. Each event stores `body_hash` over
actor + event + payload and `chain_hash = sha256(prev + body_hash)`. Editing any
field in SQLite breaks verification — there is a test for exactly that.

## Enforced now

| Requirement | Implementation |
|---|---|
| tenant from credential, never body | bearer key lookup; request body has no tenant field |
| cross-tenant isolation | every query filtered by `tenant_id`; 404 on foreign answer |
| idempotency | `Idempotency-Key`, stored response, 24h retention (cleanup job TODO) |
| rate limit | 60 requests/min per tenant, in-process (`SIMBA_RATE_LIMIT`) |
| usage metering | `usage_events` per answer |
| audit chain | append-only, hash-linked, verified on read |
| no secrets at rest | keys stored as SHA-256 only |

## Not built yet

- User login (only tenant API keys; no per-user identity/roles yet)
- Redis-backed rate limits and idempotency for multi-worker deploys
- Key rotation/revocation UI (a `revoked_at` column exists; no endpoint)
- Postgres/RLS (SQLite is the pilot store; schema is portable)
- Per-tenant quotas/billing
