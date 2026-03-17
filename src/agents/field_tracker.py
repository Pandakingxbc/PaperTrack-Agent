"""
Field Tracker Agent - Agent 1

Monitors arXiv and Semantic Scholar for new papers in specified research fields.
"""
import arxiv
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
from tqdm import tqdm

from ..utils.llm_client import get_text_llm


class FieldTrackerAgent:
    """Agent for tracking papers in specific research fields"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./reports",
        max_papers: int = 20,
    ):
        # 如果传入 None，则不初始化 LLM（用于无 LLM 测试模式）
        self.llm = llm_client if llm_client is not None else None
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.max_papers = max_papers

    def expand_query(self, field: str) -> str:
        """
        Use DeepSeek-V3 to expand search query with synonyms and related terms

        Args:
            field: Research field (e.g., "Multi-Agent Systems")

        Returns:
            Expanded arXiv query string
        """
        # 如果 LLM 未初始化，直接返回原始查询
        if self.llm is None:
            print(f"[Field Tracker] LLM not available, using original field as query")
            return f'all:"{field}"'

        prompt = f"""你是一个科研领域专家。给定一个研究领域，生成 arXiv 搜索查询。

研究领域: {field}

任务:
1. 识别核心关键词
2. 列出同义词和相关术语
3. 考虑相关子领域

输出 arXiv 查询字符串，格式为:
all:keyword1 OR all:keyword2 OR all:keyword3 ...

要求:
- 至少 5 个关键词
- 包含缩写和全称（如 "LLM" 和 "Large Language Model"）
- 使用英文

