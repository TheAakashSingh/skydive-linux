"""Local model-backed planning service with mandatory human approval."""
from __future__ import annotations

from typing import Any

from ..ollama import generate
from ..orchestration.planner import build_planning_prompt, parse_plan
from ..tool_registry import ApprovalGate

class AgentService:
    """Converts a request into bounded read-only proposals; never executes tools."""

    def __init__(self, approvals: ApprovalGate, *, model: str = "qwen2.5:3b",
                 ollama_url: str = "http://127.0.0.1:11434", timeout: int = 120):
        self.approvals = approvals
        self.model = model
        self.ollama_url = ollama_url
        self.timeout = timeout

    def plan(self, request: str) -> dict[str, Any]:
        roots = [str(root) for root in self.approvals.registry.workspace_roots]
        if not roots:
            raise PermissionError("Configure at least one allowed workspace before planning")
        prompt = build_planning_prompt(request, roots)
        raw = generate(prompt, model=self.model, base_url=self.ollama_url, timeout=self.timeout)
        plan = parse_plan(raw)
        previews = []
        for step in plan.steps:
            previews.append(self.approvals.propose(step.tool, step.arguments))
        return {
            "summary": plan.summary,
            "approval_required": True,
            "steps": previews,
            "execution": "not_started",
            "notice": "Every proposed step must be reviewed and approved separately. Planning never executes actions.",
        }
