"""
Harness Backend - 多 Agent 协作系统

产品专家 (PD) - 负责 PRD 撰写、需求分析、功能设计
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.utils.openclaw_tools import openclaw_tools


@dataclass
class Feature:
    """功能定义"""
    name: str
    description: str
    priority: str  # P0/P1/P2
    acceptance_criteria: list[str] = field(default_factory=list)
    user_stories: list[str] = field(default_factory=list)
    technical_notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "name": self.name,
            "description": self.description,
            "priority": self.priority,
            "acceptance_criteria": self.acceptance_criteria,
            "user_stories": self.user_stories,
            "technical_notes": self.technical_notes,
        }


@dataclass
class PRD:
    """产品需求文档"""
    title: str
    version: str
    created_at: datetime
    updated_at: datetime
    author: str
    features: list[Feature] = field(default_factory=list)
    user_stories: list[str] = field(default_factory=list)
    technical_requirements: list[str] = field(default_factory=list)
    background: str = ""
    goals: list[str] = field(default_factory=list)
    non_goals: list[str] = field(default_factory=list)
    collected_data_path: Optional[str] = None
    references: list[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        """转换为 Markdown 格式"""
        lines = [
            f"# {self.title}",
            "",
            f"**版本**: {self.version}",
            f"**创建时间**: {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
            f"**更新时间**: {self.updated_at.strftime('%Y-%m-%d %H:%M:%S')}",
            f"**作者**: {self.author}",
            "",
        ]

        if self.background:
            lines.extend([
                "## 项目背景",
                "",
                self.background,
                "",
            ])

        if self.goals:
            lines.extend([
                "## 项目目标",
                "",
            ])
            for goal in self.goals:
                lines.append(f"- {goal}")
            lines.append("")

        if self.non_goals:
            lines.extend([
                "## 非目标范围",
                "",
            ])
            for goal in self.non_goals:
                lines.append(f"- {goal}")
            lines.append("")

        if self.user_stories:
            lines.extend([
                "## 用户故事",
                "",
            ])
            for story in self.user_stories:
                lines.append(f"- {story}")
            lines.append("")

        lines.extend([
            "## 功能列表",
            "",
        ])

        # 按优先级排序
        priority_order = {"P0": 0, "P1": 1, "P2": 2}
        sorted_features = sorted(self.features, key=lambda f: priority_order.get(f.priority, 99))

        for feature in sorted_features:
            lines.append(f"### {feature.name} ({feature.priority})")
            lines.append(f"{feature.description}")
            lines.append("")
            
            if feature.user_stories:
                lines.append("**用户故事**:")
                for story in feature.user_stories:
                    lines.append(f"- {story}")
                lines.append("")
            
            if feature.acceptance_criteria:
                lines.append("**验收标准**:")
                for criteria in feature.acceptance_criteria:
                    lines.append(f"- {criteria}")
                lines.append("")
            
            if feature.technical_notes:
                lines.append("**技术备注**:")
                for note in feature.technical_notes:
                    lines.append(f"- {note}")
                lines.append("")

        if self.technical_requirements:
            lines.extend([
                "## 技术需求",
                "",
            ])
            for req in self.technical_requirements:
                lines.append(f"- {req}")
            lines.append("")

        if self.references:
            lines.extend([
                "## 参考资料",
                "",
            ])
            for ref in self.references:
                lines.append(f"- {ref}")
            lines.append("")

        if self.collected_data_path:
            lines.extend([
                "## 数据收集",
                "",
                f"参见：{self.collected_data_path}",
                "",
            ])

        return "\n".join(lines)


class PDAgent:
    """
    产品专家 Agent

    核心职责:
    - 需求分析与拆解
    - PRD 文档撰写
    - 功能设计
    - 验收标准定义
    """

    def __init__(self, output_dir: Optional[str] = None):
        self.prds: dict[str, PRD] = {}
        self.output_dir = Path(output_dir) if output_dir else Path.home() / ".openclaw" / "workspace-assistent" / "prd_output"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.tools = openclaw_tools

    def analyze_requirement(
        self,
        requirement: str,
        collected_data_path: Optional[str] = None,
    ) -> list[Feature]:
        """
        分析需求并拆解为功能

        Args:
            requirement: 原始需求描述
            collected_data_path: 可选的数据收集结果路径

        Returns:
            功能列表
        """
        print(f"[PD] Analyzing requirement: {requirement}")
        
        # 读取收集的数据（如果有）
        collected_content = ""
        if collected_data_path:
            try:
                collected_content = Path(collected_data_path).read_text(encoding="utf-8")[:10000]
                print(f"[PD] Loaded collected data from: {collected_data_path}")
            except Exception as e:
                print(f"[PD] Failed to load collected data: {e}")
        
        # 构建分析提示
        prompt = self._build_analysis_prompt(requirement, collected_content)
        
        # 使用 AI 分析需求（通过调用 AI 模型）
        features = self._ai_analyze_requirement(prompt, requirement)
        
        if not features:
            # 降级：使用基于规则的分析
            features = self._rule_based_analysis(requirement)
        
        print(f"[PD] Generated {len(features)} features")
        return features

    def _build_analysis_prompt(self, requirement: str, collected_content: str) -> str:
        """构建分析提示"""
        prompt = f"""请分析以下产品需求，并拆解为具体的功能列表。

