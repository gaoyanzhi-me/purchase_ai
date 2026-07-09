# 01 测试规范

> **文档版本:** v1.0
>
> **所属阶段:** Phase 08 — Development Specification
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / Phase 03 全部文档 / Phase 04 全部文档
>
> **冻结原则:** 本文档定义的测试策略、框架选择、覆盖率要求为最终版本，所有测试代码严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改测试框架（pytest / pytest-asyncio / TestClient / vitest）。
严禁修改测试目录结构（tests/）。
严禁降低覆盖率要求（后端 >= 85%，前端 >= 80%）。
严禁跳过 Repository 层的数据库测试（必须使用真实 MySQL Test 或 SQLite 内存）。
严禁在 Graph 测试中直接调用真实 MCP Server（必须 Mock）。
严禁在 E2E 测试中包含真实外部依赖。
所有测试必须可独立运行且顺序无关。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台的完整测试体系，包括：

- 测试框架与工具选型
- 测试目录结构
- 单元测试规范（Repository / Service / DTO / Utils）
- 集成测试规范（API / Graph / MCP）
- E2E 测试规范
- Mock 策略
- 测试数据与 Fixture 管理
- 测试覆盖率要求
- CI 测试执行规范

AI 依据本文档可生成完整测试代码。

---

## 2. 测试框架与工具

### 2.1 后端（Python）

| 类别 | 工具 | 版本 | 用途 |
|------|------|------|------|
| 测试框架 | pytest | >= 8.x | 核心测试框架 |
| 异步支持 | pytest-asyncio | >= 0.23.x | async test 支持 |
| HTTP 测试 | httpx.AsyncClient (TestClient) | 内置于 FastAPI | API 集成测试 |
| Mock | unittest.mock | 标准库 | Mock MCP Server / 外部服务 |
| 覆盖率 | pytest-cov | >= 5.x | 代码覆盖率 |
| 数据库测试 | SQLAlchemy | 2.x | 真实 MySQL Test DB 或 SQLite 内存 |

### 2.2 前端（TypeScript / Vue3）

| 类别 | 工具 | 版本 | 用途 |
|------|------|------|------|
| 测试框架 | vitest | >= 2.x | 核心测试框架 |
| 组件测试 | @vue/test-utils | >= 2.x | Vue 组件挂载与交互 |
| DOM 环境 | jsdom | latest | 模拟浏览器 DOM |
| Mock | vitest mock / msw | >= 2.x | API Mock / SSE Mock |
| 覆盖率 | vitest coverage (c8) | 内置 | 代码覆盖率 |
| E2E | Playwright | >= 1.45.x | 端到端浏览器测试 |

---

## 3. 测试目录结构

### 3.1 后端测试目录

```text
backend/
├── tests/
│   ├── __init__.py
│   ├── conftest.py                          # 全局 Fixture（DB Session / TestClient / Mock MCP）
│   │
│   ├── unit/                                 # 单元测试
│   │   ├── __init__.py
│   │   ├── repository/
│   │   │   ├── __init__.py
│   │   │   ├── test_user_repository.py       # UserRepository CRUD 测试
│   │   │   ├── test_session_repository.py    # SessionRepository CRUD 测试
│   │   │   └── test_memory_repository.py     # MemoryRepository CRUD 测试
│   │   ├── service/
│   │   │   ├── __init__.py
│   │   │   ├── test_auth_service.py          # AuthService 逻辑测试
│   │   │   └── test_chat_service.py          # ChatService 逻辑测试
│   │   ├── dto/
│   │   │   ├── __init__.py
│   │   │   └── test_dto_validation.py        # DTO Pydantic 校验测试
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── test_jwt.py                   # JWT 工具测试
│   │       └── test_exceptions.py            # 全局异常测试
│   │
│   ├── integration/                          # 集成测试
│   │   ├── __init__.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── test_auth_api.py              # 登录/刷新 Token API 测试
│   │   │   └── test_chat_api.py              # 对话流式 SSE API 测试
│   │   ├── graph/
│   │   │   ├── __init__.py
│   │   │   ├── test_main_graph.py            # Main Graph 调度测试
│   │   │   ├── test_requirement_graph.py     # Requirement Sub Graph 测试
│   │   │   ├── test_supplier_graph.py        # Supplier Sub Graph 测试
│   │   │   └── test_three_way_match_graph.py # ThreeWayMatch Sub Graph 测试
│   │   └── mcp/
│   │       ├── __init__.py
│   │       └── test_mcp_gateway.py           # MCP Gateway 集成测试
│   │
│   ├── e2e/                                  # E2E 测试
│   │   ├── __init__.py
│   │   └── test_full_flow.py                 # 完整对话流程 E2E 测试
│   │
│   └── fixtures/                             # 测试数据
│       ├── __init__.py
│       ├── users.json                        # 用户测试数据
│       ├── purchase_orders.json              # 采购订单测试数据
│       └── invoices.json                     # 发票测试数据
```

### 3.2 前端测试目录

