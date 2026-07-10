import json
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class GerenciadorCachePecas:
    def __init__(self, diretorio_cache: str = "cache_pecas") -> None:
        self.diretorio = Path(diretorio_cache)
        self.diretorio.mkdir(exist_ok=True)

    def _obter_caminho_arquivo(self, num_processo: str, modelo: str) -> Path:
        apenas_numeros = re.sub(r"\D", "", num_processo) + "-" + modelo
        return self.diretorio / f"{apenas_numeros}.json"

    def existe(self, num_processo: str, modelo: str) -> bool:
        return self._obter_caminho_arquivo(num_processo, modelo).exists()

    def carregar(self, num_processo: str, modelo: str) -> tuple[Any, ...] | None:
        caminho = self._obter_caminho_arquivo(num_processo, modelo)
        if caminho.exists():
            try:
                with open(caminho, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                    logger.info(f"Peças carregadas do cache: {caminho}")
                    return tuple(dados) if dados else ()
            except Exception as erro:
                logger.warning(f"Erro ao carregar cache de peças: {erro}")
                return None
        return None

    def salvar(
        self, num_processo: str, modelo: str, pecas: tuple[Any, ...] | list
    ) -> bool:
        try:
            caminho = self._obter_caminho_arquivo(num_processo, modelo)
            # Converter tupla para lista para serialização JSON (JSON não suporta tuplas)
            pecas_lista = list(pecas) if isinstance(pecas, tuple) else pecas
            pecas_dict = [
                p.model_dump() if hasattr(p, "model_dump") else p for p in pecas_lista
            ]
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(pecas_dict, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"Peças salvas em cache: {caminho}")
            return True
        except Exception as erro:
            logger.warning(f"Erro ao salvar cache: {erro}")
            return False

    def limpar(self, num_processo: str, modelo: str) -> bool:
        try:
            if num_processo:
                caminho = self._obter_caminho_arquivo(num_processo, modelo)
                if caminho.exists():
                    caminho.unlink()
                    logger.info(f"Cache removido: {caminho}")
            else:
                for arquivo in self.diretorio.glob("*.json"):
                    arquivo.unlink()
                logger.info(f"Todos os caches removidos do diretório {self.diretorio}")
            return True
        except Exception as erro:
            logger.warning(f"Erro ao limpar cache: {erro}")
            return False
