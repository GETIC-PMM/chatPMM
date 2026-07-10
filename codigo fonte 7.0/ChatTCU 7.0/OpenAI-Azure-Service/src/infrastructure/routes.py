from fastapi import APIRouter

from src.controller.benchmark_agp_controller import router as benchmark_agp_controller
from src.controller.benchmark_sumarizacao_controller import (
    router as benchmark_sumarizacao_controller,
)

from ..controller.agent_controller import router as agent_controller
from ..controller.auth_controller import router as auth_controller
from ..controller.bases_conhecimento_controller import (
    router as bases_conhecimento_controller,
)
from ..controller.central_ajuda_controller import router as central_ajuda_controller
from ..controller.chatgpt_controller import router as chatgpt_controller_router
from ..controller.compartilhamento_controller import (
    router as compartilhamento_controller,
)
from ..controller.embedding_controller import router as embedding_controller
from ..controller.health_check import router as health_check_controller
from ..controller.historico_controller import router as historico_controller
from ..controller.imagem_controller import router as imagem_controller_router
from ..controller.model_controller import router as model_controller
from ..controller.preferences_controller import router as preferences_controller
from ..controller.prompt_controller import router as prompt_controller
from ..controller.store_controller import router as store_controller
from ..controller.update_index_casa_controller import (
    router as update_index_casa_controller,
)
from ..controller.upload_controller import router as upload_controller
from ..controller.vote_controller import router as vote_controller_router

router = APIRouter()

# rotas da API
router.include_router(
    health_check_controller,
    prefix="/api/health",
    tags=["health-check"],
)

router.include_router(
    chatgpt_controller_router,
    prefix="/api/v1/chats",
    tags=["Chats"],
)

router.include_router(
    model_controller,
    prefix="/api/v1/models",
    tags=["Modelos de IA"],
    deprecated=True,
)

router.include_router(
    embedding_controller,
    prefix="/api/v1/embeddings",
    tags=["Embeddings"],
)

router.include_router(
    bases_conhecimento_controller,
    prefix="/api/v1/base",
    tags=["Bases de Conhecimento"],
    deprecated=True,
)

router.include_router(
    agent_controller,
    prefix="/api/v2/agent",
    tags=["Agentes de IA"],
)

router.include_router(
    vote_controller_router,
    # @TODO remover esse controler e apontar para agentes
    prefix="/api/v1/vote",
    tags=["Agentes de Voto"],
    deprecated=True,
)

router.include_router(
    upload_controller,
    prefix="/api/v1/storage",
    tags=["Upload de Arquivos"],
)

router.include_router(
    compartilhamento_controller,
    prefix="/api/v1/share",
    tags=["Compartilhamentos"],
)

router.include_router(
    preferences_controller,
    prefix="/api/v1/preferencias",
    tags=["Preferências de Usuário"],
)

router.include_router(
    prompt_controller,
    prefix="/api/v1/prompts",
    tags=["Biblioteca de Prompts"],
)

router.include_router(
    central_ajuda_controller,
    prefix="/api/v1/central-ajuda",
    tags=["Central de Ajuda"],
)

router.include_router(
    historico_controller,
    prefix="/api/v1/historico",
    tags=["Histórico"],
    include_in_schema=False,
)

router.include_router(
    imagem_controller_router,
    prefix="/api/v1/imagens",
    tags=["Serviço de Imagens"],
)


# rotas ocultas da API
router.include_router(
    auth_controller,
    prefix="/api/v1/auth",
    tags=["auth"],
    include_in_schema=False,
)

router.include_router(
    update_index_casa_controller,
    prefix="/api/v1/segedam",
    tags=["segedam"],
    include_in_schema=False,
)

router.include_router(
    store_controller,
    prefix="/api/v1/store",
    tags=["Store de Agentes de IA"],
    include_in_schema=False,
)

router.include_router(
    benchmark_agp_controller,
    prefix="/api/v1/benchmark-agp",
    tags=["Benchmark"],
    include_in_schema=False,
)

router.include_router(
    benchmark_sumarizacao_controller,
    prefix="/api/v1/benchmark-sumarizacao",
    tags=["Benchmark"],
    include_in_schema=False,
)