```text
frontend/
├── src/
│   └── __tests__/                            # 与源码同目录的测试
│       ├── setup.ts                          # vitest 全局 setup
│       ├── components/
│       │   ├── ChatPanel.test.ts             # 聊天面板组件测试
│       │   ├── MessageBubble.test.ts         # 消息气泡组件测试
│       │   └── FileUpload.test.ts            # 文件上传组件测试
│       ├── views/
│       │   ├── ChatView.test.ts              # 聊天页面测试
│       │   └── LoginView.test.ts             # 登录页面测试
│       ├── stores/
│       │   ├── auth.test.ts                  # Auth Store 测试
│       │   └── chat.test.ts                  # Chat Store 测试
│       └── utils/
│           ├── sse.test.ts                   # SSE 客户端工具测试
│           └── api.test.ts                   # Axios 封装测试
│
├── e2e/                                      # Playwright E2E 测试
│   ├── login.spec.ts                         # 登录流程 E2E
│   ├── chat.spec.ts                          # 对话流程 E2E
│   └── file-upload.spec.ts                   # 文件上传 E2E
│
└── vitest.config.ts                          # vitest 配置
```

---

## 4. 单元测试规范

### 4.1 通用规则

```python
# ── 命名规范 ──
# 测试文件: test_<target_module>.py
# 测试类: Test<TargetClass>
# 测试方法: test_<scenario>_<expected_behavior>
# 示例: test_user_login_success / test_user_login_invalid_password

# ── 测试结构（AAA 模式）──
# Arrange → Act → Assert

# ── 独立性要求 ──
# 每个测试函数必须独立，不依赖其他测试的执行顺序
# 共享的初始化逻辑放入 conftest.py 的 Fixture
```

### 4.2 Repository 层测试

使用 SQLite 内存数据库进行 Repository 层测试。

```python
# backend/tests/unit/repository/test_user_repository.py

import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from repository.user_repository import UserRepository
from model.user import User


@pytest.fixture
async def db_session():
    """创建 SQLite 内存数据库的 Session Fixture"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(User.metadata.create_all)

    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
class TestUserRepository:
    """UserRepository CRUD 测试"""

    async def test_create_user_success(self, db_session: AsyncSession):
        """Arrange"""
        repo = UserRepository(db_session)
        user = User(username="admin", password_hash="hashed_xxx", is_active=True)

        """Act"""
        created = await repo.create(user)

        """Assert"""
        assert created.id is not None
        assert created.username == "admin"
        assert created.is_active is True

    async def test_get_by_username_found(self, db_session: AsyncSession):
        """Arrange"""
        repo = UserRepository(db_session)
        user = User(username="admin", password_hash="hashed_xxx")
        await repo.create(user)

        """Act"""
        result = await repo.get_by_username("admin")

        """Assert"""
        assert result is not None
        assert result.username == "admin"

    async def test_get_by_username_not_found(self, db_session: AsyncSession):
        """Arrange"""
        repo = UserRepository(db_session)

        """Act"""
        result = await repo.get_by_username("nonexistent")

        """Assert"""
        assert result is None

    async def test_get_by_id_found(self, db_session: AsyncSession):
        """测试完 get by username 后测试 get by id"""
        ...

    async def test_get_by_id_not_found(self, db_session: AsyncSession):
        ...

    async def test_update_user_success(self, db_session: AsyncSession):
        ...

    async def test_delete_user_success(self, db_session: AsyncSession):
        ...
```

### 4.3 Repository 测试覆盖清单

每个 Repository 必须覆盖：

| 场景 | 覆盖项 |
|------|--------|
| CREATE | 正常创建、重复主键、必填字段缺失、字段长度超限 |
| READ | 单条查询存在、单条查询不存在、列表查询空、列表查询有数据、分页边界 |
| UPDATE | 正常更新、更新不存在记录、并发更新 |
| DELETE | 正常删除、删除不存在记录、级联删除（如有关联数据） |

### 4.4 Service 层测试

Service 层测试使用 Mock Repository，不连接真实数据库。

```python
# backend/tests/unit/service/test_auth_service.py

import pytest
from unittest.mock import AsyncMock, patch
from service.auth_service import AuthService
from dto.auth_dto import LoginRequest, TokenResponse
from exceptions import AuthenticationError


@pytest.mark.asyncio
class TestAuthService:
    """AuthService 单元测试"""

    @pytest.fixture
    def mock_user_repo(self):
        """Mock UserRepository"""
        mock = AsyncMock()
        return mock

    @pytest.fixture
    def auth_service(self, mock_user_repo):
        return AuthService(user_repo=mock_user_repo)

    async def test_login_success(self, auth_service: AuthService, mock_user_repo):
        """正常登录成功"""
        """Arrange"""
        from model.user import User
        mock_user = User(
            id=1,
            username="admin",
            password_hash="$2b$12$hashed_correct_password",
            is_active=True,
        )
        mock_user_repo.get_by_username.return_value = mock_user

        """Act"""
        result = await auth_service.login(
            LoginRequest(username="admin", password="correct_password")
        )

        """Assert"""
        assert result.access_token is not None
        assert result.token_type == "bearer"

    async def test_login_user_not_found(self, auth_service: AuthService, mock_user_repo):
        """用户不存在"""
        """Arrange"""
        mock_user_repo.get_by_username.return_value = None

        """Act & Assert"""
        with pytest.raises(AuthenticationError, match="用户名或密码错误"):
            await auth_service.login(
                LoginRequest(username="ghost", password="any")
            )

    async def test_login_wrong_password(self, auth_service: AuthService, mock_user_repo):
        """密码错误"""
        ...

    async def test_login_user_disabled(self, auth_service: AuthService, mock_user_repo):
        """账号已禁用"""
        ...

    async def test_refresh_token_success(self, auth_service: AuthService):
        """刷新 Token 成功"""
        ...

    async def test_refresh_token_expired(self, auth_service: AuthService):
        """Refresh Token 已过期"""
        ...
```

