# Ritmo — shortest hosting launch path

Prepared December 4, 2026. No deployment, publication, purchase, billing activation, Gemini request or Neon mutation performed by this preparation. Existing verified Neon runtime/admin connections and zero-use production allocation are preserved. No application expiration, registration, access code or personal API key is introduced.

## 1. Owner: approve the Google project and operating allocation

In Google AI Studio, select the operator/institution-approved project, verify gemini-3.5-flash-lite access and the paid-service/region agreement for the intended 19+ professional/educational audience. After separate financial approval only, complete Google's billing setup and any required prepayment. Configure a dedicated backend API key for the project, restrict it to the intended API where supported, and keep it out of Netlify/VITE/Git. Configure available provider spend/quota controls and budget notifications; do not assume a notification is a hard stop. Do not enable automatic recharge unintentionally. Nothing in these instructions activates billing.

## 2. Exact proposed paid environment

Backend settings below match current validation. Values marked private must be entered securely in Render. Confirmations must remain unset until the corresponding real-world checks are complete.

```text
PYTHON_VERSION=3.12.16
COMMUNICATION_PROVIDER=gemini
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_API_KEY=<private key for approved paid project>
BETA_ENABLED=true
BETA_ACCESS_MODE=public
HOSTED_INPUT_MODE=general
BETA_ALLOWED_ORIGINS=https://ritmoagent.netlify.app
BETA_TRUST_CLOUDFLARE_IP=false
BETA_MAX_REQUEST_BYTES=262144
BETA_REQUESTS_PER_MINUTE=60
BETA_INFERENCES_PER_MINUTE=4
BETA_MAX_REQUESTS=8
USAGE_PROTECTION_ENABLED=true
USAGE_DATABASE_URL=<existing private pooled runtime-role URL>
USAGE_SSL_ROOT_CERT=system
USAGE_SCOPE=ritmo-educational-beta
USAGE_DAILY_LIMIT=50
USAGE_TOTAL_LIMIT=200
USAGE_REQUEST_COST_CEILING_MICROS=500000
USAGE_DAILY_BUDGET_MICROS=25000000
USAGE_TOTAL_BUDGET_MICROS=100000000
GEMINI_PAID_SERVICE_CONFIRMED=true
USAGE_COST_BOUND_CONFIRMED=true
HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED=true
```

The monetary values are a PROPOSAL requiring owner review, not approved expenditure or activated limits. At Google's published December 4 standard text pricing ($0.30/million input, $2.50/million output including thinking) and model limits (1,048,576 input,65,536 output), a full-limit call costs at most $0.4784128 under those assumptions. The proposed $0.50 reservation rounds up. Assumptions: one standard-tier text candidate/request; no paid tools, explicit cache storage, priority/batch services or retries; output maximum covers billable output/thinking; model limits/pricing remain applicable. Existing provider requests use text, no tools and one transport attempt. Recheck the account and published limits/pricing before setting USAGE_COST_BOUND_CONFIRMED; an environment flag cannot verify a provider contract. This is a conservative per-attempt reservation, not an invoice meter, actual-spend prediction or comprehensive account-wide cap. It excludes taxes, hosting charges and calls outside Ritmo's ledger. No generation parameters or prompts are changed to obtain the bound.

$25/day and $100 cumulative allow the proposed50daily/200total attempts at that very conservative reservation. Actual small-email costs can be substantially lower, but unused reservation is not refunded. Lower approved budgets are valid but can stop generation before the request-count allocation is exhausted. For example, $5/day/$20cumulative would allow10/day/40total attempts at the same ceiling. Choose the desired exposure explicitly; do not infer payment authorization from a prepared file. Render's Blueprint intentionally leaves the three monetary fields and confirmation flags for manual entry instead of activating this proposal.

Keep BETA_CODE_FILE and USAGE_FREE_ONLY_CONFIRMED unset in paid public operation. Never give the Render runtime USAGE_DATABASE_DIRECT_URL, DATABASE_URL_UNPOOLED, test database credentials, Neon CLI login tokens or the owner credential. It needs only the pooled service-role URL. On Linux, system trust must verify the Neon certificate; if the image requires an explicit CA file, set its trusted bundle path after checking it. Never use require/disable to work around a trust failure or copy a Windows filesystem path.

## 3. Owner/admin: apply the approved allocation without resetting counters

The existing production row is initialized and currently has zero usage and zero monetary fields. Merely changing Render environment cannot make its cost-ceiling check pass: update the same ledger explicitly first. In the activated project environment, repository root, use a private ADMIN shell (not the Render runtime):

```powershell
# Load only the existing private owner/admin URL and trusted CA without printing.
Get-Content .\backend\.env.local | ForEach-Object {
  if ($_ -match '^(USAGE_DATABASE_DIRECT_URL|USAGE_SSL_ROOT_CERT|USAGE_SCOPE|HOSTED_INPUT_MODE)=(.*)$') {
    [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
  }
}
$env:PYTHONPATH="$PWD/backend"
$env:HOSTED_INPUT_MODE='general'
# Example only: use the owner-approved values, matching Render exactly.
$env:USAGE_DAILY_LIMIT='50'
$env:USAGE_TOTAL_LIMIT='200'
$env:USAGE_REQUEST_COST_CEILING_MICROS='500000'
$env:USAGE_DAILY_BUDGET_MICROS='25000000'
$env:USAGE_TOTAL_BUDGET_MICROS='100000000'
# Set only after independently reviewing the actual per-request bound.
$env:USAGE_COST_BOUND_CONFIRMED='true'
python -m app.usageProtection configure
python -m app.usageProtection status
```

