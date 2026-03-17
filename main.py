"""
PaperTrack-Agent Main Entry Point

Multi-Agent Paper Research Assistant
- Week 1: Field Tracking + Paper Retrieval
- Week 2: Paper Reading + Code Extraction
- Week 3: Comparative Analysis + Trend Analysis + Citation Network
- Week 4: Research Gap Finding
- Week 5: Writing Assistance + Experiment Planning
"""
import os
import sys
import json
import argparse
from pathlib import Path
from typing import TypedDict, List, Dict, Any, Optional
from datetime import datetime
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Load environment variables
load_dotenv()

# Import all agents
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


class ResearchState(TypedDict):
    """State for the research workflow"""
    research_fields: List[str]
    time_range: str
    max_papers_per_field: int
    # Phase 1: Discovery
    tracked_papers: Dict[str, Any]
    retrieved_papers: Dict[str, List[Dict[str, Any]]]
    # Phase 2: Analysis
    paper_analyses: Dict[str, List[Dict[str, Any]]]
    code_extractions: Dict[str, List[Dict[str, Any]]]
    # Phase 3: Comparative
    comparative_analysis: Dict[str, Any]
    trend_analysis: Dict[str, Any]
    citation_network: Dict[str, Any]
    # Phase 4: Innovation
    research_gaps: Dict[str, Any]
    # Phase 5: Writing
    writing_assistance: Dict[str, Any]
    experiment_plan: Dict[str, Any]
    # Status
    status: str


def run_phase1_discovery(state: ResearchState) -> ResearchState:
    """Phase 1: Field Tracking + Paper Retrieval"""
    print("\n" + "="*80)
    print("PHASE 1: PAPER DISCOVERY")
    print("="*80)

    # Field Tracking
    print("\n[Phase 1.1] Field Tracking...")
    tracker = FieldTrackerAgent(max_papers=state["max_papers_per_field"])

    all_results = {}
    for field in state["research_fields"]:
        result = tracker.track_papers(
            field=field,
            time_range=state["time_range"],
            max_papers=state["max_papers_per_field"],
            expand_query=True,
        )
        all_results[field] = result

    state["tracked_papers"] = all_results

    # Paper Retrieval
    print("\n[Phase 1.2] Paper Retrieval...")
    retriever = PaperRetrievalAgent()

    all_retrieved = {}
    for field, result in state["tracked_papers"].items():
        papers = result["papers"]
        retrieved = retriever.retrieve_papers(papers, field=field)
        all_retrieved[field] = retrieved

    state["retrieved_papers"] = all_retrieved
    state["status"] = "phase1_complete"

    return state


def run_phase2_analysis(state: ResearchState) -> ResearchState:
    """Phase 2: Paper Reading + Code Extraction"""
    print("\n" + "="*80)
    print("PHASE 2: DEEP ANALYSIS")
    print("="*80)

    # Paper Reading
    print("\n[Phase 2.1] Paper Reading...")
    reader = PaperReaderAgent(extract_figures=True, max_figures_per_paper=5)

    all_analyses = {}
    all_texts = {}  # Store texts for code extraction

    for field, papers in state["retrieved_papers"].items():
        # Filter successfully downloaded papers
        downloaded = [p for p in papers if p.get("download_status") == "success"]
        analyses = reader.read_papers(downloaded)
        all_analyses[field] = analyses

        # Collect texts for code extraction
        for analysis in analyses:
            if analysis.get("read_status") == "success":
                arxiv_id = analysis.get("arxiv_id")
                # Get text from the analysis (it was extracted during reading)
                pdf_path = analysis.get("pdf_path")
                if pdf_path:
                    try:
                        text_data = reader.extract_text_from_pdf(pdf_path)
                        all_texts[arxiv_id] = text_data.get("full_text", "")
                    except:
                        pass

    state["paper_analyses"] = all_analyses

    # Code Extraction
    print("\n[Phase 2.2] Code Extraction...")
    extractor = CodeExtractorAgent()

    all_extractions = {}
    for field, analyses in all_analyses.items():
        extractions = extractor.extract_from_papers(analyses, all_texts)
        all_extractions[field] = extractions

    state["code_extractions"] = all_extractions
    state["status"] = "phase2_complete"

    return state


def run_phase3_comparative(state: ResearchState) -> ResearchState:
    """Phase 3: Comparative Analysis + Trend Analysis + Citation Network"""
    print("\n" + "="*80)
    print("PHASE 3: COMPARATIVE ANALYSIS")
    print("="*80)

    # Combine all analyses
    all_papers = []
    for field, analyses in state["paper_analyses"].items():
        for paper in analyses:
            paper["field"] = field
            all_papers.append(paper)

    if not all_papers:
        print("[Phase 3] No papers to analyze")
        state["status"] = "phase3_complete"
        return state

    # Comparative Analysis
    print("\n[Phase 3.1] Comparative Analysis...")
    comparator = ComparativeAnalysisAgent()
    comparative = comparator.analyze(all_papers, field=state["research_fields"][0])
    state["comparative_analysis"] = comparative

    # Trend Analysis
    print("\n[Phase 3.2] Trend Analysis...")
    trend_analyzer = TrendAnalyzerAgent()
    trends = trend_analyzer.analyze(all_papers, field=state["research_fields"][0])
    state["trend_analysis"] = trends

    # Citation Network
    print("\n[Phase 3.3] Citation Network Analysis...")
    citation_analyzer = CitationNetworkAgent()
    citation = citation_analyzer.analyze(all_papers, field=state["research_fields"][0])
    state["citation_network"] = citation

    state["status"] = "phase3_complete"

    return state


