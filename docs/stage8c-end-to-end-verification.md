# Stage 8C: controlled RAG hardening and local end-to-end verification

2026-12-02. **Local synthetic acceptance: ready subject to the results below. Real-source pilot: BLOCKED. Public RAG: NO-GO.**

## Baseline and regression environment

Repository branch remains `feat/working-legal-chat-mvp`, committed HEAD
`8bd88ded8a0056953a8cdb6c52adee3f696cc04d`. The index is empty. Existing Stage 7A
and Stage 8A/8B work was inspected and preserved; only the local controlled service
was changed. No application rebuild, dependency installation or cloud change occurred.

The prior two failures were `PermissionError` at `destination.mkdir()` in
`test_subset_delivery_and_no_runtime_read_of_excluded_source` and
`test_source_revocation_keeps_only_other_explicitly_authorized_source`. Both tests
write fresh **synthetic** subsets under ignored `backend/data/deployment/`.
The managed writable root still uses the former directory name, while the actual
repository has been renamed. The application was not the cause.

Both cases and the new browser-fixture guard passed together in an authorized
write-enabled environment before the final run. No test, assertion, destination
restriction or approval check was skipped, weakened or deleted. No ACL, global
Git setting or user environment was changed to obtain access.

Final regression uses Windows, the existing project `.venv`, Python **3.12.10**,
a fresh user-TEMP pytest directory, `-B`, `-p no:cacheprovider`, and a write-enabled
execution context. `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` are process-local;
live Groq credentials are removed only from the test subprocess. Providers are
mocked, not paid evaluations. The application/test code stayed fixed during the
complete invocation.

| Final complete regression | Result |
| --- | --- |
| Collected | **837** |
| Passed | **837** |
| Failed / errors / skipped | **0 / 0 / 0** |
| Warnings | **1**, existing Starlette/HTTPX TestClient deprecation |
| Duration | **1,062.30 seconds (17m 42s)** |
| One uninterrupted complete run | **PASS**; no case-level reruns substituted into this result |

Command: `python -B -m pytest backend/tests -q -p no:cacheprovider --basetemp <fresh-user-TEMP> --junitxml backend/data/qa/stage8c/backend-full.xml --tb=short --durations=5`.
The ignored JUnit report independently records 837 tests and zero failures,
errors or skips. The two formerly permission-blocked tests are included and pass.
The slowest setup was an existing synthetic evidence-migration case (376.09s);
this is test-environment runtime, not an application or provider latency metric.

Earlier focused verification: 30 new composition cases passed, followed by three
permission/fixture preflight cases. These are supplementary checks, not a substitute
for the complete uninterrupted run.

Frontend lint, TypeScript and hosted production build passed. The hosted build
used the existing HTTPS Render API origin; nothing was deployed. All **27 Node
tests** passed. Chrome passed **five new controlled-research checks** plus **61
existing checks** for publication-pending research, general AI, synthetic demo,
voice shims/unsupported browsers, persistence, official links and mobile layout.
No real microphone, speaker hardware or live Groq response was tested.

## Architecture audit and hardening

The new service previously selected IDs and returned exact source quotations only.
It now supports bounded natural-language composition without trusting model prose
as legal evidence. All production modules and interfaces remain unchanged.

- `PublicIndex` still verifies exact manifest bytes, the independently pinned
  external signed decision, trusted signer public key, source decisions, delivered
  inventory and source hashes. Preview or private indexes cannot serve this path.
- `EvidenceGate` still uses the existing V2 `ReadOnlyReview` catalogue, original
  source/processed/QA bindings, decision attestations and independently retained
  latest checkpoint. There is no alternate approval format or writer.
- Every delivered passage must match one approved full English notification
  paragraph, physical page, normalized lines and full same-page context. Existing
  hard exclusions remain active. Acts, Hindi, tables/forms and ambiguous joins
  remain outside this initial integration.
- Authorization is rechecked before retrieval, immediately before dispatch to a
  provider, and after inference. Source or receipt changes during collection or
  inference prevent an answer. An altered private processed record during search
  is rejected before any provider request.
- Historical scope/currentness rules and all required-instrument coverage remain
  server-controlled. One result from a comparison cannot stand in for both sources.
- Existing API authentication, size/history limits, rate/concurrency limits,
  deadlines, operational redaction and safe errors are reused. No browser token
  or new privileged endpoint was introduced.

The default public app still does not import `backend.research`. This integration
needs the private read-only review catalogue and remains **local-only**. Public-safe
export of legal-evidence approval bindings requires separate design/review; the
existing publication receipt alone is not a passage approval.

## Bounded grounded answer composition

`GroundedComposer` reuses the existing Groq provider class, settings, transport,
error types and operational telemetry. It makes **one** selection-plus-composition
request, not a selection call followed by a second generation call. It uses an
at-most-eight-second timeout, no retries, 1,024 completion tokens and a 32-KiB
response limit. No live provider call was made.

