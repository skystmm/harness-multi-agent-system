#!/usr/bin/env python3
"""
Harness Backend - 性能测试套件

测试范围:
1. API 响应时间测试
2. 并发请求测试
3. 负载测试
4. WebSocket 性能测试
5. 内存/CPU 监控
"""

import asyncio
import json
import statistics
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor
import threading

# HTTP 客户端
try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False
    print("警告：aiohttp 未安装，使用同步请求")
    import urllib.request
    import urllib.error


@dataclass
class PerformanceMetrics:
    """性能指标"""
    test_name: str
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_time: float = 0.0
    min_time: float = float('inf')
    max_time: float = 0.0
    avg_time: float = 0.0
    median_time: float = 0.0
    p95_time: float = 0.0
    p99_time: float = 0.0
    requests_per_second: float = 0.0
    errors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "test_name": self.test_name,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "total_time": round(self.total_time, 3),
            "min_time_ms": round(self.min_time, 3),
            "max_time_ms": round(self.max_time, 3),
            "avg_time_ms": round(self.avg_time, 3),
            "median_time_ms": round(self.median_time, 3),
            "p95_time_ms": round(self.p95_time, 3),
            "p99_time_ms": round(self.p99_time, 3),
            "requests_per_second": round(self.requests_per_second, 2),
            "error_count": len(self.errors),
        }


