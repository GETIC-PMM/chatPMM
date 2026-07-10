import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.domain.schemas import FiltrosPrompt
from src.exceptions import BusinessException
from src.infrastructure.mongo.prompt_mongo import PromptMongo

logger = logging.getLogger(__name__)


class PromptService:
    def __init__(self):
        self.prompt_mongo = PromptMongo

    async def criar_prompt(
        self, dados_prompt: Dict[str, Any], autor_id: str, autor_nome: str
    ) -> Dict[str, Any]:
        """Cria um novo prompt"""
        try:
            # Gerar ID único
            prompt_id = str(uuid4())
            data_atual = datetime.now(timezone.utc).isoformat()

            # Preparar documento
            documento_prompt = {
                "id": prompt_id,
                "titulo": dados_prompt["titulo"],
                "descricao": dados_prompt["descricao"],
                "conteudo": dados_prompt["conteudo"],
                "publico": dados_prompt.get("publico", True),
                "categoria": dados_prompt.get("categoria", "Geral"),
                "tags": dados_prompt.get("tags", []),
                "autor_id": autor_id,
                "autor_nome": autor_nome,
                "data_criacao": data_atual,
                "data_atualizacao": data_atual,
                "contador_uso": 0,
                "ultima_utilizacao": None,
            }

            sucesso = await self.prompt_mongo.inserir_prompt(documento_prompt)

            if not sucesso:
                raise BusinessException("Erro ao criar prompt no banco de dados")

            return documento_prompt

        except Exception as e:
            logger.error(f"Erro ao criar prompt: {e}")
            if isinstance(e, BusinessException):
                raise
            raise BusinessException("Erro interno ao criar prompt")

    async def clonar_prompt(
        self, prompt_id: str, autor_id: str, autor_nome: str
    ) -> Optional[Dict[str, Any]]:
        """
        Clona um prompt existente.
        O novo prompt terá um novo ID, o título com um contador, o autor atualizado.
        """
        try:
            prompt_original = await self.buscar_prompt(prompt_id, autor_id)

            if not prompt_original:
                logger.warning(
                    f"Prompt {prompt_id} não encontrado ou sem permissão para clonar para o usuário {autor_id}"
                )
                return None

            titulo_base = prompt_original["titulo"]
            if "(cópia)" in titulo_base:
                titulo_base = titulo_base.replace(" (cópia)", "")

            contador = 1
            prompts_do_autor = await self.prompt_mongo.buscar_prompts_por_autor(
                autor_id
            )
            titulos_existentes = {p["titulo"] for p in prompts_do_autor}

            while f"{titulo_base} ({contador})" in titulos_existentes:
                contador += 1

            titulo_novo = f"{titulo_base} ({contador})"

            if len(titulo_novo) > 255:
                titulo_novo = f"{titulo_base[:250]} ({contador})"

            novo_prompt_data = {
                "titulo": titulo_novo,
                "descricao": prompt_original.get("descricao", ""),
                "conteudo": prompt_original["conteudo"],
                "publico": False,
                "categoria": prompt_original.get("categoria", "Geral"),
                "tags": prompt_original.get("tags", []),
            }

            novo_prompt = await self.criar_prompt(
                dados_prompt=novo_prompt_data,
                autor_id=autor_id,
                autor_nome=autor_nome,
            )

            if not novo_prompt:
                raise BusinessException("Erro ao clonar prompt no banco de dados")

            return novo_prompt

        except Exception as e:
            logger.error(f"Erro ao clonar prompt {prompt_id}: {e}")
            if isinstance(e, BusinessException):
                raise
            raise BusinessException("Erro interno ao clonar prompt")

    async def buscar_prompt(
        self, prompt_id: str, usuario_requisitante_id: str = None
    ) -> Optional[Dict[str, Any]]:
        """Busca um prompt por ID"""
        try:
            prompt = await self.prompt_mongo.buscar_prompt_por_id(prompt_id)

            if not prompt:
                return None

            if (
                usuario_requisitante_id
                and not prompt.get("publico", False)
                and prompt.get("autor_id") != usuario_requisitante_id
            ):
                logger.warning(
                    f"Usuário {usuario_requisitante_id} tentou acessar prompt privado {prompt_id}"
                )
                raise BusinessException(
                    "Você não tem permissão para acessar este prompt."
                )

            if usuario_requisitante_id:
                prompts_favoritos_ids = (
                    await self.prompt_mongo.buscar_prompts_favoritos_por_usuario(
                        usuario_requisitante_id
                    )
                )
                prompt["isFavorito"] = prompt["id"] in prompts_favoritos_ids
                logger.info(
                    f"Prompt {prompt_id} - isFavorito: {prompt['isFavorito']} para usuário {usuario_requisitante_id}"
                )
            else:
                prompt["isFavorito"] = False

            return prompt

        except BusinessException:
            raise
        except Exception as e:
            logger.error(f"Erro ao buscar prompt {prompt_id}: {e}")
            return None

    async def listar_prompts(
        self,
        filtros: FiltrosPrompt,
        usuario_requisitante_id: str = None,
    ) -> Dict[str, Any]:
        """Lista prompts com filtros e paginação"""
        try:
            filtros_mongo = {}

            logger.info(
                f"Listando prompts - Usuario: {usuario_requisitante_id}, Filtros: {filtros.dict()}"
            )

            # Texto de busca
            if filtros.texto_pesquisa:
                filtros_mongo["$or"] = [
                    {"titulo": {"$regex": filtros.texto_pesquisa, "$options": "i"}},
                    {"descricao": {"$regex": filtros.texto_pesquisa, "$options": "i"}},
                    {"conteudo": {"$regex": filtros.texto_pesquisa, "$options": "i"}},
                ]

            if filtros.categoria:
                filtros_mongo["categoria"] = filtros.categoria

            if filtros.tags:
                filtros_mongo["tags"] = {"$in": filtros.tags}

            if filtros.meus_prompts and usuario_requisitante_id:
                filtros_mongo["autor_id"] = usuario_requisitante_id
                logger.info(
                    f"Filtro: apenas prompts do usuário {usuario_requisitante_id}"
                )
            elif filtros.publico is not None:
                filtros_mongo["publico"] = filtros.publico
                logger.info(f"Filtro: publico = {filtros.publico}")
            else:
                if usuario_requisitante_id:
                    filtros_mongo["$or"] = [
                        {"publico": True},
                        {"autor_id": usuario_requisitante_id},
                    ]
                    logger.info(
                        f"Filtro: públicos + privados do usuário {usuario_requisitante_id}"
                    )
                else:
                    filtros_mongo["publico"] = True
                    logger.info("Filtro: apenas públicos (usuário não logado)")

            logger.info(f"Filtros MongoDB construídos: {filtros_mongo}")

            resultado = await self.prompt_mongo.listar_prompts(
                filtros=filtros_mongo,
                pagina=filtros.pagina,
                por_pagina=filtros.por_pagina,
                ordenar_por=filtros.ordenar_por,
                ordem=filtros.ordem,
                # NOVO PARÂMETRO
                usuario_id=usuario_requisitante_id,
            )

            prompts_com_favoritos = resultado["prompts"]

            if not usuario_requisitante_id:
                prompts_com_favoritos = [
                    {**prompt, "isFavorito": False} for prompt in resultado["prompts"]
                ]

            logger.info(f"Resultado da busca: {resultado['total']} prompts encontrados")
            return {
                "prompts": prompts_com_favoritos,
                "total": resultado["total"],
                "pagina": resultado["pagina"],
                "por_pagina": resultado["por_pagina"],
                "total_paginas": resultado["total_paginas"],
            }

        except Exception as e:
            logger.error(f"Erro ao listar prompts: {e}")
            import traceback

            traceback.print_exc()
            return {
                "prompts": [],
                "total": 0,
                "pagina": filtros.pagina,
                "por_pagina": filtros.por_pagina,
                "total_paginas": 0,
            }

    async def atualizar_prompt(
        self, prompt_id: str, atualizacoes: Dict[str, Any], usuario_requisitante_id: str
    ) -> Optional[Dict[str, Any]]:
        """Atualiza um prompt"""
        try:
            prompt_atual = await self.prompt_mongo.buscar_prompt_por_id(prompt_id)

            if not prompt_atual:
                logger.warning(f"Prompt {prompt_id} não encontrado para atualização")
                return None

            if prompt_atual.get("autor_id") != usuario_requisitante_id:
                logger.warning(
                    f"Usuário {usuario_requisitante_id} tentou editar prompt {prompt_id} de outro autor"
                )
                raise BusinessException("Apenas o autor pode editar o prompt")

            atualizacoes["data_atualizacao"] = datetime.now(timezone.utc).isoformat()

            logger.info(f"Atualizando prompt {prompt_id} com dados: {atualizacoes}")

            sucesso = await self.prompt_mongo.atualizar_prompt(prompt_id, atualizacoes)

            if not sucesso:
                logger.error(f"Falha ao atualizar prompt {prompt_id} no banco")
                return None

            return await self.prompt_mongo.buscar_prompt_por_id(prompt_id)

        except Exception as e:
            logger.error(f"Erro ao atualizar prompt {prompt_id}: {e}")
            if isinstance(e, BusinessException):
                raise
            return None

    async def excluir_prompt(
        self, prompt_id: str, usuario_requisitante_id: str
    ) -> bool:
        """Exclui um prompt"""
        try:
            logger.info(
                f"Tentando excluir prompt {prompt_id} pelo usuário {usuario_requisitante_id}"
            )

            prompt_atual = await self.prompt_mongo.buscar_prompt_por_id(prompt_id)

            if not prompt_atual:
                logger.warning(f"Prompt {prompt_id} não encontrado para exclusão")
                return False

            logger.info(
                f"Prompt encontrado - Autor: {prompt_atual.get('autor_id')}, Usuario: {usuario_requisitante_id}"
            )

            if prompt_atual.get("autor_id") != usuario_requisitante_id:
                logger.warning(
                    f"Usuário {usuario_requisitante_id} tentou excluir prompt {prompt_id} de outro autor"
                )
                raise BusinessException("Apenas o autor pode excluir o prompt")

            sucesso = await self.prompt_mongo.excluir_prompt(prompt_id)
            logger.info(f"Resultado da exclusão: {sucesso}")

            return sucesso

        except Exception as e:
            logger.error(f"Erro ao excluir prompt {prompt_id}: {e}")
            import traceback

            traceback.print_exc()
            if isinstance(e, BusinessException):
                raise
            return False

    async def registrar_uso_prompt(self, prompt_id: str, usuario_id: str) -> bool:
        """Registra o uso de um prompt"""
        try:
            prompt = await self.buscar_prompt(prompt_id, usuario_id)

            if not prompt:
                logger.warning(
                    f"Prompt {prompt_id} não encontrado ou sem acesso para uso"
                )
                return False

            return await self.prompt_mongo.incrementar_contador_uso(prompt_id)

        except Exception as e:
            logger.error(f"Erro ao registrar uso do prompt {prompt_id}: {e}")
            return False

    async def favoritar_prompt(self, prompt_id: str, usuario_id: str) -> bool:
        """Adiciona um prompt à lista de favoritos do usuário."""
        try:
            prompt_existente = await self.prompt_mongo.buscar_prompt_por_id(prompt_id)
            if not prompt_existente:
                logger.warning(f"Prompt {prompt_id} não encontrado")
                return False

            if (
                not prompt_existente.get("publico", False)
                and prompt_existente.get("autor_id") != usuario_id
            ):
                logger.warning(
                    f"Usuário {usuario_id} sem permissão para favoritar prompt privado {prompt_id}"
                )
                return False

            sucesso = await self.prompt_mongo.adicionar_favorito(prompt_id, usuario_id)

            if sucesso:
                logger.info(
                    f"Prompt {prompt_id} favoritado com sucesso pelo usuário {usuario_id}"
                )
            else:
                logger.warning(
                    f"Falha ao favoritar prompt {prompt_id} para o usuário {usuario_id}"
                )

            return sucesso

        except Exception as e:
            logger.error(
                f"Erro ao favoritar prompt {prompt_id} para o usuário {usuario_id}: {e}"
            )
            return False

    async def desfavoritar_prompt(self, prompt_id: str, usuario_id: str) -> bool:
        """Remove um prompt da lista de favoritos do usuário."""
        try:
            sucesso = await self.prompt_mongo.remover_favorito(prompt_id, usuario_id)

            if sucesso:
                logger.info(
                    f"Prompt {prompt_id} desfavoritado com sucesso pelo usuário {usuario_id}"
                )
            else:
                logger.warning(
                    f"Falha ao desfavoritar prompt {prompt_id} para o usuário {usuario_id}"
                )

            return sucesso

        except Exception as e:
            logger.error(
                f"Erro ao desfavoritar prompt {prompt_id} para o usuário {usuario_id}: {e}"
            )
            return False

    async def buscar_prompts_por_autor(self, autor_id: str) -> List[Dict[str, Any]]:
        """Busca todos os prompts de um autor"""
        try:
            filtros = {"autor_id": autor_id}
            resultado = await self.prompt_mongo.listar_prompts(
                filtros=filtros,
                pagina=1,
                por_pagina=1000,
                ordenar_por="data_criacao",
                ordem="desc",
            )
            return resultado.get("prompts", [])
        except Exception as e:
            logger.error(f"Erro ao buscar prompts do autor {autor_id}: {e}")
            return []

    async def buscar_prompts_publicos(self) -> List[Dict[str, Any]]:
        """Busca todos os prompts públicos"""
        try:
            filtros = {"publico": True}
            resultado = await self.prompt_mongo.listar_prompts(
                filtros=filtros,
                pagina=1,
                por_pagina=1000,
                ordenar_por="contador_uso",
                ordem="desc",
            )
            return resultado.get("prompts", [])
        except Exception as e:
            logger.error(f"Erro ao buscar prompts públicos: {e}")
            return []

    async def excluir_multiplos_prompts(
        self, prompt_ids: List[str], usuario_requisitante_id: str
    ) -> bool:
        """Exclui múltiplos prompts"""
        prompts_excluidos = 0
        erros = []

        logger.info(
            f"Tentando excluir {len(prompt_ids)} prompts pelo usuário {usuario_requisitante_id}"
        )

        for prompt_id in prompt_ids:
            try:
                prompt_atual = await self.buscar_prompt(
                    prompt_id, usuario_requisitante_id
                )

                if not prompt_atual:
                    logger.warning(
                        f"Prompt {prompt_id} não encontrado ou sem permissão para exclusão."
                    )
                    erros.append(f"Prompt {prompt_id} não encontrado ou sem permissão.")
                    continue

                sucesso = await self.prompt_mongo.excluir_prompt(prompt_id)
                if sucesso:
                    prompts_excluidos += 1
                    logger.info(f"Prompt {prompt_id} excluído com sucesso.")
                else:
                    erros.append(f"Falha ao excluir prompt {prompt_id}")

            except Exception as e:
                logger.error(f"Erro ao excluir prompt {prompt_id}: {e}")
                erros.append(f"Erro ao excluir prompt {prompt_id}: {str(e)}")
                continue

        logger.info(
            f"Exclusão múltipla finalizada: {prompts_excluidos} excluídos, {len(erros)} erros"
        )

        if erros:
            logger.warning(f"Erros durante exclusão múltipla: {erros}")

        return prompts_excluidos > 0


def get_prompt_service() -> PromptService:
    """Factory function para obter instância do PromptService"""
    return PromptService()
