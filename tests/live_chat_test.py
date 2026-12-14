"""Live ACP smoke test: boot the ClaimScout agent, send it one ChatMessage
from a throwaway client agent over localhost, and check the reply carries
sourced verification text.

Usage:
    python tests/live_chat_test.py [--query "text"] [--timeout 150]

Exit code 0 = agent started, answered, and the reply mentions at least one
source URL or an honest no-results message. Anything else is a failure.
The agent under test runs with a throwaway dev seed; nothing is registered.
"""

import argparse
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VENV_PY = os.path.join(ROOT, ".venv", "bin", "python")
SEED = "live-test-seed-claimscout-do-not-reuse"

CLIENT_CODE = r'''
import os, sys, time
from datetime import datetime
from uuid import uuid4
from uagents import Agent, Context
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, TextContent,
)
from uagents_core.identity import Identity
from uagents.resolver import RulesBasedResolver

TARGET = Identity.from_seed(os.environ["TARGET_SEED"], 0).address
QUERY = os.environ["TEST_QUERY"]
OUT = os.environ["OUT_FILE"]

# Local-only delivery: bypass the Almanac (unreachable from this
# sandbox) by mapping the target address straight to its local endpoint.
client = Agent(name="smoke-client", seed="smoke-client-seed-x",
               port=8002, endpoint=["http://127.0.0.1:8002/submit"],
               resolve=RulesBasedResolver(
                   {TARGET: "http://127.0.0.1:8001/submit"}))
got = {"reply": None, "done": False}

@client.on_event("startup")
async def start(ctx: Context):
    await ctx.send(TARGET, ChatMessage(
        timestamp=datetime.now(), msg_id=uuid4(),
        content=[TextContent(type="text", text=QUERY)],
    ))

@client.on_message(ChatMessage)
async def on_reply(ctx: Context, sender: str, msg: ChatMessage):
    text = "".join(
        item.text for item in msg.content if isinstance(item, TextContent)
    )
    with open(OUT, "w") as f:
        f.write(text)
    got["done"] = True
    os._exit(0)

@client.on_message(ChatAcknowledgement)
async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass

client.run()
'''


def wait_for_port(port: int, timeout: int = 60) -> bool:
    """TCP connect check: the uAgents server has no route on '/', so an
    HTTP GET would 404 — a plain socket connect is the right probe."""
    import socket

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                return True
        except OSError:
            time.sleep(1)
    return False


def test_env() -> dict:
    """Env for the test processes.

    The sandbox no_proxy contains bracketed IPv6 entries ([::1],
    [fd8b:...]) which httpx cannot parse as URL patterns; uAgents'
    startup task (_resolve_events_enabled) then raises and the agent's
    on_startup handlers never run. Sanitise no_proxy to plain hosts.
    The egress http(s)_proxy vars are kept so the scout's live web
    search still works.
    """
    env = dict(os.environ)
    env["no_proxy"] = "localhost,127.0.0.1"
    env["NO_PROXY"] = "localhost,127.0.0.1"
    return env


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", default="any new free VPS today?")
    ap.add_argument("--timeout", type=int, default=150)
    args = ap.parse_args()

    env = test_env()
    env["CLAIM_SCOUT_SEED"] = SEED
    env["CLAIM_SCOUT_PORT"] = "8001"
    env["CLAIM_SCOUT_ENDPOINT"] = "http://127.0.0.1:8001/submit"
    # Let the server reply to the test client directly (local peer map);
    # without this the server would try the Almanac, unreachable here.
    from uagents_core.identity import Identity

    client_address = Identity.from_seed("smoke-client-seed-x", 0).address
    env["CLAIM_SCOUT_PEER_MAP"] = (
        '{"%s": "http://127.0.0.1:8002/submit"}' % client_address
    )

    server = subprocess.Popen(
        [VENV_PY, "-m", "claimscout.agent"],
        cwd=ROOT, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        if not wait_for_port(8001, timeout=60):
            print("FAIL: agent did not start listening on :8001")
            return 1
        print("agent up on :8001")

        out_file = os.path.join(ROOT, ".smoke-reply.txt")
        cenv = dict(env)
        cenv.update({
            "TARGET_SEED": SEED,
            "TEST_QUERY": args.query,
            "OUT_FILE": out_file,
        })
        client = subprocess.Popen(
            [VENV_PY, "-c", CLIENT_CODE],
            cwd=ROOT, env=cenv,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True,
        )
        deadline = time.time() + args.timeout
        reply = None
        while time.time() < deadline:
            if os.path.exists(out_file):
                with open(out_file) as f:
                    reply = f.read()
                break
            if client.poll() is not None and not os.path.exists(out_file):
                break
            time.sleep(2)
        client.terminate()
        if not reply:
            print("FAIL: no ChatMessage reply received within timeout")
            return 1
        print("---- reply ----")
        print(reply)
        print("---------------")
        has_url = bool(re.search(r"https?://\S+", reply))
        honest_empty = ("No verifiable results" in reply
                        or "没搜到可核实的结果" in reply)
        if has_url or honest_empty:
            print("PASS: reply carries sources or an honest no-results message")
            return 0
        print("FAIL: reply has neither sources nor an honest no-results note")
        return 1
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        if server.stdout:
            tail = server.stdout.read()[-3000:]
            print("---- agent log (tail) ----")
            print(tail)


if __name__ == "__main__":
    sys.exit(main())
