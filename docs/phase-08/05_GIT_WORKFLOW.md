# 05 Git 工作流规范

> **文档版本:** v1.0
>
> **所属阶段:** Phase 08 — Development Specification
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档
>
> **冻结原则:** 本文档定义的分支策略、Commit 规范、PR 流程为最终版本，所有团队成员严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁直接向 main 分支推送代码。
严禁直接向 develop 分支推送代码（除 CI 自动提交）。
严禁使用 git push --force 到共享分支。
严禁跳过 PR Review 直接合入。
严禁在 Commit Message 中使用中文（正文可用中文说明但不允许只有中文）。
严禁提交包含 TODO/FIXME 而未关联 Issue 的代码。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台的 Git 工作流完整规范，包括：

- 分支管理策略
- Commit Message 规范（Conventional Commits）
- Pull Request 流程
- 代码审查流程
- 合并策略
- 版本标签管理
- 冲突解决策略

---

## 2. 分支策略

### 2.1 分支模型

```mermaid
gitGraph
    commit id: "init"
    branch develop
    checkout develop
    commit id: "dev-init"
    branch feature/01-auth
    checkout feature/01-auth
    commit id: "feat: jwt login"
    commit id: "feat: refresh token"
    checkout develop
    merge feature/01-auth
    branch feature/02-graph
    checkout feature/02-graph
    commit id: "feat: main graph"
    commit id: "feat: requirement graph"
    checkout develop
    merge feature/02-graph
    branch release/0.1.0
    checkout release/0.1.0
    commit id: "chore: bump version"
    checkout main
    merge release/0.1.0 tag: "v0.1.0"
    checkout develop
    merge release/0.1.0
    branch hotfix/login-bug
    checkout hotfix/login-bug
    commit id: "fix: login redirect"
    checkout main
    merge hotfix/login-bug tag: "v0.1.1"
    checkout develop
    merge hotfix/login-bug
```

### 2.2 分支定义

| 分支 | 用途 | 来源 | 合入目标 | 命名规则 |
|------|------|------|----------|----------|
| `main` | 生产就绪代码 | release / hotfix | — | main |
| `develop` | 开发主线 | main | — | develop |
| `feature/*` | 功能开发 | develop | develop | feature/xx-简短描述 |
| `bugfix/*` | Bug 修复 | develop | develop | bugfix/xx-简短描述 |
| `release/*` | 发布准备 | develop | main + develop | release/x.y.z |
| `hotfix/*` | 紧急修复 | main | main + develop | hotfix/xx-简短描述 |

### 2.3 分支生命周期

```text
feature 分支:
  1. 从 develop 创建: git checkout -b feature/03-requirement-graph develop
  2. 开发 + 测试 + Lint
  3. 推送到远程: git push origin feature/03-requirement-graph
  4. 创建 PR: feature/03-requirement-graph → develop
  5. Review 通过后 squash merge 到 develop
  6. 删除分支（远程 + 本地）

release 分支:
  1. 从 develop 创建: git checkout -b release/0.1.0 develop
  2. Bug 修复 + 版本号更新 + Changelog
  3. 创建 PR: release/0.1.0 → main
  4. Merge 到 main（不打 squash）+ 打 Tag
  5. Merge 回 develop（不打 squash）
  6. 删除分支

hotfix 分支:
  1. 从 main 创建: git checkout -b hotfix/password-reset main
  2. 修复 + 测试
  3. 创建 PR: hotfix/password-reset → main
  4. Merge 到 main（不打 squash）+ 打 Tag
  5. Merge 回 develop
  6. 删除分支
```

---

## 3. Commit Message 规范

### 3.1 Conventional Commits 格式

```text
<type>(<scope>): <subject>

<body>

<footer>
```

### 3.2 Type 类型

