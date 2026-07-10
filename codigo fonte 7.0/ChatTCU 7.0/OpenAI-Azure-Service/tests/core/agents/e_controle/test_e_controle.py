import asyncio
from types import SimpleNamespace

import pytest

from src.core.agents.e_controle.e_controle import EControleAgent, EControleConfig
from src.domain.schemas import ChatGptInput


class DummySSE:
    def __init__(self):
        self.events = []

    async def send_start_step(self, message, node_name):
        self.events.append(("start", node_name, message))

    async def send_event(self, message):
        # armazena o objeto (pode ser ChunkResponseDTO ou similar)
        self.events.append(("event", getattr(message, "node_name", None), message))

    async def send_stop_stream(self):
        self.events.append(("stop", None, None))


class DummyLLM:
    def __init__(self, response=None):
        self._response = response

    async def ainvoke(self, messages):
        return self._response


class DummyDoc:
    def __init__(self, source, acao_controle, content):
        self.metadata = {"source": source, "acao_controle": acao_controle}
        self.page_content = content


class DummyRetriever:
    def __init__(
        self,
        system_message=None,
        usr_roles=None,
        login=None,
        llm=None,
        prompt_usuario=None,
        acao_controle=None,
        top_k=None,
    ):
        self.system_message = system_message
        self._prompt = prompt_usuario

    async def aget_relevant_documents(self, query):
        # retorna dois documentos dummy
        return [
            DummyDoc("file1.pdf", "881", "Conteudo A"),
            DummyDoc("file2.pdf", "881", "Conteudo B"),
        ]


def make_token():
    return SimpleNamespace(siga_roles=["role1"], login="tester")


def make_agent():
    # agente mínimo com atributos usados pelo EControleAgent
    return SimpleNamespace(
        msg_sistema="SISTEMA E-CONTROLE",
        arquivos_busca="E-Controle",
        parametro_tipo_busca=None,
        parametro_nome_indice_busca=None,
    )


@pytest.mark.asyncio
async def test_init_parses_json_prompt_and_cleans_prompt():
    # agora o acao_controle deve vir em metadados
    chat_input = ChatGptInput(
        stream=True,
        prompt_usuario="Qual?",
        metadados={"acao_controle": "881", "top_k": 10},
    )
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    # usa EControleConfig por compatibilidade com novo construtor
    config = EControleConfig(
        chat_id="cid1",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)

    assert e._acao_controle == "881"
    assert e._top_k == 10
    assert chat_input.prompt_usuario == "Qual?"


@pytest.mark.asyncio
async def test_initialize_retriever_raises_when_missing():
    chat_input = ChatGptInput(stream=True, prompt_usuario="pergunta simples")
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    config = EControleConfig(
        chat_id="cid2",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)

    with pytest.raises(ValueError):
        await e._initialize_retriever(None)


@pytest.mark.asyncio
async def test_initialize_retriever_creates_retriever(monkeypatch):
    chat_input = ChatGptInput(stream=True, prompt_usuario="pergunta")
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    # monkeypatch EControleRetriever para nossa DummyRetriever
    monkeypatch.setattr(
        "src.core.agents.e_controle.e_controle.EControleRetriever", DummyRetriever
    )

    config = EControleConfig(
        chat_id="cid3",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)
    e.llm = DummyLLM()

    await e._initialize_retriever("881", top_k=7)

    assert isinstance(e.retriever, DummyRetriever)


@pytest.mark.asyncio
async def test_build_context_from_documents_and_empty():
    chat_input = ChatGptInput(stream=True, prompt_usuario="p")
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    config = EControleConfig(
        chat_id="cid4",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)

    empty_context = await e._build_context_from_documents([])
    assert "Nenhum documento relevante" in empty_context

    docs = [DummyDoc("src1", "881", "A1"), DummyDoc("src2", "881", "B2")]
    context = await e._build_context_from_documents(docs)
    assert (
        "Documento 1" in context
        and "Fonte: src1" in context
        and "Ação de Controle: 881" in context
    )


@pytest.mark.asyncio
async def test_generate_response_handles_ai_message_and_str():
    # testa _generate_response com resposta plain string e com objeto contendo .content
    chat_input = ChatGptInput(stream=True, prompt_usuario="p")
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    config = EControleConfig(
        chat_id="cid5",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)

    # caso: LLM retorna string
    e.llm = DummyLLM(response="plain text")
    out = await e._generate_response(context="ctx", query="q")
    assert isinstance(out, str)
    assert "plain text" in out

    # caso: LLM retorna objeto com atributo content
    class FakeAIMessage:
        def __init__(self, content):
            self.content = content

    e.llm = DummyLLM(response=FakeAIMessage("ok"))
    out2 = await e._generate_response(context="ctx", query="q")
    assert isinstance(out2, str)
    assert "ok" in out2


