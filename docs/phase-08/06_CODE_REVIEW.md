# 06 代码审查规范

> **文档版本:** v1.0
>
> **所属阶段:** Phase 08 — Development Specification
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 08 01_TESTING.md / Phase 08 04_CODING_STANDARD.md / Phase 08 05_GIT_WORKFLOW.md
>
> **冻结原则:** 本文档定义的审查流程、检查清单、质量门禁为最终版本，所有 PR 严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁跳过 Code Review 合入代码。
严禁 Reviewer 审查自己提交的 PR。
严禁 Reviewer Approve 未通过 CI 检查的 PR。
严禁使用 "LGTM" 作为唯一的 Review 意见（必须包含实质性反馈）。
严禁 Reviewer 在未充分理解变更的情况下 Approve。
严禁因赶进度降低 Review 标准。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台的代码审查完整规范，包括：

- 审查角色与职责
- 审查流程与时间要求
- 审查检查清单（架构 / 代码质量 / 安全 / 性能）
- 审查意见分类与处理
- 质量门禁标准
- 常见问题与最佳实践

---

## 2. 审查角色与职责

| 角色 | 职责 | 权限 |
|------|------|------|
| **Author（提交者）** | 编写代码、自测通过、创建 PR、响应 Review 意见 | 创建 PR、修改代码 |
| **Reviewer（审查者）** | 审查代码质量、架构合规性、安全、性能 | Approve / Request Changes / Comment |
| **Maintainer（维护者）** | 最终审批、合并决策、解决审查分歧 | Merge PR、覆盖决策 |

### 2.1 审查分配规则

```text
1. 每个 PR 至少 1 名 Reviewer（建议 2 名）
2. Reviewer 不能是 Author 本人
3. 优先分配给相关模块的负责人
4. 后端 PR: 至少 1 名后端 Reviewer
5. 前端 PR: 至少 1 名前端 Reviewer
6. 架构变更（Graph/MCP/目录）: 必须有 Architect Reviewer
```

---

## 3. 审查流程

### 3.1 标准审查流程

```mermaid
sequenceDiagram
    participant A as Author
    participant PR as PR
    participant CI as CI/CD
    participant R as Reviewer
    participant M as Maintainer

    A->>PR: 创建 PR（填写完整模板）
    PR->>CI: 触发 CI 检查
    CI-->>PR: Lint / Test / Type Check 结果
    A->>R: 请求 Review（@reviewer）
    R->>PR: 审查代码
    alt 发现需要修改
        R-->>A: Request Changes + 具体意见
        A->>A: 修改代码 + 自测
        A->>R: 重新请求 Review
    else 通过审查
        R-->>PR: Approve
        R->>M: 通知 Maintainer
        M->>PR: 确认所有条件满足
        M->>PR: Merge
    end
```

### 3.2 时间要求

| 优先级 | PR 类型 | Review 响应时间 | 说明 |
|--------|---------|----------------|------|
| P0 紧急 | Hotfix | < 2 小时 | 生产环境 Bug |
| P1 高 | Release Blocker | < 4 小时 | 阻塞发布 |
| P2 中 | Feature / Bugfix | < 1 工作日 | 常规开发 |
| P3 低 | Docs / Chore | < 2 工作日 | 文档/工具变更 |

### 3.3 PR 大小限制

| 级别 | 变更行数 | 要求 |
|------|----------|------|
| S（推荐） | < 200 行 | 无特殊要求 |
| M（可接受） | 200 ~ 500 行 | 需要充分说明 |
| L（需关注） | 500 ~ 1000 行 | 需要分解为多个 PR 的理由说明 |
| XL（拆分） | > 1000 行 | 必须拆分为多个小而独立的 PR |

---

## 4. 审查检查清单

### 4.1 架构合规性 ⭐（一票否决）

