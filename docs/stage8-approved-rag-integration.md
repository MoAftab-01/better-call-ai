# Stage 8A/8B: controlled archival research integration

**2026-11-30 — local engineering only. Real approved research: BLOCKED. Public RAG: NO-GO.**

## Approval audit

No returned reviewer findings or authentic approvals were found in the inspected
Stage 7A/7B directories or the repository's existing approval locations. Paths to
any findings held elsewhere have been requested; their absence from this search
is not proof that they do not exist elsewhere.

| Requirement | Observed state |
| --- | --- |
| Returned independent findings identifying exact sources/passages | Not supplied; inspected findings are preparation research only |
| Three notification decisions | Stage 7B `REVIEW-DECISIONS.json` remains a blank `UNREVIEWED` template |
| Evidence decisions and retained latest checkpoint | Both real ledgers have zero events, submissions and approvals; both allowlists empty |
| Rights for exact intended public use | Unresolved; original-source access and editorial notes are not publication clearance |
| Currentness and later instruments | Unknown; no comprehensive later-instrument review or current-law cut-off established |
| Externally signed publication decision | Not supplied in inspected locations |
| Independent signer key, latest receipt hash and manifest pin | Not configured in this verification process; cloud settings were neither inspected nor changed |

**Verified real approval scope: zero passages and zero documents.** A verbal update,
blank workbook, agent observation, migration record or software-test signature is
not a human approval. No actual reviewer identity, decision, receipt, signing
credential or publication authorization was created in this stage.

See [human handoff](stage7a-human-review-handoff.md),
[publication review](publication-review.md),
[receipt schema](publication-decision.schema.json),
[evidence migration](evidence-migration.md) and
[Stage 6F limitations](stage6f-release-readiness.md).

## Local implementation and boundaries

Five new files:

- `backend/research/__init__.py`
- `backend/research/controlled.py`
- `backend/tests/controlled_research_fixtures.py`
- `backend/tests/test_controlled_research.py`
- `docs/stage8-approved-rag-integration.md`

The pre-existing untracked `docs/stage7a-human-review-handoff.md` is preserved.
Private preservation records are under ignored `backend/data/qa/stage8-integration/`.
No existing application source, deployment inventory, evidence schema, signed
format, review writer or frontend file was changed.

`ControlledResearchService` is an **opt-in local dependency** for the existing
`create_app(service=...)` factory. The default application does not import or
activate it. It accepts only a serving `PublicIndex` and an `EvidenceGate` supplied
with an explicit repository root and independently retained V2 `(sequence, hash)`
checkpoint. Private `ArchivalIndex` objects and public preview indexes cannot pass.

The gates run before retrieval and again after model selection:

1. Reuse the existing public runtime's exact manifest pin, independently pinned
   signed decision, external trusted Ed25519 public key, complete source decisions,
   delivered-file inventory, source-shard hashes and live revocation checks.
2. Reuse `ReadOnlyReview(Catalog(root)).allowlist(checkpoint)`. No checkpoint is
   inferred from a supplied ledger. Missing approvals, a stale checkpoint, changed
   original PDFs/processed records/QA, invalid attestations or blocked entries deny
   access. A hash chain alone does not authenticate a person's qualifications;
   the operator must authenticate actual returned findings and retain trust pins.
3. Match **every delivered passage** unambiguously against a separately approved
   V2 notification candidate: raw hash, source URL, title, authority, publication
   date, edition, instrument, physical page, normalized line boundaries, exact
   text and full same-page context. Public document IDs bind raw hashes; private
   ingestion IDs are not assumed interchangeable. Public citations omit private
   paths, reviewer identity and private catalogue/processed hashes.
4. Require the original QA-anchored complete English operative paragraph and
   enclosing full-page context. Existing hard exclusions and review attestations
   remain mandatory. Acts, Hindi, tables/forms, ambiguous labels and cross-page
   associations are outside this initial integration's scope.

