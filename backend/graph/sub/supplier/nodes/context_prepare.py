# backend/graph/sub/supplier/nodes/context_prepare.py

import re
from typing import Dict, Any, List

import jieba
from langchain_core.messages import HumanMessage
from loguru import logger

from backend.graph.sub.base_node import BaseNode
from backend.mcp.gateway import mcp_gateway, MCPToolCall
from backend.mcp.srm_mcp import (  # noqa: F401
    QuerySupplierTool, QuerySupplierDetailTool, GetSupplierListTool,
    QueryQuotationsTool, QueryDeliveryRecordsTool, QueryQualityMetricsTool,
)
from backend.mcp.supplier_mcp import (  # noqa: F401
    EvaluateSupplierTool, RankSuppliersTool,
    QueryQualificationsTool, QueryAfterServiceTool,
)

# 关键词到类别的映射
KEYWORD_CATEGORY_MAP = {
    "电脑": "IT设备", "计算机": "IT设备", "笔记本": "IT设备", "台式机": "IT设备",
    "服务器": "IT设备", "显示器": "IT设备", "打印机": "IT设备", "复印机": "IT设备",
    "投影仪": "IT设备", "网络设备": "IT设备", "交换机": "IT设备", "路由器": "IT设备",
    "办公": "办公用品", "办公用品": "办公用品", "办公设备": "办公用品", "文具": "办公用品",
    "纸": "办公用品", "耗材": "办公用品", "墨盒": "办公用品", "硒鼓": "办公用品",
    "电子": "电子元器件", "芯片": "电子元器件", "电容": "电子元器件", "电阻": "电子元器件",
    "集成电路": "电子元器件", "元器件": "电子元器件", "光电": "电子元器件",
    "机械": "机械设备", "设备": "机械设备", "仪器": "机械设备", "精密": "机械设备",
    "包装": "包装材料", "纸箱": "包装材料", "胶带": "包装材料",
    "五金": "五金工具", "工具": "五金工具", "螺丝": "五金工具", "螺母": "五金工具",
    "化工": "化工原料", "化学": "化工原料", "原料": "化工原料",
}

# 需要去除的无意义词汇（停用词）
STOP_WORDS = {
    "帮我", "评估", "一下", "供应商", "的", "看看", "分析", "评测", "评", "估",
    "请", "帮忙", "进行", "做", "个", "了", "吗", "吧", "呢", "啊",
    "有限公司", "公司", "企业", "集团", "股份",
}

# jieba 初始化时加载供应商领域词典
jieba.add_word("供应商")
jieba.add_word("办公用品")
jieba.add_word("电子元器件")
jieba.add_word("化工原料")
jieba.add_word("五金工具")
jieba.add_word("包装材料")


def extract_category_from_query(query: str) -> str:
    """从用户查询中提取供应商类别"""
    # 先用 jieba 分词，检查是否包含类别关键词
    words = list(jieba.cut(query))
    for word in words:
        if word in KEYWORD_CATEGORY_MAP:
            return KEYWORD_CATEGORY_MAP[word]

    # 再用子串匹配兜底
    query_lower = query.lower()
    for keyword, category in KEYWORD_CATEGORY_MAP.items():
        if keyword in query_lower:
            return category
    return ""


def extract_name_keywords(query: str) -> List[str]:
    """从用户查询中提取可能的供应商名称关键词（使用 jieba 分词）

    例如:
        "帮我评估深圳优品电子科技有限公司" -> ["深圳", "优品", "电子", "科技"]
        "评估华创和鼎盛" -> ["华创", "鼎盛"]
        "评估一下优品电子" -> ["优品", "电子"]
    """
    # jieba 分词
    words = list(jieba.cut(query))

    # 过滤停用词和无意义词
    keywords = []
    for word in words:
        word = word.strip()
        if not word:
            continue
        # 跳过停用词
        if word in STOP_WORDS:
            continue
        # 跳过纯标点、数字、单字
        if len(word) < 2:
            continue
        if re.match(r'^[\d\s\W]+$', word):
            continue
        keywords.append(word)

    logger.debug(f"jieba 分词结果: {words} -> 关键词: {keywords}")
    return keywords