### 4.5 DTO 测试

```python
# backend/tests/unit/dto/test_dto_validation.py

import pytest
from pydantic import ValidationError
from dto.auth_dto import LoginRequest
from dto.chat_dto import ChatMessageRequest


class TestLoginRequest:
    """LoginRequest DTO 校验测试"""

    def test_valid_login_request(self):
        dto = LoginRequest(username="admin", password="secret123")
        assert dto.username == "admin"
        assert dto.password == "secret123"

    def test_username_required(self):
        with pytest.raises(ValidationError) as exc:
            LoginRequest(password="secret123")
        assert "username" in str(exc.value)

    def test_password_required(self):
        with pytest.raises(ValidationError) as exc:
            LoginRequest(username="admin")
        assert "password" in str(exc.value)

    def test_username_min_length(self):
        with pytest.raises(ValidationError) as exc:
            LoginRequest(username="ab", password="secret123")
        assert "username" in str(exc.value) or "length" in str(exc.value).lower()

    def test_password_min_length(self):
        with pytest.raises(ValidationError) as exc:
            LoginRequest(username="admin", password="123")
        assert "password" in str(exc.value) or "length" in str(exc.value).lower()
```

### 4.6 前端组件测试

```typescript
// frontend/src/__tests__/components/ChatPanel.test.ts

import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import { createTestingPinia } from "@pinia/testing";
import ChatPanel from "@/components/ChatPanel.vue";

describe("ChatPanel", () => {
  const createWrapper = (props = {}) => {
    return mount(ChatPanel, {
      props: {
        sessionId: "test-session-001",
        ...props,
      },
      global: {
        plugins: [
          createTestingPinia({
            createSpy: vi.fn,
            initialState: {
              chat: {
                messages: [],
                isLoading: false,
              },
            },
          }),
        ],
        stubs: {
          MessageBubble: true,
          ChatInput: true,
        },
      },
    });
  };

  it("正常渲染聊天面板", () => {
    const wrapper = createWrapper();
    expect(wrapper.find(".chat-panel").exists()).toBe(true);
  });

  it("不传 sessionId 时不渲染", () => {
    const wrapper = createWrapper({ sessionId: "" });
    expect(wrapper.find(".chat-panel").exists()).toBe(false);
  });

  it("加载中状态显示 Loading 指示器", () => {
    const wrapper = mount(ChatPanel, {
      props: { sessionId: "test-session-001" },
      global: {
        plugins: [
          createTestingPinia({
            createSpy: vi.fn,
            initialState: {
              chat: {
                messages: [],
                isLoading: true,
              },
            },
          }),
        ],
        stubs: {
          MessageBubble: true,
          ChatInput: true,
        },
      },
    });
    expect(wrapper.find(".loading-indicator").exists()).toBe(true);
  });

  it("空消息列表显示空状态", () => {
    const wrapper = createWrapper();
    expect(wrapper.find(".empty-state").exists()).toBe(true);
    expect(wrapper.find(".empty-state").text()).toBe("开始新的对话");
  });

  it("有消息时渲染消息列表", () => {
    const wrapper = mount(ChatPanel, {
      props: { sessionId: "test-session-001" },
      global: {
        plugins: [
          createTestingPinia({
            createSpy: vi.fn,
            initialState: {
              chat: {
                messages: [
                  { id: "1", role: "user", content: "你好" },
                  { id: "2", role: "assistant", content: "你好！请问有什么可以帮助您的？" },
                ],
                isLoading: false,
              },
            },
          }),
        ],
      },
    });
    // stubs rendering message-bubble for each message
    const bubbles = wrapper.findAllComponents({ name: "MessageBubble" });
    expect(bubbles).toHaveLength(2);
  });

  it("错误状态显示错误信息", () => {
    const wrapper = mount(ChatPanel, {
      props: { sessionId: "test-session-001" },
      global: {
        plugins: [
          createTestingPinia({
            createSpy: vi.fn,
            initialState: {
              chat: {
                messages: [],
                isLoading: false,
                error: "网络连接失败，请重试",
              },
            },
          }),
        ],
      },
    });
    expect(wrapper.find(".error-message").exists()).toBe(true);
    expect(wrapper.find(".error-message").text()).toContain("网络连接失败");
  });
});
```

### 4.7 前端 Pinia Store 测试

