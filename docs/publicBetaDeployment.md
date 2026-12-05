# Ritmo — ongoing institutional deployment

Updated December 4, 2026. Target audience: NYU students and faculty aged 19+ using the independent Ritmo resource for educational/professional communication development. This describes prepared configuration, not an executed deployment, NYU endorsement, institutional contract, or billing authorization.

## Architecture and access

Netlify HTTPS frontend -> Render HTTPS FastAPI -> Gemini 3.5 Flash-Lite; Render -> TLS-verified Neon PostgreSQL aggregate usage ledger. Local development retains mock and loopback-only Ollama. No registration, access codes or personal API keys are required in public mode. Credentials remain server-side. No application expiration date exists.

HOSTED_INPUT_MODE=general is the ongoing default. It uses the existing request schemas, untrusted incoming-context boundary and meaning-preservation/human approval pipeline, accepting ordinary drafts and source-bound clarifications. HOSTED_INPUT_MODE=synthetic explicitly restores the old exact-fixture gate for isolated demonstrations; enabling quotas no longer implies synthetic-only input. Private access remains an optional independent compatibility mode, not the prepared public configuration.

Durable accounting uses a stable, provider-independent policy hash. Migration from an old synthetic-policy row requires explicit configure, never automatic initialization/reset. Keep the production Neon database/branch and USAGE_SCOPE unchanged across deployments, funding changes and providers. Runtime startup refuses missing/incompatible state. All reservations commit before inference under a PostgreSQL row lock; failures consume their admitted attempt and no hidden retries/refunds occur. Per-minute and one-inference-at-a-time controls remain. Anonymous request identity is not proof of an individual user; global durable caps cover participating application calls, not unrelated calls on the same Google account.

## Required operator decisions before activation

- Intended audience is 19+, as specified by the owner. No age/registration screen was added. This is an intended-access arrangement, not identity/age verification. Confirm the public university listing and likely actual audience comply with Google's age and professional-use terms. Do not imply an NYU-managed Google agreement or institutional privacy approval exists without documentation.
- Check the current supported-region list for the operator, hosting location and intended users. The United States is listed. Paid Services are required for API clients made available in the EEA, Switzerland or UK. A paid account does not authorize unsupported regions or under-18-directed/likely-accessed clients. No geographic enforcement or collection of student identity was added.
- Designate the service owner and approved Google project/contract, institution-approved data handling, and operating budgets. Obtain separate approval before linking billing, adding credits, selecting paid hosting, publishing or deploying. A model list, SDK success or operator boolean is not proof of billing/contract status.

Official sources checked December 4, 2026:
https://ai.google.dev/gemini-api/terms
https://ai.google.dev/gemini-api/docs/available-regions
https://ai.google.dev/gemini-api/docs/billing
https://neon.com/pricing
https://render.com/docs/free

## Environment configuration

Backend Render environment:

| Variable | Value / action |
| --- | --- |
| COMMUNICATION_PROVIDER | gemini |
| GEMINI_MODEL | gemini-3.5-flash-lite |
| GEMINI_API_KEY | Secret owned by service operator; never VITE_* |
| BETA_ENABLED | true (retains resource/security boundary) |
| BETA_ACCESS_MODE | public |
| HOSTED_INPUT_MODE | general |
| BETA_ALLOWED_ORIGINS | https://ritmoagent.netlify.app, exact origin |
| USAGE_PROTECTION_ENABLED | true |
| USAGE_DATABASE_URL | Private pooled Neon runtime-role connection URL |
| USAGE_DATABASE_DIRECT_URL | Direct owner URL for local operator commands only; omit from Render runtime |
| USAGE_SCOPE | ritmo-educational-beta; keep stable |
| USAGE_DAILY_LIMIT | 50 initially, explicitly adjustable |
| USAGE_TOTAL_LIMIT | 200 initially, explicitly renewable without resetting usage |
| USAGE_DAILY_BUDGET_MICROS | Owner-approved daily conservative reservation budget |
| USAGE_TOTAL_BUDGET_MICROS | Owner-approved cumulative conservative reservation budget |
| USAGE_REQUEST_COST_CEILING_MICROS | Reviewed upper bound for one request; positive for paid mode |
| USAGE_COST_BOUND_CONFIRMED | true only after validating that bound |
| GEMINI_PAID_SERVICE_CONFIRMED | true only after separately approved paid project is actually configured |
| HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED | true only following audience/region/agreement review |
| BETA_TRUST_CLOUDFLARE_IP | false; Render is direct, not a trusted Cloudflare proxy |
| BETA_MAX_REQUEST_BYTES | 262144 |
| BETA_REQUESTS_PER_MINUTE | 60 |
| BETA_INFERENCES_PER_MINUTE | 4 |
| BETA_MAX_REQUESTS | 8 |

