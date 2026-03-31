"""
Harness Backend - 多 Agent 协作系统

技术专家 (RD) - 负责编码实现、代码审查、技术设计
"""

import asyncio
import json
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional

from src.utils.openclaw_tools import openclaw_tools
from src.utils.code_formatter import code_formatter


class CodeLanguage(str, Enum):
    """编程语言"""
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    RUST = "rust"
    WXSS = "wxss"
    WXML = "wxml"
    JSON = "json"
    MARKDOWN = "markdown"


@dataclass
class CodeFile:
    """代码文件"""
    path: str
    language: CodeLanguage
    content: str
    created_at: datetime = field(default_factory=datetime.now)
    prd_reference: Optional[str] = None
    description: str = ""

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "path": self.path,
            "language": self.language.value,
            "content": self.content,
            "created_at": self.created_at.isoformat(),
            "prd_reference": self.prd_reference,
            "description": self.description,
        }


@dataclass
class CodeReview:
    """代码审查结果"""
    file_path: str
    issues: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    passed: bool = True
    review_time: datetime = field(default_factory=datetime.now)
    language: Optional[CodeLanguage] = None

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "file_path": self.file_path,
            "issues": self.issues,
            "suggestions": self.suggestions,
            "passed": self.passed,
            "review_time": self.review_time.isoformat(),
            "language": self.language.value if self.language else None,
        }


