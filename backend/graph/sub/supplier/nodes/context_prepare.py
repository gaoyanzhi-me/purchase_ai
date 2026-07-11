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


# 常见地名/区域名，匹配时优先级低
LOCATION_NAMES = {
    "北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "南京", "天津", "苏州",
    "重庆", "西安", "长沙", "郑州", "青岛", "大连", "厦门", "宁波", "东莞", "佛山",
    "广东", "浙江", "江苏", "四川", "湖北", "湖南", "山东", "福建", "河南", "河北",
    "海淀", "朝阳", "浦东", "天河", "南山", "福田", "武侯", "江宁", "滨海", "园区",
    "中关村", "望京", "张江", "漕河泾", "光谷", "天府", "科学城", "科技园",
}


def extract_name_keywords(query: str) -> tuple[List[str], List[str]]:
    """从用户查询中提取可能的供应商名称关键词（使用 jieba 分词）

    返回: (所有关键词, 非地名关键词)
    例如:
        "帮我评估深圳优品电子科技有限公司" -> (["深圳", "优品", "电子科技"], ["优品", "电子科技"])
        "评估华创和鼎盛" -> (["华创", "鼎盛"], ["华创", "鼎盛"])
    """
    # jieba 分词
    words = list(jieba.cut(query))

    # 过滤停用词和无意义词
    all_keywords = []
    specific_keywords = []  # 非地名关键词，优先级更高
    for word in words:
        word = word.strip()
        if not word:
            continue
        # 跳过停用词
        if word in STOP_WORDS:
            continue
        # 跳过类别词（避免把类别词当作名称匹配）
        if word in KEYWORD_CATEGORY_MAP:
            continue
        # 跳过纯标点、数字、单字
        if len(word) < 2:
            continue
        if re.match(r'^[\d\s\W]+$', word):
            continue
        all_keywords.append(word)
        # 区分地名和非地名关键词
        if word not in LOCATION_NAMES:
            specific_keywords.append(word)

    logger.debug(f"jieba 分词结果: {words} -> 全部关键词: {all_keywords}, 具体关键词: {specific_keywords}")
    return all_keywords, specific_keywords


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
                # 从用户查询中提取关键词
                category = extract_category_from_query(user_query)
                all_keywords, specific_keywords = extract_name_keywords(user_query)
                logger.info(f"供应商评估: 用户查询='{user_query}', 类别='{category}', 全部关键词={all_keywords}, 具体关键词={specific_keywords}")

                # 获取全量供应商列表
                all_list_result = await mcp_gateway.call(
                    MCPToolCall(
                        server_name="srm", tool_name="get_supplier_list",
                        params={"page": 1, "page_size": 200},
                        skip_cache=True,
                    ),
                    use_db=True,
                )

                all_items = []
                if all_list_result.data and all_list_result.data.get("items"):
                    all_items = all_list_result.data["items"]

                logger.info(f"供应商评估: 全量供应商数量={len(all_items)}")

                # 第一步：用具体关键词（非地名）匹配，精确度更高
                if specific_keywords and all_items:
                    name_matched = []
                    for item in all_items:
                        item_name = item.get("name", item.get("supplier_name", ""))
                        for keyword in specific_keywords:
                            if keyword in item_name:
                                name_matched.append(item)
                                logger.info(f"供应商评估: '{item_name}' 匹配具体关键词 '{keyword}'")
                                break
                    if name_matched:
                        supplier_list = name_matched
                        logger.info(f"供应商评估: 按具体关键词匹配到 {len(name_matched)} 家供应商")

                # 第二步：如果具体关键词没匹配到，用全部关键词（含地名）
                if not supplier_list and all_keywords and all_items:
                    name_matched = []
                    for item in all_items:
                        item_name = item.get("name", item.get("supplier_name", ""))
                        for keyword in all_keywords:
                            if keyword in item_name:
                                name_matched.append(item)
                                logger.info(f"供应商评估: '{item_name}' 匹配关键词 '{keyword}'")
                                break
                    if name_matched:
                        supplier_list = name_matched
                        logger.info(f"供应商评估: 按全部关键词匹配到 {len(name_matched)} 家供应商")

                # 第三步：如果名称没匹配到，按类别筛选
                if not supplier_list and category:
                    category_matched = [item for item in all_items if item.get("category") == category]
                    if category_matched:
                        supplier_list = category_matched
                        logger.info(f"供应商评估: 按类别'{category}'匹配到 {len(category_matched)} 家供应商")
                    else:
                        supplier_list = all_items
                        logger.info(f"供应商评估: 类别未匹配，使用全量 {len(all_items)} 家供应商")
                elif not supplier_list:
                    supplier_list = all_items
                    logger.info(f"供应商评估: 无明确匹配，使用全量 {len(all_items)} 家供应商")

                if not supplier_list:
                    logger.warning(f"供应商评估: 未找到匹配的供应商")
                    return {
                        "error_code": "NO_SUPPLIERS",
                        "error_message": f"未找到匹配的供应商: {user_query}",
                        "stream_output": f"未找到匹配的供应商。请确认供应商名称或类别后重试。",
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

                # 报价数据 - 为每条记录添加 supplier_id
                if quote_r.data and isinstance(quote_r.data, dict):
                    q_list = quote_r.data.get("quotations", [])
                    if q_list:
                        for item in (q_list if isinstance(q_list, list) else [q_list]):
                            if isinstance(item, dict):
                                item["supplier_id"] = sid
                                quotation_data.append(item)

                # 交付记录 - 为每条记录添加 supplier_id
                if delivery_r.data and isinstance(delivery_r.data, dict):
                    d_list = delivery_r.data.get("delivery_records", [])
                    if d_list:
                        for item in (d_list if isinstance(d_list, list) else [d_list]):
                            if isinstance(item, dict):
                                item["supplier_id"] = sid
                                delivery_records.append(item)
                    # 也记录汇总数据（on_time_rate）
                    elif delivery_r.data.get("on_time_rate") is not None:
                        delivery_records.append({
                            "supplier_id": sid,
                            "on_time_rate": delivery_r.data.get("on_time_rate", 0),
                        })

                # 质量指标 - 为每条记录添加 supplier_id
                if quality_r.data and isinstance(quality_r.data, dict):
                    qm_list = quality_r.data.get("quality_metrics", [])
                    if qm_list:
                        for item in (qm_list if isinstance(qm_list, list) else [qm_list]):
                            if isinstance(item, dict):
                                item["supplier_id"] = sid
                                quality_metrics.append(item)
                    # 也记录汇总数据（qualification_rate）
                    elif quality_r.data.get("qualification_rate") is not None:
                        quality_metrics.append({
                            "supplier_id": sid,
                            "qualification_rate": quality_r.data.get("qualification_rate", 0),
                        })

                # 资质数据 - 为每条记录添加 supplier_id
                if qual_r.data and isinstance(qual_r.data, dict):
                    cert_list = qual_r.data.get("certifications", [])
                    if cert_list:
                        for item in (cert_list if isinstance(cert_list, list) else [cert_list]):
                            if isinstance(item, dict):
                                item["supplier_id"] = sid
                                qualification_data.append(item)
                    # 资质列表可能为空，但有 supplier_id
                    else:
                        qualification_data.append({
                            "supplier_id": sid,
                            "certifications": [],
                        })

                # 售后服务 - 为每条记录添加 supplier_id
                if service_r.data and isinstance(service_r.data, dict):
                    svc_list = service_r.data.get("service_records", [])
                    if svc_list:
                        for item in (svc_list if isinstance(svc_list, list) else [svc_list]):
                            if isinstance(item, dict):
                                item["supplier_id"] = sid
                                after_service_records.append(item)
                    # 也记录汇总数据（satisfaction_rate）
                    elif service_r.data.get("satisfaction_rate") is not None:
                        after_service_records.append({
                            "supplier_id": sid,
                            "satisfaction_rate": service_r.data.get("satisfaction_rate", 0),
                        })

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
