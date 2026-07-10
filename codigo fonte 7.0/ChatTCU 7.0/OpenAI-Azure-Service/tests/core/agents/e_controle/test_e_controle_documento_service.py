import pytest

from src.core.agents.e_controle import e_controle_documento_service as svc


class DummyDoc:
    def __init__(self, id):
        self.id = id

    @classmethod
    def from_search_result(cls, res):
        return DummyDoc(res.get("id"))


@pytest.mark.asyncio
async def test_extrair_id_base_variantes():
    f = svc.EControleDocumentoService._extrair_id_base
    assert f("") == ("", None)
    assert f(None) == (None, None)
    assert f("  documento-0001  ") == ("documento", "0001")
    assert f("sem-sufixo-12") == ("sem-sufixo-12", None)
    assert f("nome-simples") == ("nome-simples", None)


@pytest.mark.asyncio
async def test_ensure_search_index_creates_if_missing(monkeypatch):
    created = {"called": False}

    class FakeCS:
        def __init__(self, index_name, chunk_size, usr_roles, login):
            pass

        async def verifica_existencia_indice(self):
            return False

        async def cria_indice(self):
            created["called"] = True

    monkeypatch.setattr(svc, "EControleCS", FakeCS)

    s = svc.EControleDocumentoService(index_name="idx")
    await s.ensure_search_index()
    assert created["called"] is True


@pytest.mark.asyncio
async def test_buscar_por_id_exact_and_base_flows(monkeypatch):
    # exact found
    class CS1:
        async def buscar_por_id(self, doc_id):
            return {"id": doc_id}

        async def buscar_por_id_base(self, id_base):
            return None

    monkeypatch.setattr(svc, "EControleCS", lambda **k: CS1())
    monkeypatch.setattr(svc, "TipoDocumentoEControle", DummyDoc)

    s = svc.EControleDocumentoService()
    doc = await s.buscar_por_id("doc-0001")
    assert isinstance(doc, DummyDoc)
    assert doc.id == "doc-0001"

    # exact raises -> fallback to base found
    class CS2:
        async def buscar_por_id(self, doc_id):
            raise ValueError("not found")

        async def buscar_por_id_base(self, id_base):
            return {"id": f"{id_base}-0002"}

    monkeypatch.setattr(svc, "EControleCS", lambda **k: CS2())
    res = await s.buscar_por_id("doc-0003")
    assert isinstance(res, DummyDoc)
    assert res.id.endswith("-0002")

    # none found
    class CS3:
        async def buscar_por_id(self, doc_id):
            return None

        async def buscar_por_id_base(self, id_base):
            return None

    monkeypatch.setattr(svc, "EControleCS", lambda **k: CS3())
    res2 = await s.buscar_por_id("nao-existe")
    assert res2 is None


@pytest.mark.asyncio
async def test_buscar_por_acao_controle_dedup_and_error(monkeypatch):
    # prepare results with duplicated base ids
    results = [
        {"id": "docA-0001"},
        {"id": "docA-0002"},
        {"id": "outro-0001"},
    ]

    class CS:
        async def buscar_por_acao_controle(self, acao_controle):
            return results

    monkeypatch.setattr(svc, "EControleCS", lambda **k: CS())

    class TipoDoc:
        def __init__(self, id):
            self.id = id

        @classmethod
        def from_search_result(cls, res):
            return TipoDoc(res.get("id"))

    monkeypatch.setattr(svc, "TipoDocumentoEControle", TipoDoc)

    s = svc.EControleDocumentoService()
    docs = await s.buscar_por_acao_controle("acaoX")
    ids = [d.id for d in docs]
    assert "docA-0001" in ids and "outro-0001" in ids
    assert len(ids) == 2

    # exception path
    class CSErr:
        async def buscar_por_acao_controle(self, acao_controle):
            raise RuntimeError("boom")

    monkeypatch.setattr(svc, "EControleCS", lambda **k: CSErr())
    with pytest.raises(RuntimeError):
        await s.buscar_por_acao_controle("acaoX")
