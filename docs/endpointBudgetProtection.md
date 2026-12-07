# Hosted endpoint budget protection

The opt-in policy is reviewed for `gemini-3.5-flash-lite`, standard text pricing,
one candidate and one generation attempt. It does not apply automatically to
other models or local Ollama/free-tier testing.

| Operation | Input token maximum | Generated token maximum, including thinking | Bounded cost | Reservation |
| --- | ---: | ---: | ---: | ---: |
| Reader analysis | 10,000 | 2,048 | $0.008120 | $0.01 |
| Adaptation, clarity or optional review | 20,000 | 4,096 | $0.016240 | $0.02 |

Rates reviewed December 7, 2026: $0.30/million input and $2.50/million output,
including thinking. Sources: [model pricing](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite#pricing),
[countTokens](https://aistudio.google.com/api-reference/tokens/count-tokens),
[thinking/output limits](https://aistudio.google.com/docs/thinking#token-limits).
Recheck the policy before changing models, pricing, service tier or tools.

Admission commits the endpoint reservation in Neon **before any Google call**.
The official SDK then makes one tokenizer request for the complete generation
request, including system instructions and JSON schema. This is not generation.
An unavailable/invalid count or an over-limit input prevents generation. The
same content/schema is sent once with a provider-enforced output cap. Truncated
or invalid responses remain rejected. No automatic retry, refund or fallback.
Long inputs may need shortening; the output cap can truncate unusually long
drafts, which are rejected rather than silently accepted. Prompts and semantics
validators are unchanged. The extra tokenizer round trip may add latency.

Production configuration (server-side; no credentials belong in this file):

```text
USAGE_ENDPOINT_RESERVATIONS_ENABLED=true
USAGE_REQUEST_COST_CEILING_MICROS=20000
USAGE_DAILY_BUDGET_MICROS=1000000
USAGE_TOTAL_BUDGET_MICROS=9000000
USAGE_DAILY_LIMIT=100
USAGE_TOTAL_LIMIT=1000
```

The single stored cost ceiling remains the maximum endpoint reservation. The
trusted HTTP endpoint determines the smaller reader amount, never a client
field. Existing atomic row locking, fail-closed storage, pause and emergency
shutdown remain. No new schema or per-message data storage is introduced.

A session with one reader analysis and one adaptation reserves $0.03: up to
33 complete sessions per fresh UTC day and 300 over an unused $9 allocation.
The count limits are raised only to avoid pre-empting these monetary limits;
per-minute limits/concurrency remain unchanged. Additional adaptations/reviews
consume their own reservations. Reservations are not actual invoice charges.

Migration must pause the existing scope, configure matching budgets and maximum
reservation, deploy the guarded code/environment, then restore its prior enabled
state. Never initialize/reset/refund an existing allocation. Preserve day/total
counts and reservations exactly. Historical $1 reservations leave $8 for 266
additional complete sessions; a historical $1 daily reservation exhausts the
new daily limit until the next UTC rollover. No fixed application expiration.
The separate $1 buffer outside the $9 app allocation is unchanged. Unrelated
Google project spending, taxes and price changes are outside this ledger.

Emergency stop: private operator `python -m app.usageProtection pause`, using
the existing production scope and secure direct administration environment.
Pausing does not erase counters. Render `INFERENCE_ENABLED=false` plus redeploy
is a second stop; frontend editing/review remains available. Renewal requires
explicit funding review and counter-preserving configuration, never automatic
recharge or a hosting upgrade.
