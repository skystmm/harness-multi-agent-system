# Harness 快速开始指南

## 🚀 5 分钟快速上手

### 1. 环境检查

```bash
# 检查 Python 版本 (需要 3.11+)
python3 --version

# 检查 Node.js 版本 (需要 18+)
node --version
```

### 2. 安装依赖

```bash
cd ~/.openclaw/harness

# 后端依赖
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 前端依赖（可选）
cd ../frontend
npm install
```

### 3. 启动后端服务

```bash
cd ~/.openclaw/harness/backend
source .venv/bin/activate
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

访问 http://localhost:8000/docs 查看 API 文档

### 4. 运行测试

```bash
cd ~/.openclaw/harness/backend
source .venv/bin/activate
python3 test_agents.py
```

---

## 📋 核心功能使用

### 创建任务

**方式 1: API 调用**
```bash
curl -X POST "http://localhost:8000/tasks?description=开发共享记账本小程序"
```

**方式 2: Python 代码**
```python
from src.agents.assistant import assistant_agent

task = assistant_agent.create_task("开发共享记账本小程序")
print(f"Task ID: {task.task_id}")
```

### 执行完整工作流

```python
import asyncio
from src.coordinator import coordinator
from src.agents.assistant import AgentType

async def main():
    task = await coordinator.execute_workflow(
        description="开发共享记账本小程序",
        workflow=[AgentType.COLLECTOR, AgentType.PD, AgentType.RD],
    )
    print(f"Completed: {task.task_id}")
    print(f"Result: {task.result_path}")

asyncio.run(main())
```

### 手动分发任务

```python
import asyncio
from src.coordinator import coordinator
from src.agents.assistant import AgentType, assistant_agent

async def main():
    # 创建任务
    task = assistant_agent.create_task("分析竞争对手 Q2 财报")
    
    # 分发到 Collector
    await coordinator.dispatch_task(
        task.task_id,
        AgentType.COLLECTOR,
        "收集 Q2 财报数据",
    )
    
    # 等待完成后分发到 PD
    await coordinator.dispatch_task(
        task.task_id,
        AgentType.PD,
        "基于数据设计产品功能",
    )

asyncio.run(main())
```

### 数据收集

```python
from src.agents.collector import collector_agent
import asyncio

async def main():
    # 网络搜索
    results = await collector_agent.search_web("港股 IPO 市场趋势", count=10)
    
    # 抓取网页
    content = await collector_agent.fetch_url("https://example.com")
    
    # 完整数据收集
    data = await collector_agent.collect_data("共享记账本小程序需求")
    print(f"Output: {data.metadata['output_path']}")

asyncio.run(main())
```

### 创建 PRD

```python
from src.agents.pd import pd_agent

# 创建 PRD
prd = pd_agent.create_prd(
    title="共享记账本小程序",
    requirement="开发一个支持多人共享的记账小程序",
    background="用户需求：多人协同记账、实时同步、数据可视化",
    goals=[
        "实现快速记账",
        "支持多人共享",
        "数据实时同步",
    ],
)

# 保存 PRD
prd_path = pd_agent.save_prd(prd)
print(f"PRD saved to: {prd_path}")

# 查看功能列表
for feature in prd.features:
    print(f"- {feature.name} ({feature.priority})")
```

### 创建项目结构

```python
from src.agents.rd import rd_agent

# 创建标准小程序项目
project_info = rd_agent.create_project_structure(
    "shared_bookkeeping",
    prd_path="/path/to/prd.md",
)

print(f"Project root: {project_info['project_root']}")
print(f"Miniprogram: {project_info['miniprogram_dir']}")
print(f"Server: {project_info['server_dir']}")
```

### 生成代码

```python
from src.agents.rd import rd_agent, CodeLanguage
import asyncio

async def main():
    # 设置项目根目录
    rd_agent.set_project_root("shared_bookkeeping")
    
    # 生成 TypeScript 代码
    code_file = await rd_agent.generate_code(
        requirement="实现用户登录页面",
        language=CodeLanguage.TYPESCRIPT,
        file_path="pages/login/index.tsx",
        prd_path="/path/to/prd.md",
    )
    
    # 代码审查
    review = await rd_agent.review_code("pages/login/index.tsx")
    print(f"Review passed: {review.passed}")
    print(f"Issues: {review.issues}")
    print(f"Suggestions: {review.suggestions}")

asyncio.run(main())
```

---

## 🔧 API 接口参考

### 任务管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/tasks` | 获取任务列表 |
| GET | `/tasks/{task_id}` | 获取任务详情 |
| POST | `/tasks?description=xxx` | 创建任务 |
| POST | `/tasks/{task_id}/dispatch?agent_type=collector` | 分发任务 |
| GET | `/tasks/stats` | 任务统计 |

### Agent 管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/agents/sessions` | Agent 会话列表 |

### 输出管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/collector/output?query=xxx` | 数据收集输出 |
| GET | `/prd/output` | PRD 输出列表 |
| GET | `/projects` | 项目列表 |

---

## 📊 任务状态流转

```
INIT (初始化)
  ↓
AGENT_COLLECTOR (数据收集)
  ↓
AGENT_PD (产品设计)
  ↓
AGENT_RD (开发实现)
  ↓
COMPLETED (完成)
```

**状态说明**:
- `init` - 任务已创建，等待处理
- `agent_collector` - 数据收集专家处理中
- `agent_pd` - 产品专家处理中
- `agent_rd` - 技术专家处理中
- `completed` - 任务完成
- `failed` - 任务失败
- `cancelled` - 任务取消

---

## 📁 目录结构

```
~/.openclaw/workspace-assistent/
├── task_info.json              # 任务持久化文件
├── session_registry.json       # Agent 会话注册
├── collector_output/           # 数据收集输出
│   └── collected_{query}_{timestamp}.md
├── prd_output/                 # PRD 文档输出
│   └── prd_{title}_{timestamp}.md
└── projects/                   # 项目代码
    └── {project_name}/
        ├── {project}_miniprogram/
        └── {project}_server/
```

---

## 🐛 常见问题

### Q: 任务没有持久化？
**A**: 检查 `task_info.json` 文件权限，确保可写

### Q: Collector 无法调用 web_search？
**A**: 确保 `openclaw` CLI 已安装且在 PATH 中

### Q: 项目结构创建失败？
**A**: 检查 `projects/` 目录权限

### Q: API 无法启动？
**A**: 检查端口 8000 是否被占用
```bash
lsof -i :8000
```

---

## 📚 相关文档

- [IMPROVEMENTS.md](IMPROVEMENTS.md) - 改进报告
- [README.md](README.md) - 工程说明
- [../SOUL.md](../SOUL.md) - Agent 行为规范
- [../AGENTS.md](../AGENTS.md) - 工作流程

---

**最后更新**: 2026-03-31  
**版本**: 1.0.0
