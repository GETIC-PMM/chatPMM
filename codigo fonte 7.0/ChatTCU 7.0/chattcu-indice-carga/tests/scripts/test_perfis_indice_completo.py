import json
import types
from pathlib import Path
from unittest import mock

import pytest
from azure.core.exceptions import HttpResponseError, ResourceNotFoundError

import src.scripts.perfis_indice_completo as script


@pytest.fixture
def schema_stub(monkeypatch):
    def _stub(*args, **kwargs):
        return {"args": args, "kwargs": kwargs}

    for name in [
        "SimpleField",
        "SearchableField",
        "SearchField",
        "SearchIndex",
        "SemanticConfiguration",
        "SemanticField",
        "SemanticPrioritizedFields",
        "SemanticSearch",
        "VectorSearch",
        "VectorSearchProfile",
        "HnswAlgorithmConfiguration",
        "CorsOptions",
    ]:
        monkeypatch.setattr(script, name, _stub, raising=False)


class _FakeIndexClient:
    def __init__(self, *args, **kwargs):
        self.deleted = []
        self.created = []
        self.get_calls = []

    def delete_index(self, name):
        self.deleted.append(name)

    def create_or_update_index(self, index):
        self.created.append(index)

    def get_index(self, name):
        self.get_calls.append(name)
        return {"name": name}


def test_utils_primitivos():
    assert script.sanitize_key("A B/C") == "A_B_C"
    assert script.sanitize_key("") == "UNKNOWN"

    assert script.pad_cod_recurso(2) == "002"
    assert script.pad_cod_recurso("-5", width=2) == "-05"
    assert script.pad_cod_recurso("abc") == "abc"

    data = {"a": "10", "b": "2.0", "c": None, "d": "SIM", "e": "talvez"}
    assert script._get_value(data, "a") == "10"
    assert script._get_value("nao-dict", "a", default=99) == 99
    assert script._get_str(data, "a") == "10"
    assert script._get_str(data, "c", default="x") == "x"
    assert script._get_int(data, "a") == 10
    assert script._get_int(data, "b") == 2
    assert script._get_int({"x": "nan"}, "x", default=7) == 7
    assert script._coerce_bool("SIM") is True
    assert script._coerce_bool("NAO") is False
    assert script._coerce_bool(1) is True
    assert script._coerce_bool("desconhecido", default=True) is True
    assert script._get_bool(data, "d") is True


def test_criar_texto_para_vetorizar():
    texto = script._criar_texto_para_vetorizar(
        {
            "perfil_nome": "Perfil X",
            "perfil_descricao": "Descricao",
            "funcao_computacional_descricao": "Gerir dados",
            "recurso_computacional_nome": "E-DOC",
            "recurso_computacional_sigla": "EDOC",
            "perfil_tipo_usuario": "Servidor",
        }
    )
    assert "Nome: Perfil X" in texto
    assert "Função: Gerir dados" in texto
    assert "Sistema: EDOC - E-DOC" in texto

    assert script._criar_texto_para_vetorizar({}) == ""


def test_normalizar_fontes():
    one = script._normalizar_fontes("data/edoc.json")
    many = script._normalizar_fontes([Path("a.json"), "b.json"])
    default = script._normalizar_fontes(None)
    assert len(one) == 1
    assert len(many) == 2
    assert len(default) >= 1


def test_carregar_fontes_perfis_cobre_formatos(tmp_path):
    f_list = tmp_path / "list.json"
    f_list.write_text(json.dumps([{"a": 1}, {"b": 2}, "ignora"]), encoding="utf-8")

    f_dict_docs = tmp_path / "dict_docs.json"
    f_dict_docs.write_text(json.dumps({"docs": [{"x": 1}, {"y": 2}]}), encoding="utf-8")

    f_dict_single = tmp_path / "dict_single.json"
    f_dict_single.write_text(json.dumps({"z": 3}), encoding="utf-8")

    f_invalid = tmp_path / "invalid.json"
    f_invalid.write_text("{invalid", encoding="utf-8")

    f_unknown = tmp_path / "unknown.json"
    f_unknown.write_text(json.dumps("texto"), encoding="utf-8")

    docs = script.carregar_fontes_perfis([f_list, f_dict_docs, f_dict_single, f_invalid, f_unknown, tmp_path / "missing.json"])
    assert any(d.get("a") == 1 for d in docs)
    assert any(d.get("x") == 1 for d in docs)
    assert any(d.get("z") == 3 for d in docs)


