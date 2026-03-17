"""
Code Extractor Agent - Agent 4

Extracts algorithms, pseudocode, and code snippets from papers.
Also attempts to find associated GitHub repositories.
"""
import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from tqdm import tqdm
import requests

from ..utils.llm_client import get_text_llm


class CodeExtractorAgent:
    """Agent for extracting code and algorithms from papers"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./code_extracts",
    ):
        self.llm = llm_client or get_text_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract_pseudocode(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract pseudocode/algorithm blocks from paper text

        Args:
            text: Paper text content

        Returns:
            List of extracted pseudocode blocks
        """
        max_chars = 30000
        if len(text) > max_chars:
            text = text[:max_chars]

        prompt = f"""分析以下论文文本，提取所有算法和伪代码。

论文文本:
{text}

请提取所有算法/伪代码，以 JSON 格式返回:
{{
    "algorithms": [
        {{
            "name": "算法名称（如 Algorithm 1: XXX）",
            "description": "算法功能描述",
            "inputs": ["输入参数1", "输入参数2"],
            "outputs": ["输出1"],
            "pseudocode": "伪代码内容（保持原格式）",
            "complexity": "时间/空间复杂度（如有）"
        }}
    ]
}}

如果没有找到算法，返回空数组。只返回 JSON，不要解释。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.1)
            return result.get("algorithms", [])
        except Exception as e:
            print(f"[Code Extractor] Pseudocode extraction failed: {e}")
            return []

    def extract_equations(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract key mathematical equations from paper

        Args:
            text: Paper text content

        Returns:
            List of key equations
        """
        max_chars = 25000
        if len(text) > max_chars:
            text = text[:max_chars]

        prompt = f"""分析以下论文文本，提取关键数学公式和方程。

论文文本:
{text}

请提取论文中的关键公式（损失函数、目标函数、核心方程等），以 JSON 格式返回:
{{
    "equations": [
        {{
            "name": "公式名称或编号（如 Equation 1, Loss Function）",
            "latex": "LaTeX 格式的公式",
            "description": "公式含义解释",
            "variables": {{
                "x": "变量 x 的含义",
                "y": "变量 y 的含义"
            }}
        }}
    ]
}}

只提取最重要的 5-10 个公式。只返回 JSON，不要解释。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.1)
            return result.get("equations", [])
        except Exception as e:
            print(f"[Code Extractor] Equation extraction failed: {e}")
            return []

    def find_github_repo(self, paper_info: Dict[str, Any], text: str) -> Optional[Dict[str, Any]]:
        """
        Find associated GitHub repository for the paper

        Args:
            paper_info: Paper metadata
            text: Paper text content

        Returns:
            GitHub repo info if found
        """
        # Method 1: Search in paper text
        github_patterns = [
            r'github\.com/[\w-]+/[\w-]+',
            r'https?://github\.com/[\w-]+/[\w-]+',
        ]

        found_urls = []
        for pattern in github_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            found_urls.extend(matches)

        # Method 2: Use LLM to find code mentions
        prompt = f"""分析以下论文信息，找出与代码/实现相关的链接。

标题: {paper_info.get('title', '')}
摘要: {paper_info.get('abstract', '')}

论文文本片段:
{text[:5000]}

请查找:
1. GitHub 仓库链接
2. 代码公开声明
3. 其他代码托管平台链接

以 JSON 格式返回:
{{
    "github_url": "GitHub 链接（如果有）",
    "code_available": true/false,
    "code_notes": "关于代码的说明",
    "other_links": ["其他相关链接"]
}}

