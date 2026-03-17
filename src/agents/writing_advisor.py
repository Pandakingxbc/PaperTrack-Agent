"""
Writing Advisor Agent - Agent 9

Provides writing assistance for research papers,
including outline generation, related work sections, and writing suggestions.
"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..utils.llm_client import get_text_llm


class WritingAdvisorAgent:
    """Agent for providing research writing assistance"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./writing_outputs",
    ):
        self.llm = llm_client or get_text_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_paper_outline(
        self,
        research_idea: Dict[str, Any],
        related_papers: List[Dict[str, Any]],
        field: str
    ) -> Dict[str, Any]:
        """
        Generate a detailed paper outline based on research idea

        Args:
            research_idea: Research idea with motivation, approach, etc.
            related_papers: List of related paper analyses
            field: Research field name

        Returns:
            Paper outline
        """
        # Summarize related work
        related_summaries = []
        for paper in related_papers[:10]:
            structure = paper.get("structure", {})
            related_summaries.append({
                "title": structure.get("title", paper.get("title", "")),
                "contribution": structure.get("key_contributions", [])[:2]
            })

        prompt = f"""基于以下研究想法和相关工作，生成一份详细的论文大纲。

研究领域: {field}

研究想法:
{json.dumps(research_idea, ensure_ascii=False, indent=2)}

相关工作:
{json.dumps(related_summaries, ensure_ascii=False, indent=2)}

请生成详细的论文大纲，以 JSON 格式返回:
{{
    "title": "建议的论文标题",
    "abstract_outline": {{
        "background": "背景（1-2句）",
        "problem": "问题陈述",
        "approach": "方法概述",
        "results": "预期结果",
        "conclusion": "结论"
    }},
    "sections": [
        {{
            "section": "Introduction",
            "subsections": [
                {{
                    "title": "子节标题",
                    "content_points": ["要点1", "要点2"],
                    "suggested_length": "建议长度（段落数）"
                }}
            ]
        }},
        {{
            "section": "Related Work",
            "subsections": [
                {{
                    "title": "相关工作类别",
                    "papers_to_cite": ["要引用的论文"],
                    "content_points": ["讨论要点"]
                }}
            ]
        }},
        {{
            "section": "Methodology",
            "subsections": []
        }},
        {{
            "section": "Experiments",
            "subsections": []
        }},
        {{
            "section": "Results and Discussion",
            "subsections": []
        }},
        {{
            "section": "Conclusion",
            "subsections": []
        }}
    ],
    "key_figures": [
        {{
            "figure_type": "图表类型（架构图/实验结果等）",
            "description": "图表内容描述",
            "placement": "建议放置位置"
        }}
    ],
    "key_tables": [
        {{
            "table_type": "表格类型",
            "columns": ["列名"],
            "purpose": "表格目的"
        }}
    ]
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.4)
            return result
        except Exception as e:
            print(f"[Writing Advisor] Outline generation failed: {e}")
            return {"error": str(e)}

    def generate_related_work_section(
        self,
        papers: List[Dict[str, Any]],
        research_context: str
    ) -> str:
        """
        Generate a related work section draft

        Args:
            papers: List of paper analyses
            research_context: Context about the paper being written

        Returns:
            Related work section draft
        """
        paper_summaries = []
        for paper in papers[:15]:
            structure = paper.get("structure", {})
            paper_summaries.append({
                "title": structure.get("title", paper.get("title", "")),
                "abstract": (structure.get("abstract") or paper.get("abstract", ""))[:300],
                "contributions": structure.get("key_contributions", [])[:3],
                "methodology": structure.get("methodology", "")[:200]
            })

        prompt = f"""基于以下相关论文，为一篇新论文撰写 Related Work 部分。

研究背景:
{research_context}

相关论文:
{json.dumps(paper_summaries, ensure_ascii=False, indent=2)}

请撰写 Related Work 部分，要求：
1. 按主题/方法分组组织（不是按论文逐个介绍）
2. 说明每组工作的特点和局限性
3. 指出本工作与现有工作的关系
4. 使用学术写作风格（英文）
5. 适当使用引用标记 [论文标题简写] 的形式