def test_transformar_para_perfis_recursos_agrega_funcoes_e_flags():
    docs = [
        {
            "funcaoComputacional": {
                "cod": 101,
                "descr": "Gerir dados documento",
                "textoUrl": "/f1",
                "perfis": [
                    {
                        "codRecursoComputacional": 2,
                        "seq": 7,
                        "nome": "Perfil A",
                        "descr": "Desc A",
                        "tiposUsuarioPodemReceberPerfil": ["Servidor", {"descricao": "Ministro"}],
                        "recursoComputacional": {"cod": 22, "sigla": "EDOC", "nome": "E-DOC"},
                    }
                ],
            },
            "nomeClasse": "Classe1",
            "htmlsReferenciandoBean": [{"caminho": "/a", "conteudoSemTags": "conteudo a"}],
        },
        {
            "funcaoComputacional": {
                "cod": 202,
                "descr": "Consultar documento",
                "textoUrl": "/f2",
                "perfis": [
                    {
                        "codRecursoComputacional": 2,
                        "seq": 7,
                        "nome": "Perfil A",
                        "tiposUsuarioPodemReceberPerfil": ["Procurador", "Estagiário"],
                        "recursoComputacional": {"cod": 22, "sigla": "EDOC", "nome": "E-DOC"},
                    }
                ],
            },
            "nomeClasse": "Classe2",
            "htmlsReferenciados": [{"caminho": "/b", "conteudoSemTags": "conteudo b"}],
        },
        "nao-dict",
        {"funcaoComputacional": []},
    ]

    out = script.transformar_para_perfis_recursos(docs)

    # Agora é 1 doc por associação recurso_seq_cod + função
    assert len(out) == 2

    descricoes = {item["funcao_computacional_descricao"] for item in out}
    assert "Gerir dados documento" in descricoes
    assert "Consultar documento" in descricoes

    for item in out:
        assert item["recurso_seq_cod"] == "R002S007"
        assert item["perfil_nome"] == "Perfil A"
        assert item["id"] == item["perfilRecursoId"]
        assert item["id"].startswith("R002S007_F")
        assert "sigaweb/concessao-propria/R002S007" in item["perfil_url_link_concessao"]
        assert isinstance(item["perfil_permite_servidor"], bool)
        assert isinstance(item["perfil_permite_ministro"], bool)
        assert isinstance(item["perfil_permite_procurador"], bool)
        assert isinstance(item["perfil_permite_estagiario"], bool)

    # Flags distribuídas entre as duas associações
    assert any(i["perfil_permite_servidor"] for i in out)
    assert any(i["perfil_permite_ministro"] for i in out)
    assert any(i["perfil_permite_procurador"] for i in out)
    assert any(i["perfil_permite_estagiario"] for i in out)


def test_criar_schema_perfis_unicos_recriar_false(schema_stub, monkeypatch):
    fake = _FakeIndexClient()
    monkeypatch.setattr(script, "VETOR", False, raising=False)
    monkeypatch.setattr(script, "SearchIndexClient", lambda *a, **k: fake)

    script.criar_schema_perfis_unicos(recriar=False)

    assert fake.get_calls == [script.INDEX_NAME]
    assert len(fake.created) == 1


def test_criar_schema_perfis_unicos_recriar_true_not_found(schema_stub, monkeypatch):
    class NotFoundDelete(_FakeIndexClient):
        def delete_index(self, name):
            raise ResourceNotFoundError("nao existe")

    fake = NotFoundDelete()
    monkeypatch.setattr(script, "VETOR", False, raising=False)
    monkeypatch.setattr(script, "SearchIndexClient", lambda *a, **k: fake)

    script.criar_schema_perfis_unicos(recriar=True)
    assert len(fake.created) == 1


