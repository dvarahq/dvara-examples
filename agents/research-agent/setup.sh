#!/bin/sh
# Writes .env with keys made on this machine. Run it once, then put your model provider's key in .env.
set -eu
cd "$(dirname "$0")"
if [ -e .env ]; then
  echo ".env already exists; nothing changed. Delete it to start again." >&2
  exit 1
fi
random() { openssl rand -hex 32; }
made=$(docker run --rm ghcr.io/dvarahq/dvara-ai-gateway:1.45.1 --generate-key --name agent-run --workspace default 2>/dev/null)
key=$(printf '%s\n' "$made" | grep -oE 'gw_[A-Za-z0-9_-]+' | head -n 1)
hash=$(printf '%s\n' "$made" | grep -oE 'sha256:[0-9a-f]{64}' | head -n 1)
if [ -z "$key" ] || [ -z "$hash" ]; then
  echo "The gateway image did not make a key. Is Docker running?" >&2
  exit 1
fi
umask 077
sed -e "s|^DVARA_GATEWAY_KEY=.*|DVARA_GATEWAY_KEY=$key|" \
    -e "s|^DVARA_KEY_HASH=.*|DVARA_KEY_HASH=$hash|" \
    -e "s|^DVARA_AUDIT_HMAC_SECRET=.*|DVARA_AUDIT_HMAC_SECRET=$(random)|" \
    -e "s|^CALLER_KEY_ME=.*|CALLER_KEY_ME=$(random)|" \
    -e "s|^CALLER_KEY_FRONT_DESK=.*|CALLER_KEY_FRONT_DESK=$(random)|" \
    -e "s|^REPEAT_CHECK_KEY=.*|REPEAT_CHECK_KEY=$(openssl rand -base64 48 | tr -d '\n')|" .env.example > .env
echo "Wrote .env. Now open it and set OPENAI_API_KEY or ANTHROPIC_API_KEY."
