"""
Multi-agent LangGraph pipeline.
Phase 1: Stubs with structure. Full LLM logic added in Phase 3.
"""
from __future__ import annotations
import asyncio
from typing import Dict, List, Any, TypedDict
from langgraph.graph import StateGraph, END

from app.core.models import CodeChunk
from app.core.logging import get_logger
from app.db import models as db_models

logger = get_logger(__name__)


class AnalysisState(TypedDict):
    comparison_id: str
    repos: List[Any]
    chunks_by_repo: Dict[str, List[CodeChunk]]
    architecture_findings: Dict[str, Any]
    semantics_findings: Dict[str, Any]
    quality_findings: Dict[str, Any]
    dependency_findings: Dict[str, Any]
    synthesis_result: Dict[str, Any]
    errors: List[str]


async def _run_architecture_agent(state: AnalysisState) -> AnalysisState:
    from app.agents.architecture_agent import ArchitectureAgent
    agent = ArchitectureAgent()
    for repo in state["repos"]:
        chunks = state["chunks_by_repo"].get(repo.id, [])
        result = await agent.run(chunks, repo)
        state["architecture_findings"][repo.id] = result
    return state


async def _run_semantics_agent(state: AnalysisState) -> AnalysisState:
    from app.agents.semantics_agent import SemanticsAgent
    agent = SemanticsAgent()
    for repo in state["repos"]:
        chunks = state["chunks_by_repo"].get(repo.id, [])
        result = await agent.run(chunks, repo)
        state["semantics_findings"][repo.id] = result
    return state


async def _run_quality_agent(state: AnalysisState) -> AnalysisState:
    from app.agents.quality_agent import QualityAgent
    agent = QualityAgent()
    for repo in state["repos"]:
        chunks = state["chunks_by_repo"].get(repo.id, [])
        result = await agent.run(chunks, repo)
        state["quality_findings"][repo.id] = result
    return state


async def _run_dependency_agent(state: AnalysisState) -> AnalysisState:
    from app.agents.dependency_agent import DependencyAgent
    agent = DependencyAgent()
    for repo in state["repos"]:
        chunks = state["chunks_by_repo"].get(repo.id, [])
        result = await agent.run(chunks, repo)
        state["dependency_findings"][repo.id] = result
    return state


async def _run_synthesis_agent(state: AnalysisState) -> AnalysisState:
    from app.agents.synthesis_agent import SynthesisAgent
    agent = SynthesisAgent()
    result = await agent.run(state)
    state["synthesis_result"] = result
    return state


def build_analysis_graph():
    graph = StateGraph(AnalysisState)

    graph.add_node("architecture_agent", _run_architecture_agent)
    graph.add_node("semantics_agent", _run_semantics_agent)
    graph.add_node("quality_agent", _run_quality_agent)
    graph.add_node("dependency_agent", _run_dependency_agent)
    graph.add_node("synthesis_agent", _run_synthesis_agent)

    graph.set_entry_point("architecture_agent")

    # Parallel: all four agents → synthesis
    # LangGraph runs nodes sequentially by default; for true parallelism we use asyncio.gather
    graph.add_edge("architecture_agent", "semantics_agent")
    graph.add_edge("semantics_agent", "quality_agent")
    graph.add_edge("quality_agent", "dependency_agent")
    graph.add_edge("dependency_agent", "synthesis_agent")
    graph.add_edge("synthesis_agent", END)

    return graph.compile()


async def run_agent_pipeline(
    comparison_id: str,
    repos: List[db_models.Repository],
    chunks_by_repo: Dict[str, List[CodeChunk]],
) -> Dict[str, Any]:
    graph = build_analysis_graph()

    initial_state: AnalysisState = {
        "comparison_id": comparison_id,
        "repos": repos,
        "chunks_by_repo": chunks_by_repo,
        "architecture_findings": {},
        "semantics_findings": {},
        "quality_findings": {},
        "dependency_findings": {},
        "synthesis_result": {},
        "errors": [],
    }

    final_state = await graph.ainvoke(initial_state)
    return final_state["synthesis_result"]
