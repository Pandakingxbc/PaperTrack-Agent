"""
Comparative Analysis Agent - Agent 5

Compares multiple papers to identify similarities, differences,
and relative strengths/weaknesses.
"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..utils.llm_client import get_text_llm


class ComparativeAnalysisAgent:
    """Agent for comparing and analyzing multiple papers"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./comparative_analysis",
    ):
        self.llm = llm_client or get_text_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def compare_methods(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compare methodologies across papers

        Args:
            papers: List of paper analyses (with structure and technical_details)

        Returns:
            Method comparison results
        """
        # Prepare paper summaries for comparison
        paper_summaries = []
        for i, p in enumerate(papers[:10]):  # Limit to 10 papers
            structure = p.get("structure", {})
            technical = p.get("technical_details", {})

            methodology = structure.get('methodology') or 'N/A'
            summary = f"""
论文 {i+1}: {structure.get('title', p.get('title', 'Unknown'))}
- 方法: {methodology[:300]}
- 算法: {json.dumps(technical.get('algorithms', [])[:3], ensure_ascii=False)}
- 模型: {json.dumps(technical.get('models', [])[:3], ensure_ascii=False)}
"""
            paper_summaries.append(summary)

        prompt = f"""分析以下论文的方法论，进行对比分析。

{chr(10).join(paper_summaries)}

请从以下维度进行对比分析，以 JSON 格式返回:
{{
    "common_approaches": ["共同采用的方法1", "共同采用的方法2"],
    "unique_methods": [
        {{"paper": "论文名称", "method": "独特方法", "novelty": "创新点"}}
    ],
    "method_comparison_table": [
        {{
            "aspect": "对比维度（如：训练方式、架构设计等）",
            "papers": [
                {{"paper": "论文1", "approach": "该论文的做法"}},
                {{"paper": "论文2", "approach": "该论文的做法"}}
            ]
        }}
    ],
    "strengths_weaknesses": [
        {{
            "paper": "论文名称",
            "strengths": ["优点1", "优点2"],
            "weaknesses": ["局限1", "局限2"]
        }}
    ],
    "evolution": "方法演进分析（如果论文有时间顺序）"
}}

只返回 JSON，不要解释。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.2)
            return result
        except Exception as e:
            print(f"[Comparative Analysis] Method comparison failed: {e}")
            return {"error": str(e)}

    def compare_results(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compare experimental results across papers

        Args:
            papers: List of paper analyses

        Returns:
            Results comparison
        """
        paper_results = []
        for i, p in enumerate(papers[:10]):
            structure = p.get("structure", {})
            technical = p.get("technical_details", {})

            results = structure.get('results') or 'N/A'
            result_info = f"""
论文 {i+1}: {structure.get('title', p.get('title', 'Unknown'))}
- 结果: {results[:300]}
- 数据集: {json.dumps(technical.get('datasets', []), ensure_ascii=False)}
- 指标: {json.dumps(technical.get('metrics', []), ensure_ascii=False)}
- Baselines: {json.dumps(technical.get('baselines', []), ensure_ascii=False)}
"""
            paper_results.append(result_info)

        prompt = f"""分析以下论文的实验结果，进行对比分析。

{chr(10).join(paper_results)}

请进行结果对比，以 JSON 格式返回:
{{
    "common_datasets": ["共用的数据集"],
    "common_metrics": ["共用的评估指标"],
    "performance_comparison": [
        {{
            "dataset": "数据集名称",
            "metric": "指标名称",
            "results": [
                {{"paper": "论文名称", "value": "结果值", "rank": 1}}
            ]
        }}
    ],
    "best_performing": {{
        "paper": "整体表现最好的论文",
        "reason": "原因"
    }},
    "result_insights": ["从结果对比中得出的洞察1", "洞察2"]
}}

如果无法精确比较（缺少具体数值），用定性描述。只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.2)
            return result
        except Exception as e:
            print(f"[Comparative Analysis] Results comparison failed: {e}")
            return {"error": str(e)}

    def generate_comparison_table(self, papers: List[Dict[str, Any]]) -> str:
        """
        Generate a comprehensive comparison table in Markdown

        Args:
            papers: List of paper analyses

        Returns:
            Markdown formatted comparison table
        """
        paper_info = []
        for p in papers[:8]:  # Limit for table readability
            structure = p.get("structure", {})
            technical = p.get("technical_details", {})

            info = {
                "title": structure.get("title", p.get("title", "Unknown"))[:40],
                "methodology": structure.get("methodology", "N/A")[:100],
                "contributions": structure.get("key_contributions", [])[:2],
                "datasets": [d.get("name", d) if isinstance(d, dict) else d
                            for d in technical.get("datasets", [])[:3]],
                "code": "Yes" if technical.get("implementation", {}).get("code_available") else "No"
            }
            paper_info.append(info)

        prompt = f"""基于以下论文信息，生成一个 Markdown 格式的对比表格。

论文信息:
{json.dumps(paper_info, ensure_ascii=False, indent=2)}

请生成一个清晰的 Markdown 表格，包含以下列:
- 论文标题
- 核心方法
- 主要贡献
- 使用数据集
- 代码开源

表格后面附上简要的对比总结（2-3段）。"""

        try:
            table = self.llm.generate(prompt, temperature=0.2)
            return table
        except Exception as e:
            return f"Table generation failed: {str(e)}"

    def identify_research_themes(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Identify common research themes and clusters

        Args:
            papers: List of paper analyses

        Returns:
            Research themes analysis
        """
        paper_abstracts = []
        for p in papers[:15]:
            structure = p.get("structure", {})
            abstract = structure.get("abstract", p.get("abstract", ""))
            keywords = structure.get("keywords", [])

            paper_abstracts.append({
                "title": structure.get("title", p.get("title", "Unknown")),
                "abstract": abstract[:500] if abstract else "N/A",
                "keywords": keywords[:5]
            })

        prompt = f"""分析以下论文，识别研究主题和聚类。

论文列表:
{json.dumps(paper_abstracts, ensure_ascii=False, indent=2)}

请识别研究主题，以 JSON 格式返回:
{{
    "main_themes": [
        {{
            "theme": "主题名称",
            "description": "主题描述",
            "papers": ["属于该主题的论文标题"],
            "keywords": ["相关关键词"]
        }}
    ],
    "theme_connections": [
        {{
            "theme1": "主题1",
            "theme2": "主题2",
            "connection": "两个主题之间的联系"
        }}
    ],
    "emerging_topics": ["新兴研究方向1", "新兴研究方向2"],
    "research_landscape": "整体研究领域的概述（100-200字）"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Comparative Analysis] Theme identification failed: {e}")
            return {"error": str(e)}

    def analyze(self, papers: List[Dict[str, Any]], field: str = None) -> Dict[str, Any]:
        """
        Perform comprehensive comparative analysis

        Args:
            papers: List of paper analyses
            field: Research field name (optional)

        Returns:
            Complete comparative analysis
        """
        print(f"\n{'='*60}")
        print(f"[Comparative Analysis] Analyzing {len(papers)} papers...")
        print(f"{'='*60}\n")

        # 1. Compare methods
        print("[Comparative Analysis] Comparing methodologies...")
        method_comparison = self.compare_methods(papers)

        # 2. Compare results
        print("[Comparative Analysis] Comparing results...")
        result_comparison = self.compare_results(papers)

        # 3. Identify themes
        print("[Comparative Analysis] Identifying research themes...")
        themes = self.identify_research_themes(papers)

        # 4. Generate comparison table
        print("[Comparative Analysis] Generating comparison table...")
        comparison_table = self.generate_comparison_table(papers)

        # Compile results
        analysis = {
            "field": field,
            "paper_count": len(papers),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "method_comparison": method_comparison,
            "result_comparison": result_comparison,
            "research_themes": themes,
            "comparison_table": comparison_table,
        }

        # Save results
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        field_str = field.replace(" ", "_") if field else "general"

        # Save JSON
        json_path = self.output_dir / f"comparative_analysis_{field_str}_{timestamp_str}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)

        # Save Markdown report
        md_path = self.output_dir / f"comparative_analysis_{field_str}_{timestamp_str}.md"
        self._save_markdown_report(analysis, md_path)

        analysis["json_path"] = str(json_path)
        analysis["markdown_path"] = str(md_path)

        print(f"[Comparative Analysis] Results saved to: {json_path}")

        return analysis

    def _save_markdown_report(self, analysis: Dict[str, Any], path: Path):
        """Save analysis as Markdown report"""
        report = f"""# Comparative Analysis Report

**Field**: {analysis.get('field', 'General')}
**Papers Analyzed**: {analysis.get('paper_count', 0)}
**Generated**: {analysis.get('timestamp', '')}

---

## 1. Comparison Table

{analysis.get('comparison_table', 'N/A')}

---

## 2. Research Themes

{self._format_themes(analysis.get('research_themes', {}))}

---

## 3. Method Comparison

{self._format_method_comparison(analysis.get('method_comparison', {}))}

---

## 4. Results Comparison

{self._format_result_comparison(analysis.get('result_comparison', {}))}

---

*Generated by PaperTrack-Agent Comparative Analysis*
"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(report)

    def _format_themes(self, themes: Dict[str, Any]) -> str:
        if "error" in themes:
            return f"Error: {themes['error']}"

        output = []
        for theme in themes.get("main_themes", []):
            output.append(f"### {theme.get('theme', 'Unknown Theme')}")
            output.append(f"\n{theme.get('description', '')}\n")
            if theme.get("papers"):
                output.append("**Papers:**")
                for p in theme["papers"]:
                    output.append(f"- {p}")

        if themes.get("emerging_topics"):
            output.append("\n### Emerging Topics")
            for topic in themes["emerging_topics"]:
                output.append(f"- {topic}")

        if themes.get("research_landscape"):
            output.append(f"\n### Research Landscape\n\n{themes['research_landscape']}")

        return "\n".join(output)

    def _format_method_comparison(self, comparison: Dict[str, Any]) -> str:
        if "error" in comparison:
            return f"Error: {comparison['error']}"

        output = []

        if comparison.get("common_approaches"):
            output.append("### Common Approaches")
            for approach in comparison["common_approaches"]:
                output.append(f"- {approach}")

        if comparison.get("unique_methods"):
            output.append("\n### Unique Methods")
            for method in comparison["unique_methods"]:
                output.append(f"- **{method.get('paper', 'Unknown')}**: {method.get('method', '')}")

        return "\n".join(output)

    def _format_result_comparison(self, comparison: Dict[str, Any]) -> str:
        if "error" in comparison:
            return f"Error: {comparison['error']}"

        output = []

        if comparison.get("best_performing"):
            best = comparison["best_performing"]
            output.append(f"### Best Performing: {best.get('paper', 'Unknown')}")
            output.append(f"\n{best.get('reason', '')}")

        if comparison.get("result_insights"):
            output.append("\n### Key Insights")
            for insight in comparison["result_insights"]:
                output.append(f"- {insight}")

        return "\n".join(output)


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = ComparativeAnalysisAgent()

    # Test with sample papers
    sample_papers = [
        {
            "title": "Paper 1: Multi-Agent RL",
            "structure": {
                "title": "Multi-Agent Reinforcement Learning",
                "methodology": "Uses centralized training with decentralized execution",
                "results": "Achieves SOTA on SMAC benchmark",
                "key_contributions": ["New communication protocol", "Efficient training"]
            },
            "technical_details": {
                "algorithms": [{"name": "QMIX", "description": "Value decomposition"}],
                "datasets": [{"name": "SMAC"}],
                "metrics": [{"name": "Win Rate", "value": "95%"}]
            }
        },
        {
            "title": "Paper 2: Cooperative Learning",
            "structure": {
                "title": "Cooperative Multi-Agent Learning",
                "methodology": "Graph neural network based communication",
                "results": "Outperforms baselines on coordination tasks",
                "key_contributions": ["GNN-based agent modeling", "Scalable architecture"]
            },
            "technical_details": {
                "algorithms": [{"name": "CommNet", "description": "Communication network"}],
                "datasets": [{"name": "Traffic Junction"}],
                "metrics": [{"name": "Success Rate", "value": "92%"}]
            }
        }
    ]

    result = agent.analyze(sample_papers, field="Multi-Agent Systems")
    print(f"\nAnalysis complete. Report saved to: {result.get('markdown_path')}")
