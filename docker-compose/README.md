# Docker Compose Examples

Ready-to-run stacks for DVARA. Each folder stands on its own: `cd` into one, copy `.env.example` to
`.env`, fill it in and run `docker compose up -d`.

There are two kinds:

- **Open source, no licence.** One gateway container that reads a `gateway.yaml` file. No Flightdeck
  and no database. Start here to try DVARA.
- **With Flightdeck, licence needed.** The gateway, the Flightdeck console and PostgreSQL. You need a
  trial or production licence from DVARA: [talk to us](https://dvarahq.com/pricing).

## Variants

| Directory | Licence | Services | When to use |
|---|---|---|---|
| [`multi-provider/`](multi-provider) | No | gateway | OpenAI and Anthropic behind one address. Uncomment a line to add Gemini, Mistral, Cohere, Groq or Azure. |
| [`ollama/`](ollama) | No | gateway + ollama | Local models, no provider key and no outside calls. |
| [`quick-start/`](quick-start) | Yes | postgres + Flightdeck + gateway | The full product, with OpenAI. |
| [`mcp-quickstart/`](mcp-quickstart) | Yes | postgres + Flightdeck + gateway + a JBang MCP server | Governed MCP tool calls: allowed, PII-redacted and policy-denied. No provider key. |
| [`with-email/`](with-email) | Yes | postgres + Flightdeck + gateway | `quick-start/` plus email (`log`, `resend` or `smtp`), with its retries and delivery log. |

## Run an open-source stack

The steps are the same for `multi-provider/` and `ollama/`:

```bash
cd multi-provider
cp .env.example .env

# 1. Make a gateway API key. Keep the gw_... key: it is shown once.
docker run --rm ghcr.io/dvarahq/dvara-ai-gateway:1.47.0 --generate-key --name dev --workspace default

# 2. Edit .env: put the sha256:... line in DVARA_KEY_HASH, the output of
#    `openssl rand -base64 32` in DVARA_AUDIT_HMAC_SECRET, and your provider keys.

# 3. Start it.
docker compose up -d --wait
```

Then call it with the key from step 1:

```bash
export DVARA_API_KEY="gw_<your-key>"

curl http://localhost:8080/v1/chat/completions \
  -H "Authorization: Bearer $DVARA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4o", "messages": [{"role": "user", "content": "Say hello."}]}'
```

For `ollama/`, pull a model first, and put `ollama/` in front of its name in the call:

```bash
docker compose exec ollama ollama pull llama3.2     # then call "model": "ollama/llama3.2"
```

`gateway.yaml` in each folder holds the workspace, the key's fingerprint and two rules: personal data is
removed before the model sees it, and prompt-injection attempts are refused. More samples are in
[`../gateway-yaml/`](../gateway-yaml).

Read the signed audit log with:

```bash
docker compose exec dvara-gateway cat /var/lib/dvara/audit.jsonl
```

## Run a stack with Flightdeck

```bash
cd quick-start
cp .env.example .env
# Edit .env: DVARA_LICENSE_KEY, DVARA_ENROLMENT_SECRET, the other secrets and OPENAI_API_KEY.
docker compose up -d
docker compose ps
```

- Gateway: http://localhost:8080/actuator/health
- Flightdeck: http://localhost:8090 (the first visit opens `/setup`, to create the owner account)

**The licence.** Without one, Flightdeck opens only its Licence page and the gateway answers every call
with `402 license_required`. Set `DVARA_LICENSE_KEY` in `.env` before the first start, or paste the
licence in Flightdeck under **Settings → Licence**. It takes effect without a restart.

**Before the first call**, in Flightdeck:

1. Create a workspace on the **Workspaces** tab.
2. Open **Environments** and give the `main` environment to that workspace. `main` is the gateway's
   cluster (`DVARA_CLUSTER_NAME`). Until then the gateway accepts none of that workspace's keys.
3. In the workspace, create an API key.
4. Add the models you will call. A gateway serves only the models its cluster lists. Release the model on
   the provider's **Models** page, then add it to the **Models** table of the `main` cluster. See
   [Choose the models a cluster serves](https://dvarahq.com/docs/flight-deck/clusters-and-environments#choose-the-models-a-cluster-serves).

A change saved in Flightdeck reaches the gateway in about 10 seconds.

| If you see | Then |
|---|---|
| `402 license_required` | No licence is stored. Add it on the Licence page. |
| `404` with `model_not_on_cluster` | Do step 4 for that model. |
| `cluster_required` or `cluster_unknown` in the gateway's log | `DVARA_CLUSTER_NAME` is missing, or differs between the two services. |

Flightdeck is the only service that connects to PostgreSQL, so it starts first. The gateway enrols with
it using `DVARA_ENROLMENT_SECRET`, gets its configuration and licence from it, and sends its audit and
usage records back.

## Requirements

- Docker with Compose v2
- `multi-provider/`, `quick-start/` and `with-email/`: at least one provider API key
- `quick-start/`, `mcp-quickstart/` and `with-email/`: a DVARA licence

## Stopping

```bash
docker compose down        # stop, keep data
docker compose down -v     # stop and delete the volumes: database, audit log and models
```

## Images

The images are public on GitHub Container Registry. You can pull them with no account and no
`docker login`.

| Image | Used by | Licence |
|---|---|---|
| `ghcr.io/dvarahq/dvara-ai-gateway:1.47.0` | `multi-provider/`, `ollama/` | None. Open source. |
| `ghcr.io/dvarahq/dvara-ai-gateway-ent:1.46.0` | `quick-start/`, `mcp-quickstart/`, `with-email/` | Needed |
| `ghcr.io/dvarahq/dvara-flightdeck:1.46.0` | `quick-start/`, `mcp-quickstart/`, `with-email/` | Needed |

`dvara-ai-gateway-ent` used to be called `dvara-gateway`. If a file of yours still names the old image,
change it: the old name is being removed.

### Platform

The images are multi-architecture (`linux/amd64` and `linux/arm64`) since 1.14.0, and these compose files name no platform. Docker pulls the image for your host: an Apple Silicon Mac or an ARM cloud instance (Graviton, Ampere) runs the arm64 image natively.

To force the amd64 image on an arm64 host, set `DOCKER_DEFAULT_PLATFORM=linux/amd64` before `docker compose up`. It then runs under emulation, and the first start is slower.

Tags: `latest` (current release) or a version tag (e.g. `1.46.0`).

## Documentation

Full product docs at [dvarahq.com/docs](https://dvarahq.com/docs).