| Type | 说明 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat(graph): add intent router node` |
| `fix` | Bug 修复 | `fix(auth): resolve token refresh 401 error` |
| `docs` | 文档更新 | `docs(phase-08): add testing specification` |
| `style` | 代码格式（不影响逻辑） | `style(backend): format with ruff` |
| `refactor` | 代码重构 | `refactor(mcp): extract timeout handler` |
| `perf` | 性能优化 | `perf(db): add index to sessions.user_id` |
| `test` | 测试相关 | `test(graph): add requirement graph unit tests` |
| `chore` | 构建/工具/依赖 | `chore(deps): update langgraph to 0.2.1` |
| `ci` | CI/CD 变更 | `ci: add coverage report step` |
| `revert` | 回滚提交 | `revert: rollback feat(graph) due to regression` |

### 3.3 Scope 范围

| Scope | 说明 |
|-------|------|
| `auth` | 认证模块 |
| `graph` | LangGraph 相关 |
| `mcp` | MCP Server / Gateway |
| `api` | API 路由 |
| `db` | 数据库相关 |
| `frontend` | 前端整体 |
| `ui` | UI 组件 |
| `store` | Pinia Store |
| `deps` | 依赖更新 |
| `docs` | 文档 |
| `docker` | Docker / 部署 |

### 3.4 Subject 规范

```text
规则 1: 使用英文（小写开头）
规则 2: 不超过 72 字符
规则 3: 使用祈使句（"add" 而非 "added" / "adds"）
规则 4: 末尾不加句号
规则 5: 简明扼要描述"做了什么"

正确:
  feat(graph): add intent router node
  fix(auth): resolve token refresh 401 error
  refactor(mcp): extract timeout handler to base class

错误:
  feat(graph): 添加了意图路由节点          # 使用了中文
  fix(auth): Fixed token refresh 401 error  # 过去式
  refactor: extract timeout handler.        # 无 scope + 末尾句号
```

### 3.5 Body 规范（可选）

```text
规则 1: 解释 WHY（为什么做）和 WHAT（做了什么），而非 HOW（代码自解释）
规则 2: 每行不超过 72 字符
规则 3: 可包含关联 Issue 引用

示例:
  feat(graph): add retry mechanism for MCP calls

  MCP servers are unreliable under high load. This adds a
  configurable retry mechanism with exponential backoff.

  - Max 3 retries, 1s / 2s / 4s intervals
  - Jitter ±20% to avoid thundering herd
  - Timeout per call: 30s

  Closes #42
```

### 3.6 Footer 规范（可选）

```text
# 关联 Issue
Closes #42
Fixes #42
Refs #42

# Breaking Changes（必须大写）
BREAKING CHANGE: MCP Gateway API changed from sync to async

# 关联 PR
Related-PR: #78

# Co-author
Co-authored-by: teammate <email@example.com>
```

### 3.7 完整示例

```text
# 简单功能
feat(graph): add requirement clarification node

# Bug 修复
fix(auth): prevent token blacklist race condition

When two requests with the same refresh token arrive
simultaneously, both could pass validation. Added mutex
lock using Redis SETNX to ensure only one succeeds.

Closes #103

# Breaking Change
feat(mcp)!: redesign tool schema to use JSON Schema

BREAKING CHANGE: All MCP tool schemas now use
JSON Schema format instead of custom format.
Existing MCP servers must be updated.

Migration guide: docs/migration/mcp-schema-v2.md

# 重构
refactor(service): extract common error handling to base class

- Added BaseService with standard error patterns
- Migrated AuthService, ChatService to inherit
- Removed duplicated try-except blocks

Closes #57
```

---

## 4. Pull Request 流程

### 4.1 PR 创建规范

```text
PR 标题格式:
  <type>(<scope>): <description>

示例:
  feat(graph): add requirement clarification node
  fix(auth): resolve token refresh 401 error
  docs(phase-08): add development guide

PR 描述模板:
```

```markdown
## 变更概述

简要描述本次 PR 做了什么。

## 变更类型

- [ ] 新功能 (feat)
- [ ] Bug 修复 (fix)
- [ ] 重构 (refactor)
- [ ] 文档 (docs)
- [ ] 其他

## 关联 Issue

Closes #XXX

## 变更清单

- [ ] 代码变更完成
- [ ] 单元测试通过
- [ ] 集成测试通过
- [ ] Lint 检查通过 (ruff + mypy / eslint + vue-tsc)
- [ ] 文档已更新（如有需要）
- [ ] 数据库变更已生成 Migration 文件（如有需要）
- [ ] API 变更已更新 OpenAPI 文档（如有需要）

## 测试说明

- 运行了哪些测试
- 测试结果

## 截图 / 录制（前端变更）

| 变更前 | 变更后 |
|--------|--------|
| ...    | ...    |

## 审查要点