class RDAgent:
    """
    技术专家 Agent

    核心职责:
    - 代码实现
    - 代码审查
    - 技术设计
    - 单元测试编写
    """

    def __init__(self, projects_dir: Optional[str] = None):
        self.code_files: dict[str, CodeFile] = {}
        self.project_root: Optional[Path] = None
        self.projects_dir = Path(projects_dir) if projects_dir else Path.home() / ".openclaw" / "workspace-assistent" / "projects"
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self.reviews: dict[str, CodeReview] = {}
        self.tools = openclaw_tools

    def set_project_root(self, project_name: str) -> Path:
        """设置项目根目录并创建标准结构"""
        self.project_root = self.projects_dir / project_name
        self.project_root.mkdir(parents=True, exist_ok=True)
        
        # 创建标准目录结构（小程序规范）
        miniprogram_dir = self.project_root / f"{project_name}_miniprogram"
        miniprogram_dir.mkdir(exist_ok=True)
        
        server_dir = self.project_root / f"{project_name}_server"
        server_dir.mkdir(exist_ok=True)
        
        print(f"[RD] Project root set to: {self.project_root}")
        return self.project_root

    async def generate_code(
        self,
        requirement: str,
        language: CodeLanguage,
        file_path: str,
        prd_path: Optional[str] = None,
        context: Optional[str] = None,
        auto_format: bool = True,
    ) -> CodeFile:
        """
        生成代码

        Args:
            requirement: 需求描述
            language: 编程语言
            file_path: 文件路径
            prd_path: PRD 文档路径（可选）
            context: 额外上下文（可选）

        Returns:
            生成的代码文件
        """
        print(f"[RD] Generating {language.value} code for: {file_path}")
        
        # 读取 PRD（如果有）
        prd_content = ""
        if prd_path:
            try:
                prd_content = Path(prd_path).read_text(encoding="utf-8")[:5000]
            except Exception as e:
                print(f"[RD] Failed to read PRD: {e}")
        
        # 生成代码
        content = await self._ai_generate_code(requirement, language, file_path, prd_content, context)
        
        code_file = CodeFile(
            path=file_path,
            language=language,
            content=content,
            prd_reference=prd_path,
            description=requirement[:100],
        )
        
        self.code_files[file_path] = code_file
        self.save_code(code_file, auto_format=auto_format)
        
        print(f"[RD] Code saved to: {self.project_root / file_path if self.project_root else file_path}")
        return code_file

    async def _ai_generate_code(
        self,
        requirement: str,
        language: CodeLanguage,
        file_path: str,
        prd_content: str = "",
        context: str = "",
    ) -> str:
        """使用 AI 生成代码"""
        # 构建提示
        prompt = self._build_code_generation_prompt(requirement, language, file_path, prd_content, context)
        
        # 这里应该调用 AI 模型 API
        # 当前实现：使用模板生成 + 启发式方法
        
        content = self._generate_code_template(requirement, language, file_path, prd_content)
        return content

    def _build_code_generation_prompt(
        self,
        requirement: str,
        language: CodeLanguage,
        file_path: str,
        prd_content: str,
        context: str,
    ) -> str:
        """构建代码生成提示"""
        prompt = f"""请生成以下代码文件：

## 文件路径
{file_path}

## 编程语言
{language.value}

## 需求描述
{requirement}

"""
        if prd_content:
            prompt += f"""## PRD 参考
{prd_content[:3000]}

"""
        
        if context:
            prompt += f"""## 额外上下文
{context}

"""
        
        prompt += """## 要求
1. 代码完整、可运行
2. 遵循最佳实践
3. 添加必要的注释
4. 处理边界情况
"""
        return prompt

    def _generate_code_template(
        self,
        requirement: str,
        language: CodeLanguage,
        file_path: str,
        prd_content: str = "",
    ) -> str:
        """生成代码模板"""
        
        if language == CodeLanguage.TYPESCRIPT:
            return self._generate_typescript(requirement, file_path, prd_content)
        
        elif language == CodeLanguage.PYTHON:
            return self._generate_python(requirement, file_path, prd_content)
        
        elif language == CodeLanguage.WXSS:
            return self._generate_wxss(requirement, file_path)
        
        elif language == CodeLanguage.WXML:
            return self._generate_wxml(requirement, file_path)
        
        elif language == CodeLanguage.JSON:
            return self._generate_json(requirement, file_path)
        
        elif language == CodeLanguage.MARKDOWN:
            return self._generate_markdown(requirement, file_path, prd_content)
        
        else:
            return f"// {file_path}\n// TODO: Implement\n// Requirement: {requirement}\n"

    def _generate_typescript(self, requirement: str, file_path: str, prd_content: str) -> str:
        """生成 TypeScript 代码"""
        component_name = Path(file_path).stem.replace("-", "_").replace(".", "_")
        
        # 判断是否是页面组件
        is_page = "pages" in file_path
        
        if is_page:
            return f'''/**
 * {file_path}
 * {requirement}
 */

import React, {{ useState, useEffect }} from 'react';
import {{ View, Text, Button }} from '@tarojs/components';
import Taro from '@tarojs/taro';

interface PageState {{
  // TODO: Define state
  loading: boolean;
  error: string | null;
}}

const {component_name}: React.FC = () => {{
  const [state, setState] = useState<PageState>({{
    loading: false,
    error: null,
  }});

  useEffect(() => {{
    // TODO: Initialize page
    console.log('{component_name} mounted');
    
    return () => {{
      console.log('{component_name} unmounted');
    }};
  }}, []);

  const handleAction = async () => {{
    try {{
      setState(prev => ({{ ...prev, loading: true }}));
      // TODO: Implement action
    }} catch (error) {{
      setState(prev => ({{ ...prev, error: String(error), loading: false }}));
    }} finally {{
      setState(prev => ({{ ...prev, loading: false }}));
    }}
  }};

  return (
    <View className="{component_name}-container">
      <View className="header">
        <Text className="title">{component_name}</Text>
      </View>
      
      <View className="content">
        <Text>Requirement: {requirement[:50]}...</Text>
        
        {{state.loading && <Text>Loading...</Text>}}
        {{state.error && <Text className="error">{{state.error}}</Text>}}
      </View>
      
      <View className="footer">
        <Button onClick={{handleAction}} type="primary">
          操作
        </Button>
      </View>
    </View>
  );
}};

export default {component_name};
'''
        else:
            # 普通组件
            return f'''/**
 * {file_path}
 * {requirement}
 */

import React, {{ useState, useEffect }} from 'react';

interface Props {{
  // TODO: Define props
}}

export const {component_name}: React.FC<Props> = ({{}}) => {{
  const [data, setData] = useState<any>(null);

  useEffect(() => {{
    // TODO: Initialize component
    console.log('{component_name} mounted');
  }}, []);

  return (
    <div className="{component_name}-component">
      <h3>{component_name}</h3>
      <p>Requirement: {requirement[:50]}...</p>
    </div>
  );
}};

export default {component_name};
'''

    def _generate_python(self, requirement: str, file_path: str, prd_content: str) -> str:
        """生成 Python 代码"""
        module_name = Path(file_path).stem
        
        return f'''"""
{file_path}
{requirement}
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class {module_name.title().replace("_", "")}Result:
    """Result dataclass"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None


class {module_name.title().replace("_", "")}:
    """
    {requirement}
    """

    def __init__(self):
        self.initialized = False

    async def initialize(self) -> None:
        """Initialize component"""
        logger.info("Initializing {module_name}")
        # TODO: Add initialization logic
        self.initialized = True

    async def execute(self, **kwargs) -> {module_name.title().replace("_", "")}Result:
        """
        Execute main logic

        Args:
            **kwargs: Input parameters

        Returns:
            Result object
        """
        if not self.initialized:
            await self.initialize()

        try:
            logger.info("Executing {module_name}")
            # TODO: Implement logic
            result = {module_name.title().replace("_", "")}Result(
                success=True,
                data={{}},
            )
            return result
        except Exception as e:
            logger.exception("Execution failed")
            return {module_name.title().replace("_", "")}Result(
                success=False,
                error=str(e),
            )


def main():
    """Main function"""
    import asyncio
    
    async def run():
        component = {module_name.title().replace("_", "")}()
        result = await component.execute()
        print(f"Result: {{result}}")
    
    asyncio.run(run())


if __name__ == "__main__":
    main()
'''

    def _generate_wxss(self, requirement: str, file_path: str) -> str:
        """生成 WXSS 样式"""
        component_name = Path(file_path).stem
        
        return f'''/* {file_path} */
/* {requirement} */

.{component_name}-container {{
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background-color: #f5f5f5;
}}

.{component_name}-header {{
  padding: 30rpx;
  background-color: #fff;
  border-bottom: 1rpx solid #eee;
}}

.{component_name}-title {{
  font-size: 36rpx;
  font-weight: bold;
  color: #333;
}}

.{component_name}-content {{
  flex: 1;
  padding: 30rpx;
}}

.{component_name}-footer {{
  padding: 30rpx;
  background-color: #fff;
  border-top: 1rpx solid #eee;
}}

.error {{
  color: #ff4444;
  font-size: 28rpx;
  margin-top: 20rpx;
}}

.loading {{
  color: #999;
  font-size: 28rpx;
  text-align: center;
}}
'''

    def _generate_wxml(self, requirement: str, file_path: str) -> str:
        """生成 WXML 模板"""
        component_name = Path(file_path).stem
        
        return f'''<!-- {file_path} -->
<!-- {requirement} -->

<view class="{component_name}-container">
  <!-- Header -->
  <view class="{component_name}-header">
    <text class="{component_name}-title">Page Title</text>
  </view>

  <!-- Content -->
  <view class="{component_name}-content">
    <text>Requirement: {requirement[:50]}...</text>
    
    <!-- Loading State -->
    <view wx:if="{{loading}}" class="loading">
      <text>Loading...</text>
    </view>
    
    <!-- Error State -->
    <view wx:if="{{error}}" class="error">
      <text>{{error}}</text>
    </view>
  </view>

  <!-- Footer -->
  <view class="{component_name}-footer">
    <button bindtap="handleAction" type="primary">
      操作
    </button>
  </view>
</view>
'''

    def _generate_json(self, requirement: str, file_path: str) -> str:
        """生成 JSON 配置"""
        return json.dumps({
            "name": Path(file_path).stem,
            "description": requirement[:100],
            "version": "1.0.0",
            "generated_at": datetime.now().isoformat(),
        }, ensure_ascii=False, indent=2)

    def _generate_markdown(self, requirement: str, file_path: str, prd_content: str) -> str:
        """生成 Markdown 文档"""
        return f'''# {Path(file_path).stem}

**需求**: {requirement}

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## 概述

TODO: 填写概述

## 实现方案

TODO: 填写实现方案

## 代码结构

TODO: 填写代码结构

## 测试计划

TODO: 填写测试计划

## 参考资料

- PRD: {prd_content[:100] if prd_content else 'N/A'}
'''

    async def review_code(self, file_path: str) -> CodeReview:
        """
        代码审查

        Args:
            file_path: 文件路径

        Returns:
            审查结果
        """
        code_file = self.code_files.get(file_path)
        
        # 读取代码内容
        if code_file:
            content = code_file.content
            language = code_file.language
        else:
            # 尝试从文件读取
            full_path = self.project_root / file_path if self.project_root else Path(file_path)
            if full_path.exists():
                content = full_path.read_text(encoding="utf-8")
                language = self._detect_language(file_path)
            else:
                return CodeReview(
                    file_path=file_path,
                    issues=["File not found"],
                    passed=False,
                )
        
        issues = []
        suggestions = []
        
        lines = content.split("\n")
        
        # 通用检查
        # 1. 行长度检查
        for i, line in enumerate(lines, 1):
            if len(line) > 120:
                issues.append(f"Line {i}: Line too long ({len(line)} > 120)")
        
        # 2. TODO 检查
        todo_count = content.upper().count("TODO")
        if todo_count > 0:
            suggestions.append(f"Found {todo_count} TODO comment(s) - consider implementing")
        
        # 3. 尾随空行检查
        if content.endswith("\n\n\n"):
            suggestions.append("Remove trailing blank lines")
        
        # 4. 文件末尾换行检查
        if not content.endswith("\n"):
            suggestions.append("Add newline at end of file")
        
        # 语言特定检查
        if language == CodeLanguage.PYTHON:
            issues.extend(self._review_python(content, lines))
        elif language == CodeLanguage.TYPESCRIPT:
            issues.extend(self._review_typescript(content, lines))
        
        passed = len(issues) == 0
        
        review = CodeReview(
            file_path=file_path,
            issues=issues,
            suggestions=suggestions,
            passed=passed,
            language=language,
        )
        
        self.reviews[file_path] = review
        return review

    def _review_python(self, content: str, lines: list[str]) -> list[str]:
        """Python 代码审查"""
        issues = []
        
        # 检查 import
        if "def " in content and "import" not in content:
            issues.append("Consider adding necessary imports")
        
        # 检查 docstring
        if "def " in content and '"""' not in content and "'''" not in content:
            issues.append("Add docstrings to functions")
        
        # 检查 print 语句（应该用 logging）
        if "print(" in content and "logging" not in content:
            issues.append("Consider using logging instead of print")
        
        return issues

    def _review_typescript(self, content: str, lines: list[str]) -> list[str]:
        """TypeScript 代码审查"""
        issues = []
        
        # 检查 any 类型
        if ": any" in content or "<any>" in content:
            issues.append("Avoid using 'any' type, use proper types")
        
        # 检查 console.log
        if "console.log" in content:
            issues.append("Remove console.log statements before production")
        
        # 检查 var
        if re.search(r'\bvar\b', content):
            issues.append("Use 'let' or 'const' instead of 'var'")
        
        return issues

    def _detect_language(self, file_path: str) -> CodeLanguage:
        """检测文件语言"""
        ext = Path(file_path).suffix.lower()
        
        ext_map = {
            ".py": CodeLanguage.PYTHON,
            ".ts": CodeLanguage.TYPESCRIPT,
            ".tsx": CodeLanguage.TYPESCRIPT,
            ".js": CodeLanguage.JAVASCRIPT,
            ".jsx": CodeLanguage.JAVASCRIPT,
            ".wxss": CodeLanguage.WXSS,
            ".wxml": CodeLanguage.WXML,
            ".json": CodeLanguage.JSON,
            ".md": CodeLanguage.MARKDOWN,
        }
        
        return ext_map.get(ext, CodeLanguage.PYTHON)

    def save_code(self, code_file: CodeFile, auto_format: bool = True) -> Path:
        """
        保存代码文件

        Args:
            code_file: 代码文件对象
            auto_format: 是否自动格式化

        Returns:
            保存的文件路径
        """
        if self.project_root:
            full_path = self.project_root / code_file.path
        else:
            full_path = Path(code_file.path)
        
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 自动格式化
        content = code_file.content
        if auto_format:
            if code_file.language in (CodeLanguage.TYPESCRIPT,):
                content = code_formatter.format_typescript(content, str(full_path))
            elif code_file.language == CodeLanguage.PYTHON:
                content = code_formatter.format_python(content, str(full_path))
        
        full_path.write_text(content, encoding="utf-8")
        print(f"[RD] Code saved (formatted={auto_format}): {full_path}")
        
        return full_path

    def get_code(self, file_path: str) -> Optional[CodeFile]:
        """获取代码文件"""
        return self.code_files.get(file_path)

    async def run_tests(self, test_path: str) -> dict:
        """
        运行测试

        Args:
            test_path: 测试文件路径

        Returns:
            测试结果
        """
        if not self.project_root:
            return {"error": "Project root not set"}
        
        full_path = self.project_root / test_path
        
        if not full_path.exists():
            return {"error": f"Test file not found: {test_path}"}
        
        try:
            # 根据文件类型选择测试命令
            if test_path.endswith(".py"):
                cmd = ["python3", "-m", "pytest", str(full_path), "-v", "--tb=short"]
            elif test_path.endswith(".ts") or test_path.endswith(".tsx"):
                cmd = ["npm", "test", "--", test_path]
            else:
                return {"error": f"Unsupported test file type: {test_path}"}
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd=self.project_root)
            
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {"error": "Test timeout"}
        except Exception as e:
            return {"error": str(e)}

    def create_project_structure(self, project_name: str, prd_path: Optional[str] = None) -> dict:
        """
        创建标准项目结构

        Args:
            project_name: 项目名称
            prd_path: PRD 文档路径

        Returns:
            项目结构信息
        """
        root = self.set_project_root(project_name)
        
        # 创建小程序前端结构
        miniprogram_dir = root / f"{project_name}_miniprogram"
        (miniprogram_dir / "pages").mkdir(exist_ok=True)
        (miniprogram_dir / "components").mkdir(exist_ok=True)
        (miniprogram_dir / "utils").mkdir(exist_ok=True)
        (miniprogram_dir / "images").mkdir(exist_ok=True)
        
        # 创建基础文件
        app_json = {
            "pages": ["pages/index/index"],
            "window": {
                "backgroundTextStyle": "light",
                "navigationBarBackgroundColor": "#fff",
                "navigationBarTitleText": project_name,
                "navigationBarTextStyle": "black",
            },
            "style": "v2",
            "sitemapLocation": "sitemap.json",
        }
        (miniprogram_dir / "app.json").write_text(json.dumps(app_json, ensure_ascii=False, indent=2), encoding="utf-8")
        
        (miniprogram_dir / "app.js").write_text('''// app.js
App({
  onLaunch() {
    console.log("App launched");
  },
  globalData: {
    userInfo: null,
  },
});
''', encoding="utf-8")
        
        (miniprogram_dir / "app.wxss").write_text('''/* app.wxss */
page {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background-color: #f5f5f5;
}
''', encoding="utf-8")
        
        # 创建后端云函数结构
        server_dir = root / f"{project_name}_server"
        (server_dir / "functions").mkdir(exist_ok=True)
        
        # 创建 package.json
        package_json = {
            "name": f"{project_name}-server",
            "version": "1.0.0",
            "description": f"Backend for {project_name}",
            "dependencies": {
                "wx-server-sdk": "latest",
            },
        }
        (server_dir / "package.json").write_text(json.dumps(package_json, ensure_ascii=False, indent=2), encoding="utf-8")
        
        # 创建项目说明文档
        readme = f"# {project_name}\n\n"
        readme += f"## 项目结构\n\n"
        readme += f"- `{project_name}_miniprogram/` - 小程序前端代码\n"
        readme += f"- `{project_name}_server/` - 后端云函数代码\n\n"
        if prd_path:
            readme += f"## PRD 文档\n\n参见：{prd_path}\n\n"
        readme += f"## 开发指南\n\n### 前端开发\n\n```bash\ncd {project_name}_miniprogram\n# 使用微信开发者工具打开\n```\n\n"
        readme += f"### 后端开发\n\n```bash\ncd {project_name}_server\nnpm install\n# 部署云函数\n```\n"
        
        (root / "README.md").write_text(readme, encoding="utf-8")
        
        print(f"[RD] Project structure created: {root}")
        return {
            "project_root": str(root),
            "miniprogram_dir": str(miniprogram_dir),
            "server_dir": str(server_dir),
            "readme_path": str(root / "README.md"),
        }

    def get_review(self, file_path: str) -> Optional[CodeReview]:
        """获取代码审查结果"""
        return self.reviews.get(file_path)

    async def generate_from_prd(self, prd_path: str) -> list[CodeFile]:
        """
        根据 PRD 生成项目代码

        Args:
            prd_path: PRD 文档路径

        Returns:
            生成的代码文件列表
        """
        # 读取 PRD
        try:
            prd_content = Path(prd_path).read_text(encoding="utf-8")
        except Exception as e:
            print(f"[RD] Failed to read PRD: {e}")
            return []
        
        # 提取项目名称（从 PRD 标题）
        title_match = re.search(r'^#\s+(.+)$', prd_content, re.MULTILINE)
        project_name = title_match.group(1).strip() if title_match else "project"
        project_name = project_name.replace(" ", "_").replace("/", "_")[:50]
        
        # 创建项目结构
        self.create_project_structure(project_name, prd_path)
        
        # 生成基础文件
        code_files = []
        
        # 生成首页
        home_file = await self.generate_code(
            requirement="小程序首页 - 展示主要功能和导航",
            language=CodeLanguage.TYPESCRIPT,
            file_path=f"pages/index/index.tsx",
            prd_path=prd_path,
        )
        code_files.append(home_file)
        
        # 生成样式
        style_file = await self.generate_code(
            requirement="首页样式",
            language=CodeLanguage.WXSS,
            file_path=f"pages/index/index.wxss",
            prd_path=prd_path,
        )
        code_files.append(style_file)
        
        return code_files


# 全局单例
rd_agent = RDAgent()
