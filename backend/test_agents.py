#!/usr/bin/env python3
"""
Harness Backend - 快速测试脚本

测试改进后的 Agent 模块功能
"""

import sys
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.agents.assistant import AssistantAgent, TaskStatus, AgentType
from src.agents.collector import CollectorAgent
from src.agents.pd import PDAgent
from src.agents.rd import RDAgent, CodeLanguage
from src.coordinator import Coordinator


def test_assistant():
    """测试 Assistant Agent"""
    print("\n=== Testing Assistant Agent ===")
    
    assistant = AssistantAgent()
    
    # 创建任务
    task = assistant.create_task("测试任务 - 验证功能")
    print(f"✓ Created task: {task.task_id}")
    print(f"  Status: {task.status.value}")
    print(f"  Start time: {task.start_time}")
    
    # 更新状态
    assistant.update_task_status(
        task.task_id,
        TaskStatus.AGENT_COLLECTOR,
        AgentType.COLLECTOR,
    )
    print(f"✓ Updated status to: {task.status.value}")
    
    # 获取统计
    stats = assistant.get_task_stats()
    print(f"✓ Task stats: {stats}")
    
    # 测试任务持久化
    print(f"✓ Tasks storage path: {assistant.storage_path}")
    print(f"  Tasks loaded: {len(assistant.tasks)}")
    
    return task.task_id


def test_collector():
    """测试 Collector Agent"""
    print("\n=== Testing Collector Agent ===")
    
    collector = CollectorAgent()
    print(f"✓ Collector output dir: {collector.output_dir}")
    
    # 测试数据收集（模拟）
    print(f"✓ Data sources registered: {len(collector.data_sources)}")
    
    return True


def test_pd():
    """测试 PD Agent"""
    print("\n=== Testing PD Agent ===")
    
    pd = PDAgent()
    print(f"✓ PD output dir: {pd.output_dir}")
    
    # 创建 PRD
    prd = pd.create_prd(
        title="测试项目 PRD",
        requirement="开发一个测试小程序",
        background="这是一个测试项目",
        goals=["目标 1", "目标 2"],
    )
    print(f"✓ Created PRD with {len(prd.features)} features")
    
    # 保存 PRD
    prd_path = pd.save_prd(prd)
    print(f"✓ Saved PRD to: {prd_path}")
    
    # 验证功能
    for feature in prd.features:
        print(f"  - {feature.name} ({feature.priority})")
    
    return str(prd_path)


def test_rd():
    """测试 RD Agent"""
    print("\n=== Testing RD Agent ===")
    
    rd = RDAgent()
    print(f"✓ RD projects dir: {rd.projects_dir}")
    
    # 创建项目结构
    project_info = rd.create_project_structure("test_project")
    print(f"✓ Created project structure:")
    print(f"  Root: {project_info['project_root']}")
    print(f"  Miniprogram: {project_info['miniprogram_dir']}")
    print(f"  Server: {project_info['server_dir']}")
    
    return project_info["project_root"]


def test_coordinator():
    """测试 Coordinator"""
    print("\n=== Testing Coordinator ===")
    
    coordinator = Coordinator()
    print(f"✓ Coordinator initialized")
    print(f"  Sessions loaded: {len(coordinator.assistant.agent_sessions)}")
    
    # 测试任务分发（不实际执行）
    print(f"✓ Coordinator ready for task dispatch")
    
    return True


def main():
    """主测试函数"""
    print("=" * 60)
    print("Harness Backend - Agent Module Tests")
    print("=" * 60)
    
    try:
        # 运行测试
        task_id = test_assistant()
        test_collector()
        prd_path = test_pd()
        project_root = test_rd()
        test_coordinator()
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
        
        print("\n📊 Summary:")
        print(f"  - Task ID: {task_id}")
        print(f"  - PRD Path: {prd_path}")
        print(f"  - Project Root: {project_root}")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
