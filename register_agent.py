"""Register ClaimScout on Agentverse (Day 2-3 step, NOT run on Day 1).

Prerequisites (see docs/agentverse-registration.md):
  * Agentverse account + API key  -> AGENTVERSE_KEY
  * The agent seed phrase (same seed the running agent uses) -> AGENT_SEED_PHRASE
  * A public HTTPS endpoint routing to the running agent -> CLAIM_SCOUT_ENDPOINT
  * The agent must be RUNNING when this script executes.

Usage:
    export AGENTVERSE_KEY=...
    export AGENT_SEED_PHRASE=...
    export CLAIM_SCOUT_ENDPOINT=https://<public-host>/submit
    python register_agent.py

Uses the official uagents-core registration helper
(uagents_core.utils.registration.register_chat_agent).
"""

import os
import sys

from uagents_core.utils.registration import (
    AgentverseRequestError,
    RegistrationRequestCredentials,
    register_chat_agent,
)

KEYWORDS = [
    "free VPS",
    "free AI credits",
    "free cloud",
    "no credit card",
    "free tier",
    "claim verification",
    "free server",
    "free trial check",
]

README = """ClaimScout — free-compute claim scout.

Ask it for free VPS or free AI credits and it searches the web, fetches
the offer pages, and verifies whether each offer is genuinely free with
no card required, returning sourced results and claim steps — all inside
an ASI:One conversation. No payment, no card, no API keys.
"""


def main() -> int:
    api_key = os.environ.get("AGENTVERSE_KEY", "")
    seed = os.environ.get("AGENT_SEED_PHRASE", "")
    endpoint = os.environ.get("CLAIM_SCOUT_ENDPOINT", "")
    if not api_key or not seed or not endpoint:
        print("Missing AGENTVERSE_KEY, AGENT_SEED_PHRASE or CLAIM_SCOUT_ENDPOINT.")
        return 2
    try:
        register_chat_agent(
            name="ClaimScout",
            endpoint=endpoint,
            active=True,
            credentials=RegistrationRequestCredentials(
                agentverse_api_key=api_key,
                agent_seed_phrase=seed,
            ),
            metadata={
                "readme": README,
                "keywords": KEYWORDS,
            },
        )
    except AgentverseRequestError as err:
        print(f"Registration failed: {err}")
        return 1
    print("Registration request accepted by Agentverse.")
    print("Next: in Agentverse, open the agent and select Evaluate Registration")
    print("while the agent stays online, then confirm it appears in ASI:One.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
