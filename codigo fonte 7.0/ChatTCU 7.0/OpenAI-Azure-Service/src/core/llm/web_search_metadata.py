from typing import Any, Dict, List, Literal, TypedDict


class WebSearchMetadata(TypedDict):
    finish_reason: (
        Literal["end_turn", "stop", "length", "tool_calls_exhausted", "unknown"] | None
    )
    call: bool = False
    queries: List[str] = []
    citations: List[Dict[str, Any]] = []
    open_pages: List[str] = []