```typescript
// frontend/src/__tests__/stores/auth.test.ts

import { describe, it, expect, beforeEach, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import { useAuthStore } from "@/stores/auth";

// Mock API 模块
vi.mock("@/utils/api", () => ({
  apiClient: {
    post: vi.fn(),
  },
}));

import { apiClient } from "@/utils/api";

describe("AuthStore", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    localStorage.clear();
  });

  it("初始状态未登录", () => {
    const store = useAuthStore();
    expect(store.isLoggedIn).toBe(false);
    expect(store.accessToken).toBeNull();
    expect(store.username).toBeNull();
  });

  it("登录成功更新状态", async () => {
    const mockTokenResponse = {
      access_token: "eyJhbGciOi...",
      refresh_token: "eyJhbGciOi...",
      token_type: "bearer",
      username: "admin",
    };

    vi.mocked(apiClient.post).mockResolvedValueOnce({
      data: mockTokenResponse,
    });

    const store = useAuthStore();
    await store.login("admin", "password123");

    expect(store.isLoggedIn).toBe(true);
    expect(store.accessToken).toBe("eyJhbGciOi...");
    expect(store.username).toBe("admin");
    expect(localStorage.getItem("access_token")).toBe("eyJhbGciOi...");
  });

  it("登录失败状态不变", async () => {
    vi.mocked(apiClient.post).mockRejectedValueOnce(
      new Error("用户名或密码错误")
    );

    const store = useAuthStore();

    await expect(store.login("admin", "wrong_password")).rejects.toThrow();

    expect(store.isLoggedIn).toBe(false);
    expect(store.accessToken).toBeNull();
  });

  it("登出清除所有状态", async () => {
    const store = useAuthStore();
    store.accessToken = "some_token";
    store.username = "admin";
    store.isLoggedIn = true;
    localStorage.setItem("access_token", "some_token");

    store.logout();

    expect(store.isLoggedIn).toBe(false);
    expect(store.accessToken).toBeNull();
    expect(store.username).toBeNull();
    expect(localStorage.getItem("access_token")).toBeNull();
  });

  it("从 localStorage 恢复 Token", () => {
    localStorage.setItem("access_token", "saved_token");

    const store = useAuthStore();
    store.restoreToken();

    expect(store.accessToken).toBe("saved_token");
  });
});
```

---

## 5. 集成测试规范

### 5.1 API 集成测试

使用 FastAPI TestClient + 真实数据库（SQLite 内存）进行 API 集成测试。

```python
# backend/tests/integration/api/test_auth_api.py

import pytest
from httpx import AsyncClient, ASGITransport
from main import create_app
from settings import Settings


@pytest.fixture
async def app():
    """创建测试 App"""
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        secret_key="test_secret_key_for_testing",
        access_token_expire_minutes=30,
    )
    app = create_app(settings)
    return app


@pytest.fixture
async def client(app):
    """创建 TestClient"""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest.mark.asyncio
class TestAuthAPI:
    """Auth API 集成测试"""

    async def test_login_success_returns_tokens(self, client: AsyncClient):
        """正常登录返回 Token"""
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "Admin@123"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_invalid_credentials_returns_401(self, client: AsyncClient):
        """错误密码返回 401"""
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "wrong_password"},
        )

        assert response.status_code == 401
        data = response.json()
        assert data["error_code"] == "AUTH_INVALID_CREDENTIALS"

    async def test_login_missing_fields_returns_422(self, client: AsyncClient):
        """缺少字段返回 422"""
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin"},
        )

        assert response.status_code == 422

    async def test_refresh_token_success(self, client: AsyncClient):
        """刷新 Token 成功"""
        # 先登录获取 refresh_token
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "Admin@123"},
        )
        refresh_token = login_resp.json()["refresh_token"]

        # 刷新 Token
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
```

### 5.2 Graph 集成测试

Graph 测试核心原则：**Mock 所有外部依赖（MCP Server / LLM / 数据库），仅测试 Graph 流程逻辑。**

```python
# backend/tests/integration/graph/test_requirement_graph.py

import pytest
from unittest.mock import AsyncMock, patch
from graph.requirement_graph import RequirementGraph
from graph.state import RequirementState


@pytest.fixture
def mock_mcp_gateway():
    """Mock MCP Gateway"""
    mock = AsyncMock()
    # 模拟 MCP 返回数据
    mock.call_tool.return_value = {
        "status": "success",
        "data": {
            "items": [
                {"name": "办公电脑", "spec": "ThinkPad X1", "price": 8000},
            ]
        }
    }
    return mock


@pytest.fixture
def mock_llm():
    """Mock LLM 调用"""
    mock = AsyncMock()
    mock.ainvoke.return_value = {
        "content": "根据您提到的需求，我建议选择 ThinkPad X1 Carbon，预算合理。"
    }
    return mock


@pytest.mark.asyncio
class TestRequirementGraph:
    """Requirement Sub Graph 集成测试"""

    async def test_requirement_clarification_flow(
        self, mock_mcp_gateway, mock_llm
    ):
        """测试需求澄清完整流程"""
        """Arrange"""
        graph = RequirementGraph(
            mcp_gateway=mock_mcp_gateway,
            llm=mock_llm,
        )

        initial_state = RequirementState(
            session_id="test-session-001",
            user_message="我需要采购 10 台办公电脑",
            history=[],
        )

        """Act"""
        result = await graph.ainvoke(initial_state)

        """Assert"""
        assert result["status"] == "completed"
        assert result["clarified_requirement"] is not None
        assert len(result["clarified_requirement"]) > 0

    async def test_context_prepare_calls_mcp(self, mock_mcp_gateway, mock_llm):
        """Context Prepare 节点调用 MCP"""
        """Arrange"""
        graph = RequirementGraph(
            mcp_gateway=mock_mcp_gateway,
            llm=mock_llm,
        )

        state = RequirementState(
            session_id="test-session-001",
            user_message="我需要采购 10 台办公电脑",
            history=[],
        )

        """Act"""
        result = await graph.ainvoke(state)

        """Assert"""
        mock_mcp_gateway.call_tool.assert_called()
        # 验证调用了 ERP MCP 的 query_products
        call_args = mock_mcp_gateway.call_tool.call_args
        assert "query_products" in str(call_args)

    async def test_retry_on_mcp_failure(self, mock_mcp_gateway, mock_llm):
        """MCP 调用失败时触发重试"""
        """Arrange"""
        # 前 2 次失败，第 3 次成功
        mock_mcp_gateway.call_tool.side_effect = [
            Exception("Connection timeout"),
            Exception("Connection timeout"),
            {"status": "success", "data": {"items": []}},
        ]

        graph = RequirementGraph(
            mcp_gateway=mock_mcp_gateway,
            llm=mock_llm,
        )

        state = RequirementState(
            session_id="test-session-001",
            user_message="采购 10 台电脑",
            history=[],
        )

        """Act"""
        result = await graph.ainvoke(state)

        """Assert"""
        assert result["status"] == "completed"
        assert mock_mcp_gateway.call_tool.call_count == 3

    async def test_streaming_yields_events(self, mock_mcp_gateway, mock_llm):
        """Streaming 模式输出事件"""
        """Arrange"""
        graph = RequirementGraph(
            mcp_gateway=mock_mcp_gateway,
            llm=mock_llm,
        )

        state = RequirementState(
            session_id="test-session-001",
            user_message="采购 10 台电脑",
            history=[],
        )

        """Act"""
        events = []
        async for event in graph.astream(state):
            events.append(event)

        """Assert"""
        assert len(events) > 0
        # 验证事件类型
        event_types = [e.get("type") for e in events if "type" in e]
        assert "reasoning" in event_types or "token" in event_types

    async def test_empty_user_message_handled(self, mock_mcp_gateway, mock_llm):
        """空消息被正确处理"""
        """Arrange"""
        graph = RequirementGraph(
            mcp_gateway=mock_mcp_gateway,
            llm=mock_llm,
        )

        state = RequirementState(
            session_id="test-session-001",
            user_message="",
            history=[],
        )

        """Act"""
        result = await graph.ainvoke(state)

        """Assert"""
        assert "error" in result
        assert "empty" in str(result["error"]).lower()
```

