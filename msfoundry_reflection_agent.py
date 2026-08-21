import os
from dataclasses import dataclass

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition
from dotenv import load_dotenv

load_dotenv() 
# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PROJECT_ENDPOINT = os.getenv("AZURE_AI_PROJECT_ENDPOINT", "your_project_endpoint")
MODEL_DEPLOYMENT = os.getenv("MODEL_DEPLOYMENT", "gpt-5-mini")

GENERATOR_AGENT_NAME = "reflection-generator"
CRITIC_AGENT_NAME = "reflection-critic"

MAX_ITERATIONS = 4
APPROVAL_TOKEN = "APPROVED"

GENERATOR_INSTRUCTIONS = """You are a senior corporate communications writer.
You draft customer-facing business content (incident notices, proposals,
policy responses, etc.) based on a task description and a set of
requirements. When you receive feedback on a previous draft, revise the
draft to address every point raised. Return ONLY the work product itself —
no preamble, no meta-commentary about what you changed."""

CRITIC_INSTRUCTIONS = f"""You are Legal & Brand Compliance review for a
corporate communications team. You will be shown a task (with its
requirements) and a draft that attempts to satisfy it. Critique the draft
against EVERY stated requirement — tone, legal exposure, factual/technical
accuracy, completeness, and brand voice.

If the draft fully satisfies all requirements with no significant issues,
respond with exactly the single word: {APPROVAL_TOKEN}

Otherwise, respond with a concise, actionable bullet list of what must
change, citing which requirement each point violates. Do not rewrite the
draft yourself — only critique it."""


# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

def get_project_client() -> AIProjectClient:
    return AIProjectClient(
        endpoint=PROJECT_ENDPOINT,
        credential=DefaultAzureCredential(),
    )


def ensure_agent(project: AIProjectClient, name: str, instructions: str):
    """Create (or version) an agent with the given instructions."""
    return project.agents.create_version(
        agent_name=name,
        definition=PromptAgentDefinition(
            model=MODEL_DEPLOYMENT,
            instructions=instructions,
        ),
    )


@dataclass
class ReflectionResult:
    final_output: str
    iterations: int
    approved: bool
    history: list


# ---------------------------------------------------------------------------
# Reflection loop
# ---------------------------------------------------------------------------

def run_reflection(task: str, max_iterations: int = MAX_ITERATIONS) -> ReflectionResult:
    project = get_project_client()

    # Register both agents in the Foundry project
    ensure_agent(project, GENERATOR_AGENT_NAME, GENERATOR_INSTRUCTIONS)
    ensure_agent(project, CRITIC_AGENT_NAME, CRITIC_INSTRUCTIONS)

    # OpenAI-protocol clients bound to each agent, each with its own conversation
    generator = project.get_openai_client(agent_name=GENERATOR_AGENT_NAME)
    critic = project.get_openai_client(agent_name=CRITIC_AGENT_NAME)

    gen_conversation = generator.conversations.create()
    critic_conversation = critic.conversations.create()

    history = []
    draft = ""
    approved = False

    for i in range(1, max_iterations + 1):
        # --- Generate or revise ---
        if i == 1:
            gen_input = f"Task:\n{task}"
        else:
            gen_input = (
                f"Here is feedback on your previous draft:\n{feedback}\n\n"
                "Please revise the draft to address all of it."
            )

        gen_response = generator.responses.create(
            conversation=gen_conversation.id,
            input=gen_input,
        )
        draft = gen_response.output_text
        history.append({"iteration": i, "role": "generator", "content": draft})

        # --- Critique ---
        critic_input = f"Task:\n{task}\n\nDraft to review:\n{draft}"
        critic_response = critic.responses.create(
            conversation=critic_conversation.id,
            input=critic_input,
        )
        feedback = critic_response.output_text
        history.append({"iteration": i, "role": "critic", "content": feedback})

        print(f"\n=== Iteration {i} ===")
        print(f"[generator]\n{draft}\n")
        print(f"[critic]\n{feedback}\n")

        if feedback.strip().upper().startswith(APPROVAL_TOKEN):
            approved = True
            break

    return ReflectionResult(
        final_output=draft,
        iterations=len(history) // 2,
        approved=approved,
        history=history,
    )


# ---------------------------------------------------------------------------
# Example usage
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    task = """
Draft a customer notification email about a service outage.

Context:
- Our SaaS platform had a 3-hour outage yesterday (2pm-5pm UTC) affecting
  all customers on the Enterprise tier.
- Root cause: a failed database failover during routine maintenance.
- No customer data was lost or exposed.
- Affected customers are entitled to a 5% service credit per our SLA,
  automatically applied to their next invoice.

Requirements the email MUST satisfy:
1. Acknowledge the outage and apologize, without admitting legal liability
   or using language that could be construed as an admission of fault
   in a contract dispute.
2. Clearly state the impact window and that no data was lost or exposed.
3. Explain the SLA credit and that it will be applied automatically
   (customer does not need to request it).
4. Briefly describe what's being done to prevent recurrence, without
   disclosing internal system architecture details.
5. Tone: professional, empathetic, concise. Not overly casual, not
   defensive or legalistic.
6. Include a clear subject line and a closing line inviting the customer
   to reach out to their account manager with questions.
"""

    result = run_reflection(task)

    print("\n" + "=" * 60)
    print(f"Approved: {result.approved} after {result.iterations} iteration(s)")
    print("=" * 60)
    print(result.final_output)