- [ ] 架构合规性（四层架构/Graph/MCP 规范）
- [ ] 代码质量（命名/类型/日志/异常）
- [ ] 安全审查（SQL 注入/XSS/权限）
- [ ] 性能审查（N+1/缓存/超时）
```

### 4.2 PR 生命周期

```mermaid
stateDiagram-v2
    [*] --> Draft: 创建 Draft PR
    Draft --> Ready: 完成开发 + 自测通过
    Ready --> Review: 请求 Review
    Review --> ChangesRequested: Reviewer 提出修改意见
    Review --> Approved: Reviewer 批准
    ChangesRequested --> Review: 修改完成后重新请求
    Approved --> Merging: 满足合并条件
    Merging --> CI_Passing: CI 检查通过
    CI_Passing --> Merged: Merge 到目标分支
    Merged --> [*]

    note right of Review
        至少 1 人 Approve
        所有 CI 通过
        无未解决的 Conversation
    end note
```

### 4.3 PR 合并条件

```text
必须满足以下全部条件才能合并:

1. 至少 1 名 Reviewer Approve
2. 所有 CI 检查通过（Lint / Test / Type Check）
3. 无未解决的 Review Conversation
4. 无合并冲突
5. 代码覆盖率不低于阈值
6. 没有 TODO/FIXME 标记未关联 Issue
```

### 4.4 合并策略

| 分支 | 合并策略 | 理由 |
|------|----------|------|
| feature → develop | **Squash Merge** | 保持 develop 历史清晰，一条 PR 一个 commit |
| release → main | **Merge Commit** | 保留完整发布历史 |
| release → develop | **Merge Commit** | 确保 develop 与 main 同步 |
| hotfix → main | **Merge Commit** | 保留完整修复历史 |
| hotfix → develop | **Merge Commit** | 确保同步 |

### 4.5 合并命令

```bash
# feature → develop (Squash Merge)
gh pr merge <PR_NUMBER> --squash --delete-branch

# release → main (Merge Commit)
gh pr merge <PR_NUMBER> --merge

# 手动合并（解决冲突场景）
git checkout develop
git merge --squash feature/xx-xxx
git commit -m "feat(scope): description"
git push origin develop
```

---

## 5. 版本标签管理

### 5.1 语义化版本号

```text
格式: vMAJOR.MINOR.PATCH

MAJOR: 不兼容的 API 修改
MINOR: 向后兼容的功能新增
PATCH: 向后兼容的 Bug 修复

示例:
  v0.1.0 → 初始开发版本
  v0.2.0 → 新增 Supplier Graph（向后兼容）
  v0.2.1 → 修复登录 Bug
  v1.0.0 → 第一个正式发布版本
```

### 5.2 打标签

```bash
# 创建标签
git tag -a v0.1.0 -m "Release v0.1.0: Auth + Main Graph + Requirement Graph"

# 推送标签
git push origin v0.1.0

# 推送所有标签
git push origin --tags

# 删除标签
git tag -d v0.1.0
git push origin --delete v0.1.0

# 查看标签
git tag -l            # 列表
git show v0.1.0       # 详情
```

### 5.3 标签注释格式

```text
Release vX.Y.Z: <简短描述>

新增功能:
  - feat 1
  - feat 2

Bug 修复:
  - fix 1

Breaking Changes:
  - change 1 (如有)
```

---

## 6. Git Hooks（Pre-commit）

### 6.1 Pre-commit 配置

```yaml
# .pre-commit-config.yaml

repos:
  # Python Lint & Format
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.5.0
    hooks:
      - id: ruff
        args: [--fix]
        files: ^backend/
      - id: ruff-format
        files: ^backend/

  # Python Type Check
  - repo: local
    hooks:
      - id: mypy
        name: mypy
        entry: uv run mypy backend/
        language: system
        pass_filenames: false
        files: ^backend/

  # 前端 Lint & Format
  - repo: local
    hooks:
      - id: eslint
        name: eslint
        entry: bash -c 'cd frontend && npx eslint src/ --ext .ts,.vue'
        language: system
        pass_filenames: false
        files: ^frontend/

      - id: prettier
        name: prettier
        entry: bash -c 'cd frontend && npx prettier --check "src/**/*.{ts,vue,css}"'
        language: system
        pass_filenames: false
        files: ^frontend/

  # 通用检查
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-json
      - id: check-toml
      - id: detect-private-key              # 防止私钥提交
      - id: check-added-large-files
        args: [--maxkb=500]
```

### 6.2 安装 Pre-commit

```bash
# 安装
pre-commit install