## 原始需求
{requirement}

"""
        if collected_content:
            prompt += f"""## 参考数据
{collected_content[:5000]}

"""
        
        prompt += """## 输出要求

请按以下格式输出功能列表：

### 功能名称 (优先级 P0/P1/P2)
功能描述...

**用户故事**:
- 作为 [用户角色]，我希望 [功能]，以便 [价值]

**验收标准**:
- [可验证的标准 1]
- [可验证的标准 2]

**技术备注**:
- [技术实现要点]

---

请确保：
1. P0 功能是核心 MVP，必须实现
2. P1 功能是重要增强
3. P2 功能是锦上添花
4. 每个功能都有明确的验收标准
"""
        return prompt

    def _ai_analyze_requirement(self, prompt: str, requirement: str) -> list[Feature]:
        """使用 AI 分析需求"""
        # 这里应该调用 AI 模型 API
        # 当前实现：使用简化的规则分析 + 启发式方法
        
        features = []
        
        # 从需求中提取关键词
        keywords = self._extract_keywords(requirement)
        
        # 根据关键词生成功能
        if any(kw in requirement.lower() for kw in ["小程序", "miniprogram", "wechat"]):
            features.extend(self._generate_miniprogram_features(requirement))
        
        if any(kw in requirement.lower() for kw in ["记账", "bookkeeping", "财务", "finance"]):
            features.extend(self._generate_bookkeeping_features(requirement))
        
        if any(kw in requirement.lower() for kw in ["共享", "shared", "协作", "collab"]):
            features.extend(self._generate_sharing_features(requirement))
        
        if any(kw in requirement.lower() for kw in ["日历", "calendar", "日程"]):
            features.extend(self._generate_calendar_features(requirement))
        
        if any(kw in requirement.lower() for kw in ["IPO", "股票", "stock", "投资"]):
            features.extend(self._generate_investment_features(requirement))
        
        # 去重
        seen_names = set()
        unique_features = []
        for f in features:
            if f.name not in seen_names:
                seen_names.add(f.name)
                unique_features.append(f)
        
        return unique_features

    def _rule_based_analysis(self, requirement: str) -> list[Feature]:
        """基于规则的需求分析（降级方案）"""
        return [
            Feature(
                name="用户认证",
                description="实现用户登录、注册、授权等功能",
                priority="P0",
                acceptance_criteria=[
                    "支持微信一键登录",
                    "支持手机号验证码登录",
                    "用户信息持久化存储",
                ],
            ),
            Feature(
                name="核心功能",
                description="实现产品的主要业务逻辑",
                priority="P0",
                acceptance_criteria=[
                    "核心功能流程完整",
                    "用户操作流畅无卡顿",
                    "数据实时同步",
                ],
            ),
            Feature(
                name="数据展示",
                description="数据可视化展示和查询",
                priority="P1",
                acceptance_criteria=[
                    "支持图表展示",
                    "支持数据筛选",
                    "支持导出功能",
                ],
            ),
        ]

    def _extract_keywords(self, text: str) -> list[str]:
        """提取关键词"""
        # 简单的中文分词（基于常见词）
        common_words = [
            "小程序", "登录", "注册", "分享", "记账", "日历", "日程",
            "数据", "统计", "报表", "导出", "导入", "同步",
            "用户", "权限", "管理", "设置", "通知", "消息",
        ]
        
        keywords = []
        for word in common_words:
            if word in text:
                keywords.append(word)
        
        return keywords

    def _generate_miniprogram_features(self, requirement: str) -> list[Feature]:
        """生成小程序相关功能"""
        return [
            Feature(
                name="微信授权登录",
                description="支持微信小程序一键登录，获取用户基本信息",
                priority="P0",
                acceptance_criteria=[
                    "点击登录按钮触发微信授权",
                    "获取用户昵称、头像、openid",
                    "登录状态持久化",
                ],
                user_stories=[
                    "作为用户，我希望一键登录，以便快速使用小程序",
                ],
            ),
            Feature(
                name="小程序分享",
                description="支持将小程序页面分享给好友或群聊",
                priority="P1",
                acceptance_criteria=[
                    "自定义分享标题和图片",
                    "分享卡片携带页面参数",
                    "分享回调处理",
                ],
            ),
        ]

    def _generate_bookkeeping_features(self, requirement: str) -> list[Feature]:
        """生成记账相关功能"""
        return [
            Feature(
                name="快速记账",
                description="支持快速记录收入/支出，选择分类和金额",
                priority="P0",
                acceptance_criteria=[
                    "支持输入金额（整数和小数）",
                    "支持选择收支分类",
                    "支持添加备注",
                    "支持选择日期",
                ],
                user_stories=[
                    "作为用户，我希望快速记账，以便记录日常开销",
                ],
            ),
            Feature(
                name="分类管理",
                description="支持自定义收支分类，支持多级分类",
                priority="P1",
                acceptance_criteria=[
                    "支持添加/编辑/删除分类",
                    "支持分类图标选择",
                    "支持分类排序",
                ],
            ),
            Feature(
                name="统计报表",
                description="收支统计、趋势分析、分类占比",
                priority="P1",
                acceptance_criteria=[
                    "支持日报/周报/月报切换",
                    "支持分类统计图表",
                    "支持趋势折线图",
                    "支持数据导出",
                ],
            ),
        ]

    def _generate_sharing_features(self, requirement: str) -> list[Feature]:
        """生成共享/协作相关功能"""
        return [
            Feature(
                name="共享账本",
                description="支持创建共享账本，邀请成员共同记账",
                priority="P0",
                acceptance_criteria=[
                    "支持创建共享账本",
                    "支持生成邀请码/链接",
                    "支持成员权限管理（管理员/普通成员）",
                    "支持成员列表查看",
                ],
                user_stories=[
                    "作为用户，我希望创建共享账本，以便和家人/朋友共同记账",
                ],
            ),
            Feature(
                name="实时同步",
                description="多成员记账数据实时同步",
                priority="P0",
                acceptance_criteria=[
                    "新增记录实时同步到所有成员",
                    "修改/删除操作实时同步",
                    "支持冲突处理",
                ],
            ),
        ]

    def _generate_calendar_features(self, requirement: str) -> list[Feature]:
        """生成日历相关功能"""
        return [
            Feature(
                name="日历视图",
                description="支持月视图/周视图/日视图展示",
                priority="P0",
                acceptance_criteria=[
                    "支持切换月/周/日视图",
                    "支持日期跳转",
                    "支持今日快速定位",
                ],
            ),
            Feature(
                name="日程管理",
                description="支持添加/编辑/删除日程",
                priority="P0",
                acceptance_criteria=[
                    "支持设置日程标题、时间、提醒",
                    "支持日程分类/标签",
                    "支持日程重复设置",
                ],
            ),
        ]

    def _generate_investment_features(self, requirement: str) -> list[Feature]:
        """生成投资相关功能"""
        return [
            Feature(
                name="IPO 日历",
                description="展示近期 IPO 股票信息",
                priority="P0",
                acceptance_criteria=[
                    "展示 IPO 日期、公司名称、代码",
                    "展示募资规模、发行价",
                    "支持日历视图筛选",
                ],
            ),
            Feature(
                name="申购提醒",
                description="IPO 申购截止提醒",
                priority="P1",
                acceptance_criteria=[
                    "支持设置提醒时间",
                    "支持消息推送",
                    "支持一键跳转申购",
                ],
            ),
        ]

    def create_prd(
        self,
        title: str,
        requirement: str,
        features: Optional[list[Feature]] = None,
        author: str = "AI Agent",
        background: str = "",
        goals: Optional[list[str]] = None,
        non_goals: Optional[list[str]] = None,
        collected_data_path: Optional[str] = None,
    ) -> PRD:
        """
        创建 PRD 文档

        Args:
            title: PRD 标题
            requirement: 原始需求
            features: 功能列表（如不提供则自动分析）
            author: 作者
            background: 项目背景
            goals: 项目目标
            non_goals: 非目标范围
            collected_data_path: 数据收集结果路径

        Returns:
            PRD 文档
        """
        now = datetime.now()
        
        if not features:
            features = self.analyze_requirement(requirement, collected_data_path)

        prd = PRD(
            title=title,
            version="1.0",
            created_at=now,
            updated_at=now,
            author=author,
            features=features,
            background=background,
            goals=goals or [],
            non_goals=non_goals or [],
            collected_data_path=collected_data_path,
        )

        self.prds[title] = prd
        return prd

    def save_prd(self, prd: PRD, filename: Optional[str] = None) -> Path:
        """保存 PRD 到文件"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_title = prd.title.replace(" ", "_").replace("/", "_").replace("【", "").replace("】", "")[:50]
            filename = f"prd_{safe_title}_{timestamp}.md"
        
        output_path = self.output_dir / filename
        content = prd.to_markdown()
        output_path.write_text(content, encoding="utf-8")
        
        # 同时保存 JSON 元数据
        meta_path = output_path.with_suffix(".json")
        meta = {
            "title": prd.title,
            "version": prd.version,
            "created_at": prd.created_at.isoformat(),
            "features": [f.to_dict() for f in prd.features],
            "background": prd.background,
            "goals": prd.goals,
            "output_path": str(output_path),
        }
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        
        print(f"[PD] PRD saved to: {output_path}")
        return output_path

    def get_prd(self, title: str) -> Optional[PRD]:
        """获取 PRD"""
        return self.prds.get(title)

    def get_latest_prd_path(self) -> Optional[Path]:
        """获取最新生成的 PRD 路径"""
        if not self.output_dir.exists():
            return None
        
        prd_files = list(self.output_dir.glob("prd_*.md"))
        if not prd_files:
            return None
        
        return sorted(prd_files, key=lambda p: p.stat().st_mtime, reverse=True)[0]


# 全局单例
pd_agent = PDAgent()
