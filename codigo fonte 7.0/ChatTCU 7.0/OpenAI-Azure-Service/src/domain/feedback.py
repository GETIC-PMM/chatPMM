from typing import Optional

from pydantic import BaseModel, Field

from src.domain.schemas import FeedbackOut

from .reacao_enum import ReacaoEnum


class Feedback(BaseModel):
    cod_mensagem: str = ""
    conteudo: str
    reacao: ReacaoEnum

    ofensivo: bool = Field(
        False, description="Indica se a resposta do modelo foi ofensiva ou inapropriada"
    )
    inveridico: bool = Field(
        False,
        description="Indica se a resposta do modelo é inverídica, incorreta ou incompleta",
    )
    nao_ajudou: bool = Field(
        False,
        description="Indica se a resposta do modelo não ajudou ou o usuário não entendeu a resposta",
    )
    outra: bool = Field(
        False, description="Indica se feedback informado foca outra questão não listada"
    )
    desatualizado: bool = Field(
        False, description="Indica se a resposta do modelo é desatualizada"
    )
    ajudou: bool = Field(
        False, description="Indica se a resposta do modelo ajudou o usuário"
    )
    clara: bool = Field(
        False,
        description="Indica se a resposta do modelo foi clara e fácil de entender",
    )
    atualizada: bool = Field(
        False, description="Indica se a resposta do modelo foi atualizada e precisa"
    )
    exata: bool = Field(
        False,
        description="Indica se a resposta do modelo foi exatamente o que o usuário esperava",
    )
    ponto_critico: Optional[bool] = Field(
        False,
        description="Indica se a equipe de análise identificou o feedback como um ponto crítico",
    )
    observacoes_ponto_critico: Optional[str] = Field(
        None,
        description="Observações adicionais sobre o ponto crítico apontadas pela equipe de análise",
    )
    data_envio: Optional[str] = Field(
        None,
        description="Data e hora em que o feedback foi enviado",
    )


def elastic_para_feedback(dado) -> Feedback:
    if dado:
        feed = Feedback(
            conteudo=dado["conteudo"],
            nao_ajudou=dado["nao_ajudou"],
            inveridico=dado["inveridico"],
            ofensivo=dado["ofensivo"],
            reacao=ReacaoEnum[dado["reacao"]],
            outra=dado.get("outra", False),
            desatualizado=dado.get("desatualizado", False),
            ajudou=dado.get("ajudou", False),
            clara=dado.get("clara", False),
            atualizada=dado.get("atualizada", False),
            exata=dado.get("exata", False),
            ponto_critico=dado.get("ponto_critico", False),
            observacoes_ponto_critico=dado.get("observacoes_ponto_critico", None),
            data_envio=dado.get("data_envio", None),
        )

        return feed
    return None


def elastic_para_feedback_dict(dado) -> FeedbackOut | None:
    if dado:
        feed = FeedbackOut(
            conteudo=dado["conteudo"],
            nao_ajudou=dado["nao_ajudou"],
            inveridico=dado["inveridico"],
            ofensivo=dado["ofensivo"],
            reacao=dado["reacao"] if dado["reacao"] else "",
            outra=dado.get("outra", False),
            desatualizado=dado.get("desatualizado", False),
            ajudou=dado.get("ajudou", False),
            clara=dado.get("clara", False),
            atualizada=dado.get("atualizada", False),
            exata=dado.get("exata", False),
            ponto_critico=dado.get("ponto_critico", False),
            observacoes_ponto_critico=dado.get("observacoes_ponto_critico", None),
            data_envio=dado.get("data_envio", None),
        )

        return feed
    return None