def test_criar_schema_perfis_unicos_forbidden_levanta(schema_stub, monkeypatch):
    class ForbiddenCreate(_FakeIndexClient):
        def create_or_update_index(self, index):
            resp = mock.MagicMock()
            resp.status_code = 403
            raise HttpResponseError("Forbidden", response=resp)

    fake = ForbiddenCreate()
    monkeypatch.setattr(script, "VETOR", False, raising=False)
    monkeypatch.setattr(script, "SearchIndexClient", lambda *a, **k: fake)

    with pytest.raises(HttpResponseError):
        script.criar_schema_perfis_unicos(recriar=True)


def test_criar_schema_perfis_unicos_vetorial_caminho(schema_stub, monkeypatch):
    fake = _FakeIndexClient()
    monkeypatch.setattr(script, "VETOR", True, raising=False)
    monkeypatch.setattr(script, "SearchIndexClient", lambda *a, **k: fake)

    script.criar_schema_perfis_unicos(recriar=False)

    assert len(fake.created) == 1


def test_popular_perfis_recursos_sem_docs(monkeypatch):
    monkeypatch.setattr(script, "carregar_fontes_perfis", lambda fontes: [])
    assert script.popular_perfis_recursos(fontes=[]) is False


def test_popular_perfis_recursos_upload_misto(monkeypatch):
    docs = [{"recurso_seq_cod": "R001S001"}, {"recurso_seq_cod": "R001S002"}]
    monkeypatch.setattr(script, "VETOR", False, raising=False)
    monkeypatch.setattr(script, "carregar_fontes_perfis", lambda fontes: [{"x": 1}])
    monkeypatch.setattr(script, "transformar_para_perfis_recursos", lambda d: docs)

    class FakeSC:
        def __init__(self, *a, **k):
            pass

        def upload_documents(self, documents):
            r1 = types.SimpleNamespace(succeeded=True, key="R001S001", error_message="")
            r2 = types.SimpleNamespace(succeeded=False, key="R001S002", error_message="falha")
            return [r1, r2][: len(documents)]

    monkeypatch.setattr(script, "SearchClient", FakeSC)
    assert script.popular_perfis_recursos(fontes=[]) is True


def test_popular_perfis_recursos_vetor_com_erro(monkeypatch):
    docs = [{"recurso_seq_cod": "R001S001", "perfil_nome": "A"}, {"recurso_seq_cod": "R001S002", "perfil_nome": "B"}]
    monkeypatch.setattr(script, "VETOR", True, raising=False)
    monkeypatch.setattr(script, "tqdm", lambda seq, **kw: seq)
    monkeypatch.setattr(script, "carregar_fontes_perfis", lambda fontes: [{"x": 1}])
    monkeypatch.setattr(script, "transformar_para_perfis_recursos", lambda d: docs)

    class FakeEmb:
        def embed_query(self, text):
            if "B" in text:
                raise RuntimeError("erro embed")
            return [0.1, 0.2]

    script.embeddings_openai = FakeEmb()

    class FakeSC:
        def __init__(self, *a, **k):
            pass

        def upload_documents(self, documents):
            return [types.SimpleNamespace(succeeded=True, key=d["recurso_seq_cod"], error_message="") for d in documents]

    monkeypatch.setattr(script, "SearchClient", FakeSC)
    assert script.popular_perfis_recursos(fontes=[]) is True
    assert docs[0]["perfilVector"] == [0.1, 0.2]
    assert docs[1]["perfilVector"] == []


def test_executar_sistema_completo_corrigido_atualiza_cosmos(monkeypatch):
    chamadas = {}

    # evita chamada real ao Azure Search
    monkeypatch.setattr(script, "criar_schema_perfis_unicos", lambda *args, **kwargs: None)

    # mantém foco do teste no comportamento de atualização no Cosmos
    monkeypatch.setattr(
        script.cosmos_service,
        "acao_atualiza_cosmos",
        lambda **kw: chamadas.setdefault("cosmos", kw),
    )
    monkeypatch.setattr(
        script.cosmos_service,
        "acao_atualiza_few_shot_learning",
        lambda **kw: chamadas.setdefault("fsl", kw),
    )

    script.executar_sistema_completo_corrigido(recriar_indice=False, fontes=[])

    assert "cosmos" in chamadas
    assert "fsl" in chamadas
