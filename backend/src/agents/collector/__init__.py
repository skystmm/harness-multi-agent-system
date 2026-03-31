"""
Harness Backend - 多 Agent 协作系统

数据收集专家 (Collector) - 负责网络搜索、数据采集、信息整理
"""

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.utils.openclaw_tools import openclaw_tools


@dataclass
class DataSource:
    """数据源配置"""
    name: str
    url: str
    api_key: Optional[str] = None
    headers: Optional[dict] = None


@dataclass
class CollectedData:
    """收集的数据"""
    source: str
    content: str
    metadata: dict
    collected_at: datetime = field(default_factory=datetime.now)
    output_path: Optional[str] = None


class CollectorAgent:
    """
    数据收集专家 Agent

    核心职责:
    - 网络搜索 (web_search)
    - 网页抓取 (web_fetch)
    - 数据采集与整理
    - 数据质量验证
    """

    def __init__(self, output_dir: Optional[str] = None):
        self.data_sources: list[DataSource] = []
        self.collected_data: list[CollectedData] = []
        self.output_dir = Path(output_dir) if output_dir else Path.home() / ".openclaw" / "workspace-assistent" / "collector_output"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.tools = openclaw_tools

    def register_data_source(self, source: DataSource) -> None:
        """注册数据源"""
        self.data_sources.append(source)

    async def search_web(self, query: str, count: int = 10) -> list[dict]:
        """
        网络搜索

        Args:
            query: 搜索关键词
            count: 结果数量

        Returns:
            搜索结果列表
        """
        return await self.tools.web_search(query, count=count)

    async def fetch_url(self, url: str, extract_mode: str = "markdown") -> str:
        """
        抓取网页内容

        Args:
            url: 目标 URL
            extract_mode: 提取模式 (markdown/text)

        Returns:
            提取的内容
        """
        return await self.tools.web_fetch(url, extract_mode=extract_mode)

    async def collect_data(
        self,
        query: str,
        sources: Optional[list[str]] = None,
        max_depth: int = 3,
    ) -> CollectedData:
        """
        收集数据

        Args:
            query: 查询关键词
            sources: 指定数据源
            max_depth: 最大抓取深度（抓取前 N 个搜索结果）

        Returns:
            收集的数据
        """
        print(f"[Collector] Starting data collection for: {query}")
        
        # 执行网络搜索
        search_results = await self.search_web(query, count=10)
        print(f"[Collector] Found {len(search_results)} search results")
        
        # 抓取前 N 个结果的内容
        content_parts = []
        metadata = {
            "query": query,
            "sources_used": sources or ["web_search"],
            "result_count": len(search_results),
            "search_results": [],
        }
        
        for i, result in enumerate(search_results[:max_depth]):
            title = result.get("title", "Unknown")
            url = result.get("url", "")
            
            metadata["search_results"].append({
                "index": i + 1,
                "title": title,
                "url": url,
            })
            
            if url:
                print(f"[Collector] Fetching: {url}")
                page_content = await self.fetch_url(url)
                if page_content:
                    content_parts.append(
                        f"## Source {i+1}: {title}\n\n**URL**: {url}\n\n{page_content}"
                    )
        
        # 组装内容
        if content_parts:
            content = "\n\n---\n\n".join(content_parts)
        else:
            content = f"# 未找到相关内容\n\n查询：{query}\n\n搜索结果数：{len(search_results)}"
        
        # 创建数据对象
        collected = CollectedData(
            source="web_search",
            content=content,
            metadata=metadata,
        )
        
        self.collected_data.append(collected)
        
        # 保存到文件
        output_path = self._save_collected_data(collected, query)
        collected.output_path = str(output_path)
        collected.metadata["output_path"] = str(output_path)
        
        print(f"[Collector] Data saved to: {output_path}")
        return collected

    def _save_collected_data(self, data: CollectedData, query: str) -> Path:
        """保存收集的数据到文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_query = query.replace(" ", "_").replace("/", "_").replace("【", "").replace("】", "")[:50]
        filename = f"collected_{safe_query}_{timestamp}.md"
        output_path = self.output_dir / filename
        
        # 构建 Markdown 内容
        content = f"# Collected Data: {query}\n\n"
        content += f"**Source**: {data.source}\n"
        content += f"**Collected at**: {data.collected_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        content += "## Metadata\n\n"
        content += f"- Query: {data.metadata.get('query', query)}\n"
        content += f"- Sources: {', '.join(data.metadata.get('sources_used', []))}\n"
        content += f"- Result Count: {data.metadata.get('result_count', 0)}\n\n"
        
        # 搜索结果列表
        if data.metadata.get("search_results"):
            content += "## Search Results\n\n"
            for result in data.metadata["search_results"]:
                content += f"{result['index']}. **{result['title']}**\n"
                content += f"   URL: {result['url']}\n\n"
        
        content += "---\n\n## Content\n\n"
        content += data.content
        
        output_path.write_text(content, encoding="utf-8")
        
        # 同时保存 JSON 元数据
        meta_path = output_path.with_suffix(".json")
        meta = {
            "query": query,
            "source": data.source,
            "collected_at": data.collected_at.isoformat(),
            "metadata": data.metadata,
            "output_path": str(output_path),
        }
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        
        return output_path

    def validate_data(self, data: CollectedData) -> bool:
        """验证数据质量"""
        if not data.content:
            return False
        if len(data.content) < 10:
            return False
        return True

    def get_output_path(self, query: str) -> Optional[Path]:
        """获取最近一次收集的输出路径"""
        if not self.output_dir.exists():
            return None
        
        safe_query = query.replace(" ", "_").replace("/", "_").replace("【", "").replace("】", "")[:50]
        pattern = f"collected_{safe_query}_*.md"
        
        files = sorted(self.output_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        return files[0] if files else None

    def get_latest_output(self) -> Optional[CollectedData]:
        """获取最近一次收集的数据"""
        if not self.collected_data:
            return None
        return self.collected_data[-1]

    async def collect_with_retry(
        self,
        query: str,
        max_retries: int = 2,
        retry_delay: int = 5,
    ) -> CollectedData:
        """
        带重试的数据收集

        Args:
            query: 查询关键词
            max_retries: 最大重试次数
            retry_delay: 重试间隔（秒）

        Returns:
            收集的数据
        """
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    print(f"[Collector] Retry {attempt}/{max_retries} for: {query}")
                    await asyncio.sleep(retry_delay)
                
                result = await self.collect_data(query)
                
                if self.validate_data(result):
                    return result
                else:
                    last_error = "Data validation failed"
                    
            except Exception as e:
                last_error = str(e)
                print(f"[Collector] Attempt {attempt + 1} failed: {e}")
        
        # 所有重试失败，返回空数据
        return CollectedData(
            source="web_search",
            content=f"# 数据收集失败\n\n查询：{query}\n\n错误：{last_error}",
            metadata={"error": last_error, "query": query},
        )


# 全局单例
collector_agent = CollectorAgent()
