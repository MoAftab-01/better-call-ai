"""Opt-in LOCAL notification inspection, never imported by the public factory.

Publication permission and retained V2 evidence approvals are separate gates.
Private review inputs stay local. No writer, signing, delivery or approval action.
"""
from datetime import datetime, timezone
from pathlib import Path
import re
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from backend.chat.models import ChatResponse, ProviderStatus
from backend.chat.provider import ProviderError
from backend.chat.service import ChatService
from backend.discovery.passages import profile_boundary
from backend.publication.bindings import Catalog, ReadOnlyReview
from backend.public_corpus.models import PublicationDecision
from backend.public_corpus.runtime import PublicIndex, parse, read
from backend.retrieval.evidence import NOTICES, NOTICE_QUERY
from backend.retrieval.intent import historical_task, plan, temporal_class
from backend.review.models import Candidate
from backend.review.service import span_text, validate_candidate
from .composition import GroundedComposer, validate_draft

LIMITATIONS = [
    'Local, narrowly scoped archival notification inspection; not current legal advice.',
    'Publication permission and passage approval are checked separately. Neither establishes currentness.',
    'Only exact original English operative paragraphs are supported; no Hindi, Acts, tables or inferred cross-page associations.',
    'Existing citation labels remain ARCHIVAL_UNVERIFIED; no current-law or whole-document verification is asserted.',
]


class EvidenceGate:
    """Revalidate existing read-only V2 decisions, not an exported new approval format.

    checkpoint MUST be the independently retained latest (sequence, event hash).
    These private catalogue inputs deliberately cannot enter the public package.
    """
    def __init__(self, root, checkpoint):
        if (not isinstance(checkpoint, tuple) or len(checkpoint) != 2
                or type(checkpoint[0]) is not int or checkpoint[0] < 0
                or type(checkpoint[1]) is not str or not re.fullmatch('[0-9a-f]{64}', checkpoint[1])):
            raise ValueError('Explicit independently retained V2 checkpoint required')
        self.root, self.checkpoint = Path(root), checkpoint

    def validate(self, index):
        if not isinstance(index, PublicIndex) or index.preview or not index.valid():
            raise ValueError('Serving publication authorization required')
        # Existing signed format has no expiry field. Never invent an expiry policy.
        decision = PublicationDecision.model_validate(parse(read(index.decision_file, 32768)))
        if decision.approved_at > datetime.now(timezone.utc):
            raise ValueError('Future publication decision')
        catalog = Catalog(self.root)
        allowed = ReadOnlyReview(catalog).allowlist(self.checkpoint)
        if not allowed['entries'] or allowed['blocked']:
            raise ValueError('Explicit current passage approvals required')
        candidates = []
        for entry in allowed['entries']:
            c = Candidate.model_validate(entry['candidate'])
            if datetime.fromisoformat(entry['approval']['decision_time'].replace('Z', '+00:00')) > datetime.now(timezone.utc):
                raise ValueError('Future passage decision')
            item, doc = validate_candidate(catalog, c)
            boundary, _ = profile_boundary(item, doc)
            if (c.source_metadata.instrument_type != 'notification' or len(c.spans) != 1
                    or len(c.context_spans) != 1 or c.attribution.kind != 'document_only'):
                continue
            s, context = c.spans[0], c.context_spans[0]
            page = doc.pages[s.physical_page - 1]
            if (boundary != (s.physical_page, s.start_line, s.end_line)
                    or context.physical_page != s.physical_page or context.start_line != 1
                    or context.end_line != len(page.text.split('\n'))):
                continue
            candidates.append((c, doc, span_text(doc, s), span_text(doc, context)))
        bindings = {}
        for hit in index.passages:
            r, source, page = hit.record, hit.source, hit.page
            matches = []
            for c, doc, text, context in candidates:
                s = c.spans[0]
                original = c.original_identifiers
                if (source.kind == 'notification' and source.instrument in NOTICES
                        and source.instrument == original.get('notification_number')
                        and source.raw_sha256 == c.raw_sha256
                        and source.title == (original.get('official_title') or c.source_metadata.official_title)
                        and source.source_url == str(c.source_metadata.source_url)
                        and source.issuing_authority == c.source_metadata.issuing_authority
                        and source.publication_date == c.source_metadata.publication_date
                        and source.physical_pages == len(doc.pages)
                        and source.edition == str(original.get('version', 'original archival source; currentness unknown'))
                        and (page.physical_page, r.start_line, r.end_line, r.text_sha256)
                        == (s.physical_page, s.start_line, s.end_line, s.text_sha256)
                        and r.text == text and page.text == context
                        and page.text_sha256 == c.context_spans[0].text_sha256
                        and r.printed_number_unverified is None):
                    matches.append(c.candidate_id)
            if len(matches) != 1:
                raise ValueError('Delivered passage lacks one exact reviewed source/context binding')
            bindings[hit.identifier] = matches[0]
        if not bindings or len(bindings) != len(index.passages):
            raise ValueError('Empty or ambiguous delivered subset')
        return bindings


