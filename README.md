# Ritmo

**Ritmo** (formerly Agent EL) is a human-centered AI communication-learning platform and English email workspace. It helps people understand communication styles and adapt their writing while retaining control of their intended message. AI suggestions require human review; Ritmo does not send email.

Ritmo is an independent educational prototype.

Repository: [rob4493/agentRitmo](https://github.com/rob4493/agentRitmo).

## Current functionality

The local prototype follows **Discover → Understand → Compose & Review** across three screens:

- **Discover:** explore Expressive, Amiable, Driver and Analytical communication through an interactive educational carousel. These are contextual writing patterns, not permanent personality labels.
- **Understand:** optionally analyze a received email, explore the tentative reader-style suggestion and its supporting observations before proceeding.
- **Compose & Review:** write an original response and request an adaptation through the explicitly configured provider, or improve clarity when no reader style is set. Incoming messages supply context; the original response remains authoritative. Explore an evidence-supported communication lesson and up to three interactive practices, then check the concise Final review summary. Edit and revalidate, regenerate or reject as needed. Explicitly approve the current revision before copying. Source, style and output changes revoke earlier validation and approval.

Optional experimental AI meaning review remains available in backend/research utilities, outside the normal UI. It adds one inference with the same model and is not an independent accuracy check. Internal editing experiments and evaluation reports are not production features.

Discover introduces four writing patterns; Understand analyzes an optional received email only when requested, using the configured Ollama or Gemini model. It displays Ritmo's tentative writing-style suggestion, a brief style description, and the established course guidance for communicating with the selected reader. Up to three validated source observations explain the suggestion, followed by a practical writing focus. Exact source matching does not establish that a style interpretation is correct. Users can continue without mandatory style confirmation, including when the result is inconclusive. Editing invalidates prior analysis and selection. Compose displays the incoming message and carries forward the tentative suggestion without recording user confirmation; users can override or clear it in Compose. Its local Ollama adaptation uses the original response as the source of truth; incoming text is untrusted background, not permission to add facts. General writer-style classification remains unimplemented; Review provides narrowly supported, evidence-based educational lessons. Mock mode does not fabricate reader analysis. Compose & Review contains the editors, preservation findings and explicit approval controls in one continuous page. Navigation preserves entered values until the page is reloaded.

The Compose workspace has side-by-side editors on desktop and stacked editors on small screens. **What you learned** teaches one supported communication skill using exact wording from the original or adapted response, an unchanged course-guidance connection and a practical takeaway. Up to **three activities** appear one at a time: choose wording, spot a narrowly verifiable difference, organize information or confirm an intention. General/hypothetical practice is clearly labeled; uncertain checks do not become quiz answer keys. Answers provide educational feedback and never edit, regenerate, approve or copy a response.

**Final review** keeps material concerns visible with repeated reminders consolidated; independent affected passages remain available under the relevant reminder. Inconclusive checks receive a brief uncertainty notice. Raw validation diagnostics are not part of the normal interface; structured findings remain available through existing API responses and developer tools. Source, output, style, incoming-context and review-revision changes invalidate stale activities and approval. A changed intention requires editing and revalidation. Explicitly approving the current validated revision and copying remain separate actions. The header reports backend/provider availability, not model readiness.

Mock mode only adjusts paragraph spacing and labels its output as a demonstration; it is not an AI rewrite. Real AI output can invent or omit information. Neither deterministic checks nor optional model review establishes semantic equivalence. The sender must review the exact final content.

Reader analysis is experimental: exact quotes do not validate style interpretations. Short samples may be inconclusive, model responses may be rejected, and styles may overlap. Ritmo keeps received emails in application memory. Ollama processes locally; selecting Gemini sends submitted emails, draft/audience/clarification context and prompts to Google for cloud processing. Remote access introduces network intermediaries; avoid secrets or confidential content you are not authorized to use.

## Technology stack

- React, TypeScript, Vite and responsive CSS.
- Python, FastAPI, Pydantic, Uvicorn and pytest.
- Vitest for frontend state, transport and component rendering tests.
- Local Ollama (`qwen3.5:4b` default) or explicitly configured Google Gemini using the official `google-genai` Python SDK.

Frontend dependency resolutions are in `frontend/package-lock.json`; backend dependency ranges are in `backend/requirements.txt`.

## Installation

Prerequisites: Python 3.12 or later, Node.js 22 or later with npm, and Git. Ollama is optional for mock development. Examples assume you are at the repository root.

```sh
git clone https://github.com/rob4493/agentRitmo.git
cd agentRitmo
```

Create and activate a virtual environment.

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
```

With that environment activated:

```sh
python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
```

If activation is unavailable, invoke the environment interpreter directly instead of changing security settings: `.\.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on macOS/Linux.

## Run locally

Start the backend from the repository root, with the Python environment activated:

```sh
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal, start the frontend:

```sh
npm run dev --prefix frontend
```

Open [the workspace](http://127.0.0.1:5173). If that port is occupied, run `npm run dev --prefix frontend -- --port 5174` and open [port 5174](http://127.0.0.1:5174). Vite proxies `/api` to the backend on port 8000.

The provider defaults to mock. Choose Get Started, enter an optional incoming email in Understand, and analyze it if desired, then continue without a mandatory style choice. In Compose, write your own response, choose a target style if needed, then select **Adapt my response**. Style adaptation requires the configured Ollama or Gemini provider; mock mode returns an honest unavailable result, not a fabricated adaptation. **Improve clarity** uses the existing general improvement/mock workflow when no target style is set. Answer any clarification questions, then review both editors, explore the learning activities and check Final review. Edit and revalidate as needed, and explicitly approve before copying.

## Enable local Ollama generation

Install Ollama separately and ensure it is running with `qwen3.5:4b` already available. Check the installed models with:

```sh
ollama list
```

If the model is missing, obtain it manually through Ollama before selecting the provider. Project installation and application startup do not download or install models. Model weights are not part of this repository.

Set environment variables in the backend terminal **before** starting or restarting Uvicorn.

PowerShell:

```powershell
$env:COMMUNICATION_PROVIDER = 'ollama'
$env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
$env:OLLAMA_MODEL = 'qwen3.5:4b'
```

macOS/Linux:

```sh
export COMMUNICATION_PROVIDER=ollama
export OLLAMA_BASE_URL=http://127.0.0.1:11434
export OLLAMA_MODEL=qwen3.5:4b
```

Use `COMMUNICATION_PROVIDER=mock` to select demonstrations explicitly. No `.env` loader is configured; setting process variables is required. Connection settings remain configurable, but the provider accepts only loopback HTTP inference and never silently switches to mock or a cloud service when a real request fails.

Ollama calls request `think: false` and consume only final message content. Explicit leaked reasoning tags or malformed/incomplete output cause a provider failure. Generation retains a 60-second socket timeout, which is not a strict end-to-end wall-clock deadline. Optional AI review may take substantial additional time, fail, misclassify differences or supply unusable evidence; unavailable review is reported explicitly.

## Optional Google Gemini cloud provider

Gemini is explicitly opt-in and never used as an Ollama failure fallback. Install the backend requirements (including `google-genai>=2.34,<3`), then set these **server-side** process variables in the terminal that starts FastAPI:

```powershell
$env:COMMUNICATION_PROVIDER = 'gemini'
$env:GEMINI_MODEL = 'gemini-3.8-flash'
# Supply GEMINI_API_KEY securely in this terminal; do not paste it into source,
# shell history, frontend variables, screenshots or logs.
python -m app.geminiModels  # with backend on PYTHONPATH; metadata only
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

For model listing from the repository root, first set `$env:PYTHONPATH="$PWD/backend"` (or `export PYTHONPATH="$PWD/backend"` in a POSIX shell). Keep `GEMINI_API_KEY` only in the backend process environment. No `.env` loader is installed. There is no Gemini default model: `GEMINI_MODEL` is required. Switch back using `COMMUNICATION_PROVIDER=ollama` or `mock` and restart; no fallback happens automatically.

On December 3, 2026, Google's [pricing documentation](https://ai.google.dev/gemini-api/docs/pricing) listed `gemini-3.8-flash` text input/output on the free tier, and its [model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash) lists structured-output support. This is a candidate for synthetic testing, not proof of availability or free quota for your project. `python -m app.geminiModels` lists models accessible to the key without generating content; it cannot verify billing status. Check project free-tier eligibility/quota in AI Studio before a synthetic-only live request. Do not enable billing or purchase credits. Changing the selected model does not guarantee free processing for a billing-enabled project.

The next controlled test candidate is `gemini-3.5-flash-lite`, following two unavailable responses from the earlier candidate. Google's [Flash-Lite model page](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) documents structured outputs and free-tier text pricing. This does not establish your account's eligibility or remaining quota; verify those separately before selecting it explicitly. Gemini 3/4 requests omit `candidateCount`; local response validation still requires exactly one complete candidate and preserves the existing JSON schemas. There is no automatic model switch or retry.

**Privacy:** Gemini sends submitted content to Google. Google's [free-tier terms/pricing](https://ai.google.dev/gemini-api/docs/pricing) state that content can be used to improve its products. Use synthetic emails for integration testing; do not submit personal, confidential, sensitive or unauthorized content. Ritmo does not control Google's retention or processing. Frontend notices distinguish local Ollama, cloud Gemini and mock. Never create `VITE_GEMINI_API_KEY` or embed the key in Netlify/frontend code.

The provider uses the official SDK with a pinned Google Developer API host, a 60-second HTTP timeout, one attempt/no automatic retries, no tools and no automatic function calls. Structured responses use the existing JSON schemas and local Pydantic/evidence validation. Truncated, blocked, empty, malformed or unexpected tool responses fail closed. Main generation/analysis endpoints return sanitized errors; rate limits return 429 with a conservative Retry-After hint, not a guarantee that quota will reset then. The optional model-review endpoint retains its existing unavailable-result contract on provider failure. Existing final approval/revalidation/copying safeguards remain mandatory.

For remote beta, the server alone needs outbound HTTPS to Google's API and the key/model settings. Existing authentication, exact-origin CORS, request/rate limits and single beta inference slot apply to Gemini too. Frontend API-base settings still point to FastAPI, never directly to Google. Additional cloud-processing disclosure/consent, data-use authorization, quotas, HTTPS configuration and external connectivity verification are required before remote rollout. Deployment and tunnel activation remain postponed.

## Ongoing hosted preparation — not deployed

Prepared architecture: Netlify frontend -> HTTPS Render FastAPI -> explicit AI provider; Neon PostgreSQL holds durable usage counters independently of the provider. No application expiration date or temporary Render database is configured. Local access remains code-free.

Initial proposed usage allocation is 50 requests per UTC day and 200 total; it can be explicitly increased without resetting consumed counts. Hosted inference reserves atomically before transport and fails closed if persistence/state is unavailable. Provider failures retain their reservation. Global pause/resume is operator-controlled. Monetary reservations require verified provider cost bounds; they are not proof of an actual billing cap.

Prepared hosted Gemini is code-free for the owner-defined 19+ educational/professional audience. General hosted inputs are separate from optional synthetic-only evaluation restrictions. Actual provider agreement, supported-region eligibility and paid-service configuration still require operator verification; no billing activation or provider switch occurs automatically.

See the [ongoing deployment guide](docs/publicBetaDeployment.md) for exact Neon/Render/Netlify configuration, private initialization/admin commands, public operation, optional synthetic evaluation, eligibility requirements and external checks. Neon and all credentials are created/configured only after separate approval. Never put Gemini keys, Neon URLs, access codes or verifier files in frontend/VITE variables, source or screenshots. Pause automatic hosting deploys before any separately approved Git publication.

## Tests and build

With the Python environment activated, from the repository root:

```sh
python -m pytest -c backend/pytest.ini backend/tests
npm test --prefix frontend
npm run build --prefix frontend
```

The backend suite uses mock/stub inference and deterministic assertions; it requires neither Ollama nor network model inference. It covers API contracts, provider response/error handling, clarification/source evidence, selected meaning-change scenarios and optional-review safeguards. Frontend tests exercise revision-bound validation/approval state. Passing tests does not establish general model accuracy or complete browser behavior.

`npm run build` writes frontend output to `frontend/dist`; it is a build check, not a deployed application. Build output, virtual environments, dependencies, caches, secrets and local model files are excluded from Git.

## Source layout and API

- `frontend/src/`: workspace, typed API client, course-linked activities, concise review summaries and revision/approval state.
- `backend/app/`: schemas, clarification/fact extraction, generation workflow, deterministic comparison, optional model review and replaceable providers.
- `backend/tests/`: automated backend tests.
- `evaluation/fixtures/stagingEmail.json`: preserved synthetic release fixture used by tests and evaluation utilities.
- `evaluation/fixtures/communicationScenarios.json`: synthetic correct/incorrect accessibility, praise, action, negative-result, commitment and release scenarios used by tests.

The fixtures are source/test inputs, not real correspondence or raw model reports. Their dates and facts remain fixed for reproducible checks.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | Service/configuration status; does not probe model readiness |
| `POST /api/analyze` | Deterministic source facts, context and selected ambiguity questions |
| `POST /api/improve` | One shared draft and deterministic review; unresolved ambiguity returns 409 |
| `POST /api/validate` | Recompute deterministic warnings and observable changes after editing |
| `POST /api/adaptResponse` | One local style-adaptation call from receivedEmail, originalDraft and explicit targetStyle (plus audience/clarifications); returns suggestion, model-described changes and preservation warnings |
| `POST /api/adaptResponse/validate` | Recheck an edited response, including conservative qualification and incoming-passage warnings |
| `POST /api/readerAnalysis` | Requested local received-email writing observations, verified quotes, uncertainty and limitations |
| `POST /api/review` | Explicit, experimental same-model review; separate completed/unavailable status |

Interactive request/response schemas are available at [the backend API docs](http://127.0.0.1:8000/docs) while the server runs. Source text, sender-confirmed context, generated content, deterministic findings and model interpretations remain distinct. Model review never promotes an interpretation into an established source fact or automatically approves a draft.

## Known limitations and privacy

- Keyword/lexical checks have false positives and missed errors. Conservative wording warnings also flag legitimate paraphrases. Numbers and timing are compared as occurrence-aware evidence with bounded subject associations; date/entity/negation handling remains limited.
- AI generation can invent attachments, claims, praise, commitments or framing despite its instructions. Human editing and review remain necessary.
- Optional review uses the same model, can repeat generation errors and can be wrong even with exact quotations. Empty findings never mean fully verified meaning.
- Source character limits do not guarantee that source plus audience context fits the model's loaded token context. Long inputs, cold starts, concurrency and request cancellation need further evaluation.
- The UI supports local review; approval is not a signed audit record. Automated frontend tests are state tests, not comprehensive browser, clipboard, accessibility or device certification.
- The application is designed for English; it does not enforce language detection. Personalized Mode C and multilingual generation are not implemented.
- Synthetic demonstration fixtures and evaluation utilities remain available to development tests; example-loading controls are not shown in the normal interface.
- Adaptation can omit qualifications or invent explanations even when amounts/dates remain unchanged. Model-described style changes also require review. Conservative checks can warn about legitimate paraphrases and miss altered names, nuanced commitments or paraphrased incoming additions.
- Compose checks also flag some changed word quantities, weekdays/times, sender sign-offs, commitment strength, conditions and status transitions. These warnings are incomplete heuristics; a clear prompt and an empty warning list do not establish faithful meaning or correct style.
- Drafts are held in application memory without a user database or intentional server-side draft persistence. There are no email account integrations or automatic sending. Gemini is an optional hosted AI provider: cloud processing and retention are governed by Google’s terms, not Ritmo’s memory-only draft policy. OS clipboard history and provider-side behavior are outside application control.
- Default local development mode is intentionally unauthenticated and must remain loopback-only. Explicit beta mode adds access codes and request controls but is not a production-security certification, distributed service or proven prompt-injection defense. Static frontend assets remain public; API data/inference is protected by the backend, not by hiding frontend controls. Expiry/revocation blocks new requests, not already received content or admitted inference. Deployment and tunnel activation require separate approval.


### Hosted safeguard compatibility

Gemini, Ollama and mock support remain in their intended environments. Durable usage accounting is provider-independent; current guarded Gemini/Ollama transports reserve through the shared boundary. Mock is not a hosted beta inference provider. A future institutional adapter must use the same accounting and approval safeguards, with separately verified eligibility and costs.

Code-free local access uses local/development settings or explicit public beta mode. The prepared hosted frontend/backend use code-free public mode for the defined 19+ audience; provider eligibility and paid-service confirmations are operator requirements, not registration gates. Do not confuse expiring individual access credentials with an application end date. No date-based application/usage expiration exists.

Frontend tests use Vitest 4.1.12 with Vite 6. Backend hosted accounting adds Psycopg 3 for TLS-verified Neon/PostgreSQL. Existing educational content, generation prompts, meaning-resolution and explicit final approval are unchanged. Isolated real Neon TLS, concurrency, persistence and hosted HTTPS checks have passed. Automated checks do not establish semantic equivalence.

## Ongoing institutional hosting preparation

The prepared public deployment is code-free for the intended 19+ educational/professional audience: Netlify -> Render -> explicitly configured Gemini, with Neon PostgreSQL aggregate usage counters. HOSTED_INPUT_MODE=general separates normal drafts/clarifications from the optional synthetic evaluation gate. Daily and cumulative allocations are renewable; no application expiration is configured. Ollama remains supported for local development.

See [the deployment guide](docs/publicBetaDeployment.md) for exact environment variables, first-time initialization versus counter-preserving migration, isolated PostgreSQL verification, public HTTPS configuration and emergency pause commands. Paid Gemini configuration requires operator-reviewed per-request cost reservations and explicit paid-service/eligibility confirmations; setting a flag does not enable billing or prove a cost bound. The deployed backend uses Render Free; cold starts are expected. Any paid hosting change requires separate approval. No registration or personal API key is required. Do not submit personal, sensitive or confidential information.

Neon usage integration is connected and verified with isolated PostgreSQL tests. USAGE_DATABASE_URL is the pooled runtime service-role URL; operator commands prefer USAGE_DATABASE_DIRECT_URL. Private values are in ignored backend/.env.local and must be loaded into the backend environment, never VITE variables. See the deployment guide for safe loading, trusted CA configuration, production zero-use initialization and remaining paid-provider/Render setup. No inference is required for database verification.

For the shortest path to the public HTTPS site, use the [hosting launch checklist](docs/hostingLaunchChecklist.md). It provides the exact Render/Netlify settings, proposed conservative paid-Gemini reservations, counter-preserving renewal and manual owner actions. Paid budgets and hosting remain proposals until separately approved; verified Neon configuration is preserved.

## Hosted operation and local testing

### Local Gemini manual testing

Use your existing PowerShell terminal containing the server-only `GEMINI_API_KEY`, with the project Python environment active. Confirm that its Google project has available free-tier quota and billing is not enabled. From the repository root:

```powershell
python evaluation/runLocalTesting.py --provider gemini --free-tier-confirmed --synthetic-only --start-frontend --port 8002 --frontend-port 5180
```

Open [local Ritmo](http://127.0.0.1:5180/). The existing launcher checks authentication/model metadata for `gemini-3.5-flash-lite` without inference, then starts loopback FastAPI and Vite together. Ctrl+C stops both. Only clicking analysis/adaptation sends content to Google; use synthetic emails. The launcher cannot verify billing state or guarantee remaining Google quota. Missing keys and unavailable models stop startup; no automatic provider switching or inference retry occurs.

This uses the existing isolated `ritmo-local-manual` allocation and ignored test database connections in `backend/.env.local`, never production counters. Existing local limits are not reset or renewed. Ports are explicit and CORS matches the frontend port. Local testing stays separate from hosted paid inference. Port 5177 is an offline visual replay, not a Gemini testing session. `startPriority5Live.ps1` remains the historical bounded evaluation launcher and must not be used or reset for ordinary manual testing. For the existing local Ollama alternative, use `--provider ollama --synthetic-only --start-frontend` with the same port arguments; the Gemini key/free-tier flag is unnecessary.

### Public website

The code-free website is [ritmoagent.netlify.app](https://ritmoagent.netlify.app/), with a Render Free backend and durable Neon Free aggregate usage protection. Hosted Gemini 3.5 Flash-Lite is activated using a server-only key. Local Ollama and free-tier Gemini testing remain separate. No registration or personal API key is required.

[Endpoint budget protection](docs/endpointBudgetProtection.md) documents the reviewed token bounds, $0.01 reader and $0.02 adaptation reservations, $1 daily and $9 cumulative caps, and emergency pause procedures. Existing counts and reservations survive restarts; exhausted allocations block generation before Google is called. Maintenance notices do not change these protections. Historical [pre-launch notes](docs/prelaunchDeployment.md) describe the earlier paused deployment, not current AI availability.

### Public availability notices

The public header does not display backend connectivity or usage/budget diagnostics. Health checks run silently. Temporary service failures show: "Ritmo is temporarily unavailable. Please try again shortly." Requests wait up to two minutes to accommodate Render cold starts; no generation is retried automatically.

Scheduled-maintenance notices are opt-in: set the frontend build variable `VITE_MAINTENANCE_NOTICE` to the intended public notice and rebuild. Leave it unset/empty to display no maintenance notice. This does not pause inference; use the existing backend emergency pause controls separately.