class PerformanceTester:
    """性能测试器"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results_dir = Path.home() / ".openclaw" / "harness" / "performance_results"
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.results: List[PerformanceMetrics] = []
        self.start_time = None

    def log(self, message: str, level: str = "info"):
        """日志记录"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [{level.upper()}] {message}")

    def http_get(self, path: str) -> tuple:
        """HTTP GET 请求（同步）"""
        url = f"{self.base_url}{path}"
        start = time.perf_counter()
        
        try:
            if AIOHTTP_AVAILABLE:
                import urllib.request
                with urllib.request.urlopen(url, timeout=30) as response:
                    data = json.loads(response.read().decode())
                    elapsed = (time.perf_counter() - start) * 1000
                    return True, data, elapsed
            else:
                with urllib.request.urlopen(url, timeout=30) as response:
                    data = json.loads(response.read().decode())
                    elapsed = (time.perf_counter() - start) * 1000
                    return True, data, elapsed
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            return False, str(e), elapsed

    async def async_get(self, session: aiohttp.ClientSession, path: str) -> tuple:
        """异步 HTTP GET 请求"""
        url = f"{self.base_url}{path}"
        start = time.perf_counter()
        
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                data = await response.json()
                elapsed = (time.perf_counter() - start) * 1000
                return True, data, elapsed
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            return False, str(e), elapsed

    async def async_post(self, session: aiohttp.ClientSession, path: str, data: dict = None) -> tuple:
        """异步 HTTP POST 请求"""
        url = f"{self.base_url}{path}"
        start = time.perf_counter()
        
        try:
            async with session.post(url, json=data or {}, timeout=aiohttp.ClientTimeout(total=30)) as response:
                result = await response.json()
                elapsed = (time.perf_counter() - start) * 1000
                return True, result, elapsed
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            return False, str(e), elapsed

    async def run_concurrent_requests(
        self,
        path: str,
        concurrent_users: int,
        requests_per_user: int,
        method: str = "GET",
        post_data: dict = None,
    ) -> PerformanceMetrics:
        """运行并发请求测试"""
        if not AIOHTTP_AVAILABLE:
            self.log("aiohttp 未安装，使用同步并发", "warning")
            return self._run_sync_concurrent_requests(path, concurrent_users, requests_per_user, method, post_data)
        
        metrics = PerformanceMetrics(test_name=f"concurrent_{concurrent_users}_users")
        all_times = []
        
        async def make_request(session, req_id: int):
            if method.upper() == "POST":
                success, data, elapsed = await self.async_post(session, path, post_data)
            else:
                success, data, elapsed = await self.async_get(session, path)
            
            metrics.total_requests += 1
            all_times.append(elapsed)
            
            if success:
                metrics.successful_requests += 1
            else:
                metrics.failed_requests += 1
                metrics.errors.append(f"Request {req_id}: {data}")
            
            return success, elapsed

        start_time = time.perf_counter()
        
        async with aiohttp.ClientSession() as session:
            tasks = []
            for user in range(concurrent_users):
                for req in range(requests_per_user):
                    req_id = user * requests_per_user + req
                    tasks.append(make_request(session, req_id))
            
            await asyncio.gather(*tasks)
        
        total_time = time.perf_counter() - start_time
        
        # 计算统计指标
        self._calculate_metrics(metrics, all_times, total_time)
        
        return metrics

    def _run_sync_concurrent_requests(
        self,
        path: str,
        concurrent_users: int,
        requests_per_user: int,
        method: str,
        post_data: dict,
    ) -> PerformanceMetrics:
        """同步并发请求测试"""
        metrics = PerformanceMetrics(test_name=f"concurrent_{concurrent_users}_users")
        all_times = []
        lock = threading.Lock()
        
        def make_request(req_id: int):
            if method.upper() == "POST":
                success, data, elapsed = self._sync_post(path, post_data)
            else:
                success, data, elapsed = self.http_get(path)
            
            with lock:
                metrics.total_requests += 1
                all_times.append(elapsed)
                if success:
                    metrics.successful_requests += 1
                else:
                    metrics.failed_requests += 1
                    metrics.errors.append(f"Request {req_id}: {data}")
        
        start_time = time.perf_counter()
        
        with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            futures = []
            for user in range(concurrent_users):
                for req in range(requests_per_user):
                    req_id = user * requests_per_user + req
                    futures.append(executor.submit(make_request, req_id))
            
            for future in futures:
                future.result()
        
        total_time = time.perf_counter() - start_time
        self._calculate_metrics(metrics, all_times, total_time)
        
        return metrics

    def _sync_post(self, path: str, data: dict = None) -> tuple:
        """同步 POST 请求"""
        url = f"{self.base_url}{path}"
        start = time.perf_counter()
        
        try:
            import urllib.request
            req = urllib.request.Request(
                url,
                data=json.dumps(data or {}).encode() if data else None,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode())
                elapsed = (time.perf_counter() - start) * 1000
                return True, result, elapsed
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            return False, str(e), elapsed

    def _calculate_metrics(self, metrics: PerformanceMetrics, all_times: List[float], total_time: float):
        """计算统计指标"""
        if not all_times:
            return
        
        metrics.total_time = total_time
        metrics.min_time = min(all_times)
        metrics.max_time = max(all_times)
        metrics.avg_time = statistics.mean(all_times)
        metrics.median_time = statistics.median(all_times)
        
        sorted_times = sorted(all_times)
        p95_idx = int(len(sorted_times) * 0.95)
        p99_idx = int(len(sorted_times) * 0.99)
        metrics.p95_time = sorted_times[p95_idx] if p95_idx < len(sorted_times) else sorted_times[-1]
        metrics.p99_time = sorted_times[p99_idx] if p99_idx < len(sorted_times) else sorted_times[-1]
        
        metrics.requests_per_second = metrics.total_requests / total_time if total_time > 0 else 0

    async def test_api_response_time(self) -> PerformanceMetrics:
        """测试 1: API 响应时间"""
        self.log("=" * 60)
        self.log("测试 1: API 响应时间", "info")
        self.log("=" * 60)
        
        endpoints = [
            "/",
            "/health",
            "/tasks/stats",
            "/websocket/stats",
            "/notifications/stats",
        ]
        
        metrics = PerformanceMetrics(test_name="api_response_time")
        all_times = []
        
        for endpoint in endpoints:
            success, data, elapsed = self.http_get(endpoint)
            metrics.total_requests += 1
            all_times.append(elapsed)
            
            status = "✓" if success else "✗"
            self.log(f"  {status} {endpoint}: {elapsed:.2f}ms", "success" if success else "error")
            
            if success:
                metrics.successful_requests += 1
            else:
                metrics.failed_requests += 1
                metrics.errors.append(f"{endpoint}: {data}")
        
        self._calculate_metrics(metrics, all_times, sum(all_times) / len(all_times))
        self.results.append(metrics)
        
        return metrics

    async def test_single_user_load(self) -> PerformanceMetrics:
        """测试 2: 单用户负载"""
        self.log("=" * 60)
        self.log("测试 2: 单用户负载 (100 次请求)", "info")
        self.log("=" * 60)
        
        metrics = await self.run_concurrent_requests(
            path="/health",
            concurrent_users=1,
            requests_per_user=100,
        )
        
        self.log(f"✓ 完成 {metrics.total_requests} 次请求", "success")
        self.log(f"✓ 平均响应时间：{metrics.avg_time:.2f}ms", "success")
        self.log(f"✓ 吞吐量：{metrics.requests_per_second:.2f} req/s", "success")
        
        self.results.append(metrics)
        return metrics

    async def test_concurrent_load(self) -> List[PerformanceMetrics]:
        """测试 3: 并发负载测试"""
        self.log("=" * 60)
        self.log("测试 3: 并发负载测试", "info")
        self.log("=" * 60)
        
        results = []
        concurrency_levels = [1, 5, 10, 20, 50]
        
        for concurrent_users in concurrency_levels:
            self.log(f"\n测试并发用户数：{concurrent_users}", "info")
            
            metrics = await self.run_concurrent_requests(
                path="/health",
                concurrent_users=concurrent_users,
                requests_per_user=20,
            )
            
            self.log(f"  ✓ 完成：{metrics.successful_requests}/{metrics.total_requests}", "success")
            self.log(f"  ✓ 平均响应：{metrics.avg_time:.2f}ms", "success")
            self.log(f"  ✓ 吞吐量：{metrics.requests_per_second:.2f} req/s", "success")
            self.log(f"  ✓ P95: {metrics.p95_time:.2f}ms", "success")
            
            results.append(metrics)
        
        self.results.extend(results)
        return results

    async def test_task_creation_load(self) -> PerformanceMetrics:
        """测试 4: 任务创建负载测试"""
        self.log("=" * 60)
        self.log("测试 4: 任务创建负载测试", "info")
        self.log("=" * 60)
        
        metrics = await self.run_concurrent_requests(
            path="/tasks",
            concurrent_users=5,
            requests_per_user=10,
            method="POST",
            post_data={"description": "性能测试任务"},
        )
        
        self.log(f"✓ 创建任务：{metrics.successful_requests}/{metrics.total_requests}", "success")
        self.log(f"✓ 平均响应：{metrics.avg_time:.2f}ms", "success")
        
        self.results.append(metrics)
        return metrics

    async def test_websocket_performance(self) -> PerformanceMetrics:
        """测试 5: WebSocket 性能测试"""
        self.log("=" * 60)
        self.log("测试 5: WebSocket 性能测试", "info")
        self.log("=" * 60)
        
        metrics = PerformanceMetrics(test_name="websocket_performance")
        
        try:
            import websockets
            
            ws_url = f"ws://localhost:8000/ws"
            message_count = 100
            all_times = []
            
            start_time = time.perf_counter()
            
            async with websockets.connect(ws_url) as websocket:
                # 测试消息发送
                for i in range(message_count):
                    msg_start = time.perf_counter()
                    
                    await websocket.send(json.dumps({"action": "heartbeat"}))
                    # 不等待响应，只测试发送性能
                    
                    elapsed = (time.perf_counter() - msg_start) * 1000
                    all_times.append(elapsed)
                    metrics.total_requests += 1
                    metrics.successful_requests += 1
            
            total_time = time.perf_counter() - start_time
            self._calculate_metrics(metrics, all_times, total_time)
            
            self.log(f"✓ 发送消息：{message_count} 条", "success")
            self.log(f"✓ 平均延迟：{metrics.avg_time:.2f}ms", "success")
            
        except ImportError:
            self.log("⚠ websockets 未安装，跳过 WebSocket 测试", "warning")
            metrics.test_name = "websocket_performance (skipped)"
        except Exception as e:
            self.log(f"✗ WebSocket 测试失败：{e}", "error")
            metrics.errors.append(str(e))
        
        self.results.append(metrics)
        return metrics

    def generate_report(self) -> str:
        """生成性能测试报告"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = self.results_dir / f"performance_report_{timestamp}.md"
        json_path = self.results_dir / f"performance_data_{timestamp}.json"
        
        # Markdown 报告
        md_lines = [
            "# Harness 性能测试报告",
            "",
            f"**测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**API 地址**: {self.base_url}",
            "",
            "## 📊 测试总览",
            "",
        ]
        
        for metrics in self.results:
            data = metrics.to_dict()
            md_lines.extend([
                f"### {data['test_name']}",
                "",
                f"- 总请求数：{data['total_requests']}",
                f"- 成功：{data['successful_requests']}",
                f"- 失败：{data['failed_requests']}",
                f"- 平均响应：{data['avg_time_ms']:.2f}ms",
                f"- P95 响应：{data['p95_time_ms']:.2f}ms",
                f"- P99 响应：{data['p99_time_ms']:.2f}ms",
                f"- 吞吐量：{data['requests_per_second']:.2f} req/s",
                "",
            ])
        
        # 保存报告
        report_content = "\n".join(md_lines)
        report_path.write_text(report_content, encoding="utf-8")
        
        # 保存 JSON 数据
        json_data = {
            "test_time": datetime.now().isoformat(),
            "base_url": self.base_url,
            "results": [m.to_dict() for m in self.results],
        }
        json_path.write_text(json.dumps(json_data, indent=2, ensure_ascii=False), encoding="utf-8")
        
        self.log(f"📄 报告已保存：{report_path}", "success")
        self.log(f"📄 数据已保存：{json_path}", "success")
        
        return str(report_path)

    async def run_all_tests(self):
        """运行所有性能测试"""
        self.log("\n" + "=" * 60)
        self.log("🚀 Harness 性能测试开始")
        self.log(f"📅 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.log(f"🌐 API: {self.base_url}")
        self.log("=" * 60 + "\n")
        
        self.start_time = time.perf_counter()
        
        # 运行测试
        await self.test_api_response_time()
        await self.test_single_user_load()
        await self.test_concurrent_load()
        await self.test_task_creation_load()
        await self.test_websocket_performance()
        
        # 生成报告
        total_time = time.perf_counter() - self.start_time
        self.log(f"\n总测试时间：{total_time:.2f}秒", "info")
        
        report_path = self.generate_report()
        
        # 打印总结
        self.log("\n" + "=" * 60)
        self.log("📊 性能测试完成", "success")
        self.log("=" * 60)
        
        total_requests = sum(m.total_requests for m in self.results)
        total_success = sum(m.successful_requests for m in self.results)
        
        self.log(f"总请求数：{total_requests}", "info")
        self.log(f"成功：{total_success}", "success")
        self.log(f"失败：{total_requests - total_success}", "error" if total_success < total_requests else "success")
        self.log(f"报告：{report_path}", "info")
        
        return all(m.failed_requests == 0 for m in self.results)


async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Harness 性能测试")
    parser.add_argument("--url", default="http://localhost:8000", help="API 基础 URL")
    parser.add_argument("--install-aiohttp", action="store_true", help="安装 aiohttp")
    
    args = parser.parse_args()
    
    if args.install_aiohttp:
        print("安装 aiohttp...")
        import subprocess
        subprocess.run(["pip3", "install", "aiohttp", "websockets", "--quiet", "--break-system-packages"], check=True)
        print("安装完成！")
        return
    
    # 创建测试器
    tester = PerformanceTester(base_url=args.url)
    
    # 运行测试
    success = await tester.run_all_tests()
    
    # 退出码
    exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
