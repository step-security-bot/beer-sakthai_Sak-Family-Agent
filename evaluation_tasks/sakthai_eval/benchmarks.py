"""SakThai Benchmark Definitions."""
from typing import Any

TOOL_BENCHMARK_DATASET: list[dict[str, Any]] = [
    {
        "prompt": "Call tool: weather(location='Bangkok')",
        "expected": "weather(location='Bangkok')"
    },
    {
        "prompt": "Call tool: search(query='SakThai agent')",
        "expected": "search(query='SakThai agent')"
    }
]

CONTEXT_BENCHMARK_DATASET: list[dict[str, Any]] = [
    {
        "prompt": "Summarize context: SakThai is an AI agent framework.",
        "expected": "SakThai is an AI agent framework."
    }
]
