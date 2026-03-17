"""
Paper Reader Agent - Agent 3

Reads and extracts structured information from PDF papers.
Uses PyMuPDF for PDF parsing and Qwen3-VL-Flash for figure analysis.
"""
import json
import fitz  # PyMuPDF
from pathlib import Path
from typing import Dict, List, Any, Optional
from tqdm import tqdm
import re

from ..utils.llm_client import get_text_llm, get_vision_llm


class PaperReaderAgent:
    """Agent for reading and extracting information from papers"""

    def __init__(
        self,
        text_llm=None,
        vision_llm=None,
        output_dir: str = "./paper_analysis",
        extract_figures: bool = True,
        max_figures_per_paper: int = 10,
    ):
        self.text_llm = text_llm or get_text_llm()
        self.vision_llm = vision_llm or get_vision_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.extract_figures = extract_figures
        self.max_figures_per_paper = max_figures_per_paper

    def extract_text_from_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract text content from PDF file

        Args:
            pdf_path: Path to PDF file

        Returns:
            Dict with extracted text sections
        """
        doc = fitz.open(pdf_path)

        full_text = ""
        page_texts = []

        for page_num, page in enumerate(doc):
            text = page.get_text()
            page_texts.append({
                "page": page_num + 1,
                "text": text
            })
            full_text += text + "\n\n"

        doc.close()

        return {
            "full_text": full_text,
            "pages": page_texts,
            "total_pages": len(page_texts)
        }

    def extract_figures_from_pdf(self, pdf_path: str, output_dir: Path) -> List[Dict[str, Any]]:
        """
        Extract figures/images from PDF file

        Args:
            pdf_path: Path to PDF file
            output_dir: Directory to save extracted figures

        Returns:
            List of figure metadata
        """
        figures = []
        doc = fitz.open(pdf_path)

        figure_count = 0
        for page_num, page in enumerate(doc):
            image_list = page.get_images()

            for img_idx, img in enumerate(image_list):
                if figure_count >= self.max_figures_per_paper:
                    break

                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    image_ext = base_image["ext"]

                    # Save figure
                    figure_path = output_dir / f"figure_{page_num+1}_{img_idx+1}.{image_ext}"
                    with open(figure_path, "wb") as f:
                        f.write(image_bytes)

                    figures.append({
                        "page": page_num + 1,
                        "index": img_idx + 1,
                        "path": str(figure_path),
                        "format": image_ext,
                        "size": len(image_bytes)
                    })

                    figure_count += 1

                except Exception as e:
                    print(f"[Paper Reader] Failed to extract figure: {e}")
                    continue

            if figure_count >= self.max_figures_per_paper:
                break

        doc.close()
        return figures

    def parse_paper_structure(self, text: str) -> Dict[str, str]:
        """
        Use LLM to extract structured sections from paper text

        Args:
            text: Full paper text

        Returns:
            Dict with paper sections (title, abstract, introduction, etc.)
        """
        # Truncate text if too long
        max_chars = 30000
        if len(text) > max_chars:
            text = text[:max_chars] + "\n\n[... truncated ...]"

        prompt = f"""分析以下论文文本，提取关键部分。

论文文本:
{text}

请提取以下信息并以 JSON 格式返回:
{{
    "title": "论文标题",
    "abstract": "摘要内容",
    "introduction": "引言部分的主要内容摘要（100-200字）",
    "methodology": "方法论/技术方案的主要内容摘要（100-200字）",
    "experiments": "实验部分的主要内容摘要（100-200字）",
    "results": "主要结果和发现（100-200字）",
    "conclusion": "结论部分的主要内容摘要（100-200字）",
    "key_contributions": ["贡献1", "贡献2", "贡献3"],
    "keywords": ["关键词1", "关键词2", ...]
}}