### 5.3 MCP Gateway 集成测试

```python
# backend/tests/integration/mcp/test_mcp_gateway.py

import pytest
from unittest.mock import AsyncMock, patch
from mcp.mcp_gateway import MCPGateway


@pytest.mark.asyncio
class TestMCPGateway:
    """MCP Gateway 集成测试"""

    @pytest.fixture
    def mcp_gateway(self):
        """创建带有 Mock MCP Servers 的 Gateway"""
        mock_erp = AsyncMock()
        mock_erp.name = "erp_mcp"
        mock_erp.list_tools.return_value = [
            {"name": "query_products", "description": "查询产品"},
            {"name": "create_purchase_order", "description": "创建采购订单"},
        ]

        mock_srm = AsyncMock()
        mock_srm.name = "srm_mcp"
        mock_srm.list_tools.return_value = [
            {"name": "search_suppliers", "description": "搜索供应商"},
        ]

        gateway = MCPGateway()
        gateway.register_server(mock_erp)
        gateway.register_server(mock_srm)
        return gateway

    async def test_list_all_tools(self, mcp_gateway: MCPGateway):
        """列出所有注册的 MCP Tools"""
        tools = await mcp_gateway.list_all_tools()

        assert len(tools) == 3
        tool_names = [t["name"] for t in tools]
        assert "query_products" in tool_names
        assert "search_suppliers" in tool_names

    async def test_call_tool_success(self, mcp_gateway: MCPGateway):
        """调用 Tool 成功"""
        result = await mcp_gateway.call_tool(
            tool_name="query_products",
            arguments={"keyword": "电脑", "limit": 10},
        )

        assert result["status"] == "success"

    async def test_call_unknown_tool_raises_error(self, mcp_gateway: MCPGateway):
        """调用不存在的 Tool 抛出异常"""
        with pytest.raises(ValueError, match="Unknown tool"):
            await mcp_gateway.call_tool(
                tool_name="nonexistent_tool",
                arguments={},
            )

    async def test_timeout_handling(self, mcp_gateway: MCPGateway):
        """MCP 超时处理"""
        ...

    async def test_retry_on_failure(self, mcp_gateway: MCPGateway):
        """MCP 失败重试"""
        ...
```

---

## 6. E2E 测试规范

### 6.1 后端 E2E

后端 E2E 测试覆盖完整对话流程：登录 → 创建 Session → 发送消息 → 接收 SSE 流 → 验证响应。

```python
# backend/tests/e2e/test_full_flow.py

import pytest
import json
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
class TestFullChatFlow:
    """完整对话流程 E2E"""

    async def test_full_login_chat_flow(self, client: AsyncClient):
        """完整登录 + 对话流程"""
        # Step 1: 登录
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "Admin@123"},
        )
        assert login_resp.status_code == 200
        access_token = login_resp.json()["access_token"]

        headers = {"Authorization": f"Bearer {access_token}"}

        # Step 2: 创建 Session
        session_resp = await client.post(
            "/api/v1/chat/sessions",
            headers=headers,
            json={"title": "采购咨询"},
        )
        assert session_resp.status_code == 201
        session_id = session_resp.json()["session_id"]

        # Step 3: 发送消息（SSE 流式）
        async with client.stream(
            "POST",
            "/api/v1/chat/stream",
            headers=headers,
            json={
                "session_id": session_id,
                "message": "需要采购 10 台办公电脑",
            },
        ) as stream:
            assert stream.status_code == 200

            events = []
            async for line in stream.aiter_lines():
                if line.startswith("data: "):
                    data = json.loads(line[6:])
                    events.append(data)

            assert len(events) > 0
            # 验证至少包含 reasoning 和 final 事件
            event_types = [e.get("type") for e in events]
            assert "final" in event_types or "done" in event_types

        # Step 4: 验证 Session 历史
        history_resp = await client.get(
            f"/api/v1/chat/sessions/{session_id}/messages",
            headers=headers,
        )
        assert history_resp.status_code == 200
        messages = history_resp.json()
        assert len(messages) >= 2  # user + assistant
```

