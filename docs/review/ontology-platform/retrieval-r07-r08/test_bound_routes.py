"""Verify normal lifespan and role routing at the candidate SHA with controlled ports."""
import importlib
from unittest.mock import AsyncMock,MagicMock
import httpx
import pytest
from context_graph.api.tenants import _create_bound_child
from context_graph.settings import RetrievalProviderPolicy
from context_graph.tenancy import Principal
from context_graph.adapters.registry import open_stores
from tests.unit.test_runtime_tenant_binding import memory_settings
from tests.unit.test_tenant_catalog import bind, configuration

@pytest.mark.asyncio
async def test_bound_routes(monkeypatch):
    module=importlib.import_module('context_graph.api.app')
    cfg=configuration('tenant-a')
    binding=bind(settings=cfg)
    app=_create_bound_child(binding)
    encoder=AsyncMock()
    encoder.prepare.side_effect=PermissionError('uncached')
    construct=MagicMock(return_value=encoder)
    spy=AsyncMock()
    monkeypatch.setattr('context_graph.adapters.embedding.service.SentenceTransformerEmbedder',construct)
    monkeypatch.setattr('context_graph.adapters.llm.client.LLMExtractionClient',MagicMock(return_value=spy))
    async def local(settings,**kw):
        stores=await open_stores(memory_settings(),bundle=kw['bundle'])
        stores.tenant_read_check=AsyncMock()
        return stores
    monkeypatch.setattr(module,'open_stores',local)
    @app.middleware('http')
    async def principal(req,call):
        req.scope['engram.principal']=Principal('fixture',binding.tenant_id,frozenset({req.headers['role']}),'source')
        return await call(req)
    async with module.lifespan(app), httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://fixture') as api:
        assert construct.call_args.kwargs['local_files_only'] is True
        for role in ('admin','api'):
            for method,path,payload in [
                ('GET','/v1/context/s',None),
                ('GET','/v1/nodes/record/lineage',None),
                ('POST','/v1/query/subgraph',dict(query='invoice',session_id='s',agent_id='a',use_hyde=True)),
                ('POST','/v1/query/artifacts',dict(query='invoice')),
            ]:
                response=await api.request(method,path,json=payload,headers={'role':role})
                assert response.status_code==(403 if role=='admin' else 200),(path,response.text)
        assert encoder.prepare.await_count==1
        assert encoder.embed_text.call_count==spy.generate_text.call_count==0
