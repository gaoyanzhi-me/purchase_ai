# backend/core/metrics.py
"""
Prometheus 指标定义

指标体系：
- HTTP 请求指标
- LLM/VLM 调用指标
- LangGraph 图执行指标
- MCP 工具调用指标
"""

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST

# ── HTTP 请求指标 ────────────────────────────────────────────

http_requests_total = Counter(
    "http_requests_total",
    "HTTP 请求总数",
    ["method", "path", "status"],
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP 请求延迟分布（秒）",
    ["method", "path"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

http_requests_in_progress = Gauge(
    "http_requests_in_progress",
    "当前进行中请求数",
    ["method", "path"],
)

# ── LLM 调用指标 ─────────────────────────────────────────────

llm_requests_total = Counter(
    "llm_requests_total",
    "LLM 调用总数",
    ["model", "type", "status"],
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "LLM Token 消耗总量",
    ["model", "direction"],
)

llm_request_duration_seconds = Histogram(
    "llm_request_duration_seconds",
    "LLM 调用延迟分布（秒）",
    ["model", "type"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
)

# ── VLM 调用指标 ─────────────────────────────────────────────

vlm_requests_total = Counter(
    "vlm_requests_total",
    "VLM 调用总数",
    ["model", "doc_type", "status"],
)

vlm_request_duration_seconds = Histogram(
    "vlm_request_duration_seconds",
    "VLM 调用延迟分布（秒）",
    ["model", "doc_type"],
    buckets=[0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
)

vlm_tokens_total = Counter(
    "vlm_tokens_total",
    "VLM Token 消耗总量",
    ["model"],
)

# ── MCP 工具调用指标 ─────────────────────────────────────────

mcp_tool_requests_total = Counter(
    "mcp_tool_requests_total",
    "MCP 工具调用总数",
    ["server", "tool", "status"],
)

mcp_tool_duration_seconds = Histogram(
    "mcp_tool_duration_seconds",
    "MCP 工具调用延迟分布（秒）",
    ["server", "tool"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
)

mcp_tool_cache_hits_total = Counter(
    "mcp_tool_cache_hits_total",
    "MCP 工具缓存命中总数",
    ["server", "tool"],
)

# ── LangGraph 图执行指标 ────────────────────────────────────

graph_requests_total = Counter(
    "graph_requests_total",
    "图执行总次数",
    ["status"],
)

graph_duration_seconds = Histogram(
    "graph_duration_seconds",
    "图执行延迟分布（秒）",
    buckets=[0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0],
)

graph_intent_total = Counter(
    "graph_intent_total",
    "意图路由分布",
    ["intent", "method"],
)


def get_metrics_response():
    """生成 /metrics 端点的 Response 内容

    Returns:
        tuple: (content_bytes, media_type)
    """
    return generate_latest(), CONTENT_TYPE_LATEST