The existing receipt schema has **no expiry field**. This stage does not invent
one or claim a time-to-live guarantee. Unknown expiry fields fail schema validation;
future-dated decisions fail. Freshness depends on independently retaining and
supplying the actual latest receipt hash and evidence checkpoint. There is no
online revocation service or discovery of unseen newer decisions.

This gate needs the private read-only review catalogue to validate originals.
It is intentionally **not a deployable public evidence-approval export**. The
unchanged 47-file public runtime inventory excludes `backend/research/`, private
review code/data and offline evaluation modules. Do not add this local package or
its private dependencies to hosting to work around missing approvals.

## Sufficiency and grounded output

The integration reuses Stage 6 temporal intent classification and planning, then
applies a deliberately restrictive source-inspection grammar. Supported examples:

- `Quote original BNS commencement notification paragraph`
- `Inspect original BNSS notification full English operative paragraph`
- `Compare original BNS and BNSS commencement notification paragraphs`

Current/later-law questions return `insufficient_current_evidence`. Ambiguous
requests require clarification; unrecognized content words abstain rather than
being treated as supported legal concepts. This narrow rule is not a general
legal reasoner, has not received independent human validation and can falsely
abstain on legitimate paraphrases. It does not repair or improve the frozen
Stage 6 benchmark labels or results.

BM25 runs per explicitly required instrument, with the existing retrieval gates.
It never pads results to a document quota. Each required notification must yield
one exact approved paragraph; source filters, a small top-k or incomplete provider
selection cannot silently produce a partial comparison. No inference that later
amendments do not exist is permitted. BNS's provision exception and BNSS's First
Schedule entry exception remain separate complete paragraphs, not a combined rule.

Configured Groq receives bounded history and canonical paragraphs through the
existing untrusted-data/ID-selection protocol. **It selects IDs only.** The server
validates IDs, refuses malformed/partial selections, recreates canonical citations
and assembles exact quotations. Model prose, URLs and quotation edits are never
used as evidence. Without configuration, extraction is explicitly deterministic;
provider errors retain existing safe responses. No live or paid provider call
was made for this stage.

Responses retain the conservative `ARCHIVAL_UNVERIFIED` and `legal_currentness:
unknown` contract. Passing separate technical authorization does not become a
claim of current-law validity or whole-document verification. No open-ended legal
answer, verified provision attribution or case-specific advice is generated.

## Existing interface and access controls

The current research UI already handles availability, publication-pending status,
evidence insufficiency, source title/authority/date/link, exact quotation,
physical page/lines, hashes and archival warnings. No frontend change is needed
for this local contract; it must not display a current-law badge.

The existing API factory retains production bearer authentication, 16,000-byte
request limits, bounded input/history, 30 research requests/minute/process,
concurrency two, provider/API deadlines, no-store responses and operational log
redaction. No privileged token is put in browser code. General-information chat,
synthetic demo, voice, storage and reference navigation remain separate.

## Verification

Tests use explicitly
synthetic PDFs/text/actors and the existing ephemeral software signing fixture;
these are not reviewer signing credentials or real approvals. Returned real
source text was never served through the temporary browser server.

| Check | Actual result |
| --- | --- |
| Complete backend run | **803 passed, 2 failed**, 805 collected, 842.71 seconds |
| Two failing existing delivery cases | Both `PermissionError` at the managed sandbox boundary for ignored synthetic delivery directories; **2 passed** on an authorized write-enabled rerun in 0.61 seconds |
| New Stage 8 coverage | **62 cases**; 61 were included in the complete run. The delivery-composition case was added after collection and passed with seven related cases in a separate 8-case run |
| Warnings | One existing Starlette/HTTPX TestClient deprecation warning; no dependency changed |
| Public no-corpus smoke | Health **200**, readiness **503 / publication_pending**, zero passages, authenticated research **503** |

All **806 distinct current backend cases** have passing results across these runs.
There was **no single all-green 806-case full-suite invocation**; the original
permission failures are reported rather than suppressed. Tests were not weakened.

Initial focused run: **54 passed** in 127.55 seconds. Additional focused binding,
prompt-injection and delivery checks: **8 passed** in 25.15 seconds. The first
attempt used an unwritable Windows temporary path (16 passed, 38 setup errors);
it was rerun with a fresh user TEMP directory. This was a test-runner path issue,
not an application fix.

