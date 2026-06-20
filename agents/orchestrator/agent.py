import os
from typing import AsyncGenerator

from google.adk.agents import SequentialAgent, LoopAgent, BaseAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions

from agents.orchestrator.helpers import create_save_output_callback, create_authenticated_client


# ── 1. Remote agent connections ───────────────────────────────────────────────
# Each agent runs as an independent Cloud Run service.
# Locally, they run on sequential ports (8000–8003).
# On Cloud Run, the URLs are injected via environment variables.

curriculum_planner = RemoteA2aAgent(
    name="curriculum_planner",
    agent_card=os.environ.get(
        "CURRICULUM_PLANNER_AGENT_CARD_URL",
        "http://localhost:8000/a2a/agent/.well-known/agent-card.json"
    ),
    description=(
        "First agent in the pipeline. Surfaces project recommendations or validates "
        "a custom request, then produces a confirmed ProjectBrief."
    ),
    after_agent_callback=create_save_output_callback("project_brief"),
    httpx_client=create_authenticated_client(
        os.environ.get(
            "CURRICULUM_PLANNER_AGENT_CARD_URL",
            "http://localhost:8000/a2a/agent/.well-known/agent-card.json"
        )
    ),
)

researcher = RemoteA2aAgent(
    name="researcher",
    agent_card=os.environ.get(
        "RESEARCHER_AGENT_CARD_URL",
        "http://localhost:8001/a2a/agent/.well-known/agent-card.json"
    ),
    description="Gathers technical research grounded in the ProjectBrief.",
    after_agent_callback=create_save_output_callback("research_findings"),
    httpx_client=create_authenticated_client(
        os.environ.get(
            "RESEARCHER_AGENT_CARD_URL",
            "http://localhost:8001/a2a/agent/.well-known/agent-card.json"
        )
    ),
)

judge = RemoteA2aAgent(
    name="judge",
    agent_card=os.environ.get(
        "JUDGE_AGENT_CARD_URL",
        "http://localhost:8002/a2a/agent/.well-known/agent-card.json"
    ),
    description="Evaluates research against the ProjectBrief for completeness and depth.",
    after_agent_callback=create_save_output_callback("judge_feedback"),
    httpx_client=create_authenticated_client(
        os.environ.get(
            "JUDGE_AGENT_CARD_URL",
            "http://localhost:8002/a2a/agent/.well-known/agent-card.json"
        )
    ),
)

content_builder = RemoteA2aAgent(
    name="content_builder",
    agent_card=os.environ.get(
        "CONTENT_BUILDER_AGENT_CARD_URL",
        "http://localhost:8003/a2a/agent/.well-known/agent-card.json"
    ),
    description="Builds the hands-on tutorial lab from approved research and the ProjectBrief.",
    httpx_client=create_authenticated_client(
        os.environ.get(
            "CONTENT_BUILDER_AGENT_CARD_URL",
            "http://localhost:8003/a2a/agent/.well-known/agent-card.json"
        )
    ),
)


# ── 2. Escalation checker ─────────────────────────────────────────────────────
# A code-only agent (no LLM). Reads the judge's structured feedback from
# session state and decides whether to break the research loop.

class EscalationChecker(BaseAgent):
    """
    Reads judge_feedback from session state.
    - status == "pass"  → escalates (breaks the LoopAgent)
    - status == "fail"  → logs missing tools/concepts and lets the loop continue
    """

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        feedback = ctx.session.state.get("judge_feedback")
        print(f"[EscalationChecker] Feedback received: {feedback}")

        is_pass = False
        if isinstance(feedback, dict) and feedback.get("status") == "pass":
            is_pass = True
        elif isinstance(feedback, str) and '"status": "pass"' in feedback:
            is_pass = True

        if is_pass:
            print("[EscalationChecker] Research passed. Breaking loop.")
            yield Event(author=self.name, actions=EventActions(escalate=True))
        else:
            # Log gaps so the researcher can target them on the next iteration
            if isinstance(feedback, dict):
                missing_tools = feedback.get("missing_tools", [])
                missing_concepts = feedback.get("missing_concepts", [])
                if missing_tools:
                    print(f"[EscalationChecker] Missing tools: {missing_tools}")
                if missing_concepts:
                    print(f"[EscalationChecker] Missing concepts: {missing_concepts}")
            print("[EscalationChecker] Research needs more work. Continuing loop.")
            yield Event(author=self.name)


escalation_checker = EscalationChecker(name="escalation_checker")


# ── 3. Research loop ──────────────────────────────────────────────────────────
# Cycles: researcher → judge → escalation_checker
# Breaks when the judge passes or max_iterations is reached.

research_loop = LoopAgent(
    name="research_loop",
    description="Iteratively researches and evaluates until the ProjectBrief is fully covered.",
    sub_agents=[researcher, judge, escalation_checker],
    max_iterations=3,
)


# ── 4. Root agent (full pipeline) ─────────────────────────────────────────────
# SequentialAgent runs agents in order and is stateful across turns.
# The curriculum_planner may take 2–3 conversational turns before producing
# a confirmed ProjectBrief. The pipeline waits at that stage before
# advancing to the research_loop, then the content_builder.

root_agent = SequentialAgent(
    name="tutorial_lab_pipeline",
    description=(
        "A pipeline that helps users choose a cloud/devops/SRE project, "
        "researches it thoroughly, and builds a complete hands-on tutorial lab."
    ),
    sub_agents=[curriculum_planner, research_loop, content_builder],
)
