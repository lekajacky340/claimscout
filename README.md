# ClaimScout

**Free-compute claim scout — Merry Shipmas 2026 entry (Fetch.ai "Get your agent hired" + Nebius "Run it on open models" power-up).**

Ask ClaimScout in an ASI:One chat, e.g. *"any new free VPS today?"* or *"今天有没有免费 AI 额度"*, and it:

1. searches the web (keyless, no API key needed),
2. fetches the offer pages,
3. verifies each offer against the page's own words — free? card required? trial only? — and
4. replies with sourced results and claim steps, all inside the conversation.

No payment. No card. No API keys. Anything it cannot verify is reported as unverified, never guessed.

## How it works

- **Agent Chat Protocol (ACP)** — built on the [uAgents](https://uagents.fetch.ai/) framework following the official ASI:One guide (`uagents_core.contrib.protocols.chat`, `chat_protocol_spec`). The agent acknowledges every `ChatMessage`, runs the scout pipeline, and replies with `TextContent` + `EndSessionContent`.
- **Scout pipeline** (`claimscout/scout.py`) — intent parsing (VPS / AI credits / region, English + Chinese) → keyless DuckDuckGo HTML search (`claimscout/search.py`) → page fetch → rule-based verification (`claimscout/verify.py`) → sourced reply.
- **Verification rules** — an offer counts as *verified free, no card* only when the offer page itself says so. Card/payment demands, paid pricing, or missing evidence are reported as-is.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # then edit CLAIM_SCOUT_SEED (see below)
python -m claimscout.agent
```

The agent listens on `http://127.0.0.1:8001` by default and prints its Agentverse inspector URL on startup.

> **Seed phrase = agent identity.** The same seed always yields the same agent address. Use a fresh, long random seed for production and keep it out of git (`.env` is gitignored). Changing the seed later breaks Agentverse registration — generate the production seed once, store it in password custody, and reuse it.

## Test it

```bash
# Unit smoke tests (stubbed search/fetch, no network needed)
python -m unittest discover -s tests -v

# Live ACP test: boots the real agent, sends one ChatMessage from a
# throwaway client agent over localhost, checks the reply carries
# sources (or an honest no-results message). Takes ~1-3 minutes.
python tests/live_chat_test.py
python tests/live_chat_test.py --query "今天有没有免费 AI 额度"
```

## Agentverse registration (Dec 15–17)

See [`docs/agentverse-registration.md`](docs/agentverse-registration.md) for the full precondition checklist, and `register_agent.py` for the registration script (official `uagents_core` helper). Registration needs: an Agentverse account + API key, the agent seed phrase, and a public HTTPS endpoint routing to the running agent.

## Known limitations (verified 2026-12-14)

- **Keyless search is flaky from datacenter egress IPs.** DuckDuckGo
  returns its "anomaly" bot page, Brave 429s + captcha, Mojeek/Ecosia/
  Qwant 403, Yahoo unreachable, SearXNG bot-checks, Jina Search needs an
  API key. Bing HTML is the only working keyless backend here, and it
  intermittently answers "free ..." queries with off-topic games results
  (same query, good results one minute, games the next — likely a soft
  rate-limit state). The agent filters off-topic hits and retries once
  with an alternate phrasing; if nothing relevant remains it says so
  honestly instead of presenting junk. A more reliable search backend
  (residential egress, or a free-tier search API key) is Dec 15–17 work.
- **Almanac/Agentverse are unreachable from this sandbox** (egress MITM
  proxy breaks TLS to agentverse.ai), so local testing uses
  `RulesBasedResolver` peer maps instead of Almanac resolution. This does
  not affect the agent code path used in production.
- The dev seed in local `.env` is throwaway. A fresh production seed must
  be generated and stored in password custody before Agentverse
  registration — the seed IS the agent identity.

## Project status

- **Dec 14 (Day 1):** concept locked, repo scaffolded, ACP agent + scout pipeline + smoke tests done and passing locally. Agentverse registration and ASI:One end-to-end testing are Dec 15–17 work.
- **Deadline:** submit via the ASI:One submission agent + demo video by Dec 18; hard deadline Dec 19 23:59 PT (Dec 20 15:59 CST).

## License

MIT — see `LICENSE` (to be added with the public repo).
