import logging
import os

import fastapi
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langchain.globals import set_debug, set_verbose
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from src.conf.env import get_configs
from src.infrastructure.cosmos.mongo import Mongo
from src.infrastructure.env import VERBOSE
from src.infrastructure.routes import router
from src.infrastructure.tracing import EXCLUDE_PROFILES, ativar_tracing

configs = get_configs()

os.environ["OTEL_PYTHON_FASTAPI_EXCLUDED_URLS"] = "api/health/.*"
os.environ["OTEL_PYTHON_EXCLUDED_URLS"] = "api/health/.*"
os.environ["OTEL_PYTHON_URLLIB3_EXCLUDED_URLS"] = "api/health/.*"
os.environ["OTEL_PYTHON_REQUESTS_EXCLUDED_URLS"] = "api/health/.*"
ativar_tracing()

set_verbose(VERBOSE)  # define a verbosidade do langchain
set_debug(VERBOSE)  # define o debug do langchain

logging.config.fileConfig(
    os.path.join(os.path.dirname(__file__), "conf/logging.conf"),
    disable_existing_loggers=False,
)

logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("openai").setLevel(logging.WARNING)

logging.info("iniciando aplicação")

app = fastapi.FastAPI(
    openapi_version="3.0.0",
    title="ChatTCU Gabi Func Process Audio",
    description="API do ChatTCU-Gabi para Processamento de Audio e Video",
    version="0.0.3",
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url=None,
)

if configs.PROFILE not in EXCLUDE_PROFILES:
    FastAPIInstrumentor.instrument_app(app, excluded_urls="api/health/check,check")


# Custom exception handler para exibir o corpo da requisição no erro
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: fastapi.Request, exc: RequestValidationError
):
    body = await request.json()
    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors(),
            "body": body,  # Incluindo o corpo da requisição
        },
    )


@app.on_event("startup")
async def startup_event():
    await Mongo.conectar()


@app.on_event("shutdown")
async def shutdown_event():
    await Mongo.fechar_conexao()


# origins = [
#     "https://stchattcuteamsapp.z15.web.core.windows.net",
#     "https://portal.tcu.gov.br",
#     "https://chat-tcu.apps.tcu.gov.br/",
#     "http://chat-tcu.producao.rancher.tcu.gov.br/",
#     "https://chat-tcu.producao.rancher.tcu.gov.br/",
# ]


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    # allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
