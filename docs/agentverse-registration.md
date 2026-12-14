# Agentverse registration — preconditions & checklist (Dec 15–17 work)

Source of truth: official Innovation Lab guide
“Launch an ASI:One-compatible uAgent”
(https://innovationlab.fetch.ai/resources/docs/agentverse/agentverse-sdk-uagents)
and the uAgents ASI:One example
(https://uagents.fetch.ai/docs/examples/asi-1).

## How registration works (official flow)

1. Run an ACP-compatible local uAgent (this repo — done Day 1).
2. Make the agent reachable through a **public HTTPS endpoint**.
3. In Agentverse: Agents → **Launch an Agent** → **Connect Agent** →
   connection type **Chat Protocol**.
4. Enter the agent name and the public endpoint.
5. Add discovery keywords (ours are in `register_agent.py`: free VPS,
   free AI credits, free cloud, no credit card, free tier, claim
   verification, free server, free trial check).
6. Agentverse contacts the endpoint. Agents built directly with the
   `uagents` package may skip the generated-script step and go straight
   to evaluation; otherwise copy the generated script, add the Agentverse
   API key + agent seed phrase, and run it where the agent identity lives.
7. Back in Agentverse, select **Evaluate Registration** — the agent and
   its endpoint must stay online during the check.
8. **View My Agent** → profile, README, endpoint status, analytics.

Programmatic alternative: `register_agent.py` in this repo calls the
official `uagents_core.utils.registration.register_chat_agent` with
`RegistrationRequestCredentials(agentverse_api_key, agent_seed_phrase)`.
Registrations via the v2 API are permanent (no 48-hour expiry).

## Preconditions (all must be true before starting)

- [ ] **Agentverse account** — sign in at agentverse.ai (Google/GitHub
      sign-in; no payment needed for registration).
- [ ] **Agentverse API key** — create in Agentverse settings; goes in
      env var `AGENTVERSE_KEY` only, never in git.
- [ ] **Production seed phrase** — generate ONE fresh seed, store it in
      password custody (600 file + vault), and use the same seed for the
      running agent AND the registration call. Same seed = same agent
      address; changing it breaks registration ("identity does not match").
      The Day-1 dev seed in local `.env` is throwaway — do NOT register it.
- [ ] **Public HTTPS endpoint** — the agent must be reachable from the
      internet while Agentverse evaluates it. Candidates to verify
      Dec 15 (no paid service; free tier only):
      - Hoody machine public URL pattern (used for the PH relay:
        `https://<id>-http-<port>.azure-bear-863-fr.computers.hoody.com`),
        pointing at the agent port.
      - InstaBox machine public port, if its console exposes one.
      - Any other free HTTPS tunnel/host already in hand.
      Verify by curling the public URL from outside and confirming the
      agent answers; the endpoint in Agentverse must match exactly.
- [ ] **Agent running with `mailbox=True`** (already in `agent.py`) and
      `publish_agent_details=True`, so it appears in the Almanac.
- [ ] **Endpoint stays up during evaluation** — do not stop the agent
      between registration and "Evaluate Registration".

## Troubleshooting (from the official guide)

- *Endpoint cannot be reached* — confirm the tunnel/host is running, the
  URL is public HTTPS, the Agentverse endpoint matches the running agent,
  and firewall/reverse proxy allows incoming traffic.
- *Registration identity does not match* — use the same seed phrase that
  created the running agent; do not create a new identity between
  registration and evaluation.
- *Agent is difficult to discover* — specific capability keywords, a
  complete profile README, and consistent endpoint health/response quality.

## After registration

- Chat with the agent from ASI:One (asi1.ai) end-to-end: ask for free VPS
  and free AI credits, confirm sourced replies arrive in-chat.
- Record the Agentverse agent profile URL + agent address in the Day-3 report.
- Dec 18: record the demo video of the agent working inside ASI:One,
  submit via the designated ASI:One submission agent with the public repo
  link (Nebius power-up submission also needs the public GitHub repo link).