# 手动运行检查所有文件
pre-commit run --all-files

# 跳过 hooks（紧急情况，需要注释说明原因）
git commit --no-verify -m "chore: emergency hotfix - pre-commit skipped due to ..."
```

---

## 7. .gitignore 配置

```gitignore
# .gitignore

# ── Python ──
__pycache__/
*.py[cod]
*.pyo
*.egg-info/
dist/
build/
.venv/
*.egg

# ── Node ──
node_modules/
frontend/dist/
frontend/.vite/

# ── Environment ──
.env
.env.local
.env.*.local

# ── IDE ──
.idea/
*.swp
*.swo
*~
.DS_Store
Thumbs.db

# ── Testing ──
.pytest_cache/
.coverage
htmlcov/
coverage/
frontend/coverage/

# ── Logs ──
logs/
*.log

# ── Database ──
*.db
*.sqlite
*.sqlite3
dump.sql

# ── Docker ──
docker-compose.override.yml

# ── OS ──
Desktop.ini
$RECYCLE.BIN/
```

---

## 8. 冲突解决策略

### 8.1 合并冲突处理流程

```text
1. 拉取最新目标分支
   git fetch origin develop

2. 合并目标分支到当前分支
   git merge origin/develop

3. 如有冲突:
   a. 查看冲突文件: git status
   b. 打开冲突文件，手动解决标记 (<<<<<<< / ======= / >>>>>>>)
   c. 标记为已解决: git add <file>
   d. 完成合并: git commit

4. 推送到远程
   git push origin feature/xx-xxx
```

### 8.2 冲突解决原则

```text
1. 与同事沟通: 不理解的代码不要删除或覆盖，先询问原作者
2. 保留双方意图: 尽量合并而非二选一
3. 测试验证: 解决冲突后完整运行测试套件
4. 不修改不相关代码: 只解决冲突标记内的代码
```

---

## 9. 禁止事项

```
严禁向 main 分支直接推送。
严禁向 develop 分支直接推送。
严禁 git push --force 到 main/develop 分支。
严禁未经 Review 直接合入 PR。
严禁在 Commit Message 中使用纯中文 title。
严禁提交未完成工作的代码（WIP 除外，用 Draft PR）。
严禁提交包含 API Key、密码、Token 的代码。
严禁提交大文件（> 500KB，除必要资源文件）。
严禁使用 git commit --amend 修改已推送的提交。
严禁使用 git rebase 修改共享分支的历史。
严禁在 .gitignore 中包含 .env.example。
```

---

## 10. Mermaid Git 工作流全景

```mermaid
graph TB
    subgraph "长期分支"
        MAIN["main<br/>生产就绪"]
        DEV["develop<br/>开发主线"]
    end

    subgraph "短期分支"
        FEAT["feature/*<br/>功能开发"]
        BUGFIX["bugfix/*<br/>Bug 修复"]
        RELEASE["release/*<br/>发布准备"]
        HOTFIX["hotfix/*<br/>紧急修复"]
    end

    MAIN -->|"创建"| DEV
    DEV -->|"创建"| FEAT
    DEV -->|"创建"| BUGFIX
    DEV -->|"创建"| RELEASE
    MAIN -->|"创建"| HOTFIX

    FEAT -->|"Squash Merge"| DEV
    BUGFIX -->|"Squash Merge"| DEV
    RELEASE -->|"Merge Commit"| MAIN
    RELEASE -->|"Merge Commit"| DEV
    HOTFIX -->|"Merge Commit"| MAIN
    HOTFIX -->|"Merge Commit"| DEV

    MAIN -->|"Tag vX.Y.Z"| TAG["Version Tags"]

    style MAIN fill:#fce4ec
    style DEV fill:#e8f5e9
    style FEAT fill:#e3f2fd
    style RELEASE fill:#fff3e0
    style HOTFIX fill:#ffebee
```

---

## 11. AI Coding Constraints

```
Git 分支操作必须严格遵循本文档定义的分支模型。
Commit Message 必须遵循 Conventional Commits 格式。
所有合入 develop 的代码必须经过 Squash Merge。
所有合入 main 的代码必须经过 Merge Commit 并打 Tag。
Pre-commit Hooks 不得被跳过（紧急情况需注释说明并创建 Issue 跟踪）。
.gitignore 不得被修改以提交应忽略的文件。
```
