from typing import Optional

from pydantic import BaseModel


class ImagemControle(BaseModel):
    hashid: str = None
    texto_inferido: Optional[str] = None
    is_upload_concluido: bool = False
    easy_id_imagem_llm: Optional[int] = (
        # é um id para o LLM poder transcrever, pois com hashid ele se complica.
        None
    )
