import logging

from bs4 import BeautifulSoup
from langchain.text_splitter import CharacterTextSplitter

from src.config.logging_config import tracer

logger = logging.getLogger(__name__)


def split_text(text):
    with tracer.start_as_current_span("split_text") as span:
        chunk_size = 1500
        text_splitter = CharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=250, separator=" ", length_function=len)
        trechos = text_splitter.split_text(text)
        logger.info(f"Texto dividido em {len(trechos)} trechos.")
        span.add_event(f"Texto dividido em {len(trechos)} trechos.")
        return trechos


# Função para remover tags HTML de uma string
def remover_tags_html(texto):
    with tracer.start_as_current_span("remover_tags_html") as span:
        soup = BeautifulSoup(texto, "html.parser")
        texto_limpo = soup.get_text()
        logger.info("Tags HTML removidas do texto.")
        span.add_event("Tags HTML removidas do texto.")
        return texto_limpo
