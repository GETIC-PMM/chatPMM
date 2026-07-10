from unittest import mock

import pytest
from src.config import env

import src.scripts.agp_conecta_indice_completo as script


@pytest.fixture
def span_falso():
    span = mock.MagicMock()
    span.__enter__ = mock.MagicMock(return_value=span)
    span.__exit__ = mock.MagicMock(return_value=None)
    return span


def test_main_fluxo_feliz(monkeypatch, span_falso):
    chattcu_object_id = "objeto_id_falso"
    chattcu_client_secret = "segredo_falso"
    chattcu_base_url = "https://base-falsa.exemplo"
    ambiente = mock.MagicMock()
    search_credential = mock.MagicMock()
    index_client = mock.MagicMock()
    tempo_inicio = 12345.0

    inicializar_script_falso = mock.MagicMock(
        return_value=(
            chattcu_object_id,
            chattcu_client_secret,
            chattcu_base_url,
            ambiente,
            search_credential,
            index_client,
            span_falso,
            tempo_inicio,
        )
    )
    autenticar_falso = mock.MagicMock(return_value="token_falso")
    upload_file_falso = mock.MagicMock(return_value={"resultado": "ok"})
    tempo_execucao_falso = mock.MagicMock()

    monkeypatch.setattr(script, "inicializar_script", inicializar_script_falso)
    monkeypatch.setattr(script.agp, "autenticar", autenticar_falso)
    monkeypatch.setattr(script.agp, "upload_file", upload_file_falso)
    monkeypatch.setattr(script.utils, "tempo_execucao", tempo_execucao_falso)

    monkeypatch.setattr(script.os.path, "exists", lambda _caminho: True)

    script.main()

    inicializar_script_falso.assert_called_once_with(script.LOGGER_NAME, "main_agp")
    autenticar_falso.assert_called_once_with(chattcu_object_id, chattcu_client_secret)

    args, kwargs = upload_file_falso.call_args
    assert args[0] == chattcu_base_url
    assert isinstance(args[1], list)
    assert len(args[1]) == 1
    assert args[2] == "AGP_CONECTA"
    assert args[3] == "token_falso"
    assert kwargs["tempo_leitura_segundos"] == env.REQUEST_TEMPO_LEITURA_PADRAO_SEGUNDOS

    span_falso.add_event.assert_called_once()
    tempo_execucao_falso.assert_called_once_with(tempo_inicio, script.LOGGER_NAME)


def test_main_arquivo_pdf_ausente(monkeypatch, span_falso):
    monkeypatch.setattr(
        script,
        "inicializar_script",
        lambda *_: (
            "objeto_id_falso",
            "segredo_falso",
            "https://base-falsa.exemplo",
            mock.MagicMock(),
            mock.MagicMock(),
            mock.MagicMock(),
            span_falso,
            12345.0,
        ),
    )

    autenticar_falso = mock.MagicMock(return_value="token_falso")
    upload_file_falso = mock.MagicMock()

    monkeypatch.setattr(script.agp, "autenticar", autenticar_falso)
    monkeypatch.setattr(script.agp, "upload_file", upload_file_falso)

    monkeypatch.setattr(script.os.path, "exists", lambda _caminho: False)

    with pytest.raises(FileNotFoundError) as erro:
        script.main()

    assert "Arquivo não encontrado" in str(erro.value)
    upload_file_falso.assert_not_called()


def test_main_propagacao_erro_no_upload(monkeypatch, span_falso):
    monkeypatch.setattr(
        script,
        "inicializar_script",
        lambda *_: (
            "objeto_id_falso",
            "segredo_falso",
            "https://base-falsa.exemplo",
            mock.MagicMock(),
            mock.MagicMock(),
            mock.MagicMock(),
            span_falso,
            12345.0,
        ),
    )

    monkeypatch.setattr(script.os.path, "exists", lambda _caminho: True)
    monkeypatch.setattr(script.agp, "autenticar", lambda *_: "token_falso")

    def upload_file_que_falha(*_args, **_kwargs):
        raise RuntimeError("falha simulada no upload")

    monkeypatch.setattr(script.agp, "upload_file", upload_file_que_falha)

    tempo_execucao_falso = mock.MagicMock()
    monkeypatch.setattr(script.utils, "tempo_execucao", tempo_execucao_falso)

    with pytest.raises(RuntimeError) as erro:
        script.main()

    assert "falha simulada" in str(erro.value)
    tempo_execucao_falso.assert_not_called()


def test_execucao_como_principal(monkeypatch, span_falso):
    import importlib
    import runpy
    import sys

    sys.modules.pop("src.scripts.agp_conecta_indice_completo", None)

    indice_modulo = importlib.import_module("src.core.indice")
    monkeypatch.setattr(
        indice_modulo,
        "inicializar_script",
        lambda *_: (
            "objeto_id_falso",
            "segredo_falso",
            "https://base-falsa.exemplo",
            mock.MagicMock(),
            mock.MagicMock(),
            mock.MagicMock(),
            span_falso,
            12345.0,
        ),
    )

    agp_modulo = importlib.import_module("src.core.agp.agp")
    monkeypatch.setattr(agp_modulo, "autenticar", lambda *_: "token_falso")
    monkeypatch.setattr(agp_modulo, "upload_file", lambda *_args, **_kwargs: {"resultado": "ok"})

    utils_modulo = importlib.import_module("src.services.utils")
    monkeypatch.setattr(utils_modulo, "tempo_execucao", lambda *_: None)

    monkeypatch.setattr("os.path.exists", lambda _caminho: True)

    runpy.run_module("src.scripts.agp_conecta_indice_completo", run_name="__main__")