def run_phase4_innovation(state: ResearchState) -> ResearchState:
    """Phase 4: Research Gap Finding"""
    print("\n" + "="*80)
    print("PHASE 4: RESEARCH INNOVATION")
    print("="*80)

    # Combine all analyses
    all_papers = []
    for field, analyses in state["paper_analyses"].items():
        all_papers.extend(analyses)

    if not all_papers:
        print("[Phase 4] No papers to analyze")
        state["status"] = "phase4_complete"
        return state

    # Research Gap Finding
    print("\n[Phase 4.1] Research Gap Finding...")
    gap_finder = ResearchGapFinderAgent()
    gaps = gap_finder.analyze(all_papers, field=state["research_fields"][0])
    state["research_gaps"] = gaps

    state["status"] = "phase4_complete"

    return state


def run_phase5_writing(state: ResearchState) -> ResearchState:
    """Phase 5: Writing Assistance + Experiment Planning"""
    print("\n" + "="*80)
    print("PHASE 5: WRITING ASSISTANCE")
    print("="*80)

    # Get research ideas from gap analysis
    research_ideas = state.get("research_gaps", {}).get("research_ideas", [])

    if not research_ideas:
        print("[Phase 5] No research ideas available. Generating default idea...")
        research_ideas = [{
            "title": f"Novel Approach for {state['research_fields'][0]}",
            "motivation": "Based on identified research gaps",
            "approach": "To be determined",
            "expected_contribution": "Advancing the field"
        }]

    # Use the first research idea
    research_idea = research_ideas[0]

    # Combine all analyses
    all_papers = []
    for field, analyses in state["paper_analyses"].items():
        all_papers.extend(analyses)

    # Writing Assistance
    print("\n[Phase 5.1] Writing Assistance...")
    writing_advisor = WritingAdvisorAgent()
    writing = writing_advisor.analyze(
        research_idea, all_papers, field=state["research_fields"][0]
    )
    state["writing_assistance"] = writing

    # Experiment Planning
    print("\n[Phase 5.2] Experiment Planning...")
    experiment_planner = ExperimentPlannerAgent()
    experiment = experiment_planner.analyze(
        research_idea, all_papers, field=state["research_fields"][0]
    )
    state["experiment_plan"] = experiment

    state["status"] = "phase5_complete"

    return state


def run_full_pipeline(
    research_fields: List[str],
    time_range: str = "last_7_days",
    max_papers_per_field: int = 10,
    phases: Optional[List[int]] = None,
) -> ResearchState:
    """
    Run the full PaperTrack-Agent pipeline

    Args:
        research_fields: List of research fields to track
        time_range: Time range filter
        max_papers_per_field: Max papers per field
        phases: Specific phases to run (default: all)

    Returns:
        Final state with all results
    """
    # Initialize state
    state: ResearchState = {
        "research_fields": research_fields,
        "time_range": time_range,
        "max_papers_per_field": max_papers_per_field,
        "tracked_papers": {},
        "retrieved_papers": {},
        "paper_analyses": {},
        "code_extractions": {},
        "comparative_analysis": {},
        "trend_analysis": {},
        "citation_network": {},
        "research_gaps": {},
        "writing_assistance": {},
        "experiment_plan": {},
        "status": "initialized",
    }

    phases = phases or [1, 2, 3, 4, 5]

    print("\n" + "="*80)
    print("PaperTrack-Agent - Full Pipeline")
    print("="*80)
    print(f"Research Fields: {research_fields}")
    print(f"Time Range: {time_range}")
    print(f"Max Papers per Field: {max_papers_per_field}")
    print(f"Phases to Run: {phases}")
    print("="*80)

    # Run phases
    if 1 in phases:
        state = run_phase1_discovery(state)

    if 2 in phases and state.get("retrieved_papers"):
        state = run_phase2_analysis(state)

    if 3 in phases and state.get("paper_analyses"):
        state = run_phase3_comparative(state)

    if 4 in phases and state.get("paper_analyses"):
        state = run_phase4_innovation(state)

    if 5 in phases and state.get("research_gaps"):
        state = run_phase5_writing(state)

    # Print summary
    print_summary(state)

    # Save final state
    save_state(state)

    return state