### 6.2 前端 E2E（Playwright）

```typescript
// frontend/e2e/login.spec.ts

import { test, expect } from "@playwright/test";

test.describe("登录页面 E2E", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("http://localhost:5173/login");
  });

  test("正常登录流程", async ({ page }) => {
    // 填写用户名和密码
    await page.fill('input[placeholder="用户名"]', "admin");
    await page.fill('input[placeholder="密码"]', "Admin@123");

    // 点击登录按钮
    await page.click('button:has-text("登录")');

    // 验证跳转到聊天页面
    await page.waitForURL("**/chat");
    expect(page.url()).toContain("/chat");
  });

  test("错误密码显示错误提示", async ({ page }) => {
    await page.fill('input[placeholder="用户名"]', "admin");
    await page.fill('input[placeholder="密码"]', "wrong_password");
    await page.click('button:has-text("登录")');

    // 验证错误提示
    const errorMsg = page.locator(".el-message--error");
    await expect(errorMsg).toBeVisible();
    await expect(errorMsg).toContainText("用户名或密码错误");
  });

  test("空表单提交验证", async ({ page }) => {
    await page.click('button:has-text("登录")');

    // 验证表单验证提示
    const usernameError = page.locator(".el-form-item__error").first();
    await expect(usernameError).toBeVisible();
  });
});
```

```typescript
// frontend/e2e/chat.spec.ts

import { test, expect } from "@playwright/test";

test.describe("聊天页面 E2E", () => {
  test.beforeEach(async ({ page }) => {
    // 先登录
    await page.goto("http://localhost:5173/login");
    await page.fill('input[placeholder="用户名"]', "admin");
    await page.fill('input[placeholder="密码"]', "Admin@123");
    await page.click('button:has-text("登录")');
    await page.waitForURL("**/chat");
  });

  test("发送消息并接收回复", async ({ page }) => {
    // 输入消息
    await page.fill(
      'textarea[placeholder="请输入您的采购需求"]',
      "我需要采购 10 台办公电脑"
    );

    // 发送
    await page.click('button[aria-label="发送"]');

    // 验证用户消息出现在对话中
    await expect(page.locator(".message-bubble.user")).toBeVisible();

    // 验证 AI 回复出现（流式输出完成）
    await expect(page.locator(".message-bubble.assistant")).toBeVisible({
      timeout: 30000,
    });
  });

  test("创建新对话", async ({ page }) => {
    await page.click('button:has-text("新建对话")');

    // 验证新对话开始
    await expect(page.locator(".empty-state")).toBeVisible();
  });

  test("切换历史对话", async ({ page }) => {
    // 点击侧边栏的历史对话
    const historyItem = page.locator(".session-item").first();
    await historyItem.click();

    // 验证消息加载
    await expect(page.locator(".message-bubble").first()).toBeVisible();
  });
});
```

---

## 7. Mock 策略

### 7.1 Mock 层级决策树

```mermaid
graph TD
    Q["什么类型的测试?"]
    Q -->|单元测试| U["Mock 所有外部依赖<br/>数据库 / MCP / LLM / Redis"]
    Q -->|集成测试| I["Mock 外部服务<br/>MCP / LLM 用 Mock<br/>数据库用 SQLite 内存"]
    Q -->|E2E 测试| E["只 Mock 不可控外部<br/>第三方 API 用 Sandbox<br/>其余全部真实"]

    style Q fill:#e1f5fe
    style U fill:#fff3e0
    style I fill:#e8f5e9
    style E fill:#fce4ec
```

### 7.2 Python Mock 规范

```python
# ── Mock MCP Server ──
# 使用 unittest.mock.AsyncMock
mock_mcp = AsyncMock()
mock_mcp.call_tool.return_value = {"status": "success", "data": {...}}

# ── Mock LLM ──
# 使用 unittest.mock.AsyncMock 或 patch
mock_llm = AsyncMock()
mock_llm.ainvoke.return_value = AIMessage(content="mock response")

# ── Mock Redis ──
# 使用 fakeredis 或 AsyncMock
mock_redis = AsyncMock()
mock_redis.get.return_value = b'{"key": "value"}'
mock_redis.set.return_value = True

# ── Mock HTTP ──
# 使用 httpx.MockTransport 或 responses
```

### 7.3 前端 Mock 规范

```typescript
// ── Mock API ──
// vitest mock 模块
vi.mock("@/utils/api", () => ({
  apiClient: {
    post: vi.fn(),
    get: vi.fn(),
  },
}));

// ── Mock SSE ──
// vitest mock EventSource
vi.mock("@/utils/sse", () => ({
  createSSEConnection: vi.fn(),
}));

// ── Mock Router ──
// vue-router mock
vi.mock("vue-router", async () => {
  const actual = await vi.importActual("vue-router");
  return { ...actual, useRouter: vi.fn(() => ({ push: vi.fn() })) };
});
```

