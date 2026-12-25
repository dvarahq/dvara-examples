# gateway.yaml samples

Five configurations for the open-source gateway, and one start-up file for Flightdeck.

| File | Read by | What it shows |
|---|---|---|
| **`gateway.openai.yaml`** | Gateway | One OpenAI provider and one API key. The smallest useful file. |
| **`gateway.anthropic.yaml`** | Gateway | One Anthropic provider. |
| **`gateway.ollama.yaml`** | Gateway | Local Ollama models. |
| **`gateway.multi-provider.yaml`** | Gateway | OpenAI and Anthropic with routes, and a key for each of two workspaces. |
| **`gateway.full.yaml`** | Gateway | All six providers, a weighted route with a fallback, two keys and rate limits. |
| **`gateway.bootstrap.yaml`** | Flightdeck | Makes workspaces and API keys on Flightdeck's first start. |

## Run a gateway sample

```bash
# 1. Make a key. Keep the gw_... line for your calls; the sha256:... line goes in DVARA_KEY_HASH.
docker run --rm ghcr.io/dvarahq/dvara-ai-gateway:1.45.1 --generate-key --name dev-key --workspace default

# 2. Start the gateway with the sample.
export DVARA_KEY_HASH="sha256:<from step 1>"
export OPENAI_API_KEY="sk-..."
docker run --rm -p 8080:8080 \
  -v "$PWD/gateway.openai.yaml:/app/gateway.yaml:ro" \
  -e DVARA_KEY_HASH -e OPENAI_API_KEY \
  ghcr.io/dvarahq/dvara-ai-gateway:1.45.1
```

`gateway.multi-provider.yaml` and `gateway.full.yaml` have two keys, so make two and set `PROD_KEY_HASH`
and `DEV_KEY_HASH`. This command keeps no audit log. For one that does, use
[`../docker-compose/multi-provider/`](../docker-compose/multi-provider).

## Use the Flightdeck file

Flightdeck needs a licence. Mount the file into the `dvara-flightdeck` service of a stack such as
[`../docker-compose/quick-start/`](../docker-compose/quick-start), and set:

```yaml
    environment:
      DVARA_BOOTSTRAP_FILE: /bootstrap.yaml
      ACME_API_KEY: ${ACME_API_KEY}     # a gw_... key you chose
    volumes:
      - ./gateway.bootstrap.yaml:/bootstrap.yaml:ro
```

A key with `generate: true` is printed once in Flightdeck's log. Copy it then: only its fingerprint is
kept. Models and routes are not set here. Add them on the cluster's page in Flightdeck.

## Notes

- `${VAR}` and `${VAR:-default}` are filled in from the environment.
- `api_keys[].key_hash` is the only way to give the gateway a key. It refuses to start on `key:` or
  `generate:`, which older samples used. Those two still work in the Flightdeck file.
- `routes[].model` is a pattern matched against the call's `model`, such as `gpt*`.
- `routes[].strategy` is `model-prefix`, `round-robin` or `weighted`. `weighted` needs a `weight` on each
  provider.
- `rate_limits` are optional, and count over one minute.

## Related

- [Configuration docs](https://dvarahq.com/docs/configuration): every setting.
- [`../docker-compose/`](../docker-compose/): stacks that use these files.