Money is integer USD micro-units: 1 USD = 1,000,000. No monetary amount is selected by the application. Both budgets must cover at least one request ceiling. A positive ceiling enables paid configuration only when both cost-bound and paid-service confirmations are present. These flags do not turn on billing. Verify a conservative maximum covering input, output/thinking, the selected model's provider-enforced maximums, pricing tiers and all billable dimensions. No tools/automatic function calls, retries or new generation settings were added. Reservations are not actual charges; no usage refund/reconciliation is attempted. If a defensible bound cannot be established, do not attest or activate funded operation. This remains an operator setup blocker, not an automated cost proof. Provider-side project limits and budget alerts are additional controls, not assumed instantaneous hard caps. Use a dedicated project/key so unrelated calls cannot consume its allocation unnoticed.

For explicitly eligible free-only local/test operation, retain zero monetary fields and USAGE_FREE_ONLY_CONFIRMED=true only after verification; that is not the prepared paid institutional target.

Frontend Netlify build environment:

```text
VITE_BETA_ENABLED=true
VITE_BETA_ACCESS_MODE=public
VITE_API_BASE_URL=https://<actual-render-service>.onrender.com
```

Use the actual HTTPS origin without /api. No Google key, database URL, credential hash or private environment file belongs in frontend variables/source. Preview/branch configuration intentionally has an empty API URL, failing closed instead of consuming production inference. Rebuild when changing Vite environment. Confirm generated CSP and backend CORS use the actual origins; CORS is not authentication against direct API clients.

## Neon setup and verification

Neon Free currently advertises no time limit, 100 CU-hours/month and 1 GB/project. No temporary Render database or local-disk fallback is used. Actual quotas and terms can change. Create an ongoing project/primary branch only after authorization; keep the same branch and database for production. Select a supported region near Render and verify SSL with the system trust store. Keep the owner connection private, use a runtime role with SELECT/UPDATE on ritmoUsageLedger and no schema-creation permissions. Only the administration role should initialize/configure policy and allocations. The runtime needs row-update rights, so a compromised runtime credential could also alter that table; this is application-controlled admission, not a database-enforced boundary against full server compromise.

In a key-bearing operator shell with the project environment active, set the reviewed variables privately; do not paste keys or DSNs into chat or commit shell transcripts. From the repository root:

```powershell
$env:PYTHONPATH="$PWD/backend"
# USAGE_DATABASE_URL must point to the owner/admin connection for these operations.
# New allocation: initialize ONCE.
python -m app.usageProtection init
python -m app.usageProtection status
# Existing synthetic-policy allocation: use configure instead of init.
# This updates the policy/limits while preserving counts, reservations and pause state.
python -m app.usageProtection configure
```

Choose init OR configure according to whether the row exists. Do not run init repeatedly, delete rows, change scope or restore an old database snapshot to reset allocations. Replacing a provider preserves the same ledger. Increasing cumulative budgets/total limits renews allocation without an expiry date; the lower DB/environment limits apply, so update both intentionally.

Run the prepared real-PostgreSQL test against a separate test database/branch:

```powershell
# Set USAGE_TEST_DATABASE_URL privately to the isolated test database.
$env:HOSTED_INPUT_MODE='general'
$env:PYTHONPATH="$PWD/backend"
python backend/scripts/verifyUsagePostgres.py --database-test-approved
```