```text
□ 四层架构分层正确
  - Repository: 唯一包含数据库操作的层
  - Service: 无 SQL / 无数据库直连
  - Graph: 无 SQL / 无数据库直连 / 无直接 MCP 调用（通过 Gateway）
  - API: 无业务逻辑 / 无 SQL

□ 未新增 Graph（Main Graph + 3 Sub Graph = 4 个）
□ 未新增 MCP Server（ERP / SRM / Inventory / Budget / Supplier = 5 个）
□ 未新增数据库表（除非 Phase 中明确定义）
□ 未新增外部依赖（除非经过审批并更新 pyproject.toml / package.json）
□ 未修改目录结构（严格遵循 Phase 01 目录规范）
□ 未修改 Main Graph 的 6 项职责（Session / Login / Intent Router / Streaming / Checkpoint / Memory）
□ MCP 调用均通过 MCP Gateway
□ Prompt 全部存储在 prompt/ 目录的 .j2 文件中
```

### 4.2 代码质量（必须通过）

```text
□ Python 代码
  □ ruff check 全部通过
  □ ruff format 全部通过
  □ mypy 类型检查通过
  □ 完整类型注解
  □ 使用 Loguru（非 print / logging）
  □ 使用全局异常体系（ErrorCodes）
  □ 文档字符串完整（Google Style）
  □ SQLAlchemy 2.x 语法
  □ Pydantic v2 语法

□ TypeScript / Vue 代码
  □ ESLint 全部通过
  □ Prettier 格式检查通过
  □ vue-tsc --noEmit 通过
  □ 无 any 类型
  □ 无 as 强制转换（或有注释说明）
  □ Vue 3 Composition API
  □ Props / Emits 类型完整

□ 通用质量
  □ 命名符合规范（snake_case / PascalCase / camelCase）
  □ 函数/方法单一职责，不超过 50 行
  □ 无死代码（注释掉的代码 / 永远不执行的 if 分支）
  □ 无 TODO/FIXME 未关联 Issue
  □ 无 print / console.log 调试代码
  □ 无硬编码的配置值（应从 .env 读取）
```

### 4.3 测试完整性（必须通过）

```text
□ 新增/修改的函数有对应的单元测试
□ 测试覆盖了正常路径和异常路径
□ 测试覆盖了边界条件（空值 / None / 空列表 / 超长输入）
□ 所有测试通过
□ 代码覆盖率不降低
□ Graph 测试 Mock 了 MCP Server 和 LLM
□ API 测试使用了 TestClient
```

### 4.4 安全性（一票否决）

```text
□ 无硬编码的密钥/密码/Token/API Key
□ SQL 查询使用参数化（无字符串拼接）
□ 用户输入经过 Pydantic 校验
□ XSS 防护：前端渲染使用 v-text 而非 v-html（必要时 sanitize）
□ 认证/授权：敏感 API 有 JWT 校验
□ 文件上传：限制文件类型和大小
□ Prompt 注入防护：用户输入变量经过 HTML 转义
□ .env 未提交到 Git
□ 错误信息不暴露内部实现细节
□ 日志不包含密码、Token、完整用户数据
```

### 4.5 性能（关注项）

```text
□ 数据库查询无 N+1 问题
□ 大数据量查询有分页
□ Redis 缓存设置合理的过期时间
□ MCP 调用有超时控制
□ LLM 调用有 Token 预算控制
□ 前端大列表使用虚拟滚动
□ 图片/文件有懒加载
```

### 4.6 可维护性（关注项）

```text
□ 代码意图清晰，无需额外解释
□ 复杂逻辑有注释说明 WHY
□ 魔法数字提取为命名常量
□ 重复代码已提取为公共函数
□ 错误信息对用户友好
□ 新增依赖有充分的引入理由
```

---

## 5. 审查意见分类

### 5.1 严重级别