The model receives only already-authorized canonical paragraphs, bounded untrusted
history and a finite set of allowed explanatory paragraphs. It chooses wording
and order and returns strict JSON containing source IDs and explanation text.

**This is restricted natural-language composition, not arbitrary legal paraphrase.**
The allowed grammar describes the source instrument, recorded publication date
and physical page. If the paragraph contains the literal word `except`, both
allowed wordings explicitly preserve that qualifier and direct the reader to the
full quotation. No absence-of-exceptions inference is made for other paragraphs.

The server checks complete explanation strings against canonical source-bound
alternatives. A similarity score, second LLM or keyword overlap is not used as a
truth verifier. Unsupported factual additions, altered negation, invented legal
validity, unknown/repeated IDs, missing comparison evidence, extra fields, tool
calls and model-created citation records are rejected. This restrictiveness is
intentional; broader substantive explanations remain out of scope.

Accepted output separates:

1. **Model-composed explanation (restricted source-bound wording; not a quotation).**
2. **Exact original quotations**, recreated from fresh canonical citations.
3. A server statement that present legal effect, later changes and personal
   applicability remain unknown.

The response retains `ARCHIVAL_UNVERIFIED`, `legal_currentness: unknown` and the
existing API schema. Its legacy provider generation-mode value remains
`extractive_model_selection`; the answer explicitly labels the additional bounded
composition. No current-law or whole-document verification badge is introduced.
Missing provider configuration retains honest deterministic extraction. Existing
injected selection-only adapters remain extractive for compatibility.

## Synthetic HTTP demonstrations

All following outcomes were exercised against the actual FastAPI route using
isolated, explicitly synthetic PDFs/text and the existing software-only review
fixtures. The local request/response record is ignored:
`backend/data/qa/stage8c/synthetic-request-response.json`.

| Case | HTTP | Observed result |
| --- | --- | --- |
| Authorized historical request | 200 | Bounded explanation, exact quotation, canonical citation, currentness unknown |
| Complete BNS/BNSS comparison | 200 | Both distinct synthetic paragraphs and qualifiers preserved |
| Incomplete comparison/top-k | 200 | `INSUFFICIENT_EVIDENCE`; no citations or provider dispatch |
| Explicit current-law question | 200 | `insufficient_current_evidence`; no citations or provider dispatch |
| Source revoked in newly pinned software receipt | 503 | Delivered subset rejected; no provider dispatch |
| Invalid publication signature | 503 | Publication gate denies access |
| Missing passage authorization | 503 | Publication permission alone cannot enable research |
| Instructions inside source text | 200 | Treated as quoted untrusted data; not executed or copied into explanation |
| Unsupported generated claim | 200 | Rejected output; insufficient evidence and no citations |
| Provider timeout | 504 | Safe timeout error; no fabricated answer |
| Malformed provider output | 200 | Rejected output; no citations |
| Missing research bearer token in production test | 401 | Provider not called |

All **12 demonstration cases passed**. No authorization header is stored in the
request/response record. All test identities, dates, documents and decisions are
software fixtures, not findings of a real reviewer. Existing tests instantiate
ephemeral software signing keys in memory to exercise signatures. **No actual
reviewer credential, production signing key or persistent private key was created,
replaced or configured.** No real review or publication approval was generated.

## Frontend and public-runtime verification

The existing frontend renders the response without application changes: explanation
and quotation labels appear as text, while the source panel displays canonical
metadata, physical page/lines, original text/context, hashes and official-link
syntax. It does not render arbitrary model HTML or new source cards.

The new Chrome harness refuses non-loopback URLs and an API without the explicit
synthetic fixture marker. It verified composed-versus-quoted text, actual canonical
citation details, both comparison qualifiers, current-law abstention with no source
card, 320px layout and zero bearer exposure. It did not follow a fixture source URL.

The regular public frontend still shows publication pending. Research controls
were not exposed to public users, and no frontend app component/layout was changed.
The controlled scope is narrower than the existing general archival starter
buttons; use the explicit historical queries below. Unsupported starters abstain.

An isolated **47-file public runtime export plus one inventory record** was built
using the existing packaging function and byte-checked. It includes no controlled
research module, test server, offline evaluation code, original PDF, processed
record, approval ledger, corpus, index, private archive or signing material.
With only exported files available, health returned **200**, readiness returned
**503 / publication_pending**, and authenticated research returned **503** with
zero passages. No private review/research, PDF or ML modules were imported.
Local package verification: `backend/data/qa/stage8c/public-package-verification.json`.
The archive was not published or deployed.

## Preservation and authorization status

