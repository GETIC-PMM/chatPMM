# """
# Command unificado para operações E-Controle: resumo, tipo, descrição.
# """

# import logging
# from http.client import OK
# from typing import Any, Dict

# from fastapi.responses import JSONResponse

# from src.core.agents.e_controle.e_controle_all import gerar_todas_informacoes_por_id
# from src.core.agents.e_controle.e_controle_descricao import gerar_descricao_por_id

# # Imports dos processadores específicos
# from src.core.agents.e_controle.e_controle_resumo import gerar_resumo_por_id
# from src.core.agents.e_controle.e_controle_tipo import classificar_tipo_por_id
# from src.infrastructure.lang_graph.command.command import Command
# from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
# from src.infrastructure.security_tokens import DecodedToken

# logger = logging.getLogger(__name__)


# class EControleCommand(Command):
#     """
#     Command unificado para operações sobre documentos E-Controle.
#     Suporta: 'resumo', 'tipo', 'descricao'.

#     Uso via endpoint /vote/command/:
#     {
#         "command": "e_controle_command",
#         "content_object": {
#             "chat_id": "...",
#             "agent_id": "e_controle",
#             "component_name": "e_controle_operations",
#             "content_data": [{
#                 "prompt_usuario": "Resuma a decisão.",
#                 "metadados": {
#                     "doc_id": "6930a68ae85e7c021d676d80",
#                     "operacao": "resumo"
#                 }
#             }]
#         }
#     }
#     """

#     def __init__(
#         self,
#         component_config_dto: ComponentConfigRequestDTO,
#         decoded_token: DecodedToken,
#     ):
#         self.component_config_dto = component_config_dto
#         self.decoded_token = decoded_token

#     async def execute(self) -> JSONResponse:
#         """Executa o comando baseado na operação solicitada."""
#         try:
#             # Extrai payload do primeiro item de content_data
#             content_data = (
#                 self.component_config_dto.content_data
#                 if self.component_config_dto
#                 else []
#             )

#             if not isinstance(content_data, list) or len(content_data) == 0:
#                 return JSONResponse(
#                     content={"error": "content_data vazio ou ausente"},
#                     status_code=400,
#                 )

#             payload = content_data[0]
#             prompt_usuario = payload.get("prompt_usuario", "").strip()
#             metadados = payload.get("metadados") or {}
#             doc_id = metadados.get("doc_id") or metadados.get("id_registro")
#             operacao = metadados.get("operacao", "resumo").lower()

#             # Validações
#             if not doc_id:
#                 return JSONResponse(
#                     content={"error": "metadados.doc_id é obrigatório"},
#                     status_code=400,
#                 )

#             if operacao not in {"resumo", "tipo", "descricao", "todas"}:
#                 return JSONResponse(
#                     content={
#                         "error": f"Operação '{operacao}' inválida. Use: 'resumo', 'tipo' ou 'descricao' ou 'todas'"
#                     },
#                     status_code=400,
#                 )

#             # Extrai token e roles do decoded_token
#             token = self._extract_token()
#             usr_roles = getattr(self.decoded_token, "siga_roles", [])
#             login = getattr(self.decoded_token, "login", None)

#             # Chama o processador adequado
#             result = await self._executar_operacao(
#                 operacao=operacao,
#                 doc_id=doc_id,
#                 prompt_usuario=prompt_usuario,
#                 token=token,
#                 usr_roles=usr_roles,
#                 login=login,
#             )

#             return JSONResponse(
#                 content={"status": 0, "data": result, "operacao": operacao},
#                 status_code=OK,
#             )

#         except Exception as e:
#             logger.exception("Erro inesperado no EControleCommand")
#             return JSONResponse(
#                 content={"error": f"Erro interno: {str(e)}"},
#                 status_code=500,
#             )

#     def _extract_token(self) -> "DecodedToken":
#         """Retorna o decoded_token para usar em downstream functions."""
#         return self.decoded_token

#     async def _executar_operacao(
#         self,
#         operacao: str,
#         doc_id: str,
#         prompt_usuario: str,
#         token: "DecodedToken",
#         usr_roles: list,
#         login: str,
#     ) -> Dict[str, Any]:
#         """Executa a operação solicitada (resumo, tipo, descricao ou todas)."""
#         if operacao == "resumo":
#             if not prompt_usuario:
#                 raise ValueError(
#                     "prompt_usuario não pode ser vazio para operação 'resumo'"
#                 )
#             return await gerar_resumo_por_id(
#                 doc_id=doc_id,
#                 prompt_usuario=prompt_usuario,
#                 token=token,
#                 usr_roles=usr_roles,
#                 login=login,
#             )

#         elif operacao == "tipo":
#             return await classificar_tipo_por_id(
#                 doc_id=doc_id,
#                 token=token,
#                 usr_roles=usr_roles,
#                 login=login,
#             )

#         elif operacao == "descricao":
#             return await gerar_descricao_por_id(
#                 doc_id=doc_id,
#                 token=token,
#                 usr_roles=usr_roles,
#                 login=login,
#             )

#         elif operacao == "todas":
#             return await gerar_todas_informacoes_por_id(
#                 doc_id=doc_id,
#                 prompt_usuario=prompt_usuario,
#                 token=token,
#                 usr_roles=usr_roles,
#                 login=login,
#             )

#         else:
#             raise ValueError(f"Operação '{operacao}' inválida")