直接输出查询字符串，不要解释。"""

        try:
            expanded = self.llm.generate(prompt, temperature=0.1)
            # Clean up response
            expanded = expanded.strip().replace("\n", " ")
            print(f"[Field Tracker] Expanded query: {expanded}")
            return expanded
        except Exception as e:
            print(f"[Field Tracker] Query expansion failed: {e}, using original field")
            return f'all:"{field}"'

    def search_arxiv(
        self, query: str, max_results: int, time_range_days: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Search arXiv for papers

        Args:
            query: Search query
            max_results: Maximum number of results
            time_range_days: Filter papers from last N days (optional)

        Returns:
            List of paper metadata dicts
        """
        print(f"[Field Tracker] Searching arXiv with query: {query[:100]}...")

        search = arxiv.Search(
            query=query,
            max_results=max_results * 2,  # Fetch more to filter by date
            sort_by=arxiv.SortCriterion.SubmittedDate,
        )

        papers = []
        cutoff_date = None
        if time_range_days:
            # 使用 UTC 时区以匹配 arXiv 返回的时间
            from datetime import timezone
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=time_range_days)

        for result in tqdm(search.results(), desc="Fetching papers", total=max_results):
            # Filter by date if specified
            if cutoff_date and result.published < cutoff_date:
                continue

            papers.append(
                {
                    "arxiv_id": result.entry_id.split("/")[-1],
                    "title": result.title,
                    "authors": [a.name for a in result.authors],
                    "abstract": result.summary,
                    "pdf_url": result.pdf_url,
                    "published_date": result.published.strftime("%Y-%m-%d"),
                    "published_timestamp": result.published.timestamp(),
                    "updated_date": result.updated.strftime("%Y-%m-%d"),
                    "categories": result.categories,
                }
            )

            if len(papers) >= max_results:
                break

        print(f"[Field Tracker] Found {len(papers)} papers")
        return papers

    def rank_by_relevance(self, papers: List[Dict[str, Any]], field: str) -> List[Dict[str, Any]]:
        """
        Use DeepSeek-V3 to rank papers by relevance to the research field

        Args:
            papers: List of paper metadata
            field: Research field

        Returns:
            Papers sorted by relevance score (high to low)
        """
        if not papers:
            return papers

        # 如果 LLM 未初始化，使用默认分数
        if self.llm is None:
            print(f"[Field Tracker] LLM not available, using default scores")
            for paper in papers:
                paper["relevance_score"] = 0.5
            return papers

        print(f"[Field Tracker] Ranking {len(papers)} papers by relevance...")

        # Create batch prompt for efficiency
        papers_info = []
        for i, p in enumerate(papers):
            papers_info.append(f"{i+1}. {p['title']}\nAbstract: {p['abstract'][:500]}...")

        prompt = f"""你是一个科研论文评审专家。给定一个研究领域和一组论文，评估每篇论文与该领域的相关性。

研究领域: {field}

论文列表:
{chr(10).join(papers_info[:10])}

任务:
为每篇论文打分（0.0-1.0），1.0 表示高度相关，0.0 表示不相关。

输出 JSON 格式:
{{
  "scores": [0.95, 0.87, 0.45, ...]
}}

只输出 JSON，不要解释。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.1)
            scores = result.get("scores", [])

            # Assign scores to papers
            for i, paper in enumerate(papers[:len(scores)]):
                paper["relevance_score"] = scores[i]

            # Sort by relevance
            ranked = sorted(papers, key=lambda x: x.get("relevance_score", 0), reverse=True)
            print(f"[Field Tracker] Top paper relevance: {ranked[0].get('relevance_score', 0):.2f}")
            return ranked

        except Exception as e:
            print(f"[Field Tracker] Ranking failed: {e}, returning original order")
            # Assign default scores
            for paper in papers:
                paper["relevance_score"] = 0.5
            return papers

    def track_papers(
        self,
        field: str,
        time_range: str = "last_7_days",
        max_papers: Optional[int] = None,
        expand_query: bool = True,
    ) -> Dict[str, Any]:
        """
        Main method: Track papers in a research field

        Args:
            field: Research field name
            time_range: Time range filter ('last_7_days', 'last_month', 'last_3_months')
            max_papers: Max papers to retrieve (default: self.max_papers)
            expand_query: Whether to use LLM to expand query

        Returns:
            Dict with field info and paper list
        """
        print(f"\n{'='*60}")
        print(f"[Field Tracker] Tracking field: {field}")
        print(f"{'='*60}\n")

        max_papers = max_papers or self.max_papers

        # Parse time range
        time_range_map = {
            "last_7_days": 7,
            "last_month": 30,
            "last_3_months": 90,
            "all": None,
        }
        days = time_range_map.get(time_range, 7)

        # 1. Expand query (optional)
        if expand_query:
            query = self.expand_query(field)
        else:
            query = f'all:"{field}"'

        # 2. Search arXiv
        papers = self.search_arxiv(query, max_papers, days)

        if not papers:
            print(f"[Field Tracker] No papers found for field: {field}")
            return {
                "field": field,
                "time_range": time_range,
                "total_papers": 0,
                "papers": [],
            }

        # 3. Rank by relevance
        ranked_papers = self.rank_by_relevance(papers, field)

        # 4. Save results
        result = {
            "field": field,
            "time_range": time_range,
            "query": query,
            "total_papers": len(ranked_papers),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "papers": ranked_papers,
        }

        # Save to file
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"field_tracker_{field.replace(' ', '_')}_{timestamp_str}.json"

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"\n[Field Tracker] Results saved to: {output_file}")
        print(f"[Field Tracker] Total papers: {len(ranked_papers)}")

        return result

    def track_multiple_fields(
        self,
        fields: List[str],
        time_range: str = "last_7_days",
        max_papers_per_field: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Track papers across multiple research fields

        Args:
            fields: List of research fields
            time_range: Time range filter
            max_papers_per_field: Max papers per field

        Returns:
            Dict with all fields' results
        """
        results = {}

        for field in fields:
            result = self.track_papers(field, time_range, max_papers_per_field)
            results[field] = result

        # Save combined results
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"field_tracker_combined_{timestamp_str}.json"

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        print(f"\n[Field Tracker] Combined results saved to: {output_file}")
        return results


# Standalone test
if __name__ == "__main__":
    agent = FieldTrackerAgent(max_papers=5)

    # Test single field
    result = agent.track_papers(
        field="Multi-Agent Systems",
        time_range="last_7_days",
        expand_query=True,
    )

    print(f"\nTop 3 papers:")
    for i, paper in enumerate(result["papers"][:3], 1):
        print(f"{i}. {paper['title']}")
        print(f"   Relevance: {paper.get('relevance_score', 0):.2f}")
        print(f"   arXiv ID: {paper['arxiv_id']}")
        print()