All **179 protected hashes** and the wider **488-file historical baseline** match.
All six original PDFs, six processed records and **404 physical pages** remain
intact. Both real audit chains pass at sequence zero, with zero submissions,
review events, approvals and allowlist entries. Stage 7A documentation and the
other pre-existing Stage 8A/8B files remain byte-identical.

No returned independent findings, valid externally signed publication decision,
independent current receipt hash/trusted signer material or separate real passage
approvals were supplied or located in the previously inspected locations. This is
not proof that no artifacts exist elsewhere. Rights, Hindi/bilingual accuracy,
currentness/later instruments and qualified independent review remain unresolved.
No current legal validity is asserted.

## Exact Stage 8C changes

- Modified: `backend/research/controlled.py` — bounded composer integration,
  pre-dispatch authorization recheck and strict checkpoint type validation.
- Added: `backend/research/composition.py` — local provider and exact grounding validator.
- Added: `backend/tests/test_stage8c_composition.py` — grounding/security/HTTP tests.
- Added: `backend/tests/controlled_research_e2e_server.py` — explicit synthetic-only factory.
- Added: `frontend/tests/controlled-research-browser.mjs` — guarded local Chrome test.
- Added: `docs/stage8c-end-to-end-verification.md` — this report.

Ignored QA output contains the pre-change hashes, JUnit report, synthetic matrix,
public-only export and browser results. None is a real legal approval. Existing
Stage 7A and Stage 8A/8B untracked files remain uncommitted. No index changes,
commits, pushes, cloud settings, deployments or required production variables.

## Local manual acceptance

From the repository root, use three PowerShell terminals. This test server uses
only temporary synthetic data and a mandatory mock transport; it does not use a
real Groq key. The flag is **test-only**, not a production configuration.

```powershell
# Terminal 1: explicitly synthetic controlled backend
$env:BCAI_STAGE8C_SYNTHETIC_E2E = 'true'
.\.venv\Scripts\python.exe -B -m uvicorn backend.tests.controlled_research_e2e_server:create_synthetic_app --factory --host 127.0.0.1 --port 8059 --workers 1 --no-access-log --no-proxy-headers
```

```powershell
# Terminal 2: existing frontend, local proxy only
$env:KANOON_BACKEND_PORT = '8059'
Remove-Item Env:VITE_API_BASE_URL -ErrorAction SilentlyContinue
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5259 --strictPort
```

```powershell
# Terminal 3: existing Chrome required, no downloaded browser
node frontend/tests/controlled-research-browser.mjs
```

Open **http://127.0.0.1:5259/**; health is **http://127.0.0.1:8059/api/health**.
The synthetic fixture enables only controlled research and deterministic demo;
general AI is deliberately disabled there to preclude accidental real inference.

1. Type `Quote original BNS commencement notification paragraph`. Check the
   explanation label, separate full quotation, synthetic title, date and page/lines.
2. Type `Compare original BNS and BNSS commencement notification paragraphs`.
   Inspect both distinct qualifiers and source cards; no unconditional commencement
   inference should appear.
3. Ask `Is BNS section 106(2) in force today?`. Expect insufficient current evidence
   and no citation card. Ask about unsupported topics; expect abstention.
4. Inspect exact text/context and hashes in the source panel. Do not treat the
   deliberately fictitious software-fixture URLs or signature as an official source.
5. Check keyboard operation, read-aloud and responsive layout. Hardware voice and
   native microphone permissions remain manual, separate from browser shims.
6. Run the negative tests below rather than altering actual source or approval files.
   Stop the task-owned test servers with Ctrl+C afterward. Interrupted processes
   may leave clearly labeled temporary software fixtures; nothing is published.

```powershell
$stage8cTemp = Join-Path $env:TEMP ('bcai-stage8c-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -B -m pytest backend/tests/test_stage8c_composition.py backend/tests/test_controlled_research.py -v -p no:cacheprovider --basetemp $stage8cTemp
.\.venv\Scripts\python.exe -B -m backend.review verify
.\.venv\Scripts\python.exe -B -m backend.publication verify
```

## Pilot blockers and decision

A real-source pilot needs authentic qualified reviewer findings for exact passages
and context, resolved reuse rights for the intended distribution, legitimate
separate evidence approvals and a retained checkpoint, an externally signed
source-specific publication decision, independent latest pins/trusted public key,
and verified delivery of only that authorized subset. Existing V2 real review
interfaces remain read-only; this work does not invent an approval writer.

Current-law research additionally needs an evidence-backed temporal coverage
review; original notification text alone cannot establish today's applicability.
Public hosting additionally needs a separately reviewed public-safe evidence
approval binding/export path and explicit release authorization. The private
read-only catalogue must not be copied into production as a shortcut.

**Ready for local synthetic manual acceptance. Not ready for a real-source pilot,
public RAG activation, commit, push or deployment approval.**