class ContextPrepareNode(BaseNode):
    """准备供应商数据：先搜索供应商列表，再并行查询每个供应商的详细数据"""

    name = "context_prepare"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        try:
            business_ctx = state.get("business_context", {})
            supplier_id = business_ctx.get("supplier_id")
            messages = state.get("messages", [])
            user_query = ""
            if messages:
                for msg in reversed(messages):
                    if isinstance(msg, HumanMessage):
                        user_query = msg.content
                        break

            # 确定要评估的供应商列表
            supplier_list: List[Dict[str, Any]] = []

            if supplier_id:
                # 指定了单个供应商ID
                logger.info(f"供应商评估: 指定 supplier_id={supplier_id}")
                detail_result = await mcp_gateway.call(
                    MCPToolCall(
                        server_name="srm", tool_name="query_supplier_detail",
                        params={"supplier_id": supplier_id},
                    ),
                    use_db=True,
                )
                if detail_result.data:
                    supplier_list = [detail_result.data]
            else:
                # 从用户查询中提取关键词，搜索供应商列表
                category = extract_category_from_query(user_query)
                name_keywords = extract_name_keywords(user_query)
                logger.info(f"供应商评估: 用户查询='{user_query}', 类别='{category}', 名称关键词={name_keywords}")

                # 获取所有供应商（用于名称匹配）
                list_params: Dict[str, Any] = {"page": 1, "page_size": 100}
                if category:
                    list_params["category"] = category

                list_result = await mcp_gateway.call(
                    MCPToolCall(
                        server_name="srm", tool_name="get_supplier_list",
                        params=list_params,
                    ),
                    use_db=True,
                )

                if list_result.data and list_result.data.get("items"):
                    all_items = list_result.data["items"]

                    # 如果有名称关键词，按名称过滤
                    if name_keywords:
                        matched = []
                        for item in all_items:
                            item_name = item.get("name", item.get("supplier_name", ""))
                            for keyword in name_keywords:
                                if keyword in item_name:
                                    matched.append(item)
                                    break
                        if matched:
                            supplier_list = matched
                            logger.info(f"供应商评估: 按名称匹配到 {len(matched)} 家供应商")
                        else:
                            # 名称没匹配到，使用类别筛选的全部结果
                            supplier_list = all_items
                            logger.info(f"供应商评估: 名称未匹配，使用类别筛选的 {len(all_items)} 家供应商")
                    else:
                        supplier_list = all_items
                        logger.info(f"供应商评估: 按类别找到 {len(all_items)} 家供应商")
                else:
                    logger.warning(f"供应商评估: 未找到匹配的供应商，类别='{category}'")
                    return {
                        "error_code": "NO_SUPPLIERS",
                        "error_message": f"未找到匹配的供应商: {category or user_query}",
                        "stream_output": f"未找到匹配的供应商。请确认供应商类别后重试。",
                        "current_node": "context_prepare",
                    }

            # 提取所有供应商ID
            supplier_ids = [s.get("supplier_id", s.get("id")) for s in supplier_list]
            supplier_ids = [sid for sid in supplier_ids if sid is not None]

            if not supplier_ids:
                return {
                    "error_code": "NO_SUPPLIERS",
                    "error_message": "未获取到有效的供应商ID",
                    "stream_output": "未获取到有效的供应商信息，请重试。",
                    "current_node": "context_prepare",
                }

            logger.info(f"供应商评估: 准备查询 {len(supplier_ids)} 家供应商的详细数据: {supplier_ids}")

            # 为每个供应商并行查询详细数据
            all_calls = []
            for sid in supplier_ids:
                all_calls.extend([
                    MCPToolCall(
                        server_name="srm", tool_name="query_supplier_detail",
                        params={"supplier_id": sid},
                    ),
                    MCPToolCall(
                        server_name="srm", tool_name="query_quotations",
                        params={"supplier_id": sid},
                    ),
                    MCPToolCall(
                        server_name="srm", tool_name="query_delivery_records",
                        params={"supplier_id": sid},
                    ),
                    MCPToolCall(
                        server_name="srm", tool_name="query_quality_metrics",
                        params={"supplier_id": sid},
                    ),
                    MCPToolCall(
                        server_name="supplier", tool_name="query_qualifications",
                        params={"supplier_id": sid},
                    ),
                    MCPToolCall(
                        server_name="supplier", tool_name="query_after_service",
                        params={"supplier_id": sid},
                    ),
                ])

            results = await mcp_gateway.batch_call(all_calls, use_db=True)

            # 按供应商整理数据
            supplier_details: Dict[int, Dict[str, Any]] = {sid: {} for sid in supplier_ids}
            quotation_data: List[Dict[str, Any]] = []
            delivery_records: List[Dict[str, Any]] = []
            quality_metrics: List[Dict[str, Any]] = []
            qualification_data: List[Dict[str, Any]] = []
            after_service_records: List[Dict[str, Any]] = []

            # 每6个调用对应一个供应商
            num_suppliers = len(supplier_ids)
            for i, sid in enumerate(supplier_ids):
                base_idx = i * 6
                if base_idx + 5 >= len(results):
                    break

                detail_r = results[base_idx]
                quote_r = results[base_idx + 1]
                delivery_r = results[base_idx + 2]
                quality_r = results[base_idx + 3]
                qual_r = results[base_idx + 4]
                service_r = results[base_idx + 5]

                # 供应商详情
                if detail_r.data and isinstance(detail_r.data, dict):
                    supplier_details[sid] = detail_r.data

                # 报价数据
                if quote_r.data and isinstance(quote_r.data, dict):
                    q_list = quote_r.data.get("quotations", [])
                    if q_list:
                        quotation_data.extend(q_list if isinstance(q_list, list) else [q_list])

                # 交付记录
                if delivery_r.data and isinstance(delivery_r.data, dict):
                    d_list = delivery_r.data.get("delivery_records", [])
                    if d_list:
                        delivery_records.extend(d_list if isinstance(d_list, list) else [d_list])

                # 质量指标
                if quality_r.data and isinstance(quality_r.data, dict):
                    qm_list = quality_r.data.get("quality_metrics", [])
                    if qm_list:
                        quality_metrics.extend(qm_list if isinstance(qm_list, list) else [qm_list])

                # 资质数据
                if qual_r.data and isinstance(qual_r.data, dict):
                    cert_list = qual_r.data.get("certifications", [])
                    if cert_list:
                        qualification_data.extend(cert_list if isinstance(cert_list, list) else [cert_list])

                # 售后服务
                if service_r.data and isinstance(service_r.data, dict):
                    svc_list = service_r.data.get("service_records", [])
                    if svc_list:
                        after_service_records.extend(svc_list if isinstance(svc_list, list) else [svc_list])

            # 构建最终的供应商列表
            final_supplier_list = []
            for sid in supplier_ids:
                detail = supplier_details.get(sid, {})
                if detail and detail.get("supplier_id"):
                    final_supplier_list.append(detail)
                else:
                    # 从初始列表中查找
                    for s in supplier_list:
                        if s.get("supplier_id") == sid or s.get("id") == sid:
                            final_supplier_list.append(s)
                            break

            logger.info(f"供应商评估: 最终评估 {len(final_supplier_list)} 家供应商")

            return {
                "business_context": {**business_ctx, "context_ready": True},
                "user_query": user_query,
                "supplier_list": final_supplier_list,
                "quotation_data": quotation_data,
                "delivery_records": delivery_records,
                "quality_metrics": quality_metrics,
                "qualification_data": qualification_data,
                "after_service_records": after_service_records,
                "mcp_results": [r.to_dict() for r in results],
                "current_node": "context_prepare",
            }
        except Exception as e:
            logger.error(f"供应商评估上下文准备失败: {e}")
            return {
                "error_code": "GRAPH_CONTEXT_ERROR",
                "error_message": str(e),
                "stream_output": f"数据获取失败: {str(e)}",
                "current_node": "context_prepare",
            }
