# app.py

import asyncio
import logging
import os
import threading

import fastapi
from fastapi.middleware.cors import CORSMiddleware
from langchain.globals import set_debug, set_verbose
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from src.conf.env import get_configs
from src.domain.enum.type_channel_redis_enum import TypeChannelRedisEnum
from src.infrastructure.env import VERBOSE
from src.infrastructure.exception_handlers import registrar_exception_handlers
from src.infrastructure.middlewares.private_network_access_middleware import (
    PrivateNetworkAccessMiddleware,
)
from src.infrastructure.mongo.mongo import Mongo
from src.infrastructure.redis.redis_chattcu import RedisClient
from src.infrastructure.routes import router
from src.infrastructure.routes_swagger import (
    criar_custom_openapi_v1,
    criar_custom_openapi_v2,
    registrar_endpoint_docs_unificado,
    registrar_endpoints_openapi_v2,
)
from src.infrastructure.routes_v2 import router as router_v2
from src.infrastructure.telemetry import configure_observability
from src.infrastructure.tracing import ativar_tracing
from src.migracoes.cosmodb_motor_migracao import executar_migrations
from src.migracoes.sincronizador_modelos_llm import sincronizar_modelos_do_cosmosdb
from src.util.vertexai_util import (
    generete_vertexai_credentials_file,
    remove_vertexai_credentials_file,
)

configs = get_configs()

# ============================================================
# IMPORTANTE: Configurar logging ANTES de inicializar tracing
# ============================================================
configure_observability()

logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("openai").setLevel(logging.WARNING)
# logging.getLogger("httpx").setLevel(logging.DEBUG)
# logging.getLogger("httpcore").setLevel(logging.DEBUG)
# logging.getLogger("botocore").setLevel(logging.WARNING)

logging.info("iniciando aplicação")

# ============================================================
# Configuração do OpenTelemetry e Langfuse
# ============================================================

# Instala certificados CA internos antes de qualquer conexão HTTPS
if configs.PROFILE in ["local", "dev"]:
    try:
        from scripts.install_certs import apply_env_vars, build_ca_bundle

        _bundle = build_ca_bundle()
        apply_env_vars(_bundle)
        logging.info(f"SSL CA bundle configurado: {_bundle.resolve()}")
    except ImportError:
        logging.warning(
            "scripts.install_certs não disponível, pulando configuração de CA bundle"
        )

# Ativa o tracing do Langfuse (após configuração do logging)
ativar_tracing()

# ============================================================
# Thread do Redis para ambientes específicos
# ============================================================
REDIS_THREAD = None
if os.environ["PROFILE"] in ["prod", "aceite", "desenvol"]:
    REDIS_THREAD = threading.Thread(
        target=RedisClient().subscribe,
        args=(TypeChannelRedisEnum.CHAT_STOP_CHANNEL.value,),
        daemon=True,
    )

# define a verbosidade do langchain
set_verbose(VERBOSE)

# define o debug do langchain
set_debug(VERBOSE)

app = fastapi.FastAPI(
    openapi_version="3.0.0",
    title="OpenAI Azure Service",
    description="API do ChatTCU",
    version="0.0.3",
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url=None,
)

# registro global de Exception Handlers (exceções customizadas e genéricas)
registrar_exception_handlers(app)

if configs.PROFILE == "dev":
    FastAPIInstrumentor.instrument_app(app)


@app.on_event("startup")
async def startup_event():
    await Mongo.conectar()
    if REDIS_THREAD:
        # registra o event loop principal do FastAPI no
        # RedisClient para permitir comunicação entre threads.
        loop = asyncio.get_running_loop()
        RedisClient.set_main_loop(loop)
        REDIS_THREAD.start()

    await generete_vertexai_credentials_file()

    # Executar migracoes do banco de dados (criar índices e inserir dados iniciais)
    await executar_migrations()

    # Sincronizar modelos do banco para memória
    await sincronizar_modelos_do_cosmosdb()


@app.on_event("shutdown")
async def shutdown_event():
    await Mongo.fechar_conexao()
    await remove_vertexai_credentials_file()


# IMPORTANTE: Adicione o middleware de Private Network Access ANTES do CORS
app.add_middleware(PrivateNetworkAccessMiddleware)


origins = [
    "https://stchattcuteamsapp.z15.web.core.windows.net",
    "https://portal.tcu.gov.br",
    "https://chat-tcu.apps.tcu.gov.br/",
    "http://chat-tcu.producao.rancher.tcu.gov.br/",
    "https://chat-tcu.producao.rancher.tcu.gov.br/",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    # allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(router)
app.include_router(router_v2)

# ============================================================
# Configuração de OpenAPI Separado para v1 e v2
# ============================================================
# Criar geradores de OpenAPI para v1 e v2
custom_openapi_v1 = criar_custom_openapi_v1(app)
custom_openapi_v2 = criar_custom_openapi_v2(app)

# Registrar custom OpenAPI generator para v1
app.openapi = custom_openapi_v1
# Registrar endpoints de documentação para v2
registrar_endpoints_openapi_v2(app, custom_openapi_v2)
# Registrar endpoint unificado com seletor de versões
registrar_endpoint_docs_unificado(app)
