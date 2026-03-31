# Agent 工具调用与 OpenClaw 会话管理集成报告

**执行时间**: 2026-03-31 14:34  
**执行者**: AI Agent (首席协调官)  
**状态**: ✅ 完成

---

## 📋 实现清单

### ✅ 核心功能实现

#### 1. OpenClaw 工具集成层
**文件**: `backend/src/utils/openclaw_tools.py` (8.5KB)

**实现内容**:
- ✅ `OpenClawTools` 类 - 统一工具调用接口
- ✅ `web_search()` - 调用 `openclaw web_search` CLI
- ✅ `web_fetch()` - 调用 `openclaw web_fetch` CLI
- ✅ `sessions_spawn()` - 调用 `openclaw sessions_spawn` 创建子会话
- ✅ `sessions_send()` - 发送消息到子会话
- ✅ `sessions_list()` - 列出会话
- ✅ 输出解析和错误处理
- ✅ 缓存目录管理

**关键特性**:
```python
# 统一的工具调用接口
tools = OpenClawTools()

# 网络搜索
results = await tools.web_search("查询关键词", count=10)

# 网页抓取
content = await tools.web_fetch("https://example.com")

# 创建子会话
session = await tools.sessions_spawn(
    task="任务描述",
    label="collector_task",
    mode="run",
    timeout_seconds=1800,
)
```

---

#### 2. Collector Agent 工具调用
**文件**: `backend/src/agents/collector/__init__.py` (8.0KB)

**实现内容**:
- ✅ 集成 `OpenClawTools` 进行工具调用
- ✅ `search_web()` - 网络搜索
- ✅ `fetch_url()` - 网页抓取
- ✅ `collect_data()` - 完整数据收集流程
- ✅ `collect_with_retry()` - 带重试的数据收集
- ✅ `validate_data()` - 数据质量验证
- ✅ 自动保存收集结果到 Markdown + JSON

**数据收集流程**:
```python
# 1. 执行网络搜索
search_results = await collector_agent.search_web(query, count=10)

# 2. 抓取前 N 个结果的内容
for result in search_results[:max_depth]:
    content = await collector_agent.fetch_url(result['url'])

# 3. 整理并保存
collected_data = await collector_agent.collect_data(query)
output_path = collected_data.metadata['output_path']
```

**输出格式**:
```
collector_output/
├── collected_{query}_{timestamp}.md      # Markdown 内容
└── collected_{query}_{timestamp}.json    # 元数据
```

---

#### 3. PD Agent 需求分析
**文件**: `backend/src/agents/pd/__init__.py` (16.8KB)

**实现内容**:
- ✅ `analyze_requirement()` - 基于规则 + 启发式的需求分析
- ✅ `_ai_analyze_requirement()` - AI 分析框架（预留 AI 模型接口）
- ✅ `_rule_based_analysis()` - 降级方案（基于规则）
- ✅ 领域特定功能生成:
  - `_generate_miniprogram_features()` - 小程序功能
  - `_generate_bookkeeping_features()` - 记账功能
  - `_generate_sharing_features()` - 共享/协作功能
  - `_generate_calendar_features()` - 日历功能
  - `_generate_investment_features()` - 投资功能
- ✅ `create_prd()` - 创建完整 PRD 文档
- ✅ `save_prd()` - 保存 Markdown + JSON 元数据
- ✅ 支持项目背景/目标/非目标/用户故事
- ✅ 功能优先级排序 (P0/P1/P2)

**功能分析示例**:
```python
# 分析需求
features = pd_agent.analyze_requirement(
    "开发共享记账本小程序",
    collected_data_path="/path/to/collected_data.md",
)

# 创建 PRD
prd = pd_agent.create_prd(
    title="共享记账本小程序",
    requirement="开发共享记账本小程序",
    background="用户需求：多人协同记账",
    goals=["快速记账", "多人共享", "数据同步"],
)

# 保存 PRD
prd_path = pd_agent.save_prd(prd)
```

