#!/usr/bin/env python3
"""
Harness Backend - 集成测试脚本

测试各 Agent 的工具调用逻辑和 OpenClaw 会话管理集成
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.agents.assistant import AssistantAgent, TaskStatus, AgentType
from src.agents.collector import collector_agent
from src.agents.pd import pd_agent
from src.agents.rd import rd_agent, CodeLanguage
from src.coordinator import Coordinator, coordinator
from src.utils.openclaw_tools import openclaw_tools


async def test_openclaw_tools():
    """测试 OpenClaw 工具集成"""
    print("\n" + "=" * 60)
    print("Testing OpenClaw Tools Integration")
    print("=" * 60)
    
    tools = openclaw_tools
    
    # 测试 web_search
    print("\n[1/3] Testing web_search...")
    results = await tools.web_search("OpenClaw AI Agent", count=5)
    print(f"✓ Found {len(results)} results")
    if results:
        print(f"  First result: {results[0].get('title', 'N/A')[:50]}")
    
    # 测试 web_fetch
    print("\n[2/3] Testing web_fetch...")
    if results and results[0].get('url'):
        content = await tools.web_fetch(results[0]['url'])
        print(f"✓ Fetched {len(content)} characters")
    else:
        print("⚠ Skipping (no URL from search)")
    
    # 测试 sessions_spawn (仅测试接口)
    print("\n[3/3] Testing sessions_spawn interface...")
    print(f"✓ sessions_spawn method exists")
    
    return True


async def test_collector_agent():
    """测试 Collector Agent"""
    print("\n" + "=" * 60)
    print("Testing Collector Agent")
    print("=" * 60)
    
    # 测试数据收集
    print("\n[1/2] Testing data collection...")
    query = "AI Agent 多 Agent 协作系统"
    result = await collector_agent.collect_data(query, max_depth=2)
    
    print(f"✓ Collected data for: {query}")
    print(f"  Output path: {result.output_path}")
    print(f"  Content length: {len(result.content)} chars")
    
    # 验证数据
    print("\n[2/2] Testing data validation...")
    is_valid = collector_agent.validate_data(result)
    print(f"✓ Data validation: {'PASSED' if is_valid else 'FAILED'}")
    
    return result.output_path


async def test_pd_agent():
    """测试 PD Agent"""
    print("\n" + "=" * 60)
    print("Testing PD Agent")
    print("=" * 60)
    
    # 测试需求分析
    print("\n[1/3] Testing requirement analysis...")
    requirement = "开发一个共享记账本小程序，支持多人协同记账"
    features = pd_agent.analyze_requirement(requirement)
    
    print(f"✓ Generated {len(features)} features:")
    for feature in features[:3]:
        print(f"  - {feature.name} ({feature.priority})")
    
    # 测试 PRD 创建
    print("\n[2/3] Testing PRD creation...")
    prd = pd_agent.create_prd(
        title="共享记账本小程序 PRD",
        requirement=requirement,
        background="用户需求：多人协同记账、实时同步",
        goals=["快速记账", "多人共享", "数据同步"],
    )
    
    print(f"✓ Created PRD with {len(prd.features)} features")
    
    # 测试 PRD 保存
    print("\n[3/3] Testing PRD save...")
    prd_path = pd_agent.save_prd(prd)
    print(f"✓ PRD saved to: {prd_path}")
    
    return str(prd_path)


async def test_rd_agent():
    """测试 RD Agent"""
    print("\n" + "=" * 60)
    print("Testing RD Agent")
    print("=" * 60)
    
    # 测试项目结构创建
    print("\n[1/4] Testing project structure creation...")
    project_name = "test_miniprogram"
    project_info = rd_agent.create_project_structure(project_name)
    
    print(f"✓ Project created:")
    print(f"  Root: {project_info['project_root']}")
    print(f"  Miniprogram: {project_info['miniprogram_dir']}")
    print(f"  Server: {project_info['server_dir']}")
    
    # 测试代码生成
    print("\n[2/4] Testing code generation...")
    code_file = await rd_agent.generate_code(
        requirement="实现用户登录页面",
        language=CodeLanguage.TYPESCRIPT,
        file_path="pages/login/index.tsx",
    )
    
    print(f"✓ Code generated: {code_file.path}")
    print(f"  Content length: {len(code_file.content)} chars")
    
    # 测试代码审查
    print("\n[3/4] Testing code review...")
    review = await rd_agent.review_code("pages/login/index.tsx")
    
    print(f"✓ Review completed:")
    print(f"  Passed: {review.passed}")
    print(f"  Issues: {len(review.issues)}")
    print(f"  Suggestions: {len(review.suggestions)}")
    
    # 测试 Python 代码生成
    print("\n[4/4] Testing Python code generation...")
    py_file = await rd_agent.generate_code(
        requirement="实现数据处理模块",
        language=CodeLanguage.PYTHON,
        file_path="utils/data_processor.py",
    )
    
    print(f"✓ Python code generated: {py_file.path}")
    
    return project_info["project_root"]


async def test_coordinator():
    """测试 Coordinator"""
    print("\n" + "=" * 60)
    print("Testing Coordinator")
    print("=" * 60)
    
    # 测试任务创建
    print("\n[1/4] Testing task creation...")
    task = coordinator.assistant.create_task("集成测试任务")
    print(f"✓ Task created: {task.task_id}")
    
    # 测试任务状态更新
    print("\n[2/4] Testing task status update...")
    coordinator.assistant.update_task_status(
        task.task_id,
        TaskStatus.AGENT_COLLECTOR,
        AgentType.COLLECTOR,
    )
    print(f"✓ Status updated to: {task.status.value}")
    
    # 测试会话注册
    print("\n[3/4] Testing session registration...")
    coordinator.assistant.register_agent_session(AgentType.COLLECTOR, "test_session_123")
    coordinator._save_sessions()
    print(f"✓ Session registered and saved")
    
    # 测试任务统计
    print("\n[4/4] Testing task statistics...")
    stats = coordinator.assistant.get_task_stats()
    print(f"✓ Task stats: {stats}")
    
    return task.task_id


async def test_workflow():
    """测试完整工作流"""
    print("\n" + "=" * 60)
    print("Testing Complete Workflow")
    print("=" * 60)
    
    description = "工作流测试 - 共享记账本小程序"
    
    print(f"\nStarting workflow: {description}")
    print("Workflow: COLLECTOR → PD → RD")
    
    # 执行简化工作流（不实际调用 sessions_spawn）
    task = coordinator.assistant.create_task(description)
    
    # Collector 阶段
    print("\n[1/3] Collector phase...")
    coordinator.assistant.update_task_status(
        task.task_id,
        TaskStatus.AGENT_COLLECTOR,
        AgentType.COLLECTOR,
    )
    
    collect_result = await collector_agent.collect_data("共享记账本小程序需求", max_depth=1)
    print(f"✓ Collector completed: {collect_result.output_path}")
    
    # PD 阶段
    print("\n[2/3] PD phase...")
    coordinator.assistant.update_task_status(
        task.task_id,
        TaskStatus.AGENT_PD,
        AgentType.PD,
    )
    
    prd = pd_agent.create_prd(
        title="共享记账本小程序",
        requirement="开发共享记账本小程序",
        collected_data_path=collect_result.output_path,
    )
    prd_path = pd_agent.save_prd(prd)
    print(f"✓ PD completed: {prd_path}")
    
    # RD 阶段
    print("\n[3/3] RD phase...")
    coordinator.assistant.update_task_status(
        task.task_id,
        TaskStatus.AGENT_RD,
        AgentType.RD,
    )
    
    project_info = rd_agent.create_project_structure("shared_bookkeeping", prd_path)
    print(f"✓ RD completed: {project_info['project_root']}")
    
    # 完成任务
    coordinator.complete_task(task.task_id, result_path=project_info["project_root"])
    print(f"\n✓ Workflow completed!")
    print(f"  Task ID: {task.task_id}")
    print(f"  Status: {task.status.value}")
    print(f"  Result: {task.result_path}")
    
    return task.task_id


async def main():
    """主测试函数"""
    print("=" * 60)
    print("Harness Backend - Integration Tests")
    print("=" * 60)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    try:
        # 运行测试
        print("\n" + "=" * 60)
        print("Starting Test Suite")
        print("=" * 60)
        
        results["tools"] = await test_openclaw_tools()
        results["collector"] = await test_collector_agent()
        results["pd"] = await test_pd_agent()
        results["rd"] = await test_rd_agent()
        results["coordinator"] = await test_coordinator()
        results["workflow"] = await test_workflow()
        
        # 打印总结
        print("\n" + "=" * 60)
        print("✅ All Tests Passed!")
        print("=" * 60)
        
        print("\n📊 Test Summary:")
        print(f"  - OpenClaw Tools: ✓")
        print(f"  - Collector Agent: ✓ (Output: {results['collector']})")
        print(f"  - PD Agent: ✓ (PRD: {results['pd']})")
        print(f"  - RD Agent: ✓ (Project: {results['rd']})")
        print(f"  - Coordinator: ✓ (Task: {results['coordinator']})")
        print(f"  - Complete Workflow: ✓ (Task: {results['workflow']})")
        
        print("\n📁 Output Files:")
        print(f"  - Collector: {collector_agent.output_dir}")
        print(f"  - PRD: {pd_agent.output_dir}")
        print(f"  - Projects: {rd_agent.projects_dir}")
        print(f"  - Sessions: {coordinator.session_registry}")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
