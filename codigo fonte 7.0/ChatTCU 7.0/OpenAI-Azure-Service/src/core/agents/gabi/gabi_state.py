from typing import List, Optional

from langchain_core.messages import BaseMessage
from pydantic import BaseModel, Field


class GabiState(BaseModel):
    """
    Modelo de estado do agente Gabi
    """

    type_content: Optional[str] = None
    messages: List[BaseMessage] = Field(default_factory=list)
    transcription: Optional[str] = None
    summary: Optional[str] = None
    original_midia_name: Optional[str] = None
    report_filename: Optional[str] = None
    additional_data: Optional[dict] = None
