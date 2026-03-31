"""
Harness Backend - FastAPI 主入口
"""

from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import WebSocket
from starlette.websockets import WebSocketState

from src.coordinator import coordinator
from src.tasks import task_manager
from src.utils.websocket_manager import websocket_manager
from src.utils.feishu_notifier import feishu_notifier


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    print("Harness Backend starting...")
    print(f"Loaded {len(coordinator.assistant.tasks)} tasks")
    yield
    # 关闭时清理
    print("Harness Backend shutting down...")


app = FastAPI(
    title="Harness Backend",
    description="Multi-Agent Coordination System API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """API 根路径"""
    return {
        "name": "Harness Backend",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "tasks_loaded": len(coordinator.assistant.tasks),
    }


@app.get("/tasks")
async def list_tasks(status: Optional[str] = None, limit: Optional[int] = None):
    """获取任务列表"""
    from src.agents.assistant import TaskStatus
    
    if status:
        try:
            task_status = TaskStatus(status)
            tasks = task_manager.list_tasks(task_status, limit)
        except ValueError:
            tasks = task_manager.list_tasks(limit=limit)
    else:
        tasks = task_manager.list_tasks(limit=limit)
    
    return {
        "tasks": [t.to_dict() for t in tasks],
        "total": len(tasks),
    }


@app.post("/tasks")
async def create_task(description: Optional[str] = None, workflow: Optional[list[str]] = None):
    """创建新任务"""
    import asyncio
    
    if not description:
        description = f"Task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    task = task_manager.create_task(description)
    
    # 如果指定了工作流，异步执行
    if workflow:
        from src.agents.assistant import AgentType
        
        agent_types = []
        for agent_name in workflow:
            try:
                agent_types.append(AgentType(agent_name.lower()))
            except ValueError:
                pass
        
        if agent_types:
            asyncio.create_task(
                coordinator.execute_workflow(description, agent_types)
            )
    
    return {
        "task_id": task.task_id,
        "status": task.status.value,
        "message": "Task created successfully",
    }


@app.get("/tasks/{task_id}")
async def get_task(task_id: str):
    """获取任务详情"""
    task = task_manager.get_task(task_id)
    if not task:
        return {"error": "Task not found"}
    return task.to_dict()


@app.post("/tasks/{task_id}/dispatch")
async def dispatch_task(task_id: str, agent_type: str):
    """分发任务到指定 Agent"""
    import asyncio
    
    from src.agents.assistant import AgentType
    
    try:
        agent = AgentType(agent_type.lower())
    except ValueError:
        return {"error": f"Invalid agent type: {agent_type}"}
    
    task = task_manager.get_task(task_id)
    if not task:
        return {"error": "Task not found"}
    
    message = f"Execute task: {task.description}"
    session_id = await coordinator.dispatch_task(task_id, agent, message)
    
    return {
        "session_id": session_id,
        "agent_type": agent_type,
        "message": "Task dispatched successfully",
    }


@app.get("/tasks/stats")
async def get_task_stats():
    """获取任务统计"""
    return task_manager.get_task_stats()


@app.get("/agents/sessions")
async def list_agent_sessions():
    """获取 Agent 会话列表"""
    return {
        "sessions": coordinator.assistant.agent_sessions,
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 连接端点"""
    import uuid
    client_id = str(uuid.uuid4())
    
    connected = await websocket_manager.connect(websocket, client_id)
    
    if not connected:
        await websocket.close()
        return
    
    try:
        if not websocket_manager.heartbeat_task:
            websocket_manager.start_heartbeat_checker()
        
        while True:
            try:
                data = await websocket.receive_json()
                action = data.get("action")
                
                if action == "subscribe":
                    task_id = data.get("task_id")
                    if task_id:
                        await websocket_manager.subscribe(client_id, task_id)
                        await websocket_manager.send_personal_message(
                            websocket,
                            {"type": "subscribed", "task_id": task_id}
                        )
                elif action == "unsubscribe":
                    task_id = data.get("task_id")
                    if task_id:
                        await websocket_manager.unsubscribe(client_id, task_id)
                elif action == "heartbeat":
                    websocket_manager.last_heartbeat[websocket] = datetime.now()
                    
            except Exception:
                break
    
    finally:
        websocket_manager.disconnect(websocket)


@app.get("/websocket/stats")
async def get_websocket_stats():
    """获取 WebSocket 连接统计"""
    return websocket_manager.get_stats()


@app.post("/websocket/config")
async def set_websocket_config(
    heartbeat_interval: Optional[int] = None,
    heartbeat_timeout: Optional[int] = None,
):
    """设置 WebSocket 配置"""
    websocket_manager.set_config(
        heartbeat_interval=heartbeat_interval,
        heartbeat_timeout=heartbeat_timeout,
    )
    return {"status": "ok", "config": websocket_manager.get_stats()["config"]}


@app.get("/collector/output")
async def list_collector_output(query: Optional[str] = None):
    """获取数据收集输出"""
    from src.agents.collector import collector_agent
    
    output_dir = collector_agent.output_dir
    
    if not output_dir.exists():
        return {"files": []}
    
    files = []
    if query:
        safe_query = query.replace(" ", "_").replace("/", "_")[:50]
        pattern = f"collected_{safe_query}_*.md"
    else:
        pattern = "collected_*.md"
    
    for file in sorted(output_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True):
        files.append({
            "filename": file.name,
            "path": str(file),
            "size": file.stat().st_size,
            "created_at": file.stat().st_ctime,
        })
    
    return {"files": files}


@app.get("/prd/output")
async def list_prd_output():
    """获取 PRD 输出"""
    from src.agents.pd import pd_agent
    
    output_dir = pd_agent.output_dir
    
    if not output_dir.exists():
        return {"files": []}
    
    files = []
    for file in sorted(output_dir.glob("prd_*.md"), key=lambda p: p.stat().st_mtime, reverse=True):
        meta_path = file.with_suffix(".json")
        meta = {}
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        
        files.append({
            "filename": file.name,
            "path": str(file),
            "size": file.stat().st_size,
            "created_at": file.stat().st_ctime,
            "metadata": meta,
        })
    
    return {"files": files}


@app.get("/projects")
async def list_projects():
    """获取项目列表"""
    from src.agents.rd import rd_agent
    
    projects_dir = rd_agent.projects_dir
    
    if not projects_dir.exists():
        return {"projects": []}
    
    projects = []
    for project in projects_dir.iterdir():
        if project.is_dir():
            readme_path = project / "README.md"
            projects.append({
                "name": project.name,
                "path": str(project),
                "has_readme": readme_path.exists(),
                "created_at": project.stat().st_ctime,
            })
    
    return {"projects": projects}


@app.get("/notifications/stats")
async def get_notification_stats():
    """获取通知统计"""
    return feishu_notifier.get_stats()


@app.post("/notifications/config")
async def set_notification_config(
    enabled: Optional[bool] = None,
    chat_id: Optional[str] = None,
    task_events: Optional[list[str]] = None,
    reminder_enabled: Optional[bool] = None,
    reminder_interval_minutes: Optional[int] = None,
):
    """设置通知配置"""
    feishu_notifier.configure(
        enabled=enabled,
        chat_id=chat_id,
        task_events=task_events,
        reminder_enabled=reminder_enabled,
        reminder_interval_minutes=reminder_interval_minutes,
    )
    return {"status": "ok", "config": feishu_notifier.get_stats()}


@app.post("/notifications/test")
async def test_notification():
    """测试通知连接"""
    success = feishu_notifier.test_connection()
    return {"status": "ok", "success": success}


@app.post("/tasks/{task_id}/notify")
async def notify_task_status(
    task_id: str,
    status: Optional[str] = None,
    send_reminder: bool = False,
):
    """发送任务状态通知"""
    from src.agents.assistant import assistant_agent
    
    task = assistant_agent.get_task(task_id)
    if not task:
        return {"error": "Task not found"}
    
    if send_reminder:
        elapsed = (datetime.now() - task.start_time).total_seconds() / 60 if task.start_time else 0
        success = await feishu_notifier.send_reminder_notification(
            task_id=task.task_id,
            description=task.description,
            status=task.status.value,
            current_agent=task.current_agent.value if task.current_agent else None,
            elapsed_minutes=elapsed,
        )
    else:
        success = await feishu_notifier.send_task_notification(
            task_id=task.task_id,
            description=task.description,
            status=status or task.status.value,
            current_agent=task.current_agent.value if task.current_agent else None,
            result_path=task.result_path,
            error_message=task.error_message,
        )
    
    return {"status": "ok", "sent": success}


# 导入 agent 模块（确保初始化）
from src.agents import collector as collector_agent, pd as pd_agent, rd as rd_agent
