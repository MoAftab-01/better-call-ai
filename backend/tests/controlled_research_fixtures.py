"""SYNTHETIC ONLY. Isolated temporary approvals, never a real reviewer action."""
import json
from pathlib import Path

from backend.app.ingestion.pipeline import canonical_json
from backend.publication.bindings import Catalog, ReadOnlyReview, QA, SPEC, POLICY
from backend.public_corpus.models import Corpus, canonical, sha
from backend.public_corpus.runtime import PublicIndex
from backend.review.models import Decision, Event
from backend.review.service import QA as OLD_QA, preview, model_hash
from backend.tests.chat_fixtures import workspace
from backend.tests.public_corpus_fixtures import fixture, sign_synthetic, test_key as synthetic_key


def build(root, monkeypatch, *, approved=True, poison=False):
    """Reuses existing synthetic sources and ephemeral SOFTWARE signing fixtures.

    Official URLs below test schema syntax only. No network/authenticity claim.
    """
    root = workspace(Path(root) / 'SYNTHETIC-NOT-LAW', poison=poison)
    qa = json.loads((root / OLD_QA).read_bytes())
    urls = ['250353', '250354', '250352']  # Deliberately fictitious fixture URLs.
    for n, item in enumerate(qa['documents']):
        p = root / item['processed_path']
        record = json.loads(p.read_bytes())
        record['metadata'].update(source_url=f'https://egazette.gov.in/WriteReadData/2024/{urls[n]}.pdf',
            publication_date='2000-01-01')
        p.write_bytes(canonical_json(record))
        item['processed_sha256'] = sha(p.read_bytes())
        item['metadata_for_citations']['source_url'] = record['metadata']['source_url']
        item['metadata_for_citations']['original_identifiers']['version'] = 'SYNTHETIC original fixture - NOT LAW'
    (root / QA).parent.mkdir(parents=True)
    (root / QA).write_bytes(canonical_json(qa))
    (root / SPEC).write_bytes(canonical_json(dict(catalog=dict(policy_version=POLICY,
        input_pins={QA: sha((root / QA).read_bytes())}))))
    catalog = Catalog(root)
    review = ReadOnlyReview(catalog)
    candidates = []
    for item in qa['documents']:
        info = item['notification_exception_check']; loc = info['location']
        c = preview(catalog, item['document_id'], [(1, loc['start_line'], loc['end_line'])],
            [(1, 1, loc['end_line'])], 'SYNTHETIC complete practice context - NOT LAW')
        candidates.append(c)
        if approved:
            for state, day in [('pending', 1), ('approved', 2)]:
                request = Decision.model_validate(dict(decision=state,
                    reviewer_id='SYNTHETIC SOFTWARE TEST ACTOR - NOT HUMAN REVIEW',
                    decision_time=f'2000-01-{day:02d}T00:00:00Z',
                    rationale='SYNTHETIC software state test only, not legal evidence approval.',
                    evidence=[dict(kind='rendered_pdf_page', file_path=c.raw_path, sha256=c.raw_sha256,
                        physical_pages=[1], note='SYNTHETIC test evidence, no actual human comparison'),
                        dict(kind='qa_report', file_path=QA, sha256=c.qa_sha256,
                        physical_pages=[1], note='SYNTHETIC QA test only')],
                    attestations=dict(visual_comparison_performed=True, boundaries_and_attribution_verified=True,
                        qualifiers_and_exceptions_preserved=True, archival_scope_only=True)))
                # Existing V2 is read-only. Construct isolated SOFTWARE test events,
                # exactly as test_evidence_migration does; never add a real writer.
                prior, _ = review.replay()
                event = Event(sequence=len(prior)+1, previous_sha256=prior[-1].event_sha256 if prior else '0'*64,
                    candidate_id=c.candidate_id, candidate=c if state == 'pending' else None,
                    review=request, event_sha256='0'*64)
                event = event.model_copy(update={'event_sha256': model_hash(event, {'event_sha256'})})
                review.store.path.mkdir(parents=True, exist_ok=True)
                path = review.store.path/f'{event.sequence:08}_{event.event_sha256}.json'
                with path.open('xb') as f: f.write(canonical_json(event.model_dump(mode='json')))
                path.chmod(0o444)
    events, _ = review.replay()
    checkpoint = (len(events), events[-1].event_sha256 if events else '0' * 64)
    # Existing fixture owns ephemeral test keys; no reviewer key is generated.
    seed, _, _, _ = fixture(root / 'SYNTHETIC-signing-fixture')
    pub = root / 'SYNTHETIC-delivered'; pub.mkdir()
    (pub / 'NOTICE.md').write_text('SYNTHETIC SOFTWARE ONLY - NOT LAW. Not real publication authorization.', encoding='utf-8')
    sources = []
    for c in candidates:
        item, doc = catalog.document(c.document_id); s = c.spans[0]
        identifier = 'doc_' + c.raw_sha256; page_id = identifier + ':page:000001'
        page = doc.pages[0]
        source = dict(document_id=identifier, title=c.source_metadata.official_title,
            instrument=c.original_identifiers['notification_number'], kind='notification',
            source_url=c.source_metadata.source_url, raw_sha256=c.raw_sha256,
            issuing_authority=c.source_metadata.issuing_authority, publication_date='2000-01-01',
            physical_pages=1, edition=c.original_identifiers['version'],
            commentary='SYNTHETIC SOFTWARE COMMENTARY - NOT LAW. No real legal source or human approval is represented. ' * 2,
            provenance='official_gazette_identity_checked_at_preparation', legal_currentness='unknown')
        text = '\n'.join(page.text.split('\n')[s.start_line-1:s.end_line])
        passage = dict(document_id=identifier, page_id=page_id, start_line=s.start_line, end_line=s.end_line,
            text=text, text_sha256=sha(text.encode()), printed_number_unverified=None,
            attribution='document_only', evidence_status='ARCHIVAL_UNVERIFIED')
        passage['passage_id'] = 'public_' + sha(canonical(passage))
        data = Corpus.model_validate(dict(schema_version=1, sources=[source],
            pages=[dict(document_id=identifier, page_id=page_id, physical_page=1, text=page.text,
                text_sha256=sha(page.text.encode()), qa_flags=[], automatic_checks_passed=True)],
            passages=[passage], legal_currentness='unknown',
            review_approval='none; publication permission is not legal evidence approval'))
        name = 'source_' + c.raw_sha256 + '.json'
        (pub / name).write_bytes(canonical(data.model_dump(mode='json')))
        sources.append(dict(document_id=identifier, raw_sha256=c.raw_sha256, filename=name, passage_count=1))
    manifest = json.loads((seed / 'manifest.json').read_bytes())
    names = ['NOTICE.md', *[s['filename'] for s in sources]]
    manifest.update(files={n:dict(sha256=sha((pub/n).read_bytes()), bytes=(pub/n).stat().st_size) for n in names},
        sources=sources, source_count=3, passage_count=3)
    (pub/'manifest.json').write_bytes(canonical(manifest)); pin=sha((pub/'manifest.json').read_bytes())
    receipt = json.loads((seed.parent/(seed.name+'-synthetic-publication-decision.json')).read_bytes())
    receipt.update(manifest_sha256=pin, sources=[dict(document_id=s['document_id'], raw_sha256=s['raw_sha256'],
        artifact_sha256=manifest['files'][s['filename']]['sha256'], decision='include',
        rationale='SYNTHETIC software publication test only, NOT real approval') for s in sources])
    receipt = sign_synthetic(seed, receipt)
    decision = root/'SYNTHETIC-receipt.json'; decision.write_bytes(canonical(receipt))
    monkeypatch.setenv('PUBLIC_CORPUS_SIGNER_PUBLIC_KEY', synthetic_key(seed).public_key().public_bytes_raw().hex())
    index = PublicIndex(pub, pin, decision, sha(decision.read_bytes()))
    assert index.valid()
    return root, checkpoint, index, candidates, seed