---

## 8. Test Fixture 与测试数据管理

### 8.1 conftest.py 全局 Fixture

```python
# backend/tests/conftest.py

import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from model.base import Base
from main import create_app
from settings import Settings

# ── 数据库 Fixture ──

@pytest.fixture(scope="session")
def event_loop():
    """创建 session-scoped event loop"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_engine():
    """创建 SQLite 内存数据库引擎"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine):
    """创建数据库 Session"""
    async_session = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session() as session:
        yield session


# ── App Fixture ──

@pytest.fixture
def test_settings():
    """测试用 Settings"""
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        secret_key="test-secret-key-for-testing",
        access_token_expire_minutes=30,
        refresh_token_expire_days=7,
        debug=True,
    )


@pytest.fixture
async def app(test_settings):
    """创建测试 FastAPI App"""
    app = create_app(test_settings)
    return app


@pytest.fixture
async def client(app):
    """创建 HTTP TestClient"""
    from httpx import AsyncClient, ASGITransport
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


# ── Auth Fixture ──

@pytest.fixture
async def auth_headers(client):
    """获取登录后的 auth headers"""
    await client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "Admin@123"},
    )
    # 实际应从数据库查 Token
    return {"Authorization": "Bearer test_access_token_xxx"}


# ── Mock MCP Fixture ──

@pytest.fixture
def mock_mcp_gateway():
    """Mock MCP Gateway（所有 5 个 MCP Server 均返回预设数据）"""
    from unittest.mock import AsyncMock
    mock = AsyncMock()
    mock.call_tool.return_value = {"status": "success", "data": {}}
    return mock
```

### 8.2 测试数据 Fixture 文件

```json
// backend/tests/fixtures/users.json
[
  {
    "username": "admin",
    "password_hash": "$2b$12$mock_hash_for_admin",
    "is_active": true
  },
  {
    "username": "viewer",
    "password_hash": "$2b$12$mock_hash_for_viewer",
    "is_active": false
  }
]
```

```json
// backend/tests/fixtures/purchase_orders.json
[
  {
    "order_number": "PO-2026-001",
    "supplier_name": "供应商A",
    "item_name": "办公电脑",
    "quantity": 10,
    "unit_price": 8000.00,
    "total_amount": 80000.00,
    "status": "pending"
  }
]
```

### 8.3 前端 vitest 全局 Setup

```typescript
// frontend/src/__tests__/setup.ts

import { config } from "@vue/test-utils";
import { createPinia } from "pinia";
import ElementPlus from "element-plus";

// Mock window.matchMedia（jsdom 不支持）
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Mock IntersectionObserver
class MockIntersectionObserver {
  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
}
Object.defineProperty(window, "IntersectionObserver", {
  writable: true,
  value: MockIntersectionObserver,
});

// Mock ResizeObserver
class MockResizeObserver {
  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
}
Object.defineProperty(window, "ResizeObserver", {
  writable: true,
  value: MockResizeObserver,
});

// 全局 Plugin 注册
config.global.plugins = [createPinia(), ElementPlus];
```

---

## 9. 测试覆盖率要求

### 9.1 覆盖率阈值

| 层级 | 行覆盖率 | 分支覆盖率 | 说明 |
|------|----------|------------|------|
| Repository | >= 90% | >= 85% | CRUD 全覆盖 |
| Service | >= 85% | >= 80% | 业务逻辑全覆盖 |
| Graph Node | >= 80% | >= 75% | 图节点逻辑 |
| API Route | >= 85% | >= 80% | 请求/响应路径 |
| DTO | >= 95% | >= 90% | Pydantic 校验 |
| Utils | >= 90% | >= 85% | 工具函数 |
| **后端总计** | **>= 85%** | **>= 80%** | — |
| Vue Components | >= 75% | >= 70% | 组件渲染 |
| Pinia Stores | >= 85% | >= 80% | 状态管理 |
| Utils | >= 85% | >= 80% | 前端工具函数 |
| **前端总计** | **>= 80%** | **>= 75%** | — |

### 9.2 覆盖率配置

#### 后端 pytest-cov 配置

```toml
# backend/pyproject.toml

[tool.pytest.ini_options]
addopts = [
    "-v",
    "--tb=short",
    "--strict-markers",
    "--cov=backend",
    "--cov-report=term-missing",
    "--cov-report=html",
    "--cov-report=xml",
    "--cov-fail-under=85",
]
testpaths = ["backend/tests"]
asyncio_mode = "auto"

[tool.coverage.run]
source = ["backend"]
omit = [
    "backend/tests/*",
    "backend/migrations/*",
    "backend/main.py",  # 入口文件，由 E2E 覆盖
]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "if __name__ == .__main__.:",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
    "class .*\\bProtocol\\):",
    "@(abc\\.)?abstractmethod",
]
fail_under = 85
```

#### 前端 vitest 覆盖率配置

```typescript
// frontend/vitest.config.ts

import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";
import { resolve } from "path";

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      "@": resolve(__dirname, "src"),
    },
  },
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: ["./src/__tests__/setup.ts"],
    coverage: {
      provider: "v8",
      reporter: ["text", "html", "lcov"],
      reportsDirectory: "./coverage",
      thresholds: {
        lines: 80,
        branches: 75,
        functions: 80,
        statements: 80,
      },
      exclude: [
        "node_modules/",
        "src/__tests__/",
        "src/main.ts",
        "e2e/",
        "**/*.d.ts",
        "**/*.config.*",
      ],
    },
  },
});
```