如果没有找到，github_url 设为 null。只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.1)

            # Combine found URLs
            if found_urls:
                # Clean URLs
                clean_urls = []
                for url in found_urls:
                    if not url.startswith("http"):
                        url = "https://" + url
                    clean_urls.append(url)

                if not result.get("github_url") and clean_urls:
                    result["github_url"] = clean_urls[0]
                result["found_urls"] = list(set(clean_urls))

            return result

        except Exception as e:
            print(f"[Code Extractor] GitHub search failed: {e}")
            if found_urls:
                return {
                    "github_url": found_urls[0] if found_urls else None,
                    "found_urls": list(set(found_urls)),
                    "code_available": bool(found_urls)
                }
            return None

    def generate_implementation_guide(
        self,
        algorithms: List[Dict[str, Any]],
        equations: List[Dict[str, Any]],
        paper_info: Dict[str, Any]
    ) -> str:
        """
        Generate implementation guide based on extracted algorithms

        Args:
            algorithms: Extracted algorithms
            equations: Extracted equations
            paper_info: Paper metadata

        Returns:
            Implementation guide in Markdown
        """
        prompt = f"""基于以下论文的算法和公式，生成一份 Python 实现指南。

论文标题: {paper_info.get('title', 'Unknown')}

提取的算法:
{json.dumps(algorithms, ensure_ascii=False, indent=2)}

关键公式:
{json.dumps(equations, ensure_ascii=False, indent=2)}

请生成一份实现指南，包含:
1. **实现概述**: 简要说明需要实现的核心组件
2. **依赖库**: 推荐使用的 Python 库
3. **核心类/函数设计**: 建议的代码结构
4. **伪代码转 Python**: 将主要算法转换为 Python 代码框架
5. **实现注意事项**: 潜在的实现难点和建议

使用 Markdown 格式，代码块使用 Python 语法高亮。"""

        try:
            guide = self.llm.generate(prompt, temperature=0.3)
            return guide
        except Exception as e:
            return f"Implementation guide generation failed: {str(e)}"

    def extract_from_paper(self, paper_info: Dict[str, Any], paper_text: str) -> Dict[str, Any]:
        """
        Extract all code-related information from a paper

        Args:
            paper_info: Paper metadata
            paper_text: Full paper text

        Returns:
            Extraction results
        """
        arxiv_id = paper_info.get("arxiv_id", "unknown")
        print(f"[Code Extractor] Processing: {paper_info.get('title', arxiv_id)[:50]}...")

        # 1. Extract pseudocode/algorithms
        algorithms = self.extract_pseudocode(paper_text)
        print(f"[Code Extractor] Found {len(algorithms)} algorithms")

        # 2. Extract equations
        equations = self.extract_equations(paper_text)
        print(f"[Code Extractor] Found {len(equations)} key equations")

        # 3. Find GitHub repo
        github_info = self.find_github_repo(paper_info, paper_text)

        # 4. Generate implementation guide (if algorithms found)
        implementation_guide = None
        if algorithms:
            implementation_guide = self.generate_implementation_guide(
                algorithms, equations, paper_info
            )

        # Compile results
        result = {
            "arxiv_id": arxiv_id,
            "title": paper_info.get("title"),
            "algorithms": algorithms,
            "equations": equations,
            "github_info": github_info,
            "implementation_guide": implementation_guide,
            "extraction_status": "success"
        }

        # Save to file
        output_dir = self.output_dir / arxiv_id
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save extraction results
        with open(output_dir / "code_extraction.json", "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        # Save implementation guide as markdown
        if implementation_guide:
            with open(output_dir / "implementation_guide.md", "w", encoding="utf-8") as f:
                f.write(f"# Implementation Guide: {paper_info.get('title', arxiv_id)}\n\n")
                f.write(implementation_guide)

        return result

    def extract_from_papers(
        self,
        papers: List[Dict[str, Any]],
        paper_texts: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """
        Extract code information from multiple papers

        Args:
            papers: List of paper metadata
            paper_texts: Dict mapping arxiv_id to paper text

        Returns:
            List of extraction results
        """
        print(f"\n{'='*60}")
        print(f"[Code Extractor] Processing {len(papers)} papers...")
        print(f"{'='*60}\n")

        results = []

        for paper in tqdm(papers, desc="Extracting code"):
            arxiv_id = paper.get("arxiv_id")
            paper_text = paper_texts.get(arxiv_id, "")

            if not paper_text:
                print(f"[Code Extractor] No text for {arxiv_id}, skipping")
                results.append({
                    **paper,
                    "extraction_status": "skipped",
                    "error": "No paper text available"
                })
                continue

            try:
                result = self.extract_from_paper(paper, paper_text)
                results.append(result)
            except Exception as e:
                print(f"[Code Extractor] Error processing {arxiv_id}: {e}")
                results.append({
                    **paper,
                    "extraction_status": "error",
                    "error": str(e)
                })

        # Statistics
        success_count = sum(1 for r in results if r.get("extraction_status") == "success")
        print(f"\n[Code Extractor] Successfully processed: {success_count}/{len(papers)}")

        return results


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = CodeExtractorAgent()

    # Test with sample text
    sample_paper = {
        "arxiv_id": "test-001",
        "title": "Test Paper on Multi-Agent Learning"
    }

    sample_text = """
    Algorithm 1: Multi-Agent Q-Learning
    Input: Number of agents n, learning rate α
    Output: Optimal Q-values

    1: Initialize Q(s,a) arbitrarily
    2: for each episode do
    3:   Initialize state s
    4:   for each step do
    5:     Choose action a using ε-greedy
    6:     Take action, observe r, s'
    7:     Q(s,a) ← Q(s,a) + α[r + γ max Q(s',a') - Q(s,a)]
    8:     s ← s'
    9:   end for
    10: end for

    The code is available at https://github.com/example/marl-code

    Our loss function is defined as:
    L = E[(Q(s,a) - (r + γ max Q(s',a')))²]
    """

    result = agent.extract_from_paper(sample_paper, sample_text)
    print(f"\nExtraction status: {result['extraction_status']}")
    print(f"Algorithms found: {len(result['algorithms'])}")
    print(f"Equations found: {len(result['equations'])}")
    print(f"GitHub info: {result['github_info']}")