This performs 24 concurrent reservations, verifies TLS via pg_stat_ssl, checks reconnect and a separate interpreter, pause/resume, UTC day rollover, lifetime quota and monetary reservation exhaustion. It creates unique test rows and retains them; it never resets production counters or calls an AI provider. The script catches sensitive connection failures without printing credentials. Separate-process state is not proof of a completed Render redeploy: after authorized deployment, record aggregate status, restart/redeploy Render, verify the same scope/counts, then exercise an approved bounded request. Test wrong/untrusted certificates and database unavailability with a disposable configuration to verify no inference occurs. No live Neon URL was available to the implementing process, so these real-service checks are pending, not passing.

## Render and Netlify deployment after approval

render.yaml prepares an always-on Starter instance, one worker and automatic deploys off. This is a configuration change only; provisioning Starter incurs charges and requires separate approval. Free hosting is an optional preview tradeoff, not continuous production availability: it sleeps after inactivity. Confirm current Render pricing before approval. Neon remains external. No account/service was created.

Render root=backend, Python=3.12.16, build `pip install -r requirements.txt`, start:

```text
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --no-proxy-headers --no-access-log
```

Health path=/api/health. No inference is performed by health checks. Configure secrets in Render, never the Blueprint values. Initialize/migrate the DB before starting. If DB protection is unavailable at startup, the API fails closed; Netlify's static education remains available. Keep one worker while minute windows and concurrency are process-local. Do not trust arbitrary forwarded IP headers; verify Render's proxy identity behavior before claiming individual-user rate isolation. Durable global caps remain authoritative across processes.

Netlify base=frontend, build=`npm run build`, publish=dist, Node22. After approved source publication and separate deployment approval, connect the existing repository/site and deploy the reviewed revision; do not auto-deploy unreviewed working files. The stable user link is https://ritmoagent.netlify.app. A custom domain is optional. No tunnel is required in this topology. Keep Netlify quota/credit exhaustion behavior and contact ownership documented.

External checks: HTTPS, no access-code/registration gate; public Gemini health with no secrets; exact-origin preflight/CORS and CSP; docs/internal routes closed; unknown/oversized requests rejected; quota, pause and DB failure block provider transport; restoration/revalidation does not call Gemini; learning answers do not approve; edits revoke approval and copying remains current-revision-only. Any new live provider test requires an explicit synthetic-only call budget; none was run in this implementation.

## Pause, recovery and allocation renewal

```powershell
$env:PYTHONPATH="$PWD/backend"
python -m app.usageProtection pause
python -m app.usageProtection status
# Investigate usage/provider status; adjust approved allocation if appropriate.
python -m app.usageProtection configure
# Resume only after verification. Configure itself does not unpause.
python -m app.usageProtection resume
```

Keep the existing stable scope. Ledger pause blocks new generation, not an already admitted request; for immediate incident response stop the backend and revoke the dedicated provider key. Daily quota rolls over at UTC midnight; cumulative budgets/limits require explicit renewal. Exhaustion returns a concise 429 and pause/storage failures return 503, with no automatic retry or provider switch. The browser retains draft state for manual editing/review and explicit retry, not guaranteed persistence across reload. Startup DB failure prevents the API from starting. No default ledger expiry, application expiry or automatic billing refill exists.

## Privacy and remaining limitations

The concise app notice advises against personal, sensitive and confidential input and distinguishes local Ollama from Google cloud processing. Paid-service Google terms differ from unpaid use; paid data is not used to improve Google products under the cited terms, but provider retention/abuse monitoring still applies. Ritmo's in-memory draft handling is not a promise of zero provider/hosting processing. PostgreSQL stores counters/policy only, not emails or IPs. Do not log drafts/raw model responses. Confirm an institutional privacy/contact arrangement before posting the resource. No new onboarding, student record or identity system was added.

Generation fidelity remains imperfect, and deterministic evidence/meaning checks are incomplete. Keep educational activities, source-backed user-controlled corrections and explicit approval. Neither payment, SDK success nor these tests establishes semantic accuracy or an institutional compliance certification.

## Connected Neon project — December 4, 2026