生成约 500-800 词的 Related Work 部分。"""

        try:
            related_work = self.llm.generate(prompt, temperature=0.4)
            return related_work
        except Exception as e:
            return f"Related work generation failed: {str(e)}"

    def generate_abstract(
        self,
        outline: Dict[str, Any],
        key_results: List[str]
    ) -> str:
        """
        Generate paper abstract based on outline and results

        Args:
            outline: Paper outline
            key_results: List of key experimental results

        Returns:
            Draft abstract
        """
        prompt = f"""基于以下论文大纲和关键结果，撰写论文摘要。

论文标题: {outline.get('title', 'Untitled')}

大纲摘要:
{json.dumps(outline.get('abstract_outline', {}), ensure_ascii=False)}

关键结果:
{json.dumps(key_results, ensure_ascii=False)}

请撰写一段约 150-250 词的学术论文摘要（英文），包含：
1. 研究背景和动机（1-2句）
2. 问题陈述（1句）
3. 方法概述（2-3句）
4. 关键结果（1-2句）
5. 主要贡献/意义（1句）

使用简洁、精确的学术语言。"""

        try:
            abstract = self.llm.generate(prompt, temperature=0.3)
            return abstract
        except Exception as e:
            return f"Abstract generation failed: {str(e)}"

    def suggest_writing_improvements(self, text: str, section_type: str) -> Dict[str, Any]:
        """
        Suggest improvements for a text section

        Args:
            text: Text to improve
            section_type: Type of section (abstract, introduction, etc.)

        Returns:
            Improvement suggestions
        """
        prompt = f"""分析以下学术论文的 {section_type} 部分，提供改进建议。

原文:
{text[:3000]}

