# Ritmo — paused pre-launch deployment

Prepared December4,2026. This supersedes the initial paid/Starter launch target: Render Free, existing Netlify site, existing Neon, live hosted inference OFF. No external deployment/publication or production database mutation has occurred during preparation. Local Ollama/free-tier Gemini testing remains separate.

## Prepared release

- Netlify site ritmoagent, ID3e905b87-9349-4d7b-89f9-db17222571c1, https://ritmoagent.netlify.app, repository rob4493/agentEl, branchmain verified read-only through the signed-in CLI. No settings changed.
- Render Free Python backend from backend root; build pip install -r requirements.txt; start python -m uvicorn app.main:app --host0.0.0.0 --port$PORT --workers1 --no-proxy-headers --no-access-log (use normally spaced flags as in render.yaml). Health /api/health. Auto deploy off.
- Render provider remains explicitly Gemini3.5Flash-Lite, but INFERENCE_ENABLED=false; no GEMINI_API_KEY supplied. Zero monetary fields match the current Neon row. No free/paid/eligibility attestations are forged just to start an inactive service.
- Netlify VITE_BETA_ENABLED=true,VITE_BETA_ACCESS_MODE=public,VITE_INFERENCE_ENABLED=false,VITE_API_BASE_URL=<actual Render HTTPS origin without /api>. Basefrontend,buildnpm run build,publishdist,Node22. Keep branch/preview API URLs empty. No keys/DSNs/owner credentials in Netlify.
- render.yaml and netlify.toml contain the exact prepared public settings. Supply only existing pooled runtime-role USAGE_DATABASE_URL privately in Render; use its Linux CA trust, not workstation paths. No new Neon allocation, reset or schema is required.

## What the inactive switch enforces

INFERENCE_ENABLED defaults true for existing local workflows; only prepared hosting sets false. Paused hosted startup still validates explicit provider/model, access mode, CORS, input mode, usage settings, TLS and initialized ledger but does not require an unused API key/funding attestation. Activating inference restores all existing credential/funding/eligibility checks. No mock provider/fallback substituted.

BetaBoundary rejects POST readerAnalysis/adaptResponse/improve/review with503 before request-body processing, inference admission counters or provider construction. BetaControl.beforeInference also rejects before reservation as defense in depth. Health and deterministic validation remain available. Health reports inferenceEnabled=false without secrets. The frontend shows a concise pre-launch notice and preserves educational screens and controls; backend remains authoritative even if frontend variables are changed. No provider SDK request occurs and no credits/usage reservations can be consumed through the guarded HTTP endpoints while paused.

On separately approved deployment also invoke the existing ledger pause command for the production scope as an independent safeguard. This changes only enabled=false and preserves requests/budgets. Do not pause the isolated local-manual allocation. The operator action is included in the requested approval, not performed in preparation.

## Actions requiring approval

1. Refresh/final-review public source manifest, commit current reviewed source on codex/ritmo-publication, push review branch, create/update PR to main and merge the reviewed release. No force push, private reports/configuration or historical experiments. Netlify is main-linked: pause automatic builds before an approved main update or explicitly include any automatic deployment in approval.
2. Pause only the production Neon ledger (no reset/consumption).
3. Create/configure the Render Free service using render.yaml and existing runtime-only secret; no credit card, paid compute, billing or Gemini key. Stop and report if any purchase is required. Obtain the real assigned API hostname; do not guess it.
4. Configure the existing Netlify production build with that hostname, code-free mode and inactive notice, then deploy only reviewed frontend build output.
5. Verify external HTTPS, health/CORS/CSP, paused inference, no keys in bundle, approval/revision safeguards, and persistence after a real Render backend restart. Leave AI disabled.

Render connection still needs to be completed; available integration was offered. Netlify CLI session and exact site are confirmed. No Render service ID/hostname has yet been obtained, and the existing external site must not be claimed to run these new sources before approval/deployment.

## Post-deployment checks without generation

- Open stable Netlify HTTPS site; no registration/code gate; pre-launch notice visible; Discover and navigation render.
- GET actualRender/api/health:200 with providergemini,inferenceEnabledfalse,no credentials; no readiness inference. Docs/redoc/openapi404.
- Exact https://ritmoagent.netlify.app CORS allowed; unrelated origin rejected on API requests; CSP connect-src only intendedorigin. Vite build never receives keys/Neon URLs.
- POST each model endpoint with harmless synthetic request:503 inactive message. Compare aggregate ledger before/after:dayUsed,totalUsed,monetary reservations unchanged. No Google key exists in the paused host.
- Record aggregate ledger state before/after actual Render restart; same scope/counters/budgets/paused state must persist. This is pending; prior two local isolated restart checks are not hosted proof.
- Deterministic edit/revalidation and explicit current-revision approval/copy safeguards remain. Learning answers never approve. No live provider smoke test is authorized by these checks.
- Render Free sleeps after15idle minutes and may need about1minute to wake. Existing health timeout can initially show unavailable; retry status after wake. Static Netlify content remains accessible. No paid upgrade or keep-awake service introduced.

