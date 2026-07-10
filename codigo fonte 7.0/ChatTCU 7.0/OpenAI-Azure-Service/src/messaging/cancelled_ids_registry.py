import logging
from collections import OrderedDict

logger = logging.getLogger(__name__)


class CancelledIdsRegistry:
    """Registro de IDs cancelados com auto-limpeza por limite de tamanho.

    Utiliza um OrderedDict que mantém a ordem de inserção.
    Ao atingir o limite máximo, descarta os EVICT_COUNT mais antigos de uma vez,
    mantendo sempre margem de trabalho.

    Deixado de maneira simples por não ser uma operação de alto throughput.
    """

    MAX_SIZE = 1500
    EVICT_COUNT = 750

    def __init__(self):
        self._cancelled_ids: OrderedDict[str, bool] = OrderedDict()

    def _evict_if_needed(self) -> None:
        """Remove os EVICT_COUNT mais antigos quando atinge o MAX_SIZE."""
        if len(self._cancelled_ids) >= self.MAX_SIZE:
            for _ in range(self.EVICT_COUNT):
                if self._cancelled_ids:
                    self._cancelled_ids.popitem(last=False)
            logger.info(
                f"CancelledIdsRegistry: eviction realizada, "
                f"removidos {self.EVICT_COUNT} IDs antigos. "
                f"Tamanho atual: {len(self._cancelled_ids)}"
            )

    def add(self, correlacao_id: str) -> None:
        """Marca um correlacao_id como cancelado."""
        if correlacao_id in self._cancelled_ids:
            self._cancelled_ids.move_to_end(correlacao_id)
            return
        self._evict_if_needed()
        self._cancelled_ids[correlacao_id] = True

    def contains(self, correlacao_id: str) -> bool:
        """Verifica se o correlacao_id está marcado como cancelado."""
        return correlacao_id in self._cancelled_ids

    def remove(self, correlacao_id: str) -> None:
        """Remove explicitamente um correlacao_id do registro."""
        self._cancelled_ids.pop(correlacao_id, None)

    def __len__(self) -> int:
        return len(self._cancelled_ids)
