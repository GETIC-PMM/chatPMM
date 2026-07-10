import json
import logging

from langchain_mcp_adapters.client import MultiServerMCPClient

# from src.infrastructure.env import MCP_BASE_URL
from src.conf.env import get_configs

logger = logging.getLogger(__name__)

configs = get_configs()


class MCPToolManager:
    def __init__(self, token):
        self.tool_metadata = {}
        self.token = token

    def extract_input_schema(self, tool) -> dict:
        # Suporta objetos e dicts
        get = (
            tool.get
            if isinstance(tool, dict)
            else lambda k, d=None: getattr(tool, k, d)
        )

        # Possíveis campos onde o schema pode vir
        candidates = [
            "input_schema",
            "parameters",
            "schema",
            "args_schema",
            "args",
        ]

        for key in candidates:
            val = get(key, None)
            if val:
                # Alguns clientes entregam schema como string JSON
                if isinstance(val, str):
                    try:
                        return json.loads(val)
                    except json.JSONDecodeError:
                        # Não era JSON válido, retorna como “fallback”
                        return {"__raw__": val}
                # Já é dict/obj JSON-like
                if isinstance(val, dict):
                    return val
        return {}

    async def discover_mcp_tools(self):
        """Descobre as tools MCP e retorna uma lista normalizada."""
        # Normaliza token em várias formas sem logar o valor sensível
        try:
            if hasattr(self.token, "raw_token"):
                token_val = getattr(self.token, "raw_token")
            # elif isinstance(self.token, dict):
            #     token_val = self.token.get("tokenJwt") or self.token.get("token")
            # elif hasattr(self.token, "tokenJwt"):
            #     token_val = getattr(self.token, "tokenJwt")
            # elif hasattr(self.token, "token"):
            #     token_val = getattr(self.token, "token")
            # elif isinstance(self.token, str):
            #     token_val = self.token
            else:
                token_val = None
        except Exception:
            token_val = None

        # Use o base_url do cliente se disponível para manter consistência
        # mcp_url = MCP_BASE_URL
        mcp_config = {
            "azure-mcp-server": {
                "transport": "streamable_http",
                "url": f"{configs.CHATTCU_MCP_SERVER}/mcp",
                "headers": (
                    {"Authorization": f"Bearer {token_val}"} if token_val else {}
                ),
            }
        }

        logger.info(
            "Iniciando descoberta de tools MCP (MultiServerMCPClient -> HTTP /tools/metadata -> JSON-RPC)"
        )

        # 1) Tentar usar MultiServerMCPClient.get_tools()
        try:
            logger.debug("Tentando descobrir tools via MultiServerMCPClient")
            client = MultiServerMCPClient(mcp_config)
            tools_raw = await client.get_tools()

            # Log da resposta bruta retornada pelo cliente MCP
            # logger.info("Resposta bruta de MultiServerMCPClient.get_tools(): %s", repr(tools_raw))

            tools_list = []
            try:
                for raw_tool in tools_raw:
                    try:
                        is_dict = isinstance(raw_tool, dict)
                        name = (
                            getattr(raw_tool, "name", None)
                            or (raw_tool.get("name") if is_dict else None)
                            or "unknown_tool"
                        )
                        description = (
                            getattr(raw_tool, "description", None)
                            or (raw_tool.get("description") if is_dict else "")
                            or ""
                        )
                        args_schema = (
                            getattr(raw_tool, "args_schema", None)
                            or getattr(raw_tool, "args", None)
                            or (raw_tool.get("args_schema") if is_dict else {})
                            or {}
                        )
                        response_format = getattr(raw_tool, "response_format", None)
                        coroutine = getattr(raw_tool, "coroutine", None)
                        server_name = getattr(raw_tool, "server_name", None) or (
                            raw_tool.get("server_name") if is_dict else "mcp"
                        )

                        input_schema = self.extract_input_schema(raw_tool)
                        _ = (
                            json.dumps(input_schema, indent=2, ensure_ascii=False)
                            if input_schema
                            else "{}"
                        )

                        tool_info = {
                            "name": name,
                            "description": description,
                            "args_schema": args_schema,
                            "input_schema": input_schema,
                            "response_format": response_format,
                            "coroutine": coroutine,
                        }

                        for attr_name, attr_value in (
                            ("args", args_schema),
                            ("args_schema", args_schema),
                            (
                                "raw_mcp_schema",
                                input_schema if input_schema else args_schema,
                            ),
                        ):
                            try:
                                setattr(raw_tool, attr_name, attr_value)
                            except Exception:
                                logger.debug(
                                    "Não foi possível setar %s em %s",
                                    attr_name,
                                    name,
                                    exc_info=True,
                                )

                        try:
                            self.tool_metadata[name] = tool_info
                        except Exception:
                            logger.debug(
                                "Falha ao armazenar metadados da tool %s",
                                name,
                                exc_info=True,
                            )

                        tools_list.append(raw_tool)
                    except Exception:
                        logger.debug(
                            "Falha ao processar tool MCP; ignorando", exc_info=True
                        )
            except Exception:
                logger.warning(
                    "Falha ao iterar/processar tools_raw; retornando tools_raw diretamente",
                    exc_info=True,
                )
                if isinstance(tools_raw, list) and tools_raw:
                    return tools_raw

            if tools_list:
                logger.info(
                    "Descobertas %d tools via JSON-RPC tools/list", len(tools_list)
                )
                return tools_list
            # Fallback: se tools_raw for uma lista válida, retorna como está
            if isinstance(tools_raw, list) and tools_raw:
                logger.info(
                    "Fallback: retornando tools_raw (não processadas) com %d items",
                    len(tools_raw),
                )
                return tools_raw
        except Exception:
            logger.debug("JSON-RPC tools/list falhou", exc_info=True)

        logger.info("Nenhuma tool MCP encontrada; retornando lista vazia")
        return []