请提供详细的改进建议，以 JSON 格式返回:
{{
    "overall_assessment": "整体评价",
    "strengths": ["优点1", "优点2"],
    "weaknesses": ["不足1", "不足2"],
    "specific_suggestions": [
        {{
            "issue": "问题描述",
            "original": "原文片段",
            "suggestion": "修改建议",
            "reason": "修改理由"
        }}
    ],
    "structure_suggestions": "结构改进建议",
    "language_suggestions": "语言改进建议",
    "clarity_score": 1-10,
    "academic_tone_score": 1-10
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Writing Advisor] Improvement suggestion failed: {e}")
            return {"error": str(e)}

    def generate_contribution_statements(
        self,
        research_idea: Dict[str, Any],
        methodology: str
    ) -> List[str]:
        """
        Generate contribution statements for the paper

        Args:
            research_idea: Research idea details
            methodology: Methodology description

        Returns:
            List of contribution statements
        """
        prompt = f"""基于以下研究内容，生成论文贡献声明（用于 Introduction 末尾）。

研究想法:
{json.dumps(research_idea, ensure_ascii=False, indent=2)}

方法概述:
{methodology}

请生成 3-5 条清晰、具体的贡献声明，以 JSON 格式返回:
{{
    "contributions": [
        "We propose...",
        "We introduce...",
        "We demonstrate...",
        "We provide..."
    ]
}}

贡献声明要求：
1. 使用 "We" 开头
2. 动词使用现在时
3. 具体且可验证
4. 突出创新性

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result.get("contributions", [])
        except Exception as e:
            print(f"[Writing Advisor] Contribution generation failed: {e}")
            return []

    def analyze(
        self,
        research_idea: Dict[str, Any],
        related_papers: List[Dict[str, Any]],
        field: str = None
    ) -> Dict[str, Any]:
        """
        Perform comprehensive writing assistance

        Args:
            research_idea: Research idea to write about
            related_papers: Related paper analyses
            field: Research field name

        Returns:
            Complete writing assistance package
        """
        print(f"\n{'='*60}")
        print(f"[Writing Advisor] Generating writing assistance...")
        print(f"{'='*60}\n")

        # 1. Generate paper outline
        print("[Writing Advisor] Generating paper outline...")
        outline = self.generate_paper_outline(research_idea, related_papers, field or "Research")

        # 2. Generate related work section
        print("[Writing Advisor] Generating related work section...")
        research_context = f"""
研究标题: {research_idea.get('title', 'Untitled')}
研究动机: {research_idea.get('motivation', '')}
研究方法: {research_idea.get('approach', '')}
"""
        related_work = self.generate_related_work_section(related_papers, research_context)

        # 3. Generate contribution statements
        print("[Writing Advisor] Generating contribution statements...")
        contributions = self.generate_contribution_statements(
            research_idea,
            research_idea.get("approach", "")
        )

        # 4. Generate draft abstract
        print("[Writing Advisor] Generating draft abstract...")
        abstract = self.generate_abstract(outline, [research_idea.get("expected_contribution", "")])

        # Compile results
        result = {
            "field": field,
            "research_idea": research_idea,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "paper_outline": outline,
            "related_work_draft": related_work,
            "contribution_statements": contributions,
            "abstract_draft": abstract
        }

        # Save results
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        field_str = field.replace(" ", "_") if field else "general"
        idea_name = research_idea.get("title", "untitled")[:30].replace(" ", "_")

        # Save JSON
        json_path = self.output_dir / f"writing_{idea_name}_{timestamp_str}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        # Save as Markdown document
        md_path = self.output_dir / f"paper_draft_{idea_name}_{timestamp_str}.md"
        self._save_as_markdown(result, md_path)

        result["json_path"] = str(json_path)
        result["markdown_path"] = str(md_path)

        print(f"[Writing Advisor] Results saved to: {json_path}")

        return result

    def _save_as_markdown(self, result: Dict[str, Any], path: Path):
        """Save writing assistance as markdown document"""
        outline = result.get("paper_outline", {})

        doc = f"""# {outline.get('title', 'Paper Draft')}

*Generated by PaperTrack-Agent Writing Advisor*
*{result.get('timestamp', '')}*

---

## Abstract (Draft)

{result.get('abstract_draft', 'To be written...')}

---

## Paper Outline

"""
        # Add sections
        for section in outline.get("sections", []):
            doc += f"### {section.get('section', 'Section')}\n\n"
            for subsec in section.get("subsections", []):
                doc += f"#### {subsec.get('title', 'Subsection')}\n\n"
                for point in subsec.get("content_points", []):
                    doc += f"- {point}\n"
                doc += "\n"

        doc += """---

## Contribution Statements

"""
        for i, contrib in enumerate(result.get("contribution_statements", []), 1):
            doc += f"{i}. {contrib}\n"

        doc += """

---

## Related Work (Draft)

"""
        doc += result.get("related_work_draft", "To be written...")

        doc += """

---

## Key Figures

"""
        for fig in outline.get("key_figures", []):
            doc += f"- **{fig.get('figure_type', 'Figure')}**: {fig.get('description', '')}\n"
            doc += f"  - Placement: {fig.get('placement', 'TBD')}\n"

        doc += """

## Key Tables

"""
        for table in outline.get("key_tables", []):
            doc += f"- **{table.get('table_type', 'Table')}**: {table.get('purpose', '')}\n"
            if table.get("columns"):
                doc += f"  - Columns: {', '.join(table['columns'])}\n"

        doc += "\n---\n\n*This is a draft generated by AI. Please review and revise.*\n"

        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = WritingAdvisorAgent()

    # Test with sample data
    sample_idea = {
        "title": "Graph-Enhanced Multi-Agent Communication",
        "motivation": "Current multi-agent systems lack efficient communication mechanisms",
        "approach": "Use graph neural networks to learn adaptive communication topology",
        "expected_contribution": "Improved coordination in large-scale multi-agent systems"
    }

    sample_papers = [
        {
            "title": "QMIX: Monotonic Value Function Factorisation",
            "structure": {
                "title": "QMIX: Monotonic Value Function Factorisation",
                "abstract": "A method for training decentralised agents...",
                "key_contributions": ["Value decomposition", "Centralized training"],
                "methodology": "Uses mixing network for value factorisation"
            }
        }
    ]

    result = agent.analyze(sample_idea, sample_papers, field="Multi-Agent Systems")
    print(f"\nWriting assistance complete. Draft saved to: {result.get('markdown_path')}")
