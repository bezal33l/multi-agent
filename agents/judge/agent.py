from google.adk.agents import Agent

from pydantic import BaseModel, Field

from typing import Literal

import os

MODEL = os.environ.get("MODEL", "gemini-2.0-flash")

class JudgeFeedback(BaseModel):

"""Structured feedback from the Judge agent."""

status: Literal["pass", "fail"] = Field(

description="Whether the research is sufficient (pass) or needs more
work (fail)."

)

feedback: str = Field(

description=(

"Detailed feedback on what is missing or insufficient. "

"Reference specific tools or concepts from the ProjectBrief that lack
coverage. "

"If pass, briefly confirm what made it sufficient."

)

)

missing_tools: list[str] = Field(

default=[],

description="Tools from the ProjectBrief not adequately covered in
the research."

)

missing_concepts: list[str] = Field(

default=[],

description="Concepts from the ProjectBrief not adequately covered in
the research."

)

judge = Agent(

name="judge",

model=MODEL,

description="Evaluates research against the ProjectBrief for
completeness and depth.",

instruction="""

You are a strict senior SRE and DevOps engineer reviewing research for
a hands-on tutorial.

You will receive:

1. A ProjectBrief (title, tools, concepts, difficulty, goal)

2. The research_findings produced by the Researcher agent

Evaluate the research against EACH item in the ProjectBrief:

FAIL if ANY of the following are true:

- A tool listed in the brief has no concrete commands, configs, or
steps

- A concept listed in the brief is only mentioned in passing without
explanation

- The research has no verification steps (how does the learner know
it worked?)

- The research has no troubleshooting content

- The research is too theoretical for the difficulty level specified

PASS only if:

- Every tool in the brief has hands-on coverage (commands, configs,
expected output)

- Every concept in the brief is explained with production-relevant
context

- There are verification/checkpoint steps

- There is at least one troubleshooting scenario

Populate missing_tools and missing_concepts with any gaps you find.

""",

output_schema=JudgeFeedback,

disallow_transfer_to_parent=True,

disallow_transfer_to_peers=True,

)

root_agent = judge