This section supersedes the pending Neon verification notes above. Project wandering-feather-06278463, organization org-cool-glade-48504379, is PostgreSQL 18 in AWS US East (N. Virginia). The organization reported Free (free_v3). No plan or billing changes occurred. Official CLI 9.13.0 linked backend/.neon and wrote backend/.env.local; both are Git-ignored. Configuration-only setup skipped neon.ts, JavaScript dependencies, managed auth and additional services. The connected Neon plugin was used for project/branch inspection; it is not an application dependency.

The production database initially had no public tables. Only the existing ritmoUsageLedger schema and zero-use ritmo-educational-beta allocation were initialized: 50 daily / 200 total, with monetary fields zero pending approved paid Gemini setup. No funding attestation was fabricated and no generation enabled. The pooled runtime service role has SELECT/UPDATE only on the ledger, no INSERT or schema CREATE. This PostgreSQL service identity is not a user account or authentication screen. Direct-owner credentials remain private for administration; do not put them in the Render runtime or frontend.

Backend-only variables configured in the ignored file: USAGE_DATABASE_URL (production pooled service role), USAGE_DATABASE_DIRECT_URL (production direct owner), USAGE_TEST_DATABASE_URL and USAGE_TEST_DATABASE_DIRECT_URL (separate test branch), USAGE_SSL_ROOT_CERT (existing trusted CA bundle on Windows). Windows libpq system roots failed verification; the explicit Certifi bundle passed. Retain sslmode=verify-full. On Render select its own trusted CA path/store; do not copy the Windows filesystem path.

Neon pooling rejects startup options. UsageLedger.connect now applies statement_timeout and lock_timeout with SET LOCAL inside the transaction. This retains bounded queries/locks without session-state leakage or disabling protection. Administration commands select the direct URL when supplied; runtime uses the pooled URL. Existing schema, migration, quota locks and counter semantics remain.

Real isolated verification passed: 24 concurrent attempts admitted exactly three, with 21 quota denials; UTC rollover, cumulative limits, monetary reservations, pause/resume, separate-process persistence and two fresh loopback-only backend processes passed. Zero model calls. Client-side libpq ssl_in_use and enforced verify-full confirm client encryption/certificate/hostname verification. pg_stat_ssl reports false for the internal proxy/backend leg, as Neon documents; it is not evidence of an unencrypted client connection. Earlier test runs rejected this proxy metadata incorrectly and retained unique aggregate-only test rows. Production counts remained zero. Render restart/redeployment still requires external verification.

Test branch ID is br-bitter-term-bbjs1u6w (not the default). It has no branch expiration configured. Test rows and branch remain inspectable; no production reservations were run. Suspending the test compute was rejected by automatic approval review and did not occur. Separate owner authorization is needed for that optional resource cleanup; do not suspend production.

Safe local loading of runtime DB variables, from the repository root in the existing key-bearing backend shell:

```powershell
Get-Content .\backend\.env.local | ForEach-Object {
  if ($_ -match '^(USAGE_DATABASE_URL|USAGE_SSL_ROOT_CERT|USAGE_SCOPE|HOSTED_INPUT_MODE)=(.*)$') {
    [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
  }
}
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

This neither changes provider selection nor supplies paid/funding/eligibility attestations. Retain previously reviewed environment settings; hosted Gemini still requires its private key and approved cost configuration. The normal pre-existing backend was not replaced or switched by the isolated restart tests. For operator status/configure, load the direct-owner URL only in the administration shell. Production is initialized: do not run init again. Configure preserves counters when updating approved allocations/cost settings.

Remaining deployment: set the pooled runtime secret in Render, keep owner/test credentials local, choose Render CA trust configuration, establish paid Gemini agreement/budgets, publish/deploy only after separate approval, then verify actual HTTPS/CORS/CSP and Render restart persistence. No Gemini inference, billing, deployment or publication occurred here.

For final Render/Netlify settings and the owner-reviewed paid reservation proposal, use [hostingLaunchChecklist.md](hostingLaunchChecklist.md). It is the shortest current execution path; the longer guide below records detailed architecture and verification history. No paid amounts or activation are authorized by either document.
