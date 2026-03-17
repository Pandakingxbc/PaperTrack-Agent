"""
Paper Retrieval Agent - Agent 2

Downloads PDF files and stores metadata in database.
"""
import json
import sqlite3
import requests
from pathlib import Path
from typing import Dict, List, Any
from tqdm import tqdm
import time


class PaperRetrievalAgent:
    """Agent for retrieving and storing papers"""

    def __init__(
        self,
        storage_dir: str = "./papers",
        db_path: str = "./papers.db",
    ):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path

        # Initialize database
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database for paper metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS papers (
            arxiv_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            authors TEXT,
            abstract TEXT,
            published_date TEXT,
            updated_date TEXT,
            categories TEXT,
            pdf_path TEXT,
            metadata_path TEXT,
            relevance_score REAL,
            field TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        conn.commit()
        conn.close()
        print(f"[Paper Retrieval] Database initialized at: {self.db_path}")

    def download_pdf(self, pdf_url: str, save_path: Path, max_retries: int = 3) -> bool:
        """
        Download PDF from URL with retry logic

        Args:
            pdf_url: URL to PDF file
            save_path: Local path to save PDF
            max_retries: Maximum retry attempts

        Returns:
            True if successful, False otherwise
        """
        for attempt in range(max_retries):
            try:
                response = requests.get(pdf_url, timeout=30, stream=True)
                response.raise_for_status()

                # Save PDF
                with open(save_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)

                # Verify file size
                if save_path.stat().st_size < 1000:
                    raise ValueError("Downloaded file too small, might be corrupted")

                return True

            except Exception as e:
                print(f"[Paper Retrieval] Download attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    print(f"[Paper Retrieval] Failed to download: {pdf_url}")
                    return False

        return False

    def save_metadata(self, metadata: Dict[str, Any], save_path: Path):
        """
        Save paper metadata to JSON file

        Args:
            metadata: Paper metadata dict
            save_path: Path to save JSON file
        """
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

    def save_to_database(self, paper_info: Dict[str, Any]):
        """
        Save paper metadata to SQLite database

        Args:
            paper_info: Paper metadata with paths
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            """
        INSERT OR REPLACE INTO papers (
            arxiv_id, title, authors, abstract, published_date, updated_date,
            categories, pdf_path, metadata_path, relevance_score, field
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                paper_info["arxiv_id"],
                paper_info["title"],
                json.dumps(paper_info["authors"]),
                paper_info["abstract"],
                paper_info.get("published_date"),
                paper_info.get("updated_date"),
                json.dumps(paper_info.get("categories", [])),
                str(paper_info.get("pdf_path")),
                str(paper_info.get("metadata_path")),
                paper_info.get("relevance_score"),
                paper_info.get("field"),
            ),
        )

        conn.commit()
        conn.close()

    def retrieve_paper(self, paper_info: Dict[str, Any], field: str = None) -> Dict[str, Any]:
        """
        Retrieve a single paper (download PDF + save metadata)

        Args:
            paper_info: Paper metadata from Field Tracker
            field: Research field (for database tagging)

        Returns:
            Updated paper_info with local paths
        """
        arxiv_id = paper_info["arxiv_id"]
        paper_dir = self.storage_dir / arxiv_id
        paper_dir.mkdir(parents=True, exist_ok=True)

        # 1. Download PDF
        pdf_path = paper_dir / "paper.pdf"
        if not pdf_path.exists():
            print(f"[Paper Retrieval] Downloading: {paper_info['title'][:50]}...")
            success = self.download_pdf(paper_info["pdf_url"], pdf_path)
            if not success:
                paper_info["download_status"] = "failed"
                paper_info["pdf_path"] = None
                return paper_info
        else:
            print(f"[Paper Retrieval] PDF already exists: {arxiv_id}")

        paper_info["download_status"] = "success"
        paper_info["pdf_path"] = str(pdf_path.resolve())

        # 2. Save metadata JSON
        metadata_path = paper_dir / "metadata.json"
        self.save_metadata(paper_info, metadata_path)
        paper_info["metadata_path"] = str(metadata_path.resolve())

        # 3. Save to database
        paper_info["field"] = field
        self.save_to_database(paper_info)

        return paper_info

    def retrieve_papers(
        self, papers: List[Dict[str, Any]], field: str = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve multiple papers

        Args:
            papers: List of paper metadata from Field Tracker
            field: Research field

        Returns:
            List of updated paper metadata with local paths
        """
        print(f"\n{'='*60}")
        print(f"[Paper Retrieval] Retrieving {len(papers)} papers...")
        print(f"{'='*60}\n")

        retrieved = []

        for paper in tqdm(papers, desc="Downloading papers"):
            try:
                updated = self.retrieve_paper(paper, field)
                retrieved.append(updated)
                time.sleep(1)  # Rate limiting
            except Exception as e:
                print(f"[Paper Retrieval] Error processing {paper['arxiv_id']}: {e}")
                paper["download_status"] = "error"
                paper["error_message"] = str(e)
                retrieved.append(paper)

        # Statistics
        success_count = sum(1 for p in retrieved if p.get("download_status") == "success")
        print(f"\n[Paper Retrieval] Successfully retrieved: {success_count}/{len(papers)}")

        return retrieved

    def get_paper_from_db(self, arxiv_id: str) -> Dict[str, Any]:
        """
        Retrieve paper metadata from database

        Args:
            arxiv_id: arXiv ID

        Returns:
            Paper metadata dict or None
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM papers WHERE arxiv_id = ?", (arxiv_id,))
        row = cursor.fetchone()

        conn.close()

        if not row:
            return None

        columns = [
            "arxiv_id",
            "title",
            "authors",
            "abstract",
            "published_date",
            "updated_date",
            "categories",
            "pdf_path",
            "metadata_path",
            "relevance_score",
            "field",
            "created_at",
        ]

        result = dict(zip(columns, row))
        result["authors"] = json.loads(result["authors"])
        result["categories"] = json.loads(result["categories"])

        return result

    def get_all_papers(self, field: str = None) -> List[Dict[str, Any]]:
        """
        Get all papers from database, optionally filtered by field

        Args:
            field: Filter by research field (optional)

        Returns:
            List of paper metadata dicts
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if field:
            cursor.execute("SELECT * FROM papers WHERE field = ? ORDER BY published_date DESC", (field,))
        else:
            cursor.execute("SELECT * FROM papers ORDER BY published_date DESC")

        rows = cursor.fetchall()
        conn.close()

        columns = [
            "arxiv_id",
            "title",
            "authors",
            "abstract",
            "published_date",
            "updated_date",
            "categories",
            "pdf_path",
            "metadata_path",
            "relevance_score",
            "field",
            "created_at",
        ]

        results = []
        for row in rows:
            result = dict(zip(columns, row))
            result["authors"] = json.loads(result["authors"])
            result["categories"] = json.loads(result["categories"])
            results.append(result)

        return results


# Standalone test
if __name__ == "__main__":
    # Test with sample paper metadata
    agent = PaperRetrievalAgent()

    sample_papers = [
        {
            "arxiv_id": "2501.12345",
            "title": "Test Paper on Multi-Agent Systems",
            "authors": ["Author A", "Author B"],
            "abstract": "This is a test abstract...",
            "pdf_url": "https://arxiv.org/pdf/2501.12345.pdf",
            "published_date": "2025-01-15",
            "updated_date": "2025-01-15",
            "categories": ["cs.AI", "cs.MA"],
            "relevance_score": 0.95,
        }
    ]

    # Retrieve papers
    retrieved = agent.retrieve_papers(sample_papers, field="Multi-Agent Systems")

    # Query from database
    papers_in_db = agent.get_all_papers(field="Multi-Agent Systems")
    print(f"\nPapers in database: {len(papers_in_db)}")