## Later paid activation — configuration only, separate explicit authorization

Use hostingLaunchChecklist.md for the exact proposed paid settings and model-price assumptions. No new code or prompt edits are needed:

1. Owner approves Google agreement/project/funding, supported regions and actual paid Gemini access. Configure paid project manually only after financial authorization; keep dedicated key server-side.
2. Leave INFERENCE_ENABLED=false and ledger paused while adding GEMINI_API_KEY,GEMINI_PAID_SERVICE_CONFIRMED=true,HOSTED_PROVIDER_ELIGIBILITY_CONFIRMED=true,USAGE_COST_BOUND_CONFIRMED=true and reviewed positive monetary reservations/budgets in Render. Configure the same production ledger with matching values through the private direct-owner CLI. Existing configure retains counters and paused state. Never repeat init or change scope to renew.
3. After explicit AI activation approval, resume that ledger and set Render INFERENCE_ENABLED=true; restart/redeploy the same backend configuration. Missing key, invalid provider, funding/eligibility errors or ledger mismatches must fail closed.
4. Set Netlify VITE_INFERENCE_ENABLED=true and rebuild/redeploy so the pre-launch notice disappears. Server switch remains the security boundary. Run only a separately approved bounded synthetic smoke test.
5. Renew total allocation/budgets with configure and matching environment values; daily quota resets at UTC midnight. No expiry or automatic purchases. Emergency:INFERENCE_ENABLED=false and/or ledger pause; revoke dedicated key/stop backend for immediate incident response. No automatic provider switching.

Local testing does not inherit Netlify/Render settings; evaluation/runLocalTesting.py uses explicit loopback public configuration, unchanged local scopes and operator-confirmed free Gemini or Ollama.

## Verification before approval

882backend/established compatibility passes,4existing adjudication skips,1existing Starlette/httpx warning;374frontend passes;paused production build passed using synthetic API origin.124focused provider/security/usage tests passed. Credential/candidate scan and exact reviewed hashes are recorded privately in evaluation/prelaunchPublicationReview.json. These offline checks are not external deployment or hosted-persistence verification.

## Published pre-launch deployment — December 4, 2026

Approved release PR2 merged in the canonical renamed repository rob4493/agentRitmo. Website: https://ritmoagent.netlify.app . Render Free backend: https://ritmo-api-x6p6.onrender.com ; service srv-dc9liqm8bjmc73fho900. Netlify visitor SSO was removed for this site, with no registration/code gate. Automatic builds remain stopped; deploys are deliberate. Inference remains disabled and production Neon ledger paused with unchanged zero usage/budget reservations. No Gemini key was installed on Render, paid billing was not activated and no live inference was run.

The Render service was created through the provider tool, which lacks rootDir/healthCheckPath parameters. Actual root is repository root; build pip install -r backend/requirements.txt; start python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT --workers 1 --no-proxy-headers --no-access-log. Planfree,regionvirginia,branchmain,auto-deployno. Host trusted CA is /opt/render/project/src/.venv/lib/python3.12/site-packages/certifi/cacert.pem . Initial system-root startup failed closed; this installed trusted bundle fixed it while retaining verify-full. Do not copy a workstation CA path or relax TLS.

Actual public HTTPS website/API health returned200, HTTP redirected301toHTTPS, all four inference endpoints503inactive, exact Netlify CORS allowed, unrelated origin rejected, API docs404, CSP restricted to exact Render origin. Production Neon state persisted unchanged across successful hosted redeploys; the local-only restart limitation is now superseded for this release. Browser verified landing/inactive notice, navigation and a denied synthetic analysis with retained input. Local private testing was untouched.

For future activation, keep INFERENCE_ENABLED=false and ledger paused while configuring an approved paid Google project/key, funding/eligibility flags and matching conservative reservation budgets. Use the existing direct-owner configure command to update the same scope without resetting counters. After explicit AI activation approval, resume the ledger and change Render INFERENCE_ENABLED=true. Netlify VITE_INFERENCE_ENABLED is intentionally maintained in its production environment, not hardcoded in netlify.toml: set it true and rebuild/deploy to remove the notice. Do not add that value back to the TOML file, because file values override dashboard environment settings. No application source-code changes are needed. Existing instructions elsewhere in this document that show a prepared Starter plan or a hardcoded frontend pause flag are historical; these deployed values supersede them.
