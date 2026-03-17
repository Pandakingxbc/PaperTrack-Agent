"""
Citation Network Agent - Agent 8

Builds and analyzes citation networks to identify
influential papers, research clusters, and knowledge flow.
"""
import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
from datetime import datetime
from collections import defaultdict
import requests

from ..utils.llm_client import get_text_llm


class CitationNetworkAgent:
    """Agent for building and analyzing citation networks"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./citation_network",
    ):
        self.llm = llm_client or get_text_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Semantic Scholar API (free tier)
        self.semantic_scholar_api = "https://api.semanticscholar.org/graph/v1"

    def extract_references_from_text(self, paper_text: str) -> List[Dict[str, Any]]:
        """
        Extract references from paper text using LLM

        Args:
            paper_text: Full paper text

        Returns:
            List of extracted references
        """
        # Focus on the references section
        ref_section = ""
        text_lower = paper_text.lower()

        # Try to find references section
        ref_markers = ["references", "bibliography", "cited literature"]
        for marker in ref_markers:
            idx = text_lower.rfind(marker)
            if idx != -1:
                ref_section = paper_text[idx:]
                break

        if not ref_section:
            ref_section = paper_text[-15000:]  # Last part of paper

        # Truncate if too long
        ref_section = ref_section[:20000]

        prompt = f"""从以下论文参考文献部分提取引用信息。

参考文献文本:
{ref_section}

请提取引用的论文，以 JSON 格式返回:
{{
    "references": [
        {{
            "title": "被引用论文标题",
            "authors": ["作者1", "作者2"],
            "year": 2023,
            "venue": "发表venue（会议/期刊）",
            "citation_key": "引用标识（如 [1] 或 作者年份）"
        }}
    ]
}}