Do not run init again. configure preserves all request counts, reservations and pause state. There is no end date: daily counts roll at UTC midnight; renew total allocation/budgets by increasing cumulative limits while retaining the same database/branch/scope. Update both admin settings and Render environment; admission uses the lower DB/environment limits. Cost-ceiling changes require matching ledger configuration. Pause does not cancel a call already admitted.

## 4. Publish reviewed source, then owner: create Render backend

Separate Git/publication approval is still required. Refresh/review the staging list; publish the approved application source including currently untracked Gemini/usage modules, backend tests, requirements, frontend fixes, render.yaml, netlify.toml and public setup guides. Do not deploy the old remote implementation or use git add . indiscriminately. Preserve historical/private manifests; current candidate scan is in ignored evaluation/hostingPublicationReview.json. Pause automatic Netlify builds before the separately approved push if the site is already Git-connected.

After separate deployment/cost approval, connect rob4493/agentEl in Render, deploy the reviewed main revision with the prepared render.yaml or equivalent Web Service settings:

- Runtime Python3; root directory backend; Python3.12.16.
- Build: pip install -r requirements.txt.
- Start: python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --no-proxy-headers --no-access-log.
- Health: /api/health. Auto deploy OFF. Starter is prepared for always-on operation; confirm its current recurring price before purchasing. Neon remains Free and is not reprovisioned.
- Enter the runtime settings above and the approved secrets. Never paste the entire local env file into Render.

Record the assigned HTTPS onrender.com origin. Do not guess the URL from the service name. Check public /api/health returns safe provider metadata, no secrets; /docs,/redoc,/openapi.json remain unavailable. Runtime startup must fail closed on ledger/cost mismatch; fix private configuration, never disable protection. If deploy happens before Netlify is built, browser-origin access remains limited to the existing Netlify origin.

## 5. Owner: update existing Netlify site

Use the existing ritmoagent site, not a new random site. Keep code-free public access and any Netlify site-password protection disabled for the intended public site. Link the reviewed repository revision and set:

```text
Base directory: frontend
Build command: npm run build
Publish directory: dist
Node version: 22
VITE_BETA_ENABLED=true
VITE_BETA_ACCESS_MODE=public
VITE_API_BASE_URL=https://<actual Render hostname>
```

Set the API variable in the production BUILD environment and rebuild. It is a public URL, without /api, credentials, query or fragment. No Gemini/Neon secrets belong in Netlify. netlify.toml blocks production inference from branch/preview configurations by leaving their API URL empty. Generated CSP restricts connect-src to the exact API origin. Confirm no stale Netlify UI overrides/build settings point at the old backend. No tunnel/custom domain is needed.

The intended stable public link is https://ritmoagent.netlify.app. It becomes functional with the approved Render deployment and new production frontend build; this preparation does not establish that the current external link runs this working tree.

## 6. Final external checks and recovery

Verify no code/registration screen; correct cloud privacy notice; exact allowed/disallowed-origin CORS behavior; CSP API access; no credentials in HTML/JS/source maps; desktop/mobile loading; no automatic retries; quota/pause errors retain manual editing/review; final approval/copy and revision invalidation intact. Reader analysis/adaptation smoke tests require a separately approved synthetic-only inference budget. Recheck same Neon counters after an actual Render restart/redeploy; prior verified two restarts were isolated local backend processes, not Render.

Emergency commands in the private administration shell:

```powershell
python -m app.usageProtection pause
python -m app.usageProtection status
# After operator verification/renewal; never automatic:
python -m app.usageProtection configure
python -m app.usageProtection resume
```

Do not reset/delete the allocation or change scope. For an immediate incident affecting an already admitted request, stop Render/revoke the dedicated Google key. Static Discover stays independently hosted; database failure at backend startup prevents API startup, not a fully available paused API. Exhausted Google credit/quota safely fails generation; service restoration requires deliberate operator funding/configuration, not automatic payment or fallback.

## What is already prepared versus manual

Prepared: verified Neon, code-free configuration, source/credential exclusions, runtime provider guards, renewable counters, pause/admin commands, exact-origin CORS/CSP and existing education/approval behavior. Manual: approve/complete paid Google agreement/billing, select/approve reservations/budgets, apply ledger configuration, approve source publication, approve Render cost/deployment, supply actual API URL in Netlify and authorize its deployment. No new Neon project, database, accounts/onboarding, interface redesign or application feature is needed.

Official references checked December4,2026:
https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite
https://ai.google.dev/gemini-api/docs/billing
https://render.com/docs/deploy-fastapi
https://docs.netlify.com/build/configure-builds/environment-variables/
