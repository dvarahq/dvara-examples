# Calling agent

A front desk that does not answer support questions itself. It passes each one to a second agent, the support agent, over
the A2A protocol, and gives you that agent's answer in its own words.

## What runs

```text
you -> agent-run (front desk) -> dvara-gateway -> your model provider
                                               -> support-agent (a second AgentRun)
```

Every call to a model, a tool or another agent goes through the
[open-source DVARA gateway](https://github.com/dvarahq/dvara-ai-gateway). It removes personal data before the model
sees it, refuses prompt injection, and records each call. The agent runs on DVARA AgentRun, from the public image
`ghcr.io/dvarahq/agent-run`. It is free for development, testing and evaluation. Production use
needs a paid subscription from DVARA (sales@dvarahq.com). Its terms are in the image at `/licenses/LICENSE`.

## What you need

- Docker with Docker Compose, and `openssl`. On Windows, use WSL.
- An API key of OpenAI or Anthropic. The model provider charges for what the agent uses.

To try it you need no DVARA licence and no account with us.

## Run it

```bash
./setup.sh               # makes .env with new keys, on your machine
# Open .env: set OPENAI_API_KEY, or ANTHROPIC_API_KEY with AGENT_MODEL=claude-sonnet-5-6
docker compose up -d --wait
```

## Try it

```bash
docker compose run --rm ask "My refund for order 1182 has not arrived. What should I do?"
```

The front desk calls `call_agent`; the support agent runs and answers; the front desk tells you what it said.

## Look at what happened

Each run is kept, with every step it took. Your key is in `.env`:

```bash
. ./.env
curl -H "Authorization: Bearer $CALLER_KEY_ME" "http://127.0.0.1:8080/api/v1/runs?limit=5"
curl -H "Authorization: Bearer $CALLER_KEY_ME" "http://127.0.0.1:8080/api/v1/runs/<run id>/events"
docker compose exec dvara-gateway cat /var/lib/dvara/audit.jsonl    # the gateway's signed record
```

## Change it

| File | What it holds |
|---|---|
| `agents/calling-agent.yaml` | The agent: its instructions, model, tools and limits. After a change, raise its `version`. |
| `agent-run.yaml` | What this runtime serves: the agent, the tools it may use, and who may call it. |
| `gateway.yaml` | The gateway's rules. After a change: `docker compose restart dvara-gateway`. |
| `support-agent/` | The second agent and what its runtime serves. |

AgentRun reads its two files again within seconds. A run that has started finishes on the version it started with.

## Who may call the support agent

The support agent answers only a caller who holds its key, `CALLER_KEY_FRONT_DESK`. The `ask` command sends that key
with your question, in the header `X-Dvara-Delegated-Authorization`. The front desk and the gateway pass it on and never
store it. A call without it is refused, and the gateway records the refusal.

## If something goes wrong

- **`AgentRun serves no agent`:** `docker compose logs agent-run` names the reason.
- **The run fails with a model error:** check the provider key and `AGENT_MODEL` in `.env`, then run
  `docker compose up -d` again.
- **Port 8080 is taken:** set `AGENT_RUN_PORT=8081` in `.env`, and use that port in the commands above.

Stop it with `docker compose down`. Add `-v` to delete its runs and records too.
