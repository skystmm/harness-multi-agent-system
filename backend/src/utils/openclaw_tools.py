"""
Harness Backend - OpenClaw 工具集成层

提供与 OpenClaw 原生工具的集成接口
"""

import asyncio
import json
import subprocess
from pathlib import Path
from typing import Optional, Any


class OpenClawTools:
    """
    OpenClaw 工具调用封装

    提供 web_search, web_fetch, sessions_spawn 等工具的调用接口
    """

    def __init__(self):
        self.cache_dir = Path.home() / ".openclaw" / ".tools_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    async def web_search(self, query: str, count: int = 10) -> list[dict]:
        """
        网络搜索

        Args:
            query: 搜索关键词
            count: 结果数量 (1-20)

        Returns:
            搜索结果列表，每项包含：title, url, content
        """
        # 尝试使用 openclaw CLI
        try:
            cmd = [
                "openclaw", "web_search",
                "--query", query,
                "--count", str(min(count, 20)),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                # 尝试解析 JSON 输出
                try:
                    data = json.loads(result.stdout)
                    if isinstance(data, list):
                        return data
                    elif isinstance(data, dict) and "results" in data:
                        return data["results"]
                except json.JSONDecodeError:
                    pass
                
                # 降级：解析文本输出
                return self._parse_search_output(result.stdout)
            else:
                print(f"web_search error: {result.stderr}")
                return []
                
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            print(f"web_search failed: {e}")
            return []

    def _parse_search_output(self, output: str) -> list[dict]:
        """解析搜索命令的文本输出"""
        results = []
        current = {}
        
        for line in output.strip().split("\n"):
            line = line.strip()
            if not line:
                if current:
                    results.append(current)
                    current = {}
                continue
            
            if line.startswith("Title:"):
                current["title"] = line[6:].strip()
            elif line.startswith("URL:"):
                current["url"] = line[4:].strip()
            elif line.startswith("Content:") or line.startswith("Snippet:"):
                current["content"] = line.split(":", 1)[1].strip() if ":" in line else ""
        
        if current:
            results.append(current)
        
        return results

    async def web_fetch(self, url: str, extract_mode: str = "markdown", max_chars: int = 50000) -> str:
        """
        抓取网页内容

        Args:
            url: 目标 URL
            extract_mode: 提取模式 (markdown/text)
            max_chars: 最大字符数

        Returns:
            提取的内容
        """
        try:
            cmd = [
                "openclaw", "web_fetch",
                "--url", url,
                "--mode", extract_mode,
                "--max-chars", str(max_chars),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                return result.stdout
            else:
                print(f"web_fetch error: {result.stderr}")
                return ""
                
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            print(f"web_fetch failed: {e}")
            return ""

    async def sessions_spawn(
        self,
        task: str,
        label: Optional[str] = None,
        mode: str = "run",
        runtime: str = "subagent",
        timeout_seconds: int = 1800,
        stream_to: Optional[str] = None,
    ) -> dict:
        """
         spawn 子 Agent 会话

        Args:
            task: 任务描述
            label: 会话标签
            mode: 模式 (run/session)
            runtime: 运行时 (subagent/acp)
            timeout_seconds: 超时时间
            stream_to: 输出流目标 (parent)

        Returns:
            会话信息：{session_id, sessionKey, status}
        """
        try:
            cmd = [
                "openclaw", "sessions_spawn",
                "--task", task,
                "--mode", mode,
                "--runtime", runtime,
                "--timeout", str(timeout_seconds),
            ]
            
            if label:
                cmd.extend(["--label", label])
            
            if stream_to:
                cmd.extend(["--stream-to", stream_to])
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                # 尝试解析 JSON 输出
                try:
                    return json.loads(result.stdout)
                except json.JSONDecodeError:
                    # 解析文本输出提取 session_id
                    session_id = self._extract_session_id(result.stdout)
                    return {
                        "session_id": session_id,
                        "sessionKey": session_id,
                        "status": "spawned",
                    }
            else:
                print(f"sessions_spawn error: {result.stderr}")
                return {"error": result.stderr}
                
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            print(f"sessions_spawn failed: {e}")
            return {"error": str(e)}

    def _extract_session_id(self, output: str) -> str:
        """从输出中提取 session ID"""
        import re
        
        # 尝试匹配 session_id 或 sessionKey
        patterns = [
            r'session_id["\s:=]+["\']?([a-zA-Z0-9_-]+)["\']?',
            r'sessionKey["\s:=]+["\']?([a-zA-Z0-9_-]+)["\']?',
            r'Session["\s:=]+["\']?([a-zA-Z0-9_-]+)["\']?',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                return match.group(1)
        
        # 降级：使用时间戳生成
        from datetime import datetime
        return f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"

    async def sessions_send(self, session_key: str, message: str, timeout_seconds: int = 300) -> str:
        """
        发送消息到子会话

        Args:
            session_key: 会话密钥
            message: 消息内容
            timeout_seconds: 超时时间

        Returns:
            响应消息
        """
        try:
            cmd = [
                "openclaw", "sessions_send",
                "--session", session_key,
                "--message", message,
                "--timeout", str(timeout_seconds),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_seconds + 10)
            
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                return f"Error: {result.stderr}"
                
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            return f"Error: {e}"

    async def sessions_list(self, limit: int = 10, active_minutes: Optional[int] = None) -> list[dict]:
        """
        列出会话

        Args:
            limit: 数量限制
            active_minutes: 最近活跃时间（分钟）

        Returns:
            会话列表
        """
        try:
            cmd = ["openclaw", "sessions_list", "--limit", str(limit)]
            
            if active_minutes:
                cmd.extend(["--active-minutes", str(active_minutes)])
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                try:
                    data = json.loads(result.stdout)
                    return data if isinstance(data, list) else data.get("sessions", [])
                except json.JSONDecodeError:
                    return self._parse_sessions_output(result.stdout)
            else:
                return []
                
        except Exception as e:
            print(f"sessions_list error: {e}")
            return []

    def _parse_sessions_output(self, output: str) -> list[dict]:
        """解析会话列表的文本输出"""
        sessions = []
        
        for line in output.strip().split("\n"):
            if not line.strip():
                continue
            
            # 简单解析：假设每行是一个会话
            sessions.append({
                "session": line.strip(),
                "label": "",
            })
        
        return sessions


# 全局单例
openclaw_tools = OpenClawTools()
