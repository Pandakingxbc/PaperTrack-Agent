"""
Research Gap Finder Agent - Agent 7

Identifies research gaps, unexplored areas, and potential
research directions based on paper analysis.
"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..utils.llm_client import get_text_llm


class ResearchGapFinderAgent:
    """Agent for identifying research gaps and opportunities"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./research_gaps",
    ):
        self.llm = llm_client or get_text_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def analyze_limitations(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Extract and analyze limitations mentioned in papers

        Args:
            papers: List of paper analyses

        Returns:
            Limitations analysis
        """
        limitations_data = []
        for paper in papers[:15]:
            structure = paper.get("structure", {})
            limitations_data.append({
                "title": structure.get("title", paper.get("title", ""))[:60],
                "conclusion": structure.get("conclusion", "")[:300],
                "methodology": structure.get("methodology", "")[:200]
            })

        prompt = f"""分析以下论文，提取作者提到的研究局限性和未来工作。

论文信息:
{json.dumps(limitations_data, ensure_ascii=False, indent=2)}

请分析这些论文的局限性，以 JSON 格式返回:
{{
    "explicit_limitations": [
        {{
            "paper": "论文标题",
            "limitation": "局限性描述",
            "category": "类别（数据/方法/评估/泛化性等）"
        }}
    ],
    "implicit_limitations": [
        {{
            "limitation": "从方法中推断出的潜在局限",
            "affected_papers": ["受影响的论文"],
            "reason": "推断理由"
        }}
    ],
    "common_limitations": [
        {{
            "limitation": "多篇论文共有的局限",
            "frequency": "出现频率（高/中/低）",
            "papers_affected": ["论文列表"]
        }}
    ],
    "limitation_patterns": "局限性模式总结"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Gap Finder] Limitations analysis failed: {e}")
            return {"error": str(e)}

    def identify_unexplored_areas(self, papers: List[Dict[str, Any]], field: str) -> Dict[str, Any]:
        """
        Identify areas not covered by current research

        Args:
            papers: List of paper analyses
            field: Research field name

        Returns:
            Unexplored areas analysis
        """
        covered_topics = []
        for paper in papers[:15]:
            structure = paper.get("structure", {})
            technical = paper.get("technical_details", {})

            covered_topics.append({
                "title": structure.get("title", paper.get("title", "")),
                "methodology": structure.get("methodology", "")[:200],
                "contributions": structure.get("key_contributions", [])[:3],
                "datasets": [d.get("name", d) if isinstance(d, dict) else d
                            for d in technical.get("datasets", [])[:3]]
            })

        prompt = f"""基于以下 {field} 领域的论文，识别未被充分探索的研究方向。

已覆盖的研究:
{json.dumps(covered_topics, ensure_ascii=False, indent=2)}

请识别研究空白，以 JSON 格式返回:
{{
    "unexplored_methods": [
        {{
            "method": "未被探索的方法/技术",
            "potential": "潜在价值",
            "challenge": "主要挑战",
            "feasibility": "可行性（高/中/低）"
        }}
    ],
    "unexplored_applications": [
        {{
            "application": "未被探索的应用场景",
            "current_gap": "当前缺口",
            "opportunity": "研究机会"
        }}
    ],
    "missing_baselines": [
        {{
            "comparison": "缺失的对比实验",
            "importance": "重要性说明"
        }}
    ],
    "underrepresented_datasets": [
        {{
            "dataset_type": "数据集类型/领域",
            "reason": "为什么重要但被忽视"
        }}
    ],
    "cross_domain_opportunities": [
        {{
            "domain1": "领域1",
            "domain2": "领域2",
            "opportunity": "跨领域研究机会"
        }}
    ]
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.4)
            return result
        except Exception as e:
            print(f"[Gap Finder] Unexplored areas analysis failed: {e}")
            return {"error": str(e)}

    def analyze_methodology_gaps(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Identify gaps in research methodologies

        Args:
            papers: List of paper analyses

        Returns:
            Methodology gaps analysis
        """
        method_data = []
        for paper in papers[:12]:
            structure = paper.get("structure", {})
            technical = paper.get("technical_details", {})

            method_data.append({
                "title": structure.get("title", paper.get("title", "")),
                "methodology": structure.get("methodology", ""),
                "algorithms": technical.get("algorithms", [])[:3],
                "metrics": technical.get("metrics", [])[:3],
                "baselines": technical.get("baselines", [])[:3]
            })

        prompt = f"""分析以下论文的研究方法，识别方法论层面的研究空白。

研究方法汇总:
{json.dumps(method_data, ensure_ascii=False, indent=2)}

请识别方法论空白，以 JSON 格式返回:
{{
    "evaluation_gaps": [
        {{
            "gap": "评估方法的缺口",
            "current_practice": "当前做法",
            "suggested_improvement": "建议的改进"
        }}
    ],
    "theoretical_gaps": [
        {{
            "gap": "理论基础的缺口",
            "importance": "为什么重要",
            "research_direction": "可能的研究方向"
        }}
    ],
    "experimental_gaps": [
        {{
            "gap": "实验设计的缺口",
            "affected_conclusions": "受影响的结论",
            "improvement": "改进建议"
        }}
    ],
    "reproducibility_issues": [
        {{
            "issue": "可复现性问题",
            "papers_affected": ["受影响论文"],
            "solution": "解决方案"
        }}
    ],
    "methodology_recommendations": "方法论改进建议总结"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Gap Finder] Methodology gaps analysis failed: {e}")
            return {"error": str(e)}

    def generate_research_ideas(
        self,
        gaps_analysis: Dict[str, Any],
        field: str
    ) -> List[Dict[str, Any]]:
        """
        Generate concrete research ideas based on identified gaps

        Args:
            gaps_analysis: Combined gaps analysis
            field: Research field name

        Returns:
            List of research ideas
        """
        prompt = f"""基于以下 {field} 领域的研究空白分析，生成具体的研究想法。

研究空白分析:
- 局限性: {json.dumps(gaps_analysis.get('limitations', {}), ensure_ascii=False)}
- 未探索领域: {json.dumps(gaps_analysis.get('unexplored_areas', {}), ensure_ascii=False)}
- 方法论缺口: {json.dumps(gaps_analysis.get('methodology_gaps', {}), ensure_ascii=False)}

请生成 5-8 个具体的研究想法，以 JSON 格式返回:
{{
    "research_ideas": [
        {{
            "title": "研究想法标题",
            "motivation": "研究动机（解决什么问题）",
            "approach": "建议的研究方法",
            "expected_contribution": "预期贡献",
            "challenges": ["主要挑战"],
            "required_resources": ["所需资源（数据/计算/专业知识）"],
            "novelty_score": 1-10,
            "feasibility_score": 1-10,
            "impact_score": 1-10,
            "time_estimate": "预估时间（月）",
            "related_gaps": ["相关的研究空白"]
        }}
    ]
}}

生成的想法应该：
1. 具有创新性但可行
2. 能够填补已识别的研究空白
3. 有明确的研究路径

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.5)
            return result.get("research_ideas", [])
        except Exception as e:
            print(f"[Gap Finder] Research ideas generation failed: {e}")
            return []

    def prioritize_gaps(self, gaps_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prioritize identified gaps based on importance and feasibility

        Args:
            gaps_analysis: Combined gaps analysis

        Returns:
            Prioritized gaps
        """
        prompt = f"""对以下研究空白进行优先级排序。

研究空白:
{json.dumps(gaps_analysis, ensure_ascii=False, indent=2)}

请根据以下标准进行优先级排序:
1. 研究重要性（对领域的影响）
2. 可行性（解决难度）
3. 紧迫性（是否阻碍领域发展）

以 JSON 格式返回:
{{
    "high_priority": [
        {{
            "gap": "研究空白描述",
            "reason": "为什么优先级高",
            "action": "建议的行动"
        }}
    ],
    "medium_priority": [
        {{
            "gap": "研究空白描述",
            "reason": "优先级中等的原因"
        }}
    ],
    "low_priority": [
        {{
            "gap": "研究空白描述",
            "reason": "优先级较低的原因"
        }}
    ],
    "prioritization_rationale": "整体排序理由"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.2)
            return result
        except Exception as e:
            print(f"[Gap Finder] Gap prioritization failed: {e}")
            return {"error": str(e)}

    def analyze(self, papers: List[Dict[str, Any]], field: str = None) -> Dict[str, Any]:
        """
        Perform comprehensive research gap analysis

        Args:
            papers: List of paper analyses
            field: Research field name

        Returns:
            Complete gap analysis with research ideas
        """
        print(f"\n{'='*60}")
        print(f"[Gap Finder] Analyzing research gaps for {len(papers)} papers...")
        print(f"{'='*60}\n")

        # 1. Analyze limitations
        print("[Gap Finder] Analyzing paper limitations...")
        limitations = self.analyze_limitations(papers)

        # 2. Identify unexplored areas
        print("[Gap Finder] Identifying unexplored areas...")
        unexplored = self.identify_unexplored_areas(papers, field or "the research area")

        # 3. Analyze methodology gaps
        print("[Gap Finder] Analyzing methodology gaps...")
        methodology_gaps = self.analyze_methodology_gaps(papers)

        # Compile gaps
        gaps_analysis = {
            "limitations": limitations,
            "unexplored_areas": unexplored,
            "methodology_gaps": methodology_gaps
        }

        # 4. Prioritize gaps
        print("[Gap Finder] Prioritizing gaps...")
        prioritized = self.prioritize_gaps(gaps_analysis)

        # 5. Generate research ideas
        print("[Gap Finder] Generating research ideas...")
        research_ideas = self.generate_research_ideas(gaps_analysis, field or "the research area")

        # Compile results
        analysis = {
            "field": field,
            "paper_count": len(papers),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "limitations_analysis": limitations,
            "unexplored_areas": unexplored,
            "methodology_gaps": methodology_gaps,
            "prioritized_gaps": prioritized,
            "research_ideas": research_ideas
        }

        # Save results
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        field_str = field.replace(" ", "_") if field else "general"

        # Save JSON
        json_path = self.output_dir / f"research_gaps_{field_str}_{timestamp_str}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)

        # Save Markdown report
        report = self._generate_report(analysis)
        md_path = self.output_dir / f"research_gaps_report_{field_str}_{timestamp_str}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(report)

        analysis["json_path"] = str(json_path)
        analysis["markdown_path"] = str(md_path)

        print(f"[Gap Finder] Results saved to: {json_path}")

        return analysis

    def _generate_report(self, analysis: Dict[str, Any]) -> str:
        """Generate comprehensive markdown report"""
        report = f"""# Research Gap Analysis Report

**Field**: {analysis.get('field', 'General')}
**Papers Analyzed**: {analysis.get('paper_count', 0)}
**Generated**: {analysis.get('timestamp', '')}

---

## Executive Summary

This report identifies research gaps and opportunities based on the analysis of {analysis.get('paper_count', 0)} papers in the {analysis.get('field', 'target')} research area.

---

## 1. Identified Limitations

"""
        # Add limitations
        limitations = analysis.get("limitations_analysis", {})
        if "common_limitations" in limitations:
            report += "### Common Limitations\n\n"
            for lim in limitations.get("common_limitations", []):
                report += f"- **{lim.get('limitation', 'Unknown')}** (Frequency: {lim.get('frequency', 'N/A')})\n"

        report += "\n---\n\n## 2. Unexplored Research Areas\n\n"

        unexplored = analysis.get("unexplored_areas", {})
        if "unexplored_methods" in unexplored:
            report += "### Unexplored Methods\n\n"
            for method in unexplored.get("unexplored_methods", []):
                report += f"- **{method.get('method', 'Unknown')}**\n"
                report += f"  - Potential: {method.get('potential', 'N/A')}\n"
                report += f"  - Feasibility: {method.get('feasibility', 'N/A')}\n\n"

        if "cross_domain_opportunities" in unexplored:
            report += "### Cross-Domain Opportunities\n\n"
            for opp in unexplored.get("cross_domain_opportunities", []):
                report += f"- {opp.get('domain1', '')} + {opp.get('domain2', '')}: {opp.get('opportunity', '')}\n"

        report += "\n---\n\n## 3. Prioritized Research Gaps\n\n"

        prioritized = analysis.get("prioritized_gaps", {})
        if "high_priority" in prioritized:
            report += "### High Priority\n\n"
            for gap in prioritized.get("high_priority", []):
                report += f"1. **{gap.get('gap', 'Unknown')}**\n"
                report += f"   - Reason: {gap.get('reason', 'N/A')}\n"
                report += f"   - Action: {gap.get('action', 'N/A')}\n\n"

        report += "\n---\n\n## 4. Research Ideas\n\n"

        for i, idea in enumerate(analysis.get("research_ideas", []), 1):
            report += f"### Idea {i}: {idea.get('title', 'Untitled')}\n\n"
            report += f"**Motivation**: {idea.get('motivation', 'N/A')}\n\n"
            report += f"**Approach**: {idea.get('approach', 'N/A')}\n\n"
            report += f"**Expected Contribution**: {idea.get('expected_contribution', 'N/A')}\n\n"

            report += "**Scores**:\n"
            report += f"- Novelty: {idea.get('novelty_score', 'N/A')}/10\n"
            report += f"- Feasibility: {idea.get('feasibility_score', 'N/A')}/10\n"
            report += f"- Impact: {idea.get('impact_score', 'N/A')}/10\n\n"

            if idea.get("challenges"):
                report += "**Challenges**:\n"
                for c in idea["challenges"]:
                    report += f"- {c}\n"

            report += "\n"

        report += "\n---\n\n*Generated by PaperTrack-Agent Research Gap Finder*\n"

        return report


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = ResearchGapFinderAgent()

    # Test with sample papers
    sample_papers = [
        {
            "title": "Multi-Agent RL Paper 1",
            "structure": {
                "title": "Cooperative Multi-Agent Learning",
                "methodology": "Uses centralized training with limited scalability",
                "conclusion": "Future work includes improving scalability and real-world testing",
                "key_contributions": ["New communication protocol"]
            },
            "technical_details": {
                "algorithms": [{"name": "QMIX"}],
                "datasets": [{"name": "SMAC"}],
                "metrics": [{"name": "Win Rate"}]
            }
        },
        {
            "title": "Multi-Agent RL Paper 2",
            "structure": {
                "title": "Graph-based Multi-Agent Coordination",
                "methodology": "GNN-based agent modeling, tested only in simulation",
                "conclusion": "Limitations include computational cost and sim-to-real gap",
                "key_contributions": ["Scalable architecture"]
            },
            "technical_details": {
                "algorithms": [{"name": "CommNet"}],
                "datasets": [{"name": "Traffic Junction"}],
                "baselines": ["QMIX", "MAPPO"]
            }
        }
    ]

    result = agent.analyze(sample_papers, field="Multi-Agent Systems")
    print(f"\nAnalysis complete. Report saved to: {result.get('markdown_path')}")
    print(f"\nGenerated {len(result.get('research_ideas', []))} research ideas")