Frontend: lint and TypeScript passed; hosted production build passed using the
existing HTTPS Render API origin; **27 Node tests passed**. Existing headless
Chrome scripts completed **61 checks** (6 pending-publication, 10 demo/mock voice,
9 demo/unsupported speech, 24 assistant/mock voice, 12 assistant/unsupported
speech). They verified zero research POSTs and no bearer exposure. Hardware
microphone/speaker tests and actual Groq responses were not performed.

A five-request synthetic deterministic measurement, with both gates revalidated
and no live provider: **median 1,097.29 ms; maximum 1,137.18 ms**. This is a small
local diagnostic, not a production latency estimate, p95 or real-corpus benchmark.
Repeated private-source validation has a cost; no caching weakens revocation checks.

Preservation: **179/179 protected hashes**, all **six original PDFs and six
processed records**, and **404 physical pages** verified. The wider **488-file**
pre-change baseline, including Stage 7 handoffs and Git-tracked files, matches.
Both actual audit chains pass at sequence zero with empty allowlists.

## Safe local demonstration and manual checks

Run from the repository root in PowerShell; tests create only synthetic temporary
sources, decisions and test keys. They need no real approval or Groq credential:

```powershell
$stage8Temp = Join-Path $env:TEMP ('bcai-stage8-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -B -m pytest backend/tests/test_controlled_research.py -v -p no:cacheprovider --basetemp $stage8Temp
.\.venv\Scripts\python.exe -B -m backend.review verify
.\.venv\Scripts\python.exe -B -m backend.publication verify
.\.venv\Scripts\python.exe -B -m backend.review allowlist
.\.venv\Scripts\python.exe -B -m backend.publication allowlist
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
$env:VITE_API_BASE_URL = 'https://better-call-ai-api.onrender.com'
npm.cmd --prefix frontend run build:hosted
node --test frontend/tests/conversation-storage.test.mjs frontend/tests/provider-guard.test.mjs frontend/tests/hosted-env.test.mjs
```

Confirm the synthetic success test preserves exact quotation/context/metadata;
the comparison test requires both distinct exceptions; invalid/stale/revoked or
changed inputs deny access; provider selection cannot fabricate or drop evidence.
The delivery test uses the existing delivery routine in a temporary synthetic
workspace and confirms `published=false` and `approval_created=false`.

For real manual review, first supply paths to returned findings, then verify:

1. Reviewer qualifications, authentic identity and actual findings; exact raw,
   processed, page, line, passage and context bindings; conditions and corrections.
2. English operative-paragraph accuracy and each distinct exception against the
   original rendering. Hindi/bilingual gaps remain unresolved unless specifically
   reviewed; do not silently repair extraction.
3. Exact permitted reuse, distribution medium, source-specific terms and scope.
   Evidence review and public publication authorization are separate decisions.
4. Actual later instruments, amendments and currentness cutoff with direct
   evidence. An original appointed date is not proof of today's legal status.
5. Legitimate separate V2 passage approvals via an explicitly authorized workflow
   and independently retained latest checkpoint. **The current V2 interface is
   read-only; this stage does not introduce a real approval writer.**
6. Externally signed schema-v2 publication decision for the exact manifest and
   each source, independently supplied signer public key/latest receipt hash,
   authorized local delivery and revalidation of the delivered inventory.

Only after these exist may a separately reviewed local application inject
`ControlledResearchService(delivered_public_index, EvidenceGate(root, retained_checkpoint), ...)`
into the existing factory. Never point the default public app at private review
material. Public activation still needs a reviewed public-safe evidence-approval
binding/export design, package-isolation verification and separate deployment
approval. No new production environment variable is required by this local work.

## Release decision

**Local synthetic integration: implemented and tested, with the execution-environment caveat above.**
**Real approved source-backed research: BLOCKED. Public activation/deployment: NO-GO.**
No source publication, approval event, cloud operation, dependency installation,
Git staging, commit or push was performed.