def print_summary(state: ResearchState):
    """Print pipeline summary"""
    print("\n" + "="*80)
    print("PIPELINE SUMMARY")
    print("="*80)

    for field in state["research_fields"]:
        print(f"\n{field}:")

        if field in state.get("tracked_papers", {}):
            tracked = len(state["tracked_papers"][field].get("papers", []))
            print(f"  - Tracked papers: {tracked}")

        if field in state.get("retrieved_papers", {}):
            retrieved = sum(1 for p in state["retrieved_papers"][field]
                          if p.get("download_status") == "success")
            print(f"  - Downloaded PDFs: {retrieved}")

        if field in state.get("paper_analyses", {}):
            analyzed = sum(1 for p in state["paper_analyses"][field]
                         if p.get("read_status") == "success")
            print(f"  - Analyzed papers: {analyzed}")

    if state.get("research_gaps", {}).get("research_ideas"):
        print(f"\nResearch ideas generated: {len(state['research_gaps']['research_ideas'])}")

    if state.get("writing_assistance", {}).get("markdown_path"):
        print(f"\nWriting draft: {state['writing_assistance']['markdown_path']}")

    if state.get("experiment_plan", {}).get("markdown_path"):
        print(f"Experiment plan: {state['experiment_plan']['markdown_path']}")

    print("\n" + "="*80)
    print("Pipeline completed!")
    print("="*80 + "\n")


def save_state(state: ResearchState):
    """Save pipeline state to file"""
    output_dir = Path("./outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    state_path = output_dir / f"pipeline_state_{timestamp}.json"

    # Create serializable version
    save_state = {}
    for key, value in state.items():
        if isinstance(value, dict):
            # Extract only summary info, not full content
            save_state[key] = {
                "status": "completed" if value else "empty",
                "keys": list(value.keys()) if isinstance(value, dict) else None
            }
        else:
            save_state[key] = value

    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(save_state, f, indent=2, ensure_ascii=False)

    print(f"State saved to: {state_path}")


def interactive_mode():
    """Interactive mode for user input"""
    print("\n" + "="*80)
    print("PaperTrack-Agent - Interactive Mode")
    print("="*80 + "\n")

    # Get user input
    fields_input = input("Enter research fields (comma-separated): ")
    research_fields = [f.strip() for f in fields_input.split(",")]

    time_range = input("Time range (last_7_days/last_month/last_3_months) [default: last_7_days]: ").strip()
    if not time_range:
        time_range = "last_7_days"

    max_papers = input("Max papers per field [default: 10]: ").strip()
    max_papers = int(max_papers) if max_papers else 10

    phases_input = input("Phases to run (1-5, comma-separated) [default: all]: ").strip()
    if phases_input:
        phases = [int(p.strip()) for p in phases_input.split(",")]
    else:
        phases = [1, 2, 3, 4, 5]

    # Run pipeline
    state = run_full_pipeline(research_fields, time_range, max_papers, phases)

    return state


def demo_mode():
    """Demo mode with preset configuration"""
    print("\n" + "="*80)
    print("PaperTrack-Agent - Demo Mode")
    print("="*80 + "\n")

    # Preset configuration
    research_fields = ["Multi-Agent Systems"]
    time_range = "last_month"
    max_papers = 5

    print(f"Research Fields: {research_fields}")
    print(f"Time Range: {time_range}")
    print(f"Max Papers per Field: {max_papers}\n")

    # Run full pipeline
    state = run_full_pipeline(research_fields, time_range, max_papers)

    return state


def quick_mode():
    """Quick mode - only Phase 1 (Discovery)"""
    print("\n" + "="*80)
    print("PaperTrack-Agent - Quick Mode (Phase 1 Only)")
    print("="*80 + "\n")

    research_fields = ["Multi-Agent Systems"]
    time_range = "last_7_days"
    max_papers = 3

    state = run_full_pipeline(research_fields, time_range, max_papers, phases=[1])

    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PaperTrack-Agent - Multi-Agent Paper Research Assistant")
    parser.add_argument(
        "--mode",
        type=str,
        choices=["interactive", "demo", "quick"],
        default="demo",
        help="Run mode (default: demo)",
    )
    parser.add_argument(
        "--fields",
        type=str,
        nargs="+",
        help="Research fields to track",
    )
    parser.add_argument(
        "--time-range",
        type=str,
        default="last_7_days",
        choices=["last_7_days", "last_month", "last_3_months"],
        help="Time range for paper search",
    )
    parser.add_argument(
        "--max-papers",
        type=int,
        default=10,
        help="Maximum papers per field",
    )
    parser.add_argument(
        "--phases",
        type=int,
        nargs="+",
        default=[1, 2, 3, 4, 5],
        help="Phases to run (1-5)",
    )

    args = parser.parse_args()

    if args.fields:
        # Direct CLI execution
        run_full_pipeline(args.fields, args.time_range, args.max_papers, args.phases)
    elif args.mode == "interactive":
        interactive_mode()
    elif args.mode == "quick":
        quick_mode()
    else:
        demo_mode()
