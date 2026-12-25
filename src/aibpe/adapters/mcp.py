from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from ..events import EventType
from ..recorder import Recorder


def _safe_summary(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return {"redacted": True, "keys": sorted(str(k) for k in value)}
    if isinstance(value, (list, tuple)):
        return {"redacted": True, "count": len(value)}
    return {"redacted": True, "type": type(value).__name__}


class MCPToolRecorder:
    """Framework-neutral wrapper for MCP-style tool invocation."""

    def __init__(
        self,
        call: Callable[[str, dict[str, Any]], Any],
        recorder: Recorder,
        *,
        producer: str = "mcp",
    ) -> None:
        self.call = call
        self.recorder = recorder
        self.producer = producer

    def invoke(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        recorded_args = arguments if self.recorder.capture_raw else _safe_summary(arguments)
        self.recorder.event(
            EventType.TOOL_REQUESTED,
            {"protocol": "mcp", "tool": tool_name, "arguments": recorded_args},
            producer=self.producer,
        )
        try:
            result = self.call(tool_name, arguments)
        except Exception as exc:
            self.recorder.event(
                EventType.TOOL_RESPONSE,
                {"protocol": "mcp", "tool": tool_name, "error": type(exc).__name__},
                producer=self.producer,
            )
            raise
        recorded_result = result if self.recorder.capture_raw else _safe_summary(result)
        self.recorder.event(
            EventType.TOOL_RESPONSE,
            {"protocol": "mcp", "tool": tool_name, "result": recorded_result},
            producer=self.producer,
        )
        return result
