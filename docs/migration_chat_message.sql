-- 对话历史设计 - 数据库迁移脚本
-- 执行日期: 2026-07-11
-- 功能: 添加会话分类字段 + 创建消息表

-- 1. chat_session 表添加 category 字段
ALTER TABLE chat_session
  ADD COLUMN category VARCHAR(20) NOT NULL DEFAULT 'chat'
  COMMENT '会话分类: chat/requirement/supplier/match'
  AFTER requirement_state;

CREATE INDEX ix_chat_session_category ON chat_session(category);

-- 2. 创建 chat_message 表（UUID 主键）
CREATE TABLE IF NOT EXISTS chat_message (
  id VARCHAR(32) NOT NULL COMMENT '消息ID（UUID）',
  session_id VARCHAR(64) NOT NULL COMMENT '所属会话ID',
  role VARCHAR(20) NOT NULL COMMENT '角色: user/assistant/system/tool',
  content TEXT NOT NULL COMMENT '消息文本内容',
  result_data JSON COMMENT '结构化结果数据（需求报告/供应商评估/匹配报告等）',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (id),
  INDEX ix_chat_message_session_id (session_id),
  CONSTRAINT fk_chat_message_session FOREIGN KEY (session_id) REFERENCES chat_session(session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='聊天消息表';