如果某个部分无法提取，设为 null。只返回 JSON，不要解释。"""

        try:
            result = self.text_llm.generate_json(prompt, temperature=0.1)
            return result
        except Exception as e:
            print(f"[Paper Reader] Structure parsing failed: {e}")
            return {
                "title": None,
                "abstract": None,
                "introduction": None,
                "methodology": None,
                "experiments": None,
                "results": None,
                "conclusion": None,
                "key_contributions": [],
                "keywords": []
            }

    def extract_technical_details(self, text: str) -> Dict[str, Any]:
        """
        Extract technical details: algorithms, models, datasets, metrics

        Args:
            text: Full paper text

        Returns:
            Dict with technical details
        """
        max_chars = 25000
        if len(text) > max_chars:
            text = text[:max_chars] + "\n\n[... truncated ...]"

        prompt = f"""分析以下论文文本，提取技术细节。

论文文本:
{text}

请提取以下信息并以 JSON 格式返回:
{{
    "algorithms": [
        {{
            "name": "算法名称",
            "description": "简要描述",
            "novelty": "创新点"
        }}
    ],
    "models": [
        {{
            "name": "模型名称",
            "architecture": "架构描述",
            "parameters": "参数信息（如有）"
        }}
    ],
    "datasets": [
        {{
            "name": "数据集名称",
            "description": "描述",
            "size": "大小（如有）"
        }}
    ],
    "metrics": [
        {{
            "name": "评估指标",
            "value": "数值（如有）",
            "comparison": "与baseline对比（如有）"
        }}
    ],
    "baselines": ["baseline方法1", "baseline方法2"],
    "implementation": {{
        "framework": "使用的框架（PyTorch/TensorFlow等）",
        "language": "编程语言",
        "code_available": true/false,
        "code_url": "代码链接（如有）"
    }}
}}

如果某项信息无法提取，设为空数组或 null。只返回 JSON，不要解释。"""

        try:
            result = self.text_llm.generate_json(prompt, temperature=0.1)
            return result
        except Exception as e:
            print(f"[Paper Reader] Technical extraction failed: {e}")
            return {
                "algorithms": [],
                "models": [],
                "datasets": [],
                "metrics": [],
                "baselines": [],
                "implementation": None
            }

    def analyze_figure(self, figure_path: str) -> Dict[str, str]:
        """
        Use Qwen3-VL-Flash to analyze a figure

        Args:
            figure_path: Path to figure image

        Returns:
            Dict with figure analysis
        """
        prompt = """分析这张论文图片，提供以下信息:
1. 图片类型（架构图/实验结果图/流程图/数据可视化等）
2. 图片主要内容描述
3. 图片展示的关键发现或信息

