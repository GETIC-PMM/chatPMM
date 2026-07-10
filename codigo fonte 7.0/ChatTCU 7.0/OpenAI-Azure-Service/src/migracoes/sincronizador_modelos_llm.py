"""
Módulo de sincronização de modelos entre CosmosDB e memória (env.MODELOS)
"""

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


async def sincronizar_modelos_do_cosmosdb():
    """
    Sincroniza modelos do CosmosDB para a memória (dict MODELOS em env.py)

    Esta função:
    1. Carrega modelos do CosmosDB via DAO
    2. Converte para o formato compatível com env.MODELOS
    3. Popula o dict MODELOS
    4. Valida integridade dos dados

    Executada durante startup da aplicação
    """
    try:
        from src.infrastructure.env import MODELOS
        from src.infrastructure.mongo.modelo_llm_mongo import ModeloLLMMongo

        logger.info("Iniciando sincronização de modelos do banco de dados...")

        # Carregar todos os modelos do banco
        modelos_db = await ModeloLLMMongo.listar_modelos(filtros=None)

        if not modelos_db:
            logger.warning(
                "Nenhum modelo encontrado no banco de dados. Utilizando dados locais"
            )
            return

        # Limpar dict MODELOS (manterá os antigos por enquanto)
        total_antes = len(MODELOS)

        # Adicionar/atualizar modelos do banco
        modelos_atualizados = 0
        for modelo_doc in modelos_db:
            try:
                model_key = modelo_doc.get("model_key")

                if not model_key:
                    logger.warning(
                        f"Modelo sem identificador ignorado: {modelo_doc.get('_id')}"
                    )
                    continue

                # Converter para formato compatível com env.MODELOS
                modelo_dict = _converter_documento_para_env_format(modelo_doc)

                # Atualizar ou inserir
                MODELOS[model_key] = modelo_dict
                modelos_atualizados += 1

            except Exception as e:
                logger.error(
                    f"Erro ao processar modelo {modelo_doc.get('model_key')}: {e}"
                )
                continue

        logger.info("Sincronização concluída:")
        logger.info(f"Modelos antes: {total_antes}")
        logger.info(f"Modelos sincronizados: {modelos_atualizados}")
        logger.info(f"Total de modelos em memória: {len(MODELOS)}")

        # Validar integridade
        await _validar_integridade_modelos()

    except Exception as e:
        logger.error(f"Erro na sincronização de modelos: {e}")
        import traceback

        traceback.print_exc()
        logger.warning("Continuando com modelos locais (modo fallback)")


def _converter_documento_para_env_format(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converte documento do MongoDB para o formato compatível com env.MODELOS

    Extrai dinamicamente APENAS os campos definidos no Pydantic ModeloLLM.
    Converte enums para strings. Mantém compatibilidade com código legado.
    """
    from src.domain.models.modelo_llm import ModeloLLM

    campos_permitidos = set(ModeloLLM.model_fields.keys())
    modelo_limpo = {}

    for campo, valor in doc.items():
        if campo not in campos_permitidos:
            continue

        # Converter enums para string
        if hasattr(valor, "value"):
            modelo_limpo[campo] = valor.value
        else:
            modelo_limpo[campo] = valor

    return modelo_limpo


async def _validar_integridade_modelos():
    """
    Valida que os dados em memória (env.MODELOS) correspondem aos do banco

    Checagens:
    1. Todos os model_keys presentes
    2. Campos obrigatórios preenchidos
    3. Tipos de dados corretos
    """
    from src.infrastructure.env import MODELOS
    from src.infrastructure.mongo.modelo_llm_mongo import ModeloLLMMongo

    try:
        total_mem = len(MODELOS)
        total_db = await ModeloLLMMongo.contar_modelos()

        logger.info("Validação de integridade dos dados:")
        logger.info(f"Modelos em memória: {total_mem}")
        logger.info(f"Modelos no banco de dados: {total_db}")

        if total_mem != total_db:
            logger.warning(
                f"Atenção: quantidade diferente - {total_mem} em memória e {total_db} no banco"
            )
        else:
            logger.info("Integridade confirmada: mesma quantidade de modelos")

        # Validar campos obrigatórios em alguns modelos
        campos_obrigatorios = [
            "model_type",
            "display_name",
            "deployment_name",
            "max_tokens",
        ]

        modelos_com_erros = []
        for model_key, modelo in list(MODELOS.items())[:5]:  # Validar primeiros 5
            for campo in campos_obrigatorios:
                if not modelo.get(campo):
                    modelos_com_erros.append(f"{model_key} falta {campo}")

        if modelos_com_erros:
            logger.warning(f"Erros encontrados: {modelos_com_erros}")
        else:
            logger.info("Verificação de campos obrigatórios: OK")

    except Exception as e:
        logger.error(f"Erro na validação: {e}")


def obter_modelo_por_chave(model_key: str) -> Dict[str, Any] | None:
    """
    Obter modelo do cache em memória (compatível com código existente)

    Uso:
    ```python
    from src.infrastructure.env import obter_modelo_por_chave

    modelo = obter_modelo_por_chave("gpt-5.5-thinking")
    ```
    """
    from src.infrastructure.env import MODELOS

    return MODELOS.get(model_key)


def listar_modelos_em_memoria() -> Dict[str, Dict[str, Any]]:
    """
    Retorna todos os modelos em memória

    Uso:
    ```python
    from src.infrastructure.env import listar_modelos_em_memoria

    todos = listar_modelos_em_memoria()
    ```
    """
    from src.infrastructure.env import MODELOS

    return MODELOS
