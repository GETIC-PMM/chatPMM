from __future__ import annotations

import functools
import logging
import os
import sys
from typing import cast

import structlog
from structlog.dev import (
    ConsoleRenderer,
    KeyValueColumnFormatter,
    LogLevelColumnFormatter,
    _pad,
)

logger = structlog.get_logger("chattcu-back")


class _PipeLevelFormatter(LogLevelColumnFormatter):
    """Formata nível com | em vez de [] (evita bug de color tags no tview/k9s)."""

    def __call__(self, key: str, value: object) -> str:
        level = cast(str, value)
        style = "" if self.level_styles is None else self.level_styles.get(level, "")
        return f"|{style}{_pad(level, self.width)}{self.reset_style}|"


def _build_console_renderer() -> ConsoleRenderer:
    renderer = ConsoleRenderer(colors=True)
    for col in renderer._columns:
        if col.key == "level":
            col.formatter = _PipeLevelFormatter(
                level_styles=renderer._level_styles,
                reset_style=renderer._styles.reset,
            )
        elif col.key in ("logger", "logger_name"):
            col.formatter = KeyValueColumnFormatter(
                key_style=None,
                value_style=(renderer._styles.bright + renderer._styles.logger_name),
                reset_style=renderer._styles.reset,
                value_repr=str,
                prefix="|",
                postfix="|",
            )
    return renderer


@functools.cache
def configure_observability() -> None:
    """Configura o structlog com ProcessorFormatter.

    Variáveis de ambiente suportadas:

    - ``LOG_LEVEL`` (default ``INFO``): nível do logger raiz.
    """

    level = os.environ.get("LOG_LEVEL", "INFO").upper()

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=shared_processors
        + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            _build_console_renderer(),
        ],
    )

    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    root.addHandler(stream_handler)
    root.setLevel(level)

    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.propagate = True
