"""Explicit SYNTHETIC Stage 8C loopback fixture. Never a deployment entry point."""
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import tempfile

import httpx
from pytest import MonkeyPatch

from backend.chat.api import create_app
from backend.chat.general import GeneralService
from backend.chat.provider import Settings
from backend.research.composition import GroundedComposer
from backend.research.controlled import ControlledResearchService, EvidenceGate
from backend.tests.controlled_research_fixtures import build


def create_synthetic_app():
    if os.getenv('BCAI_STAGE8C_SYNTHETIC_E2E') != 'true':
        raise RuntimeError('Explicit BCAI_STAGE8C_SYNTHETIC_E2E=true is required; test only')
    patch = MonkeyPatch()
    patch.setenv('KANOON_ENV','local')
    patch.setenv('CORPUS_KIND','public')
    patch.setenv('RETRIEVAL_MODE','bm25')
    patch.setenv('KANOON_ALLOWED_ORIGINS','')
    patch.setenv('DEMO_ENABLED','true')
    patch.setenv('DEMO_PROVIDER','deterministic')
    patch.setenv('AI_ASSISTANT_ENABLED','false')
    temporary = tempfile.TemporaryDirectory(prefix='bcai-stage8c-SYNTHETIC-')
    try:
        root, checkpoint, index, _, _ = build(Path(temporary.name),patch)
        def mock_groq(request):
            payload = json.loads(json.loads(request.content)['messages'][1]['content'])
            draft = dict(source_ids=list(payload['allowed_explanations']), explanations=[
                dict(source_id=k,text=options[0]) for k,options in payload['allowed_explanations'].items()])
            return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':json.dumps(draft)}}]})
        settings = Settings('SYNTHETIC_SOFTWARE_ONLY_NOT_A_KEY','SYNTHETIC-model')
        class SyntheticService(ControlledResearchService):
            def status(self):
                data = super().status()
                data['research_message'] = 'SYNTHETIC SOFTWARE TEST ONLY - NOT LAW. ' + data['research_message']
                return data
        service = SyntheticService(index,EvidenceGate(root,checkpoint),settings,
            composer=GroundedComposer(settings,httpx.MockTransport(mock_groq)))
        app = create_app(service,general_service=GeneralService(Settings()))
        original_lifespan = app.router.lifespan_context
        @asynccontextmanager
        async def lifespan(application):
            try:
                async with original_lifespan(application): yield
            finally:
                patch.undo()
                temporary.cleanup()
        app.router.lifespan_context = lifespan
        @app.middleware('http')
        async def marker(request,call_next):
            response = await call_next(request)
            response.headers['X-BCAI-SYNTHETIC-STAGE8C'] = 'true'
            return response
        return app
    except Exception:
        patch.undo()
        temporary.cleanup()
        raise
