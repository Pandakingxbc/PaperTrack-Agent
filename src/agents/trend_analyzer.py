"""
Trend Analyzer Agent - Agent 6

Analyzes research trends over time, identifies hot topics,
and generates visualizations.
"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from collections import Counter, defaultdict

from ..utils.llm_client import get_text_llm


class TrendAnalyzerAgent:
    """Agent for analyzing research trends"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./trend_analysis",
    ):
        self.llm = llm_client or get_text_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def analyze_temporal_trends(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze how research topics evolve over time

        Args:
            papers: List of paper metadata with dates

        Returns:
            Temporal trend analysis
        """
        # Group papers by time period
        papers_by_period = defaultdict(list)

        for paper in papers:
            date_str = paper.get("published_date", "")
            if date_str:
                try:
                    # Extract year-month
                    if len(date_str) >= 7:
                        period = date_str[:7]  # YYYY-MM
                    else:
                        period = date_str[:4]  # YYYY
                    papers_by_period[period].append(paper)
                except:
                    continue

        # Sort periods
        sorted_periods = sorted(papers_by_period.keys())

        # Prepare summary for LLM analysis
        period_summaries = []
        for period in sorted_periods[-12:]:  # Last 12 periods
            papers_in_period = papers_by_period[period]
            titles = [p.get("title", "")[:60] for p in papers_in_period[:5]]
            period_summaries.append({
                "period": period,
                "count": len(papers_in_period),
                "sample_titles": titles
            })

        prompt = f"""分析以下按时间排列的论文数据，识别研究趋势变化。

时间序列数据:
{json.dumps(period_summaries, ensure_ascii=False, indent=2)}

请分析研究趋势，以 JSON 格式返回:
{{
    "trend_summary": "整体趋势总结（100-200字）",
    "rising_topics": [
        {{"topic": "上升的研究话题", "evidence": "证据描述"}}
    ],
    "declining_topics": [
        {{"topic": "下降的研究话题", "evidence": "证据描述"}}
    ],
    "stable_topics": ["持续热门的话题"],
    "inflection_points": [
        {{"period": "时间点", "change": "发生的变化"}}
    ],
    "prediction": "未来趋势预测（50-100字）"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            result["papers_by_period"] = {k: len(v) for k, v in papers_by_period.items()}
            return result
        except Exception as e:
            print(f"[Trend Analyzer] Temporal analysis failed: {e}")
            return {"error": str(e), "papers_by_period": {k: len(v) for k, v in papers_by_period.items()}}

    def extract_keywords_trends(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze keyword frequency and trends

        Args:
            papers: List of paper analyses

        Returns:
            Keyword trend analysis
        """
        all_keywords = []
        keywords_by_period = defaultdict(list)

        for paper in papers:
            structure = paper.get("structure", {})
            keywords = structure.get("keywords", [])
            date_str = paper.get("published_date", "")

            all_keywords.extend(keywords)

            if date_str and len(date_str) >= 7:
                period = date_str[:7]
                keywords_by_period[period].extend(keywords)

        # Count frequencies
        keyword_counts = Counter(all_keywords)
        top_keywords = keyword_counts.most_common(20)

        # Analyze keyword trends
        prompt = f"""分析以下关键词数据，识别研究热点和趋势。

总体关键词频率（前20）:
{json.dumps(top_keywords, ensure_ascii=False)}

各时期关键词:
{json.dumps({k: Counter(v).most_common(5) for k, v in sorted(keywords_by_period.items())[-6:]}, ensure_ascii=False)}

请分析关键词趋势，以 JSON 格式返回:
{{
    "hot_keywords": ["当前最热门的关键词（前5）"],
    "emerging_keywords": ["新兴关键词（最近出现频率上升）"],
    "keyword_clusters": [
        {{"cluster_name": "聚类名称", "keywords": ["相关关键词"]}}
    ],
    "research_focus_shift": "研究重点转移分析"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.2)
            result["keyword_frequencies"] = dict(top_keywords)
            return result
        except Exception as e:
            print(f"[Trend Analyzer] Keyword analysis failed: {e}")
            return {"error": str(e), "keyword_frequencies": dict(top_keywords)}

    def analyze_methodology_evolution(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze how methodologies evolve over time

        Args:
            papers: List of paper analyses

        Returns:
            Methodology evolution analysis
        """
        method_data = []
        for paper in papers[:20]:
            structure = paper.get("structure", {})
            technical = paper.get("technical_details", {})

            method_data.append({
                "title": structure.get("title", paper.get("title", ""))[:50],
                "date": paper.get("published_date", ""),
                "methodology": structure.get("methodology", "")[:200],
                "algorithms": [a.get("name", a) if isinstance(a, dict) else a
                              for a in technical.get("algorithms", [])[:3]],
                "models": [m.get("name", m) if isinstance(m, dict) else m
                          for m in technical.get("models", [])[:3]]
            })

        # Sort by date
        method_data.sort(key=lambda x: x.get("date", ""))

        prompt = f"""分析以下论文的方法论演进。

按时间排序的论文方法:
{json.dumps(method_data, ensure_ascii=False, indent=2)}

请分析方法论演进，以 JSON 格式返回:
{{
    "evolution_stages": [
        {{
            "stage": "阶段名称",
            "time_range": "时间范围",
            "characteristics": "该阶段的特征",
            "representative_methods": ["代表性方法"]
        }}
    ],
    "paradigm_shifts": [
        {{"from": "旧范式", "to": "新范式", "when": "转变时间", "reason": "原因"}}
    ],
    "dominant_frameworks": ["当前主流框架/方法"],
    "methodology_trends": "方法论发展趋势总结"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Trend Analyzer] Methodology evolution analysis failed: {e}")
            return {"error": str(e)}

    def generate_trend_report(self, analysis_results: Dict[str, Any], field: str) -> str:
        """
        Generate a comprehensive trend report

        Args:
            analysis_results: Combined analysis results
            field: Research field name

        Returns:
            Markdown formatted report
        """
        prompt = f"""基于以下研究趋势分析数据，生成一份详细的趋势报告。

研究领域: {field}

时间趋势分析:
{json.dumps(analysis_results.get('temporal_trends', {}), ensure_ascii=False, indent=2)}

关键词趋势:
{json.dumps(analysis_results.get('keyword_trends', {}), ensure_ascii=False, indent=2)}

方法论演进:
{json.dumps(analysis_results.get('methodology_evolution', {}), ensure_ascii=False, indent=2)}

请生成一份 Markdown 格式的趋势报告，包含:

1. **执行摘要**: 关键发现（3-5点）
2. **研究热度趋势**: 论文数量变化、热门话题
3. **技术方法演进**: 方法论的发展轨迹
4. **关键词分析**: 热门关键词、新兴概念
5. **未来展望**: 预测和建议

使用清晰的 Markdown 格式，包含适当的标题层级。"""

        try:
            report = self.llm.generate(prompt, temperature=0.3)
            return report
        except Exception as e:
            return f"Report generation failed: {str(e)}"

    def generate_visualization_data(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate data for visualizations (to be used with Plotly/Matplotlib)

        Args:
            papers: List of papers

        Returns:
            Data formatted for visualization
        """
        # Timeline data
        timeline_data = defaultdict(int)
        for paper in papers:
            date_str = paper.get("published_date", "")
            if date_str and len(date_str) >= 7:
                period = date_str[:7]
                timeline_data[period] += 1

        # Keyword data for word cloud
        all_keywords = []
        for paper in papers:
            structure = paper.get("structure", {})
            all_keywords.extend(structure.get("keywords", []))

        keyword_freq = Counter(all_keywords)

        # Category distribution
        all_categories = []
        for paper in papers:
            categories = paper.get("categories", [])
            all_categories.extend(categories)

        category_freq = Counter(all_categories)

        return {
            "timeline": dict(sorted(timeline_data.items())),
            "keywords": dict(keyword_freq.most_common(30)),
            "categories": dict(category_freq.most_common(15)),
            "total_papers": len(papers)
        }

    def analyze(self, papers: List[Dict[str, Any]], field: str = None) -> Dict[str, Any]:
        """
        Perform comprehensive trend analysis

        Args:
            papers: List of paper analyses
            field: Research field name

        Returns:
            Complete trend analysis
        """
        print(f"\n{'='*60}")
        print(f"[Trend Analyzer] Analyzing trends for {len(papers)} papers...")
        print(f"{'='*60}\n")

        # 1. Temporal trends
        print("[Trend Analyzer] Analyzing temporal trends...")
        temporal_trends = self.analyze_temporal_trends(papers)

        # 2. Keyword trends
        print("[Trend Analyzer] Analyzing keyword trends...")
        keyword_trends = self.extract_keywords_trends(papers)

        # 3. Methodology evolution
        print("[Trend Analyzer] Analyzing methodology evolution...")
        methodology_evolution = self.analyze_methodology_evolution(papers)

        # 4. Generate visualization data
        print("[Trend Analyzer] Generating visualization data...")
        viz_data = self.generate_visualization_data(papers)

        # Compile results
        analysis = {
            "field": field,
            "paper_count": len(papers),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "temporal_trends": temporal_trends,
            "keyword_trends": keyword_trends,
            "methodology_evolution": methodology_evolution,
            "visualization_data": viz_data
        }

        # 5. Generate comprehensive report
        print("[Trend Analyzer] Generating trend report...")
        report = self.generate_trend_report(analysis, field or "General")
        analysis["report"] = report

        # Save results
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        field_str = field.replace(" ", "_") if field else "general"

        # Save JSON
        json_path = self.output_dir / f"trend_analysis_{field_str}_{timestamp_str}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            # Don't save the full report in JSON (save separately)
            save_data = {k: v for k, v in analysis.items() if k != "report"}
            json.dump(save_data, f, indent=2, ensure_ascii=False)

        # Save Markdown report
        md_path = self.output_dir / f"trend_report_{field_str}_{timestamp_str}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# Research Trend Analysis: {field or 'General'}\n\n")
            f.write(f"**Generated**: {analysis['timestamp']}\n")
            f.write(f"**Papers Analyzed**: {len(papers)}\n\n")
            f.write("---\n\n")
            f.write(report)

        analysis["json_path"] = str(json_path)
        analysis["markdown_path"] = str(md_path)

        print(f"[Trend Analyzer] Results saved to: {json_path}")

        return analysis


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = TrendAnalyzerAgent()

    # Test with sample papers
    sample_papers = [
        {
            "title": "Early MARL Paper",
            "published_date": "2023-01-15",
            "structure": {
                "keywords": ["multi-agent", "reinforcement learning", "cooperation"]
            },
            "categories": ["cs.AI", "cs.MA"]
        },
        {
            "title": "LLM Agent Paper",
            "published_date": "2024-03-20",
            "structure": {
                "keywords": ["LLM", "agent", "tool use", "reasoning"]
            },
            "categories": ["cs.AI", "cs.CL"]
        },
        {
            "title": "Recent Agent Paper",
            "published_date": "2024-06-10",
            "structure": {
                "keywords": ["multi-agent", "LLM", "collaboration"]
            },
            "categories": ["cs.AI", "cs.MA"]
        }
    ]

    result = agent.analyze(sample_papers, field="Multi-Agent Systems")
    print(f"\nAnalysis complete. Report saved to: {result.get('markdown_path')}")
