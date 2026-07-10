from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage
from pydantic import BaseModel, Field

from src.domain.schemas import ChatTokenResponse


class ClimaState(BaseModel):
    """
    Estado consolidado para todos os agentes de clima (Clima Brasil e Climate Scanner).
    Consolida todos os campos específicos dos agentes mantendo compatibilidade com ClimaBaseAgentState.
    Este modelo garante que ambos os agentes trabalhem com a mesma estrutura de estado,
    eliminando duplicação entre ClimaBrasilState e ClimateScannerState.
    """

    type_content: Optional[str] = None
    main_csv_file: Optional[List[Dict[str, Any]]] = None
    messages: List[BaseMessage] = Field(default_factory=list)
    base_prompt: Optional[str] = None
    current_item: Optional[str] = None
    current_prompt: Optional[str] = None
    documents_markdown: Optional[List[str]] = Field(default_factory=list)
    error: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    chat_id: Optional[str] = None
    axis_to_process: Optional[List[str]] = None
    axis_processed: Optional[List[str]] = None
    componente_to_process: Optional[List[str]] = None
    component_processed: Optional[List[str]] = None
    item_to_process: Optional[List[str]] = None
    item_processed: Optional[List[str]] = None
    current_region: Optional[str] = None
    risk_assessment_data: Optional[Dict] = Field(default_factory=dict)
    components_data: Optional[Dict[str, Any]] = None
    id_agente: Optional[str] = None
    usuario: Optional[str] = None
    contador_tokens: ChatTokenResponse = ChatTokenResponse()
    unprocessed_evidences_by_code: Optional[List[str]] = Field(default_factory=list)
    unprocessed_evidences_by_link: Optional[List[str]] = Field(default_factory=list)