@pytest.mark.asyncio
async def test_handle_command_operation_various_operations(monkeypatch):
    # testa se _handle_command_operation chama as funções corretas para cada operação
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    async def fake_resumo(**kwargs):
        return {"resumo": "r"}

    async def fake_tipo(**kwargs):
        return {"tipo_documento": "t"}

    async def fake_descricao(**kwargs):
        return {"descricao": "d"}

    async def fake_todas(**kwargs):
        return {"todas": "all"}

    monkeypatch.setattr(
        "src.core.agents.e_controle.e_controle.gerar_resumo_por_id", fake_resumo
    )
    monkeypatch.setattr(
        "src.core.agents.e_controle.e_controle.classificar_tipo_por_id", fake_tipo
    )
    monkeypatch.setattr(
        "src.core.agents.e_controle.e_controle.gerar_descricao_por_id", fake_descricao
    )
    monkeypatch.setattr(
        "src.core.agents.e_controle.e_controle.gerar_todas_informacoes_por_id",
        fake_todas,
    )

    # testa cada operação
    for operacao, esperado in [
        ("resumo", {"resumo": "r"}),
        ("tipo", {"tipo_documento": "t"}),
        ("descricao", {"descricao": "d"}),
        ("todas", {"todas": "all"}),
    ]:
        chat_input = ChatGptInput(
            stream=True,
            prompt_usuario="",
            metadados={"operacao": operacao, "doc_id": "881_1"},
        )
        config = EControleConfig(
            chat_id="cid-handle",
            chatinput=chat_input,
            agent=agent,
            app_origem="app",
            token=token,
            sse_handler=sse,
        )
        e = EControleAgent(config=config)
        result = await e._handle_command_operation()
        assert result == esperado


@pytest.mark.asyncio
async def test_executar_prompt_validation_error_sends_sse(monkeypatch):
    # prepare chatinput with no acao_controle anywhere
    chat_input = ChatGptInput(stream=True, prompt_usuario="p")
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    config = EControleConfig(
        chat_id="cid6",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)

    # Garante que inicialização do llm não falhe
    monkeypatch.setattr(e, "_initialize_llm", lambda: asyncio.sleep(0))

    with pytest.raises(ValueError):
        await e.executar_prompt()

    # verifica que SSE gravou evento de erro e stop
    kinds = [ev[0] for ev in sse.events]
    assert "start" in kinds
    assert "event" in kinds
    assert "stop" in kinds


@pytest.mark.asyncio
async def test_executar_prompt_command_flow(monkeypatch):
    # fluxo quando a operação é comando — deve enviar evento de comando e parar
    chat_input = ChatGptInput(
        stream=True,
        prompt_usuario="",
        metadados={"operacao": "resumo", "doc_id": "881_2"},
    )
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    async def fake_resumo(**kwargs):
        return {"resumo": "resposta comando"}

    monkeypatch.setattr(
        "src.core.agents.e_controle.e_controle.gerar_resumo_por_id", fake_resumo
    )

    config = EControleConfig(
        chat_id="cid-cmd",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)

    # Executa; não deve levantar exceção
    await e.executar_prompt()

    # verificar que evento de comando foi enviado e stream finalizado
    assert any(ev[1] == "e_controle_command" for ev in sse.events if ev[0] == "event")
    assert any(ev[0] == "stop" for ev in sse.events)


@pytest.mark.asyncio
async def test_executar_prompt_success_flow(monkeypatch):
    # passagem de parametros via metadados (acao_controle / top_k)
    chat_input = ChatGptInput(
        stream=True, prompt_usuario="Q?", metadados={"acao_controle": "881", "top_k": 2}
    )
    agent = make_agent()
    sse = DummySSE()
    token = make_token()

    # monkeypatch retriever, llm e geração de resposta
    async def fake_init_llm():
        # define llm dummy com conteúdo
        e.llm = DummyLLM(response=SimpleNamespace(content="resp"))

    async def fake_initialize_retriever(acao_controle, top_k=5):
        e.retriever = DummyRetriever()

    async def fake_generate_response(context, query):
        return "resposta gerada"

    config = EControleConfig(
        chat_id="cid7",
        chatinput=chat_input,
        agent=agent,
        app_origem="app",
        token=token,
        sse_handler=sse,
    )

    e = EControleAgent(config=config)

    monkeypatch.setattr(e, "_initialize_llm", fake_init_llm)
    monkeypatch.setattr(e, "_initialize_retriever", fake_initialize_retriever)
    monkeypatch.setattr(e, "_generate_response", fake_generate_response)

    # executa
    await e.executar_prompt()

    # validações SSE
    types = [ev[0] for ev in sse.events]
    assert "start" in types
    assert any(ev[1] == "e_controle_search" for ev in sse.events if ev[0] == "event")
    assert "stop" in types