以简洁的中文回答。"""

        try:
            analysis = self.vision_llm.analyze_image(figure_path, prompt)
            return {
                "path": figure_path,
                "analysis": analysis,
                "status": "success"
            }
        except Exception as e:
            return {
                "path": figure_path,
                "analysis": f"Analysis failed: {str(e)}",
                "status": "failed"
            }

    def read_paper(self, paper_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Read and analyze a single paper

        Args:
            paper_info: Paper metadata with pdf_path

        Returns:
            Complete paper analysis
        """
        arxiv_id = paper_info.get("arxiv_id", "unknown")
        pdf_path = paper_info.get("pdf_path")

        if not pdf_path or not Path(pdf_path).exists():
            print(f"[Paper Reader] PDF not found: {pdf_path}")
            return {
                **paper_info,
                "read_status": "failed",
                "error": "PDF not found"
            }

        print(f"[Paper Reader] Reading paper: {paper_info.get('title', arxiv_id)[:50]}...")

        # Create output directory for this paper
        paper_output_dir = self.output_dir / arxiv_id
        paper_output_dir.mkdir(parents=True, exist_ok=True)

        # 1. Extract text
        text_data = self.extract_text_from_pdf(pdf_path)

        # 2. Extract figures (optional)
        figures = []
        if self.extract_figures:
            figures = self.extract_figures_from_pdf(pdf_path, paper_output_dir)
            print(f"[Paper Reader] Extracted {len(figures)} figures")

        # 3. Parse paper structure
        structure = self.parse_paper_structure(text_data["full_text"])

        # 4. Extract technical details
        technical = self.extract_technical_details(text_data["full_text"])

        # 5. Analyze figures (if vision LLM is available)
        figure_analyses = []
        if figures and self.vision_llm and self.vision_llm.enabled:
            print(f"[Paper Reader] Analyzing {len(figures)} figures...")
            for fig in figures[:5]:  # Limit to 5 figures for analysis
                analysis = self.analyze_figure(fig["path"])
                figure_analyses.append(analysis)

        # Compile results
        result = {
            **paper_info,
            "read_status": "success",
            "total_pages": text_data["total_pages"],
            "structure": structure,
            "technical_details": technical,
            "figures": figures,
            "figure_analyses": figure_analyses,
        }

        # Save analysis to file
        analysis_path = paper_output_dir / "analysis.json"
        with open(analysis_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        result["analysis_path"] = str(analysis_path)

        return result

    def read_papers(self, papers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Read and analyze multiple papers

        Args:
            papers: List of paper metadata with pdf_path

        Returns:
            List of paper analyses
        """
        print(f"\n{'='*60}")
        print(f"[Paper Reader] Reading {len(papers)} papers...")
        print(f"{'='*60}\n")

        results = []

        for paper in tqdm(papers, desc="Reading papers"):
            try:
                result = self.read_paper(paper)
                results.append(result)
            except Exception as e:
                print(f"[Paper Reader] Error reading {paper.get('arxiv_id')}: {e}")
                results.append({
                    **paper,
                    "read_status": "error",
                    "error": str(e)
                })

        # Statistics
        success_count = sum(1 for r in results if r.get("read_status") == "success")
        print(f"\n[Paper Reader] Successfully read: {success_count}/{len(papers)}")

        return results

    def generate_summary(self, paper_analysis: Dict[str, Any]) -> str:
        """
        Generate a comprehensive summary of a paper

        Args:
            paper_analysis: Complete paper analysis

        Returns:
            Markdown formatted summary
        """
        structure = paper_analysis.get("structure", {})
        technical = paper_analysis.get("technical_details", {})

        prompt = f"""基于以下论文分析，生成一份简洁的论文总结（中文，300-500字）。

标题: {structure.get('title', paper_analysis.get('title', 'Unknown'))}

摘要: {structure.get('abstract', 'N/A')}

主要贡献: {json.dumps(structure.get('key_contributions', []), ensure_ascii=False)}

方法论: {structure.get('methodology', 'N/A')}

实验结果: {structure.get('results', 'N/A')}

技术细节:
- 算法: {json.dumps(technical.get('algorithms', []), ensure_ascii=False)}
- 模型: {json.dumps(technical.get('models', []), ensure_ascii=False)}
- 数据集: {json.dumps(technical.get('datasets', []), ensure_ascii=False)}

请生成一份结构化的总结，包含:
1. 研究背景与动机
2. 主要方法
3. 关键创新点
4. 实验结果
5. 局限性与未来工作（如果能推断的话）

使用 Markdown 格式。"""

        try:
            summary = self.text_llm.generate(prompt, temperature=0.3)
            return summary
        except Exception as e:
            return f"Summary generation failed: {str(e)}"


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = PaperReaderAgent(
        extract_figures=True,
        max_figures_per_paper=5,
    )

    # Test with a sample paper
    test_paper = {
        "arxiv_id": "2401.14295",
        "title": "Test Paper",
        "pdf_path": "./papers/2401.14295/paper.pdf",
    }

    if Path(test_paper["pdf_path"]).exists():
        result = agent.read_paper(test_paper)
        print(f"\nRead status: {result['read_status']}")
        print(f"Total pages: {result.get('total_pages')}")
        print(f"Figures extracted: {len(result.get('figures', []))}")

        if result.get("structure"):
            print(f"\nTitle: {result['structure'].get('title')}")
            print(f"Key contributions: {result['structure'].get('key_contributions')}")
    else:
        print(f"Test PDF not found: {test_paper['pdf_path']}")
