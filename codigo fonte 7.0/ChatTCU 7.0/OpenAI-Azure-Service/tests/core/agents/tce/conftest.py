from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def manipulador_sse_falso():
    manipulador = MagicMock()
    manipulador.send_start_step = AsyncMock()
    manipulador.send_chunk = AsyncMock()
    manipulador.send_metadata_as_done = AsyncMock()
    manipulador.send_end_step = AsyncMock()
    manipulador.send_stop_stream = AsyncMock()
    manipulador.send_business_error = AsyncMock()
    manipulador.send_event = AsyncMock()
    manipulador.send_founded_step = AsyncMock()
    manipulador.send_chatcontent_processing = AsyncMock()
    return manipulador


@pytest.fixture
def manipulador_llm_falso(manipulador_sse_falso):
    manipulador = MagicMock()
    manipulador.llm = MagicMock()
    manipulador.get_sse_handle.return_value = manipulador_sse_falso
    manipulador.call_llm_response = AsyncMock()
    return manipulador


@pytest.fixture
def requisicao_voto_falsa():
    return SimpleNamespace(
        prompt_usuario="12345678901",
        stream=True,
        tipo_geracao="TCE",
        thread_id_checkpoint="th",
        prompt_sistema="ps",
    )


@pytest.fixture
def token_falso():
    return SimpleNamespace(login="usuario.teste")


@pytest.fixture
def documento_instrucao_falso():
    return SimpleNamespace(
        numero_documento=1,
        numero_ordem_peca=1,
        tipo_documento="Instrução",
        tipo_documento_equivalente=SimpleNamespace(name="INSTRUCAO"),
        assunto="Assunto",
        conteudo_peca="Conteúdo",
    )


@pytest.fixture
def documento_parecer_falso():
    return SimpleNamespace(
        numero_documento=2,
        numero_ordem_peca=2,
        tipo_documento="Parecer do Ministério Público",
        tipo_documento_equivalente=SimpleNamespace(name="PARECER"),
        assunto="Assunto",
        conteudo_peca="Parecer",
    )


@pytest.fixture
def estado_base_tce(requisicao_voto_falsa, token_falso):
    return {
        "vote_request": requisicao_voto_falsa,
        "token": token_falso,
        "app_origem": "app",
        "client_app_header": "hdr",
        "messages": [],
        "errors": [],
    }


@pytest.fixture
def manipulador_sse_basico():
    class ManipuladorSSE:
        def __init__(self):
            self.eventos = []

        async def send_start_step(self, *args, **kwargs):
            self.eventos.append(("start", args, kwargs))

        async def send_event(self, *args, **kwargs):
            self.eventos.append(("event", args, kwargs))

    return ManipuladorSSE()


@pytest.fixture
def fabrica_requisicao_voto():
    def _construir(tipo_geracao="TCE", prompt_usuario="00000000001"):
        voto = SimpleNamespace()
        voto.tipo_geracao = tipo_geracao
        voto.prompt_usuario = prompt_usuario
        voto.thread_id_checkpoint = "thread-1"
        voto.parametro_modelo_llm = "o1"
        voto.stream = False
        voto.model_dump = lambda exclude_none=False: {}
        return voto

    return _construir


@pytest.fixture
def cores_sem_efeito(monkeypatch):
    class CoresFalsas:
        BOLD = ""
        OKBLUE = ""
        OKGREEN = ""
        OKPINK = ""
        WARNING = ""
        FAIL = ""
        ORANGE = ""
        ENDC = ""
        UNDERLINE = ""

        @staticmethod
        def print_bold_green(msg):
            return None

        @staticmethod
        def print_bold_red(msg):
            return None

        @staticmethod
        def print_bold_blue(msg):
            return None

        @staticmethod
        def print_color(color, msg):
            return None

        @staticmethod
        def string_with_color(color, msg):
            return msg

        @staticmethod
        def print_bold_color(color, msg):
            return None

        @staticmethod
        def string_with_bold_color(color, msg):
            return msg

        @staticmethod
        def string_bold_blue(msg):
            return msg

        @staticmethod
        def string_bold_green(msg):
            return msg

        @staticmethod
        def string_bold_red(msg):
            return msg

        @staticmethod
        def print_bold_orange(msg):
            return None

        @staticmethod
        def string_bold_orange(msg):
            return msg

        @staticmethod
        def print_bold_pink(msg):
            return None

        @staticmethod
        def string_bold_pink(msg):
            return msg

    monkeypatch.setattr(
        "src.infrastructure.realtimeaudio.util_realtime.Bcolors", CoresFalsas
    )
    return CoresFalsas


@pytest.fixture
def fabrica_peca():
    class PecaTeste:
        def __init__(
            self,
            numero_ordem_peca=1,
            tipo_documento="Instrução",
            data_hora_juntada=None,
            numero_ordem=1,
        ):
            self.numero_ordem_peca = numero_ordem_peca
            self.tipo_documento = tipo_documento
            import datetime

            self.data_hora_juntada = data_hora_juntada or datetime.datetime.now()
            self.numero_ordem_peca = numero_ordem_peca
            self.numero_ordem = numero_ordem

        def model_dump(self, exclude_none=False):
            return {
                "codigo": getattr(self, "codigo", self.numero_ordem_peca),
                "tipo_documento": self.tipo_documento,
                "numero_ordem_peca": self.numero_ordem_peca,
                "assunto": getattr(self, "assunto", ""),
                "conteudo_peca": getattr(self, "conteudo_peca", ""),
                "data_hora_juntada": getattr(self, "data_hora_juntada", None),
                "quantidade_paginas": getattr(self, "quantidade_paginas", 0),
                "codigo_confidencialidade": getattr(
                    self, "codigo_confidencialidade", 0
                ),
                "confidencialidade": getattr(self, "confidencialidade", ""),
                "link_documento": getattr(self, "link_documento", ""),
            }

        def dict(self, *a, **k):
            return self.model_dump()

    def _construir(**kwargs):
        return PecaTeste(**kwargs)

    return _construir


@pytest.fixture
def voto_elastic_falso():
    class VotoElasticFalso:
        def __init__(self):
            self.mensagens = []
            self.messages = self.mensagens

        async def add_message_to_chat(self, *args, **kwargs):
            self.mensagens.append((args, kwargs))
            return "msg-id"

        async def create_vote_chat(self, *args, **kwargs):
            return ("chat-id", "title")

    return VotoElasticFalso()


@pytest.fixture
def fabrica_estado(fabrica_requisicao_voto, fabrica_peca):
    def _construir(**sobrescritas):
        estado = {}
        estado["vote_request"] = fabrica_requisicao_voto()
        estado["token"] = SimpleNamespace(login="MOCKED_LOGIN")
        estado["messages"] = []
        estado["chat_id"] = None
        estado["pecas_selected"] = [fabrica_peca()]
        estado["app_origem"] = None
        estado["client_app_header"] = None
        estado.update(sobrescritas)
        return estado

    return _construir
