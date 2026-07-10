# backend/graph/streaming/streaming_config.py

STREAMING_CONFIG = {
    "llm_streaming": True,
    "llm_temperature": 0.7,
    "llm_max_tokens": 4096,
    "emit_node_events": True,
    "emit_tool_events": True,
    "emit_progress": True,
    "progress_interval_seconds": 1.0,
}
