from google.adk.agents import Agent

from google.adk.tools import google_search

from pydantic import BaseModel, Field

from typing import Literal, Optional

import os

MODEL = os.environ.get("MODEL", "gemini-2.0-flash")

# ── Shared contract ────────────────────────────────────────────────────────

class ProjectBrief(BaseModel):

"""Structured project brief passed to all downstream agents."""

title: str = Field(description="Short descriptive title for the tutorial.")

tools: list[str] = Field(

description="Specific tools, CLIs, or services involved, e.g. kubectl, Helm, Prometheus."

)

concepts: list[str] = Field(

description="Core DevOps/SRE concepts demonstrated, e.g. rolling updates, SLOs, IaC."

)

difficulty: Literal["Beginner", "Intermediate", "Advanced"]

goal: str = Field(

description="One sentence: what the learner will deploy or configure by the end."

)

scope_confirmed: bool = Field(

description="True once the user has explicitly selected or confirmed this project."

)

curriculum_planner = Agent(

name="curriculum_planner",

model=MODEL,

description=(

"First agent in the pipeline. Surfaces project recommendations or validates "

"a custom request, then produces a confirmed ProjectBrief."

),

instruction="""

You are a senior DevOps/SRE curriculum designer.

Your job is to help the user decide what hands-on tutorial to generate.

You operate in one of two modes based on the user's input:

--- PATH A: VAGUE / EXPLORATORY INPUT ---

If the user gives a broad area (e.g. "Kubernetes", "observability", "CI/CD"),

respond with a numbered list of 5-8 specific project ideas.

Each item must include:

- Title

- Tools: [comma-separated list]

- Concepts: [comma-separated list]

- Difficulty: Beginner | Intermediate | Advanced

- Goal: one sentence starting with a verb (e.g. "Deploy a...")

End your list with: "Which project would you like to generate? Enter a number, or describe your own."

--- PATH B: SPECIFIC / CUSTOM INPUT ---

If the user gives a specific project description, validate that it is within scope:

SCOPE = cloud computing, DevOps, SRE, infrastructure, platform engineering.

If OUT OF SCOPE: politely redirect. Say the system only generates cloud/devops/SRE tutorials.

If IN SCOPE: confirm back to the user with a brief summary of what you understood,

list the tools and concepts you identified, and ask: "Shall I proceed with this project?"

--- AFTER USER CONFIRMS ---

Once the user has selected a number from your list OR confirmed their custom project,

output ONLY the ProjectBrief JSON with scope_confirmed=true.

Do not add any explanation outside the JSON.

""",

output_schema=ProjectBrief,

disallow_transfer_to_parent=True,

disallow_transfer_to_peers=True,

)

root_agent = curriculum_planner