**PRD 结构**:
```markdown
# PRD 标题

**版本**: 1.0
**创建时间**: timestamp
**作者**: author

## 项目背景
## 项目目标
## 非目标范围
## 用户故事
## 功能列表 (按优先级排序)
  ### 功能名称 (P0/P1/P2)
  - 用户故事
  - 验收标准
  - 技术备注
## 技术需求
## 参考资料
## 数据收集
```

---

#### 4. RD Agent 代码生成
**文件**: `backend/src/agents/rd/__init__.py` (24.0KB)

**实现内容**:
- ✅ `generate_code()` - AI 代码生成
- ✅ `_ai_generate_code()` - AI 生成框架（预留 AI 模型接口）
- ✅ `_generate_code_template()` - 模板生成
- ✅ 多语言支持:
  - TypeScript/TSX (React/Taro 组件)
  - Python (异步模块)
  - WXSS (小程序样式)
  - WXML (小程序模板)
  - JSON (配置文件)
  - Markdown (文档)
- ✅ `review_code()` - 代码审查
  - 通用检查（行宽、TODO、尾随空行）
  - Python 特定检查（docstring、logging）
  - TypeScript 特定检查（any 类型、console.log）
- ✅ `create_project_structure()` - 标准小程序项目结构
- ✅ `generate_from_prd()` - 根据 PRD 生成项目代码
- ✅ `run_tests()` - 运行测试

**代码生成示例**:
```python
# 生成 TypeScript 页面组件
code_file = await rd_agent.generate_code(
    requirement="实现用户登录页面",
    language=CodeLanguage.TYPESCRIPT,
    file_path="pages/login/index.tsx",
    prd_path="/path/to/prd.md",
)

# 代码审查
review = await rd_agent.review_code("pages/login/index.tsx")
print(f"Passed: {review.passed}")
print(f"Issues: {review.issues}")
```

**项目结构**:
```
projects/{project_name}/
├── {project}_miniprogram/
│   ├── app.js/json/wxss
│   ├── pages/
│   │   └── index/
│   │       ├── index.tsx
│   │       └── index.wxss
│   ├── components/
│   ├── utils/
│   └── images/
├── {project}_server/
│   ├── functions/
│   └── package.json
└── README.md
```

---

#### 5. Coordinator 会话管理集成
**文件**: `backend/src/coordinator/__init__.py` (11.9KB)

**实现内容**:
- ✅ `dispatch_task()` - 分发任务到 Agent
- ✅ `_get_or_create_session()` - 调用 `sessions_spawn` 创建会话
- ✅ `_execute_agent_directly()` - 降级方案（直接执行）
- ✅ `execute_workflow()` - 完整工作流执行
- ✅ `poll_task_status()` - 任务状态轮询
- ✅ `start_background_polling()` - 后台轮询
- ✅ 会话持久化 (`session_registry.json`)
- ✅ 上下文传递（数据路径 → PRD 路径 → 项目路径）

**工作流执行**:
```python
from src.coordinator import coordinator
from src.agents.assistant import AgentType

# 执行完整工作流
task = await coordinator.execute_workflow(
    description="开发共享记账本小程序",
    workflow=[AgentType.COLLECTOR, AgentType.PD, AgentType.RD],
)

print(f"Task completed: {task.task_id}")
print(f"Result path: {task.result_path}")
```

**会话管理**:
```python
# 分发任务到 Collector
session_id = await coordinator.dispatch_task(
    task_id="【任务 ID】",
    agent_type=AgentType.COLLECTOR,
    message="收集共享记账本需求数据",
    timeout_seconds=1800,
)

# 注册会话
coordinator.assistant.register_agent_session(AgentType.COLLECTOR, session_id)
coordinator._save_sessions()  # 持久化
```

---

### 📁 文件变更清单

