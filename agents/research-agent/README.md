# Research agent

Answers a question by reading web pages. It names the address of every page it used, and says so when a page could not
be read.

## What runs

```text
you -> agent-run -> dvara-gateway -> your model provider
                                  -> web (reads one public page)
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
docker compose run --rm ask "What changed in Java 25? Use https://openjdk.org/projects/jdk/25/"
```

The agent calls `fetch`, then answers and names the page.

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
| `agents/research-agent.yaml` | The agent: its instructions, model, tools and limits. After a change, raise its `version`. |
| `agent-run.yaml` | What this runtime serves: the agent, the tools it may use, and who may call it. |
| `gateway.yaml` | The gateway's rules. After a change: `docker compose restart dvara-gateway`. |
| `tools/web.py` | The `fetch` tool: a small MCP server. It reads public pages only, never your own network. |

AgentRun reads its two files again within seconds. A run that has started finishes on the version it started with.

## Use another web tool

Any MCP server that speaks Streamable HTTP can take the place of `web`. Change its `url` and `tools` in `gateway.yaml`.
A tool is named `<server>:<tool>:1.0.0` in `agent-run.yaml`, in lower case, with `-` for `_`.

## If something goes wrong

- **`AgentRun serves no agent`:** `docker compose logs agent-run` names the reason.
- **The run fails with a model error:** check the provider key and `AGENT_MODEL` in `.env`, then run
  `docker compose up -d` again.
- **Port 8080 is taken:** set `AGENT_RUN_PORT=8081` in `.env`, and use that port in the commands above.

Stop it with `docker compose down`. Add `-v` to delete its runs and records too.
