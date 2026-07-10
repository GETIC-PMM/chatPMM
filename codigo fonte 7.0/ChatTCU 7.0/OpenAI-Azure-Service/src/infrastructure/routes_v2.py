from fastapi import APIRouter

from ..controller.bases_conhecimento_controller import (
    router as bases_conhecimento_controller,
)
from ..controller.feedback_controller import router as feedback_controller
from ..controller.model_controller import router as model_controller
from ..controller.processamento_controller import router as processamento_controller
from ..controller.v2.agent_controller import router as agent_controller_v2
from ..controller.v2.chat_controller import router as chat_v2_controller_router
from ..controller.v2.compartilhamento_controller import (
    router as compartilhamento_controller_v2,
)
from ..controller.v2.galileu_audit_controller import router as galileu_audit_controller
from ..controller.v2.upload_controller import router as upload_controller_v2

router = APIRouter()

# rotas públicas da API v2
router.include_router(
    chat_v2_controller_router,
    prefix="/api/v2/chats",
    tags=["Chats"],
)

router.include_router(
    feedback_controller,
    prefix="/api/v2/avaliacao",
    tags=["Reações e Feedbacks"],
)

router.include_router(
    model_controller,
    prefix="/api/v2/modelos",
    tags=["Modelos de IA"],
)

# router.include_router(
#     modelo_llm_controller,
#     prefix="/api/v2/modelos/crud",
#     tags=["Modelos LLM"],
# )

router.include_router(
    bases_conhecimento_controller,
    prefix="/api/v2/bases",
    tags=["Bases de Conhecimento"],
)

router.include_router(
    agent_controller_v2,
    prefix="/api/v2/agentes",
    tags=["Agentes de IA"],
)

router.include_router(
    upload_controller_v2,
    prefix="/api/v2/armazenamento",
    tags=["Upload de Arquivos"],
)

router.include_router(
    compartilhamento_controller_v2,
    prefix="/api/v2/compartilhamentos",
    tags=["Compartilhamentos"],
)

router.include_router(
    galileu_audit_controller,
    prefix="/api/v2/galileu-audit",
    tags=["Auditoria Galileu"],
)

# rotas ocultas da API v2
router.include_router(
    processamento_controller,
    prefix="/api/v2/processamento",
    tags=["Processamento"],
    include_in_schema=False,
)
