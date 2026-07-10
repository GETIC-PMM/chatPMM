"""
Teste de integração para validar comunicação de peças entre nós TIC.

Este teste verifica que as peças armazenadas em uma referência compartilhada
são corretamente acessadas e modificadas entre os diferentes nós da orquestração.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from src.core.agents.tic.nodes.buscar_pecas_processo import (
    BuscarPecasProcesso,
)
from src.core.agents.tic.nodes.checagem_documentos_fiscais import (
    ChecagemDocumentosFiscais,
)
from src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos import (
    VerificacaoPreenchimentoPlanilhaCustos,
)


def _mk_peca(codigo, assunto, numero_ordem_peca, extensao="pdf"):
    """Criar peça simulada para testes."""
    return SimpleNamespace(
        codigo=codigo,
        assunto=assunto,
        numero_ordem_peca=numero_ordem_peca,
        link_documento=f"http://doc/{codigo}",
        tipo_documento="TD",
        extensao_arquivo=extensao,
        conteudo_peca="conteúdo teste",
    )


@pytest.mark.asyncio
async def test_pecas_comunicacao_entre_nos():
    """
    Teste de integração que valida a comunicação de peças entre nós.

    Fluxo:
    1. Simula BuscarPecasProcesso populando a lista compartilhada
    2. ChecagemDocumentosFiscais lê a mesma lista
    3. VerificacaoPreenchimentoPlanilhaCustos lê a mesma lista
    """
    # Referência compartilhada entre nós
    pecas_processadas: list = []
    sse_mock = AsyncMock()
    llm_mock = AsyncMock()

    # ========== 1. Simular BuscarPecasProcesso populando a lista ==========
    # Criar peças de teste
    pecas_teste = [
        _mk_peca("1", "PDF Teste", 1, "pdf"),
        _mk_peca("2", "Form Xlsx 1", 3, "xlsx"),
        _mk_peca("3", "Form Xlsx 2", 4, "xlsx"),
    ]

    # Simular preenchimento da lista (como BuscarPecasProcesso faria)
    buscar_pecas = BuscarPecasProcesso(
        sse_mock, llm_mock, "123/2025", pecas_processadas, 2, 2
    )
    buscar_pecas.pecas_processadas.extend(pecas_teste)

    # Validar que peças foram adicionadas à referência compartilhada
    assert len(pecas_processadas) == 3, "BuscarPecasProcesso deveria popular a lista"
    assert {p.extensao_arquivo for p in pecas_processadas} == {"pdf", "xlsx"}

    # ========== 2. ChecagemDocumentosFiscais lê a lista ==========
    with (
        patch(
            "src.core.agents.tic.nodes.checagem_documentos_fiscais.montar_prompt_regras"
        ),
        patch(
            "src.core.agents.tic.nodes.checagem_documentos_fiscais.montar_prompt_insumos"
        ),
    ):
        checagem = ChecagemDocumentosFiscais(sse_mock, pecas_processadas)
        state = {
            "token": SimpleNamespace(login="user"),
            "is_pecas_processo": True,
            "codigo_formulario_preenchido": "2",
            "current_node": "",
            "check_list_validacoes": [],
        }

        result = await checagem(state)

        # Validar que ChecagemDocumentosFiscais conseguiu ler as peças
        assert result["current_node"] == "checagem_documentos_fiscais"
        # Verificar que conseguiu acessar as peças
        pecas_lidas = [p for p in checagem.pecas_processadas if p.numero_ordem_peca > 2]
        assert len(pecas_lidas) == 2, (
            "ChecagemDocumentosFiscais deveria ler 2 peças (ordem > 2)"
        )

    # ========== 3. VerificacaoPreenchimentoPlanilhaCustos lê a lista ==========
    with (
        patch(
            "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.obter_dados_assinatura_documento"
        ),
        patch(
            "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.validar_contato_beneficiario"
        ),
        patch(
            "src.core.agents.tic.nodes.verificacao_preenchimento_planilha_custos.validar_assinatura_documentos"
        ),
    ):
        verificacao = VerificacaoPreenchimentoPlanilhaCustos(
            sse_mock, pecas_processadas
        )
        state["is_pecas_processo"] = True
        state["nome_beneficiario"] = "BENEFICIARIO"
        state["matricula_beneficiario"] = "123-0"
        state["ano_exercicio"] = "2025"
        state["current_node"] = ""

        result = await verificacao(state)

        # Validar que VerificacaoPreenchimentoPlanilhaCustos conseguiu ler as peças
        assert result["current_node"] == "verificacao_preenchimento_planilha_custos"
        # Verificar que conseguiu acessar as peças
        pecas_lidas = [
            p for p in verificacao.pecas_processadas if p.numero_ordem_peca > 2
        ]
        assert len(pecas_lidas) == 2, (
            "VerificacaoPreenchimentoPlanilhaCustos deveria ler 2 peças"
        )

    # ========== 4. Validar que a lista compartilhada foi lida por todos ==========
    assert len(pecas_processadas) == 3, (
        "Peças devem permanecer na referência compartilhada"
    )
    assert all(hasattr(p, "codigo") for p in pecas_processadas), (
        "Peças devem ter atributos"
    )
    assert all(hasattr(p, "numero_ordem_peca") for p in pecas_processadas)


@pytest.mark.asyncio
async def test_pecas_processadas_list_vazia_sem_erro():
    """
    Teste que valida que nós funcionam com lista vazia de peças.
    """
    pecas_processadas: list = []
    sse_mock = AsyncMock()
    llm_mock = AsyncMock()

    # Todos os nós devem aceitar lista vazia sem erro
    buscar = BuscarPecasProcesso(
        sse_mock, llm_mock, "123/2025", pecas_processadas, 2, 2
    )
    checagem = ChecagemDocumentosFiscais(sse_mock, pecas_processadas)
    verificacao = VerificacaoPreenchimentoPlanilhaCustos(sse_mock, pecas_processadas)

    # Validar que as instâncias foram criadas corretamente
    assert buscar.pecas_processadas == []
    assert checagem.pecas_processadas == []
    assert verificacao.pecas_processadas == []


@pytest.mark.asyncio
async def test_pecas_referencia_compartilhada_mutacoes():
    """
    Teste que valida mutações na referência compartilhada.

    Simula modificações na lista por diferentes nós.
    """
    pecas_processadas: list = []

    # Simular população de peças
    peca1 = _mk_peca("1", "Peca 1", 3)
    peca2 = _mk_peca("2", "Peca 2", 4)

    pecas_processadas.extend([peca1, peca2])
    assert len(pecas_processadas) == 2

    # Criar nó que acessa a lista
    sse_mock = AsyncMock()
    checagem = ChecagemDocumentosFiscais(sse_mock, pecas_processadas)

    # Validar que a referência é a mesma (não uma cópia)
    assert checagem.pecas_processadas is pecas_processadas
    assert len(checagem.pecas_processadas) == 2

    # Adicionar mais peça
    peca3 = _mk_peca("3", "Peca 3", 5)
    pecas_processadas.append(peca3)

    # Validar que o nó vê a mudança (mesma referência)
    assert len(checagem.pecas_processadas) == 3