| 级别 | 标记 | 含义 | 处理 |
|------|------|------|------|
| 🔴 Blocker | `[blocker]` | 必须修改，否则不能合并 | 修改后重新 Review |
| 🟡 Major | `[major]` | 建议修改，有充分理由可不改 | 修改或给出不修改的理由 |
| 🟢 Minor | `[minor]` | 可选优化，合并不强求 | 可先合并，创建 Issue 跟踪 |
| 💡 Suggestion | `[suggestion]` | 纯建议，代码无误 | 仅供参考 |
| ❓ Question | `[question]` | 不理解需要澄清 | 回复解释 |

### 5.2 审查意见示例

```markdown
# 🔴 [blocker]
这里直接硬编码了 API Key，应该从 .env 读取。
参见: Phase 01 04_CODING_SPECIFICATION.md Section 8.

# 🟡 [major]
这个查询没有分页，如果 users 表有大量数据会 OOM。
建议添加 `LIMIT` 和 `OFFSET`.

# 🟢 [minor]
变量名 `x` 不够语义化，建议改为 `active_session_count`.

# 💡 [suggestion]
这个 if-else 可以用字典映射简化，代码会更清晰。

# ❓ [question]
这里为什么选择 `asyncio.gather` 而不是 `asyncio.wait`？
```

---

## 6. Review 响应规范

### 6.1 Author 响应

```text
对于每个 Review 意见，Author 必须:
  □ 逐一回复（同意 → 修改代码并标记 "Done"）
  □ 不同意 → 回复理由，@reviewer 讨论
  □ 不确定 → 标记 "Need discussion"

在完成所有修改后:
  □ 推送新 commit
  □ 在 PR 评论区 @reviewer 请求重新审查
  □ 不要 Resolve 他人的 Conversation（由提出者关闭）
```

### 6.2 分歧解决

```text
当 Author 和 Reviewer 存在分歧时:

1. 双方在 PR 评论中讨论，陈述理由
2. 如果无法达成一致 → @Maintainer 做出最终决策
3. Maintainer 的决策为最终决定，双方必须接受
4. 如有必要，争议点可记录为新的 Issue 供后续讨论
```

---

## 7. 质量门禁

### 7.1 合并前的硬性条件

```text
以下条件全部满足后才能合并 PR:

[ ] 1. 至少 1 名 Reviewer Approve
[ ] 2. 所有 CI 检查通过
      - Python: ruff check + ruff format --check + mypy
      - TypeScript: eslint + prettier --check + vue-tsc --noEmit
      - Test: pytest + vitest（覆盖率不低于阈值）
[ ] 3. 无 unresolved conversation
[ ] 4. 无合并冲突
[ ] 5. Branch 基于最新的目标分支（develop / main）
[ ] 6. 无 Blocker 级别的 Review 意见
[ ] 7. PR 模板所有必填项已填写
```

### 7.2 特殊情况下的快速通道

```text
以下情况可适当放宽 Review 要求:

1. Hotfix 紧急修复（P0）
   - 可跳过 Review 直接合入 main
   - 合并后 24 小时内补 Review
   - 必须在 PR 中说明跳过原因

2. 纯文档变更（docs/chore）
   - 可仅需 1 名 Reviewer
   - 可跳过部分 CI 检查（如测试）

3. 依赖升级（chore(deps)）
   - 需核心 Reviewer 确认
   - 运行完整测试套件确认无回归

以上所有放宽情况必须:
  - 在 PR 中明确标注
  - 获得 Maintainer 批准
```

---

## 8. 自动检查与 CI 集成

### 8.1 CI 检查项目

```yaml
# 后端 CI
backend-checks:
  - ruff check backend/
  - ruff format --check backend/
  - mypy backend/
  - pytest tests/unit/ -v --cov --cov-fail-under=85
  - pytest tests/integration/ -v

# 前端 CI
frontend-checks:
  - eslint src/ --ext .ts,.vue
  - prettier --check "src/**/*.{ts,vue,css}"
  - vue-tsc --noEmit
  - vitest run --coverage

# 安全扫描
security-checks:
  - detect-secrets scan
  - npm audit / pip-audit
```

