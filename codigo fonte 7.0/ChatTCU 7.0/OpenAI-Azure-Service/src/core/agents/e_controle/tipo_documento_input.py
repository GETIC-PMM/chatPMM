from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class TipoDocumentoEControle:
    id: Optional[str] = None
    id_registro: Optional[str] = None
    file_name: Optional[str] = None
    conteudo: Optional[str] = ""
    resumo: Optional[str] = None
    acao_controle: Optional[str] = None
    blob: Optional[str] = None
    link_sistema: Optional[str] = None
    tipo_documento: Optional[str] = None
    descricao: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_search_result(cls, resultado: Dict[str, Any]) -> "TipoDocumentoEControle":
        id_val = resultado.get("id") or resultado.get("id_registro")
        id_registro_val = resultado.get("id_registro") or resultado.get("id")
        file_name = resultado.get("file_name")
        conteudo = resultado.get("conteudo") or ""
        resumo = resultado.get("resumo")
        acao_controle = resultado.get("acao_controle")
        blob = resultado.get("blob")
        link_sistema = resultado.get("link_sistema")
        tipo_documento = resultado.get("tipo_documento")
        descricao = resultado.get("descricao")

        # Metadados extras (tudo que não foi mapeado acima)
        campos_mapeados = {
            "id",
            "id_registro",
            "file_name",
            "conteudo",
            "resumo",
            "acao_controle",
            "blob",
            "link_sistema",
            "tipo_documento",
            "descricao",
        }
        metadata = {k: v for k, v in resultado.items() if k not in campos_mapeados}

        return cls(
            id=id_val,
            id_registro=id_registro_val,
            file_name=file_name,
            conteudo=conteudo,
            resumo=resumo,
            acao_controle=acao_controle,
            blob=blob,
            link_sistema=link_sistema,
            tipo_documento=tipo_documento,
            descricao=descricao,
            metadata=metadata,
        )

    def to_langchain_document(self):
        """Converte para langchain.docstore.document.Document"""
        from langchain.docstore.document import Document

        return Document(
            page_content=self.conteudo or self.resumo or self.file_name or "",
            metadata={
                "source": self.file_name,
                "id": self.id or self.id_registro,
                "id_registro": self.id_registro,
                "acao_controle": self.acao_controle,
                "blob": self.blob or "",
                "link_sistema": self.link_sistema or "",
                "tipo_documento": self.tipo_documento,
                "descricao": self.descricao,
                **self.metadata,
            },
        )