尽可能提取完整信息，如果某项信息无法确定，设为 null。
只提取前30条引用。只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.1)
            return result.get("references", [])
        except Exception as e:
            print(f"[Citation Network] Reference extraction failed: {e}")
            return []

    def search_semantic_scholar(self, title: str) -> Optional[Dict[str, Any]]:
        """
        Search for paper on Semantic Scholar API

        Args:
            title: Paper title

        Returns:
            Paper info from Semantic Scholar or None
        """
        try:
            # Search endpoint
            search_url = f"{self.semantic_scholar_api}/paper/search"
            params = {
                "query": title,
                "limit": 1,
                "fields": "paperId,title,authors,year,citationCount,referenceCount,venue"
            }

            response = requests.get(search_url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if data.get("data"):
                    return data["data"][0]
            return None

        except Exception as e:
            print(f"[Citation Network] Semantic Scholar search failed: {e}")
            return None

    def get_paper_citations(self, paper_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get citations for a paper from Semantic Scholar

        Args:
            paper_id: Semantic Scholar paper ID
            limit: Maximum citations to fetch

        Returns:
            List of citing papers
        """
        try:
            url = f"{self.semantic_scholar_api}/paper/{paper_id}/citations"
            params = {
                "limit": limit,
                "fields": "paperId,title,authors,year,citationCount"
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                return [c.get("citingPaper", {}) for c in data.get("data", [])]
            return []

        except Exception as e:
            print(f"[Citation Network] Get citations failed: {e}")
            return []

    def get_paper_references(self, paper_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get references for a paper from Semantic Scholar

        Args:
            paper_id: Semantic Scholar paper ID
            limit: Maximum references to fetch

        Returns:
            List of referenced papers
        """
        try:
            url = f"{self.semantic_scholar_api}/paper/{paper_id}/references"
            params = {
                "limit": limit,
                "fields": "paperId,title,authors,year,citationCount"
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                return [r.get("citedPaper", {}) for r in data.get("data", [])]
            return []

        except Exception as e:
            print(f"[Citation Network] Get references failed: {e}")
            return []

    def build_citation_network(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build citation network for a set of papers

        Args:
            papers: List of paper metadata

        Returns:
            Citation network data
        """
        print("[Citation Network] Building citation network...")

        nodes = {}  # paper_id -> paper info
        edges = []  # (source_id, target_id) citing relationships

        for paper in papers[:15]:  # Limit API calls
            title = paper.get("title", "")
            arxiv_id = paper.get("arxiv_id", "")

            if not title:
                continue

            # Search on Semantic Scholar
            ss_paper = self.search_semantic_scholar(title)

            if ss_paper:
                paper_id = ss_paper.get("paperId")
                nodes[paper_id] = {
                    "id": paper_id,
                    "title": ss_paper.get("title"),
                    "arxiv_id": arxiv_id,
                    "year": ss_paper.get("year"),
                    "citation_count": ss_paper.get("citationCount", 0),
                    "authors": [a.get("name", "") for a in ss_paper.get("authors", [])[:3]],
                    "is_input": True  # Mark as input paper
                }

                # Get references
                references = self.get_paper_references(paper_id, limit=20)
                for ref in references:
                    ref_id = ref.get("paperId")
                    if ref_id and ref_id not in nodes:
                        nodes[ref_id] = {
                            "id": ref_id,
                            "title": ref.get("title"),
                            "year": ref.get("year"),
                            "citation_count": ref.get("citationCount", 0),
                            "is_input": False
                        }
                    if ref_id:
                        edges.append((paper_id, ref_id))  # paper cites ref

        return {
            "nodes": list(nodes.values()),
            "edges": edges,
            "node_count": len(nodes),
            "edge_count": len(edges)
        }

    def analyze_network(self, network: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze citation network to identify influential papers

        Args:
            network: Citation network data

        Returns:
            Network analysis results
        """
        nodes = network.get("nodes", [])
        edges = network.get("edges", [])

        if not nodes:
            return {"error": "No nodes in network"}

        # Calculate in-degree (how many papers cite this one)
        in_degree = defaultdict(int)
        out_degree = defaultdict(int)

        for source, target in edges:
            out_degree[source] += 1
            in_degree[target] += 1

        # Identify influential papers (high in-degree or citation count)
        papers_with_metrics = []
        for node in nodes:
            node_id = node.get("id")
            papers_with_metrics.append({
                **node,
                "in_degree": in_degree.get(node_id, 0),
                "out_degree": out_degree.get(node_id, 0)
            })

        # Sort by influence (citation count + in-degree)
        papers_with_metrics.sort(
            key=lambda x: (x.get("citation_count", 0) + x.get("in_degree", 0) * 10),
            reverse=True
        )

        # Identify foundational papers (high citations, older)
        foundational = [p for p in papers_with_metrics
                       if p.get("citation_count", 0) > 100 and not p.get("is_input")][:5]

        # Identify recent influential papers
        recent_influential = [p for p in papers_with_metrics
                            if p.get("year") and p.get("year") >= 2023
                            and p.get("citation_count", 0) > 10][:5]

        return {
            "most_cited": papers_with_metrics[:10],
            "foundational_papers": foundational,
            "recent_influential": recent_influential,
            "network_stats": {
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "avg_citations": sum(n.get("citation_count", 0) for n in nodes) / len(nodes) if nodes else 0
            }
        }

    def identify_research_clusters(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Use LLM to identify research clusters based on paper content

        Args:
            papers: List of paper analyses

        Returns:
            Research cluster analysis
        """
        paper_summaries = []
        for p in papers[:15]:
            structure = p.get("structure", {})
            paper_summaries.append({
                "title": structure.get("title", p.get("title", "")),
                "abstract": (structure.get("abstract") or p.get("abstract", ""))[:300],
                "keywords": structure.get("keywords", [])[:5]
            })

        prompt = f"""分析以下论文，识别研究聚类（相关研究群组）。

论文列表:
{json.dumps(paper_summaries, ensure_ascii=False, indent=2)}

请识别研究聚类，以 JSON 格式返回:
{{
    "clusters": [
        {{
            "name": "聚类名称",
            "description": "聚类描述",
            "papers": ["属于该聚类的论文标题"],
            "key_concepts": ["核心概念"],
            "representative_paper": "最具代表性的论文"
        }}
    ],
    "inter_cluster_connections": [
        {{
            "cluster1": "聚类1名称",
            "cluster2": "聚类2名称",
            "connection_type": "连接类型（方法借鉴/问题相似/数据共享等）"
        }}
    ],
    "isolated_papers": ["不属于任何明显聚类的论文"],
    "cluster_evolution": "聚类演化分析（如果能推断）"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Citation Network] Cluster identification failed: {e}")
            return {"error": str(e)}

    def generate_network_visualization_data(self, network: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate data for network visualization (compatible with pyvis/networkx)

        Args:
            network: Citation network data

        Returns:
            Visualization-ready data
        """
        nodes = network.get("nodes", [])
        edges = network.get("edges", [])

        # Format nodes for visualization
        viz_nodes = []
        for node in nodes:
            viz_nodes.append({
                "id": node.get("id"),
                "label": node.get("title", "Unknown")[:30] + "...",
                "title": node.get("title"),  # Full title for hover
                "size": min(50, 10 + node.get("citation_count", 0) / 10),  # Size by citations
                "color": "#FF6B6B" if node.get("is_input") else "#4ECDC4",
                "year": node.get("year")
            })

        # Format edges
        viz_edges = [{"from": src, "to": tgt} for src, tgt in edges]

        return {
            "nodes": viz_nodes,
            "edges": viz_edges
        }

    def analyze(self, papers: List[Dict[str, Any]], field: str = None) -> Dict[str, Any]:
        """
        Perform comprehensive citation network analysis

        Args:
            papers: List of paper analyses
            field: Research field name

        Returns:
            Complete citation network analysis
        """
        print(f"\n{'='*60}")
        print(f"[Citation Network] Analyzing {len(papers)} papers...")
        print(f"{'='*60}\n")

        # 1. Build citation network
        print("[Citation Network] Building network (this may take a while)...")
        network = self.build_citation_network(papers)

        # 2. Analyze network
        print("[Citation Network] Analyzing network structure...")
        network_analysis = self.analyze_network(network)

        # 3. Identify research clusters
        print("[Citation Network] Identifying research clusters...")
        clusters = self.identify_research_clusters(papers)

        # 4. Generate visualization data
        print("[Citation Network] Generating visualization data...")
        viz_data = self.generate_network_visualization_data(network)

        # Compile results
        analysis = {
            "field": field,
            "paper_count": len(papers),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "network": {
                "node_count": network.get("node_count"),
                "edge_count": network.get("edge_count")
            },
            "network_analysis": network_analysis,
            "research_clusters": clusters,
            "visualization_data": viz_data
        }

        # Save results
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        field_str = field.replace(" ", "_") if field else "general"

        # Save JSON
        json_path = self.output_dir / f"citation_network_{field_str}_{timestamp_str}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)

        # Save network visualization data separately (for use with pyvis)
        viz_path = self.output_dir / f"network_viz_{field_str}_{timestamp_str}.json"
        with open(viz_path, "w", encoding="utf-8") as f:
            json.dump(viz_data, f, indent=2)

        # Generate summary report
        report = self._generate_report(analysis)
        md_path = self.output_dir / f"citation_report_{field_str}_{timestamp_str}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(report)

        analysis["json_path"] = str(json_path)
        analysis["viz_path"] = str(viz_path)
        analysis["markdown_path"] = str(md_path)

        print(f"[Citation Network] Results saved to: {json_path}")

        return analysis

    def _generate_report(self, analysis: Dict[str, Any]) -> str:
        """Generate markdown report"""
        network_analysis = analysis.get("network_analysis", {})
        clusters = analysis.get("research_clusters", {})

        report = f"""# Citation Network Analysis Report

**Field**: {analysis.get('field', 'General')}
**Papers Analyzed**: {analysis.get('paper_count', 0)}
**Generated**: {analysis.get('timestamp', '')}

---

## Network Overview

- **Total Nodes**: {analysis.get('network', {}).get('node_count', 0)}
- **Total Edges**: {analysis.get('network', {}).get('edge_count', 0)}

---

## Most Influential Papers

"""
        for i, paper in enumerate(network_analysis.get("most_cited", [])[:5], 1):
            report += f"{i}. **{paper.get('title', 'Unknown')}**\n"
            report += f"   - Citations: {paper.get('citation_count', 0)}\n"
            report += f"   - Year: {paper.get('year', 'N/A')}\n\n"

        report += "\n## Research Clusters\n\n"
        for cluster in clusters.get("clusters", []):
            report += f"### {cluster.get('name', 'Unknown Cluster')}\n\n"
            report += f"{cluster.get('description', '')}\n\n"
            if cluster.get("papers"):
                report += "**Papers:**\n"
                for p in cluster["papers"][:3]:
                    report += f"- {p}\n"
            report += "\n"

        report += "\n---\n\n*Generated by PaperTrack-Agent Citation Network Analysis*\n"

        return report


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = CitationNetworkAgent()

    # Test with sample papers
    sample_papers = [
        {
            "arxiv_id": "2303.08774",
            "title": "GPT-4 Technical Report",
            "structure": {
                "abstract": "We report the development of GPT-4...",
                "keywords": ["language model", "GPT", "AI"]
            }
        }
    ]

    result = agent.analyze(sample_papers, field="Large Language Models")
    print(f"\nAnalysis complete. Report saved to: {result.get('markdown_path')}")
