from typing import List, Optional

from pydantic import BaseModel


class MediaMetadata(BaseModel):
    item_id: str
    link: Optional[str] = None
    tipo_conteudo: Optional[str] = "geral"
    language: Optional[str] = "pt"


class ItemSistema(BaseModel):
    id: int | str = None
    nome: str
    usuario: str
    st_removido: bool = False
    id_pasta_pai: int | str = -1
    data_criacao: Optional[str] = None
    st_arquivo: bool = False
    tamanho: Optional[str] = None
    tipo_midia: Optional[str] = None
    nome_blob: Optional[str] = None
    status: Optional[str] = None
    arquivos: Optional[List["ItemSistema"]] = None
    selected: Optional[bool] = False
    show: Optional[bool] = True
    uploaded: Optional[bool] = True
    open: Optional[bool] = False


class GabiResponse(BaseModel):
    transcript: str
    summary: str
    itens_filenames: List[str]
