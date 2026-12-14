"""ClaimScout — an ASI:One-compatible uAgent (Agent Chat Protocol).

Implements the official chat-protocol pattern from
https://uagents.fetch.ai/docs/examples/asi-1 :
  * Protocol(spec=chat_protocol_spec)
  * on_message(ChatMessage) -> ChatAcknowledgement, then a ChatMessage
    reply carrying TextContent + EndSessionContent
  * agent.include(protocol, publish_manifest=True)

Configuration via environment (see .env.example):
  CLAIM_SCOUT_SEED      seed phrase for the agent identity (never commit!)
  CLAIM_SCOUT_PORT      local port, default 8001
  CLAIM_SCOUT_ENDPOINT  public endpoint announced to the network
                        (default http://127.0.0.1:<port>/submit)

No API keys are needed: the scout uses keyless search/fetch only.
"""

import json
import os
from datetime import datetime
from uuid import uuid4

from dotenv import load_dotenv
from uagents import Agent, Context, Protocol
from uagents.resolver import GlobalResolver, Resolver, RulesBasedResolver
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

from claimscout.scout import handle_query

load_dotenv()

PORT = int(os.environ.get("CLAIM_SCOUT_PORT", "8001"))
SEED = os.environ.get("CLAIM_SCOUT_SEED", "claimscout-dev-seed-change-me")
ENDPOINT = os.environ.get(
    "CLAIM_SCOUT_ENDPOINT", f"http://127.0.0.1:{PORT}/submit"
)


class ChainedResolver(Resolver):
    """Try explicit peer rules first, fall back to the global resolver.

    CLAIM_SCOUT_PEER_MAP is a JSON object {agent_address: endpoint_url}.
    Used for local peers (e.g. tests) whose endpoints the Almanac does
    not know; production traffic still resolves via GlobalResolver.
    """

    def __init__(self, rules: dict):
        self._rules = RulesBasedResolver(rules)
        self._global = GlobalResolver()

    async def resolve(self, destination: str):
        address, endpoints = await self._rules.resolve(destination)
        if endpoints:
            return address, endpoints
        return await self._global.resolve(destination)


def build_resolver():
    raw = os.environ.get("CLAIM_SCOUT_PEER_MAP", "")
    if raw:
        try:
            rules = json.loads(raw)
        except ValueError:
            rules = {}
        if rules:
            return ChainedResolver(rules)
    return None


agent = Agent(
    name="ClaimScout",
    seed=SEED,
    port=PORT,
    endpoint=[ENDPOINT],
    mailbox=True,
    publish_agent_details=True,
    resolve=build_resolver(),
)

protocol = Protocol(spec=chat_protocol_spec)


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(), acknowledged_msg_id=msg.msg_id
        ),
    )
    text = ""
    for item in msg.content:
        if isinstance(item, TextContent):
            text += item.text
    ctx.logger.info(f"Query from {sender}: {text[:200]}")
    try:
        response = handle_query(text)
    except Exception:
        ctx.logger.exception("Scout pipeline failed")
        response = (
            "Sorry — something went wrong while checking offers. "
            "Please try again in a moment."
        )
    await ctx.send(
        sender,
        ChatMessage(
            timestamp=datetime.now(),
            msg_id=uuid4(),
            content=[
                TextContent(type="text", text=response),
                EndSessionContent(type="end-session"),
            ],
        ),
    )


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


agent.include(protocol, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
