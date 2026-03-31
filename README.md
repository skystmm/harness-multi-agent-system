# Harness 工程

**多 Agent 协作系统核心框架**

Harness 是一个用于管理多 Agent 协作的工程框架，提供统一的代码规范、基础设施和协调逻辑。

---

## 📁 工程结构

```
harness/
├── frontend/              # Next.js 管理界面
│   ├── eslint.config.js   # ESLint Flat Config
│   ├── .prettierrc        # Prettier 配置
│   ├── package.json       # NPM 依赖
│   └── tsconfig.json      # TypeScript 配置
├── backend/               # Python 核心逻辑
│   ├── src/
│   │   ├── agents/        # 4 个 Agent 模块
│   │   │   ├── assistant/ # 首席协调官
│   │   │   ├── collector/ # 数据收集专家
│   │   │   ├── pd/        # 产品专家
│   │   │   └── rd/        # 技术专家
│   │   ├── coordinator/   # 协调逻辑
│   │   ├── tasks/         # 任务管理
│   │   └── utils/         # 工具函数
│   ├── tests/             # 测试用例
│   ├── pyproject.toml     # Python 项目配置
│   └── .pre-commit-config.yaml
├── scripts/               # 自动化脚本
│   ├── setup.sh           # 初始化设置
│   └── check-all.sh       # 全量代码检查
└── README.md              # 本文档
```

---

## 🚀 快速开始

### 1. 初始化设置

```bash
cd ~/.openclaw/harness
./scripts/setup.sh
```

这将：
- 检查 Python/Node.js 版本
- 安装后端依赖 (pip install)
- 安装前端依赖 (npm install)
- 配置预提交钩子
- 创建环境变量文件

### 2. 启动后端

```bash
cd backend
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. 启动前端

```bash
cd frontend
npm run dev
```

访问 http://localhost:3000

---

## 🛠️ 技术栈

### 前端 (Next.js/React/TypeScript)

| 工具 | 用途 |
|------|------|
| **ESLint** | 代码检查 (Flat Config) |
| **Prettier** | 代码格式化 |
| **TypeScript** | 类型系统 |
| **Next.js 14** | React 框架 |

**核心插件**:
- `typescript-eslint`
- `eslint-plugin-react`
- `eslint-plugin-react-hooks`
- `@next/eslint-plugin-next`
- `eslint-plugin-import`

**关键规则**:
- ✅ React Hooks 规则强制检查
- ✅ TypeScript 严格模式
- ✅ Import 排序 (builtin → external → internal → parent/sibling/index)
- ✅ 允许 console.warn/error, 禁止 console.log

### 后端 (Python 3.11+)

| 工具 | 用途 |
|------|------|
| **Ruff** | Linter + Formatter |
| **Black** | 代码格式化 |
| **MyPy** | 类型检查 |
| **Pytest** | 测试框架 |
| **FastAPI** | Web 框架 |

**Lint 规则**:
- `E` - pycodestyle errors
- `W` - pycodestyle warnings
- `F` - Pyflakes
- `I` - isort
- `B` - flake8-bugbear
- `C4` - flake8-comprehensions
- `UP` - pyupgrade
- `SIM` - flake8-simplify
- `ARG` - flake8-unused-arguments
- `PTH` - flake8-use-pathlib
- `RUF` - Ruff-specific rules

**配置**:
- 行宽：88
- Python 版本：3.11+

---

## 📋 Agent 模块

### 1. Assistant (首席协调官)

**职责**: 任务分发、进度跟踪、结果汇总

```python
from src.agents.assistant import assistant_agent, TaskStatus

# 创建任务
task = assistant_agent.create_task("分析竞争对手 Q2 财报")

# 更新状态
assistant_agent.update_task_status(
    task_id=task.task_id,
    status=TaskStatus.AGENT_PD,
    current_agent=AgentType.PD,
)
```

### 2. Collector (数据收集专家)

**职责**: 网络搜索、数据采集、信息整理

```python
from src.agents.collector import collector_agent

# 网络搜索
results = await collector_agent.search_web("港股 IPO 市场趋势", count=10)

# 抓取网页
content = await collector_agent.fetch_url("https://example.com")
```

### 3. PD (产品专家)

**职责**: PRD 撰写、需求分析、功能设计

```python
from src.agents.pd import pd_agent, Feature

# 分析需求
features = pd_agent.analyze_requirement("开发共享记账本小程序")

# 创建 PRD
prd = pd_agent.create_prd(
    title="共享记账本小程序",
    features=features,
)

# 保存 PRD
pd_agent.save_prd(prd, "docs/prd.md")
```

### 4. RD (技术专家)

**职责**: 编码实现、代码审查、技术设计

```python
from src.agents.rd import rd_agent, CodeLanguage

# 生成代码
code_file = await rd_agent.generate_code(
    requirement="实现用户登录功能",
    language=CodeLanguage.TYPESCRIPT,
    file_path="src/pages/login.tsx",
)

# 代码审查
review = await rd_agent.review_code("src/pages/login.tsx")
```

---

## 🧪 代码检查

### 运行全量检查

```bash
./scripts/check-all.sh
```

### 单独检查

**后端**:
```bash
cd backend

# Ruff Lint
ruff check src/ tests/

# Ruff Format
ruff format src/ tests/

# MyPy
mypy src/

# Pytest
pytest tests/
```

**前端**:
```bash
cd frontend

# ESLint
npm run lint

# Prettier
npm run format

# TypeScript
npm run typecheck
```

---

## 📝 开发规范

### 提交信息规范

```
<类型>: <描述>

[可选的正文]

[可选的脚注]
```

**类型**:
- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式
- `refactor`: 重构
- `test`: 测试
- `chore`: 构建/工具

**示例**:
```
feat: 添加任务状态轮询功能

- 实现 Coordinator.poll_task_status 方法
- 添加超时处理
- 添加进度回调

Closes #123
```

### 代码风格

**Python**:
- 使用 type hints
- 遵循 PEP 8
- 使用 docstring
- 行宽 88

**TypeScript**:
- 使用严格模式
- 避免 `any` 类型
- 使用函数组件 + Hooks
- 行宽 100

---

## 🔧 脚本说明

### setup.sh

初始化开发环境：
- 检查依赖
- 安装包
- 配置钩子
- 创建配置文件

### check-all.sh

全量代码检查：
- 后端：Ruff + Black + MyPy + Pytest
- 前端：ESLint + Prettier + TypeScript

---

## 📚 相关文档

- [SOUL.md](../SOUL.md) - Agent 行为规范
- [AGENTS.md](../AGENTS.md) - 工作流程
- [TOOLS.md](../TOOLS.md) - 工具使用指南

---

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

MIT License

---

**维护者**: AI Agent  
**版本**: 1.0.0  
**最后更新**: 2026-03-30
