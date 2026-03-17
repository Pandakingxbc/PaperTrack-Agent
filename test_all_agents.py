"""
Test script to verify all agents can be imported and initialized
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))


def test_imports():
    """Test that all agents can be imported"""
    print("\n" + "="*60)
    print("Testing Agent Imports")
    print("="*60 + "\n")

    try:
        from src.agents import (
            FieldTrackerAgent,
            PaperRetrievalAgent,
            PaperReaderAgent,
            CodeExtractorAgent,
            ComparativeAnalysisAgent,
            TrendAnalyzerAgent,
            CitationNetworkAgent,
            ResearchGapFinderAgent,
            WritingAdvisorAgent,
            ExperimentPlannerAgent,
        )
        print("All agents imported successfully!")
        return True
    except ImportError as e:
        print(f"Import failed: {e}")
        return False


def test_initialization():
    """Test that all agents can be initialized (without LLM)"""
    print("\n" + "="*60)
    print("Testing Agent Initialization (No LLM)")
    print("="*60 + "\n")

    results = []

    # Week 1
    try:
        from src.agents.field_tracker import FieldTrackerAgent
        agent = FieldTrackerAgent(llm_client=None, max_papers=3)
        print("  FieldTrackerAgent: OK")
        results.append(("FieldTrackerAgent", True))
    except Exception as e:
        print(f"  FieldTrackerAgent: FAILED - {e}")
        results.append(("FieldTrackerAgent", False))

    try:
        from src.agents.paper_retrieval import PaperRetrievalAgent
        agent = PaperRetrievalAgent(storage_dir="./test_storage", db_path="./test.db")
        print("  PaperRetrievalAgent: OK")
        results.append(("PaperRetrievalAgent", True))
    except Exception as e:
        print(f"  PaperRetrievalAgent: FAILED - {e}")
        results.append(("PaperRetrievalAgent", False))

    # Week 2
    try:
        from src.agents.paper_reader import PaperReaderAgent
        agent = PaperReaderAgent(text_llm=None, vision_llm=None)
        print("  PaperReaderAgent: OK")
        results.append(("PaperReaderAgent", True))
    except Exception as e:
        print(f"  PaperReaderAgent: FAILED - {e}")
        results.append(("PaperReaderAgent", False))

    try:
        from src.agents.code_extractor import CodeExtractorAgent
        agent = CodeExtractorAgent(llm_client=None)
        print("  CodeExtractorAgent: OK")
        results.append(("CodeExtractorAgent", True))
    except Exception as e:
        print(f"  CodeExtractorAgent: FAILED - {e}")
        results.append(("CodeExtractorAgent", False))

    # Week 3
    try:
        from src.agents.comparative_analysis import ComparativeAnalysisAgent
        agent = ComparativeAnalysisAgent(llm_client=None)
        print("  ComparativeAnalysisAgent: OK")
        results.append(("ComparativeAnalysisAgent", True))
    except Exception as e:
        print(f"  ComparativeAnalysisAgent: FAILED - {e}")
        results.append(("ComparativeAnalysisAgent", False))

    try:
        from src.agents.trend_analyzer import TrendAnalyzerAgent
        agent = TrendAnalyzerAgent(llm_client=None)
        print("  TrendAnalyzerAgent: OK")
        results.append(("TrendAnalyzerAgent", True))
    except Exception as e:
        print(f"  TrendAnalyzerAgent: FAILED - {e}")
        results.append(("TrendAnalyzerAgent", False))

    try:
        from src.agents.citation_network import CitationNetworkAgent
        agent = CitationNetworkAgent(llm_client=None)
        print("  CitationNetworkAgent: OK")
        results.append(("CitationNetworkAgent", True))
    except Exception as e:
        print(f"  CitationNetworkAgent: FAILED - {e}")
        results.append(("CitationNetworkAgent", False))

    # Week 4
    try:
        from src.agents.research_gap_finder import ResearchGapFinderAgent
        agent = ResearchGapFinderAgent(llm_client=None)
        print("  ResearchGapFinderAgent: OK")
        results.append(("ResearchGapFinderAgent", True))
    except Exception as e:
        print(f"  ResearchGapFinderAgent: FAILED - {e}")
        results.append(("ResearchGapFinderAgent", False))

    # Week 5
    try:
        from src.agents.writing_advisor import WritingAdvisorAgent
        agent = WritingAdvisorAgent(llm_client=None)
        print("  WritingAdvisorAgent: OK")
        results.append(("WritingAdvisorAgent", True))
    except Exception as e:
        print(f"  WritingAdvisorAgent: FAILED - {e}")
        results.append(("WritingAdvisorAgent", False))

    try:
        from src.agents.experiment_planner import ExperimentPlannerAgent
        agent = ExperimentPlannerAgent(llm_client=None)
        print("  ExperimentPlannerAgent: OK")
        results.append(("ExperimentPlannerAgent", True))
    except Exception as e:
        print(f"  ExperimentPlannerAgent: FAILED - {e}")
        results.append(("ExperimentPlannerAgent", False))

    # Clean up test files
    import os
    if os.path.exists("./test.db"):
        os.remove("./test.db")
    if os.path.exists("./test_storage"):
        import shutil
        shutil.rmtree("./test_storage")

    return results


def test_llm_client():
    """Test LLM client initialization"""
    print("\n" + "="*60)
    print("Testing LLM Client")
    print("="*60 + "\n")

    import os

    # Check environment variables
    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    dashscope_key = os.getenv("DASHSCOPE_API_KEY")

    print(f"  DEEPSEEK_API_KEY: {'Set' if deepseek_key else 'Not set'}")
    print(f"  DASHSCOPE_API_KEY: {'Set' if dashscope_key else 'Not set'}")

    if deepseek_key:
        try:
            from src.utils.llm_client import DeepSeekClient
            client = DeepSeekClient()
            print("  DeepSeekClient: OK")
            return True
        except Exception as e:
            print(f"  DeepSeekClient: FAILED - {e}")
            return False
    else:
        print("  DeepSeekClient: Skipped (no API key)")
        return None


def main():
    print("\n" + "="*60)
    print("PaperTrack-Agent - Full System Test")
    print("="*60)

    # Test imports
    import_ok = test_imports()

    # Test initialization
    init_results = test_initialization()

    # Test LLM
    llm_ok = test_llm_client()

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    print(f"\nImports: {'PASSED' if import_ok else 'FAILED'}")

    print(f"\nAgent Initialization:")
    passed = sum(1 for _, ok in init_results if ok)
    total = len(init_results)
    print(f"  {passed}/{total} agents initialized successfully")

    for name, ok in init_results:
        status = "PASSED" if ok else "FAILED"
        print(f"  - {name}: {status}")

    print(f"\nLLM Client: {'PASSED' if llm_ok else 'SKIPPED' if llm_ok is None else 'FAILED'}")

    all_passed = import_ok and all(ok for _, ok in init_results)
    print("\n" + "="*60)
    if all_passed:
        print("ALL TESTS PASSED!")
    else:
        print("SOME TESTS FAILED!")
    print("="*60 + "\n")

    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