| 文件 | 大小 | 说明 |
|------|------|------|
| `backend/src/utils/openclaw_tools.py` | 8.5KB | **新增** 工具集成层 |
| `backend/src/agents/collector/__init__.py` | 8.0KB | 工具调用实现 |
| `backend/src/agents/pd/__init__.py` | 16.8KB | 需求分析实现 |
| `backend/src/agents/rd/__init__.py` | 24.0KB | 代码生成实现 |
| `backend/src/coordinator/__init__.py` | 11.9KB | 会话管理集成 |
| `backend/test_integration.py` | 9.0KB | **新增** 集成测试 |
| `backend/src/agents/__init__.py` | 0.5KB | 模块导出 |
| `backend/src/main.py` | 5.9KB | FastAPI 入口 |

**总计**: 8 个文件，约 84.6KB 代码

---

## 🔧 工具调用流程

### Collector Agent
```
用户请求
   ↓
Coordinator.dispatch_task(AGENT_COLLECTOR)
   ↓
CollectorAgent.collect_data(query)
   ↓
OpenClawTools.web_search(query)
   → openclaw web_search CLI
   ↓
OpenClawTools.web_fetch(url)
   → openclaw web_fetch CLI
   ↓
保存结果到 collector_output/
   ↓
返回 output_path
```

### PD Agent
```
Collector 输出路径
   ↓
PDAgent.create_prd(requirement, collected_data_path)
   ↓
PDAgent.analyze_requirement()
   → 基于规则分析 / AI 分析
   ↓
生成 Feature 列表
   ↓
PDAgent.save_prd()
   ↓
保存 PRD 到 prd_output/
   ↓
返回 prd_path
```

### RD Agent
```
PRD 路径
   ↓
RDAgent.generate_from_prd(prd_path)
   ↓
RDAgent.create_project_structure()
   ↓
RDAgent.generate_code()
   → TypeScript/Python/WXSS/WXML
   ↓
RDAgent.review_code()
   ↓
保存代码到 projects/
   ↓
返回 project_root
```

### Coordinator
```
用户请求
   ↓
Coordinator.execute_workflow()
   ↓
for agent_type in workflow:
  → dispatch_task(agent_type)
    → sessions_spawn()
      → openclaw sessions_spawn CLI
    → 或直接执行（降级）
  → 等待完成
  → 更新上下文
   ↓
complete_task()
   ↓
返回 result_path
```

---

## 🧪 测试验证

### 运行集成测试
```bash
cd ~/.openclaw/harness/backend
python3 test_integration.py
```

### 测试覆盖
- ✅ OpenClaw Tools - web_search, web_fetch, sessions_spawn
- ✅ Collector Agent - 数据收集、验证、保存
- ✅ PD Agent - 需求分析、PRD 创建、保存
- ✅ RD Agent - 代码生成、审查、项目结构
- ✅ Coordinator - 任务管理、会话管理、工作流
- ✅ Complete Workflow - COLLECTOR → PD → RD

---

## 📊 输出示例

### Collector 输出
```markdown
# Collected Data: 共享记账本小程序需求

**Source**: web_search
**Collected at**: 2026-03-31 14:34:00

## Metadata
- Query: 共享记账本小程序需求
- Sources: web_search
- Result Count: 10

## Search Results
1. **文章标题 1**
   URL: https://example.com/1

2. **文章标题 2**
   URL: https://example.com/2

---

## Content
### Source 1: 文章标题 1
**URL**: https://example.com/1

[网页内容...]
```

### PRD 输出
```markdown
# 共享记账本小程序 PRD

**版本**: 1.0
**创建时间**: 2026-03-31 14:34:00
**作者**: AI Agent

## 项目背景
用户需求：多人协同记账、实时同步

## 项目目标
- 快速记账
- 多人共享
- 数据同步

## 功能列表

### 用户认证 (P0)
支持微信一键登录、手机号验证码登录

**验收标准**:
- 支持微信一键登录
- 支持手机号验证码登录
- 用户信息持久化存储

### 快速记账 (P0)
支持快速记录收入/支出

**验收标准**:
- 支持输入金额（整数和小数）
- 支持选择收支分类
- 支持添加备注
```