### 8.2 CI 失败处理

```text
CI 失败 = 不能合并

Author 必须:
  1. 查看 CI 日志，定位失败原因
  2. 在本地复现并修复
  3. 推送修复 commit
  4. 等待 CI 重新通过

Reviewer 不应审查 CI 失败的 PR（除非需要 Review 帮助定位问题）
```

---

## 9. 常见问题与最佳实践

### 9.1 对 Reviewer 的建议

```text
✅ DO:
  - 关注架构、安全、性能等核心问题
  - 具体指出问题行和原因
  - 提供改进建议和示例代码
  - 对好的代码给予肯定
  - 及时 Review（P1/P2 不超过 1 个工作日）
  - 区分 Blocker 和 Suggestion

❌ DON'T:
  - 不要纠结于个人编码风格偏好
  - 不要说 "这里不好"，而不说为什么和怎么改
  - 不要 Review 超过 500 行的 PR 时要求全量检查（要求 Author 拆分）
  - 不要因为小问题延迟 Approve（标记 minor 让 Author 自行处理）
  - 不要使用讽刺或不尊重的语言
```

### 9.2 对 Author 的建议

```text
✅ DO:
  - PR 保持小且聚焦（< 500 行）
  - PR 描述清晰说明做了什么、为什么、怎么测试
  - 先自测通过再请求 Review
  - 对 Review 意见保持开放态度
  - 及时响应 Review 意见（< 1 工作日）
  - 如果 PR 还在开发中，创建 Draft PR

❌ DON'T:
  - 不要在 PR 中包含无关变更
  - 不要同时修改多个不相关模块
  - 不要对 Review 意见采取防御态度
  - 不要在没有解释的情况下 Resolve 他人的 Conversation
  - 不要 force push 已 Review 过的 commit
```

### 9.3 高效 Review 技巧

```text
1. "先看测试" 法: 先看测试用例了解意图，再看实现代码
2. "逐层审查" 法: 按 Repository → Service → Graph → API 顺序审查
3. "Security First" 法: 先扫描安全风险，再看功能实现
4. "Diff 聚焦" 法: 重点关注变更部分，跳过已有代码
5. "提问式审查" 法: 用问题而非断言提出疑虑
```

---

## 10. Review 数据统计

### 10.1 审查指标

| 指标 | 目标 | 说明 |
|------|------|------|
| PR Review 响应时间 | P0/P1 < 4h, P2/P3 < 24h | 从请求 Review 到首次 Review |
| Review 通过率 | > 80% 首次通过 | 首次 Review 即 Approve 的比例 |
| PR 生存时间 | < 2 天 | 从创建到合并的平均时间 |
| Review 意见密度 | 2-5 个意见/100 行 | 太少说明审查不充分，太多说明代码质量差 |
| 返工率 | < 20% | 需要修改后重新 Review 的 PR 比例 |

---

## 11. 禁止事项

```
严禁 Reviewer 审查自己提交的 PR。
严禁 Approve 未通过 CI 检查的 PR。
严禁在 Review 中使用 "LGTM" 作为唯一意见。
严禁 Review 意见中包含人身攻击或不尊重的语言。
严禁 Author 强行合并未经 Approve 的 PR。
严禁 Reviewer 超过 2 个工作日不响应 Review 请求。
严禁在 Review 中提出不在检查清单内的主观偏好作为 Blocker。
严禁 Author 在未回复 Review 意见的情况下 Resolve Conversation。
```

---

## 12. AI Coding Constraints

```
所有 PR 必须经过 Code Review 流程，不得跳过。
Review 检查清单中的「架构合规性」和「安全性」为一票否决项。
CI 检查全部通过是合并的必要条件。
Review 意见分类（Blocker/Major/Minor/Suggestion/Question）必须严格使用。
PR 大小超过 1000 行必须拆分。
Review 时间承诺必须遵守（P0/P1: 4h, P2/P3: 24h）。
```
