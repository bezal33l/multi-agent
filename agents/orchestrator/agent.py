import os

from google.adk.agents import SequentialAgent, LoopAgent, BaseAgent

from google.adk.agents.remote_a2a_agent import RemoteA2aAgent

from google.adk.agents.invocation_context import InvocationContext

from google.adk.events import Event, EventActions

from typing import AsyncGenerator

from agents.orchestrator.helpers import create_save_output_callback,
create_authenticated_client

# ── Remote agent connections
────────────────────────────────────────────────

# Curriculum Planner (port 8000)

planner_url = os.environ.get(

"CURRICULUM_PLANNER_AGENT_CARD_URL",

"http://localhost:8000/a2a/agent/.well-known/agent-card.json\"

)

curriculum_planner = RemoteA2aAgent(

name="curriculum_planner",

agent_card=planner_url,

description="Surfaces project recommendations or validates a custom
request.",

after_agent_callback=create_save_output_callback("project_brief"),

httpx_client=create_authenticated_client(planner_url)

)

# Researcher (port 8001)

researcher_url = os.environ.get(

"RESEARCHER_AGENT_CARD_URL",

"http://localhost:8001/a2a/agent/.well-known/agent-card.json\"

)

researcher = RemoteA2aAgent(

name="researcher",

agent_card=researcher_url,

description="Gathers technical research grounded in the
ProjectBrief.",

after_agent_callback=create_save_output_callback("research_findings"),

httpx_client=create_authenticated_client(researcher_url)

)

# Judge (port 8002)

judge_url = os.environ.get(

"JUDGE_AGENT_CARD_URL",

"http://localhost:8002/a2a/agent/.well-known/agent-card.json\"

)

judge = RemoteA2aAgent(

name="judge",

agent_card=judge_url,

description="Evaluates research against the ProjectBrief.",

after_agent_callback=create_save_output_callback("judge_feedback"),

httpx_client=create_authenticated_client(judge_url)

)

# Content Builder (port 8003)

content_builder_url = os.environ.get(

"CONTENT_BUILDER_AGENT_CARD_URL",

"http://localhost:8003/a2a/agent/.well-known/agent-card.json\"

)

content_builder = RemoteA2aAgent(

name="content_builder",

agent_card=content_builder_url,

description="Builds the hands-on tutorial lab from research and the
ProjectBrief.",

httpx_client=create_authenticated_client(content_builder_url)

)