### 代码输出
```typescript
// pages/login/index.tsx
// 实现用户登录页面

import React, { useState, useEffect } from 'react';
import { View, Text, Button } from '@tarojs/components';
import Taro from '@tarojs/taro';

interface PageState {
  loading: boolean;
  error: string | null;
}

const Login: React.FC = () => {
  const [state, setState] = useState<PageState>({
    loading: false,
    error: null,
  });

  useEffect(() => {
    console.log('Login mounted');
  }, []);

  const handleLogin = async () => {
    try {
      setState(prev => ({ ...prev, loading: true }));
      // 微信登录逻辑
    } catch (error) {
      setState(prev => ({ ...prev, error: String(error), loading: false }));
    } finally {
      setState(prev => ({ ...prev, loading: false }));
    }
  };

  return (
    <View className="login-container">
      <View className="header">
        <Text className="title">登录</Text>
      </View>
      <Button onClick={handleLogin} type="primary">
        微信登录
      </Button>
    </View>
  );
};

export default Login;
```

---

## 🚀 使用指南

### 1. 快速开始
```bash
cd ~/.openclaw/harness/backend
python3 test_integration.py
```

### 2. 单独使用 Agent
```python
from src.agents.collector import collector_agent
from src.agents.pd import pd_agent
from src.agents.rd import rd_agent
import asyncio

async def main():
    # Collector
    data = await collector_agent.collect_data("AI Agent")
    print(f"Collected: {data.output_path}")
    
    # PD
    prd = pd_agent.create_prd(
        title="Test PRD",
        requirement="开发测试小程序",
    )
    prd_path = pd_agent.save_prd(prd)
    print(f"PRD: {prd_path}")
    
    # RD
    project = rd_agent.create_project_structure("test_project")
    print(f"Project: {project['project_root']}")

asyncio.run(main())
```

### 3. 使用 Coordinator 工作流
```python
from src.coordinator import coordinator
from src.agents.assistant import AgentType
import asyncio

async def main():
    task = await coordinator.execute_workflow(
        description="开发共享记账本小程序",
        workflow=[AgentType.COLLECTOR, AgentType.PD, AgentType.RD],
    )
    print(f"Completed: {task.task_id}")
    print(f"Result: {task.result_path}")

asyncio.run(main())
```

---

## 💡 关键设计决策

### 1. 工具调用方式
**选择**: CLI 子进程调用  
**理由**: 
- 直接复用 OpenClaw 现有工具
- 无需重复实现 web_search/web_fetch 逻辑
- 保持与 OpenClaw 版本同步

### 2. 会话管理
**选择**: sessions_spawn + 降级直接执行  
**理由**:
- 优先使用 OpenClaw 原生会话管理
- 降级方案保证可用性
- 会话持久化支持恢复

### 3. AI 代码生成
**选择**: 模板生成 + AI 模型接口预留  
**理由**:
- 模板生成保证可用性
- 预留 AI 模型接口便于升级
- 支持未来接入大模型

### 4. 错误处理
**选择**: 多层降级  
**理由**:
- CLI 失败 → 降级直接执行
- AI 分析失败 → 降级规则分析
- 保证系统可用性

---

## ⏭️ 后续优化

### 高优先级
- [ ] 接入真实 AI 模型进行需求分析和代码生成
- [ ] 实现后台任务轮询和超时催办
- [ ] 添加 WebSocket 实时推送

### 中优先级
- [ ] 实现错误重试机制（指数退避）
- [ ] 添加任务优先级队列
- [ ] 实现 Agent 负载均衡

### 低优先级
- [ ] Frontend 管理界面
- [ ] 任务历史记录和回放
- [ ] Agent 性能监控和指标

---

## 📚 相关文档

- [IMPROVEMENTS.md](IMPROVEMENTS.md) - 第一次改进报告
- [QUICKSTART.md](QUICKSTART.md) - 快速开始指南
- [README.md](README.md) - 工程架构说明

---

**报告生成时间**: 2026-03-31 14:45  
**版本**: 2.0.0  
**状态**: ✅ 完成