# Deliberately narrow source-inspection grammar, not a general legal reasoning rule.
# Unknown content words abstain, even if an archival document happens to match.
WORDS = set('quote show inspect find locate read compare original archived archival commencement notification notifications paragraph paragraphs operative english full complete text wording of for in the and with versus between both all three bns bnss bsa s o e date appointed day except exception exceptions entry first schedule section sub subsection provision 106 2 848 849 850 2023 2024 please what does did state say states says which was qualifier qualifiers'.split())


def scope(question, sources):
    dates = [dict(publication_date=str(s.publication_date)) for s in sources]
    temporal = temporal_class(question, dates)
    if temporal == 'current_or_later':
        return 'insufficient_current_evidence', set()
    if temporal != 'historical_text':
        return 'clarification_required', set()
    groups = plan(question)
    required = {g.topic for g in groups}
    if (not required or not required <= set(NOTICES.values()) or not historical_task(question)
            or not NOTICE_QUERY.search(question)):
        return 'clarification_required', set()
    if set(re.findall(r'[a-z]+|[0-9]+', question.lower())) - WORDS:
        return 'outside_reviewed_scope', set()
    return 'historical_notification_text', required


class ControlledResearchService(ChatService):
    """Explicit dependency injection only; default HTTP/public runtime is unchanged."""
    def __init__(self, index, evidence_gate, settings=None, provider=None, *, composer=None):
        if not isinstance(index, PublicIndex):
            raise ValueError('Only a delivered public subset is accepted, never a private index')
        if not isinstance(evidence_gate, EvidenceGate):
            raise ValueError('Existing V2 read-only evidence gate required')
        super().__init__(index, settings, provider)
        self.evidence_gate = evidence_gate
        self.composer = composer if composer is not None else (GroundedComposer(self.settings) if provider is None and self.settings.configured else None)

    def verified(self):
        try:
            return self.evidence_gate.validate(self.index)
        except (ValueError, OSError, KeyError, TypeError):
            raise ProviderError('corpus_not_approved', 503) from None

    def status(self):
        try:
            self.verified()
            available = True
        except ProviderError:
            available = False
        return dict(available=available,
            retrieval=dict(mode='bm25', passages=len(self.index.passages) if available else 0,
                corpus_kind='public', publication_approved=available, legal_currentness='unknown',
                evidence_status='ARCHIVAL_UNVERIFIED', detail='Local controlled notification inspection only.'),
            research_state='available' if available else 'publication_pending',
            research_message=('Local approved archival notification inspection; currentness unknown.' if available
                else 'Source publication and separate passage approval must both pass. Research is unavailable.'),
            provider_configured=self.settings.configured, answer_mode='Server quotations; bounded source-validated composition available locally',
            privacy='Local private review validation; only bounded authorized paragraphs and history reach Groq if configured.')

    async def answer(self, request):
        await run_in_threadpool(self.verified)
        identifier = request.conversation_id or uuid4()
        provider = ProviderStatus(model=self.settings.model or None, status='not_called', generation_mode='extractive')

        def insufficient(reason):
            return ChatResponse(answer=(f'Evidence insufficient ({reason}). This workflow can only inspect explicitly named '
                'original commencement notification paragraphs. It cannot establish current law or unsupported comparisons.'),
                conversation_id=identifier, evidence_status='INSUFFICIENT_EVIDENCE', citations=[],
                provider=provider, warnings=[*LIMITATIONS, reason])

        classification, required = scope(request.message, self.index.corpus.sources)
        if classification != 'historical_notification_text':
            return insufficient(classification)
        # Existing BM25 per named instrument avoids global top-k truncation while
        # never padding with unrelated documents. All are independently required.
        hits = []
        for topic in sorted(required):
            found = await run_in_threadpool(self.index.search,
                f'Quote original {topic.upper()} commencement notification paragraph',
                limit=5, source_ids=request.source_ids)
            matching = [h for h in found if NOTICES.get(h.source.instrument) == topic]
            if len(matching) != 1:
                return insufficient('incomplete_required_evidence')
            hits.extend(matching)
        if len(hits) > request.top_k:
            return insufficient('incomplete_required_evidence')
        canonical = await run_in_threadpool(self.citations, hits)
        before = [c.model_dump(mode='json') for c in canonical]
        # Do not send a source revoked/changed during candidate collection to a provider.
        await run_in_threadpool(self.verified)
        draft = None
        if self.settings.configured:
            if self.composer is not None:
                value = await self.composer.compose(request.message, request.history,
                    [c.model_copy(deep=True) for c in canonical])
                try:
                    draft = validate_draft(value, canonical)
                except (ValueError, KeyError, TypeError):
                    provider.status = 'rejected_output'
                    return insufficient('unsupported_composed_explanation')
                selected = draft.source_ids
            else:
                # Existing injected selection-only test/provider adapters remain extractive.
                selected = await self.provider.select(request.message, request.history,
                    [c.model_copy(deep=True) for c in canonical])
            known = {c.id for c in canonical}
            if (not isinstance(selected, list) or any(type(s) is not str or s not in known for s in selected)
                    or len(selected) != len(set(selected)) or len(selected) > 3):
                provider.status = 'rejected_output'
                return insufficient('invalid_provider_selection')
            provider.status = 'completed'
            provider.generation_mode = 'extractive_model_selection'
            # No partial comparison: provider cannot discard any required paragraph.
            if set(selected) != known:
                return insufficient('incomplete_provider_evidence')
        else:
            provider.status = 'not_configured'
        # Revalidate publication, review tail, all original bytes and citations after inference.
        await run_in_threadpool(self.verified)
        fresh = await run_in_threadpool(self.citations, hits)
        if [c.model_dump(mode='json') for c in fresh] != before:
            raise ProviderError('source_changed', 409)
        answer = 'Exact original notification text only; no current-law or applicability determination.\n\n'
        if draft is not None:
            # Explain separately. Revalidate against fresh canonical metadata, never model citations.
            try:
                draft = validate_draft(draft, fresh)
            except (ValueError, KeyError, TypeError):
                provider.status = 'rejected_output'
                return insufficient('unsupported_composed_explanation')
            answer += 'Model-composed explanation (restricted source-bound wording; not a quotation):\n'
            answer += '\n'.join(f'[{e.source_id}] {e.text}' for e in draft.explanations)
            answer += '\n\nExact original quotations:\n'
        answer += '\n\n'.join(f'[{c.id}] {c.instrument}, physical PDF page {c.pdf_page}:\n{c.quote}' for c in fresh)
        answer += '\n\nPresent legal effect, subsequent changes and personal applicability remain unknown.'
        return ChatResponse(answer=answer, conversation_id=identifier, citations=fresh,
            evidence_status='ARCHIVAL_UNVERIFIED', provider=provider, warnings=list(LIMITATIONS))