---

## 10. CI 测试流水线

### 10.1 CI 测试阶段

```text
阶段 1: Lint & Format Check
  ├── Python: ruff check + ruff format --check + mypy
  └── TypeScript: eslint + prettier --check

阶段 2: 单元测试
  ├── Backend: pytest tests/unit/
  ├── Frontend: npx vitest run
  └── 覆盖率检查 (fail if under threshold)

阶段 3: 集成测试
  ├── Backend: pytest tests/integration/
  └── Frontend: npx vitest run --config vitest.integration.config.ts

阶段 4: E2E 测试
  ├── Backend E2E: pytest tests/e2e/
  └── Frontend E2E: npx playwright test
```

### 10.2 CI 执行命令

```bash
# ── Python Backend ──

# Lint
ruff check backend/ --config backend/pyproject.toml

# Format Check
ruff format backend/ --check --config backend/pyproject.toml

# Type Check
mypy backend/ --config-file backend/pyproject.toml

# Unit Tests
pytest backend/tests/unit/ -v --cov=backend --cov-fail-under=85

# Integration Tests
pytest backend/tests/integration/ -v --cov=backend --cov-append

# E2E Tests
pytest backend/tests/e2e/ -v

# ── Vue Frontend ──

# Lint
cd frontend && npx eslint src/ --ext .ts,.vue

# Format Check
cd frontend && npx prettier --check "src/**/*.{ts,vue,css}"

# Type Check
cd frontend && npx vue-tsc --noEmit

# Unit Tests
cd frontend && npx vitest run --coverage

# E2E Tests
cd frontend && npx playwright test
```

---

## 11. 测试命名规范

### 11.1 测试方法命名

```text
格式: test_<what>_<scenario>_<expected_behavior>

示例:
  test_user_login_success                    # 登录成功
  test_user_login_invalid_password           # 密码错误
  test_user_login_account_disabled           # 账号已禁用
  test_create_session_returns_session_id     # 创建会话返回 ID
  test_send_message_empty_content_rejected   # 空消息被拒绝
  test_mcp_call_timeout_retry_success        # 超时重试成功
```

### 11.2 测试类命名

```text
格式: Test<ClassUnderTest>

示例:
  TestUserRepository      → 测试 UserRepository
  TestAuthService         → 测试 AuthService
  TestLoginRequest        → 测试 LoginRequest DTO
  TestRequirementGraph    → 测试 RequirementGraph
  TestAuthAPI             → 测试 Auth API 路由
```

### 11.3 BDD 风格的可选写法

```python
class TestUserLogin:
    """用户登录场景（BDD 风格）"""

    async def given_valid_credentials_when_login_then_return_tokens(self):
        ...

    async def given_invalid_password_when_login_then_raise_auth_error(self):
        ...

    async def given_disabled_account_when_login_then_raise_forbidden(self):
        ...
```

---

## 12. 禁止事项

### 12.1 测试中严禁

```
严禁在测试中硬编码生产环境配置（数据库连接、API Key 等）。
严禁测试之间共享可变状态（必须独立）。
严禁在测试中使用 time.sleep()（应使用 asyncio.sleep() 或 vi.advanceTimersByTime()）。
严禁跳过边界条件测试（空值、None、空列表、超长字符串）。
严禁只测 Happy Path（必须包含异常路径和边界条件）。
严禁在 Graph 测试中调用真实 LLM API（消耗 Token 且不稳定）。
严禁在 E2E 测试中直接操作真实数据库。
严禁提交未通过的测试用例（skip/xfail 除外）。
严禁在 CI 中跳过任何测试阶段。
```

---

## 13. Mermaid 测试流程总览

```mermaid
graph TB
    subgraph "CI Pipeline"
        LINT["Lint & Format"]
        UNIT["单元测试<br/>覆盖率 >= 85%"]
        INTEG["集成测试"]
        E2E["E2E 测试"]
        REPORT["覆盖率报告"]

        LINT --> UNIT
        UNIT --> INTEG
        INTEG --> E2E
        E2E --> REPORT
    end

    subgraph "测试策略"
        MOCK_DB["Mock DB<br/>(SQLite 内存)"]
        MOCK_MCP["Mock MCP<br/>(AsyncMock)"]
        MOCK_LLM["Mock LLM<br/>(AsyncMock)"]
        REAL_DB["真实 MySQL<br/>(Test Container)"]
    end

    UNIT -.-> MOCK_DB
    UNIT -.-> MOCK_MCP
    UNIT -.-> MOCK_LLM
    INTEG -.-> MOCK_DB
    E2E -.-> REAL_DB

    style LINT fill:#e3f2fd
    style UNIT fill:#e8f5e9
    style INTEG fill:#fff3e0
    style E2E fill:#fce4ec
    style REPORT fill:#f3e5f5
```

---

## 14. AI Coding Constraints

```
测试文件必须严格放置在本文档定义的目录结构中。
所有测试必须使用本文档规定的框架和工具。
测试覆盖率不得低于本文档规定的阈值。
Mock 策略严格遵循第 7 节的规定。
所有测试 Fixture 必须在 conftest.py 中统一定义。
测试数据必须使用 fixtures/ 目录下的 JSON 文件。
CI 管线阶段和顺序不得修改。
测试命名必须遵循第 11 节的规范。
```
