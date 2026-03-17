# Agents package

from .field_tracker import FieldTrackerAgent
from .paper_retrieval import PaperRetrievalAgent
from .paper_reader import PaperReaderAgent
from .code_extractor import CodeExtractorAgent
from .comparative_analysis import ComparativeAnalysisAgent
from .trend_analyzer import TrendAnalyzerAgent
from .citation_network import CitationNetworkAgent
from .research_gap_finder import ResearchGapFinderAgent
from .writing_advisor import WritingAdvisorAgent
from .experiment_planner import ExperimentPlannerAgent

__all__ = [
    # Week 1: Paper Discovery
    "FieldTrackerAgent",
    "PaperRetrievalAgent",
    # Week 2: Deep Analysis
    "PaperReaderAgent",
    "CodeExtractorAgent",
    # Week 3: Comparative Analysis
    "ComparativeAnalysisAgent",
    "TrendAnalyzerAgent",
    "CitationNetworkAgent",
    # Week 4: Research Innovation
    "ResearchGapFinderAgent",
    # Week 5: Writing Assistance
    "WritingAdvisorAgent",
    "ExperimentPlannerAgent",
]
