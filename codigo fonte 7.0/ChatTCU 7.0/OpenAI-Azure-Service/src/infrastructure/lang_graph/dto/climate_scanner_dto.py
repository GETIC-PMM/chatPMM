from typing import Optional

from pydantic import BaseModel


class ClimateScannerCheckpointDTO(BaseModel):
    prompt_usuario: str
    parametro_modelo_llm: str
    thread_id_checkpoint: Optional[str] = None
    checkpoint_id: Optional[str] = None
    # demais campos necessários para sua execução
