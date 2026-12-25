#!/usr/bin/env bash
# DVARA MCP quickstart: one command from nothing to a governed MCP tool call.
#
#   ./start.sh      writes .env, starts the demo MCP server, the stack, and seeds it
#   ./demo.sh       sends four tool calls through the gateway and shows what happened
#   ./stop.sh       stops everything (add --reset to delete the data too)
#
# Needs Docker with Compose v2, JBang (https://www.jbang.dev), curl and a DVARA licence:
#   export DVARA_LICENSE_KEY='DVARA-...'   # for the first run; start.sh keeps it in .env
set -euo pipefail
cd "$(dirname "$0")"

FLIGHTDECK=http://localhost:8090
GATEWAY=http://localhost:8080
MCP_PORT=8060
# The MCP server's id in seed-config.json; the catalog sync addresses it by this.
MCP_SERVER_ID=6d0f3a52-9a1e-4c4e-9a37-3f5c2d1b7a01
STATE=.quickstart
mkdir -p "$STATE"

say()  { printf '\033[1;36m▸ %s\033[0m\n' "$*"; }
fail() { printf '\033[1;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

for cmd in docker jbang curl openssl; do
  command -v "$cmd" >/dev/null || fail "$cmd is not installed. See README.md for prerequisites."
done
docker compose version >/dev/null 2>&1 || fail "Docker Compose v2 is required."

# --- 1. Licence and secrets ------------------------------------------------------------
# Without a licence Flightdeck opens only its Licence page, so nothing below would work.
LICENCE=${DVARA_LICENSE_KEY:-}
if [[ -z $LICENCE && -f .env ]]; then LICENCE=$(sed -n 's/^DVARA_LICENSE_KEY=//p' .env | head -1); fi
[[ -n $LICENCE ]] || fail "This quickstart needs a DVARA licence, trial or production. Ask for one at https://dvarahq.com/pricing, then: export DVARA_LICENSE_KEY='DVARA-...' and run ./start.sh again."

# Generated once. Delete .env (and run ./stop.sh --reset) to start again from scratch.
if [[ ! -f .env ]]; then
  say "Generating .env"
  secret() { openssl rand -base64 32 | tr -d '\n'; }
  cat > .env <<EOF
# Written by start.sh. Local evaluation only. No provider key is needed.
DVARA_LICENSE_KEY=$LICENCE
DVARA_ENROLMENT_SECRET=$(secret)
DVARA_ENCRYPTION_MASTER_PASSWORD=$(secret)
DVARA_ACTUATOR_API_KEY=$(secret)
DVARA_ACTUATOR_METRICS_API_KEY=$(secret)
DVARA_AUDIT_HMAC_SECRET=$(secret)
DVARA_PII_TOKEN_ENCRYPTION_MASTER_PASSWORD=$(secret)
DB_PASSWORD=dvara
# The workspace API key. start.sh creates it in Flightdeck and fills it in. Send it as Authorization: Bearer.
DEMO_API_KEY=
# The Flightdeck owner start.sh creates. Sign in at $FLIGHTDECK with these.
OWNER_EMAIL=owner@quickstart.local
OWNER_PASSWORD=$(openssl rand -hex 12)
# A second Flightdeck user. A policy goes live only when someone other than its author approves it.
APPROVER_EMAIL=approver@quickstart.local
APPROVER_PASSWORD=$(openssl rand -hex 12)
EOF
fi
# An .env written by an earlier version of this script has no approver yet.
grep -q '^APPROVER_EMAIL=' .env || printf 'APPROVER_EMAIL=approver@quickstart.local\nAPPROVER_PASSWORD=%s\n' "$(openssl rand -hex 12)" >> .env
if grep -q '^DVARA_LICENSE_KEY=$' .env; then
  { grep -v '^DVARA_LICENSE_KEY=' .env; printf 'DVARA_LICENSE_KEY=%s\n' "$LICENCE"; } > .env.new && mv .env.new .env
fi
chmod 600 .env
set -a; source .env; set +a

# --- 2. The demo MCP server -------------------------------------------------------------
if curl -s -o /dev/null "http://localhost:$MCP_PORT/mcp" -X POST; then
  say "Demo MCP server already running on :$MCP_PORT"
else
  say "Starting the demo MCP server with JBang (the first run downloads Spring AI)"
  nohup jbang DemoMcpServer.java > "$STATE/mcp-server.log" 2>&1 &
  for _ in $(seq 1 120); do
    grep -q 'Started DemoMcpServer' "$STATE/mcp-server.log" 2>/dev/null && break
    grep -q 'APPLICATION FAILED' "$STATE/mcp-server.log" 2>/dev/null && fail "MCP server failed; see $STATE/mcp-server.log"
    sleep 2
  done
  grep -q 'Started DemoMcpServer' "$STATE/mcp-server.log" || fail "MCP server did not start; see $STATE/mcp-server.log"
fi

# --- 3. The stack ------------------------------------------------------------------------
say "Starting PostgreSQL, Flightdeck and the gateway (the first pull takes a few minutes)"
docker compose up -d --quiet-pull

wait_for() { # url, label, tries
  for _ in $(seq 1 "${3:-90}"); do
    curl -sf -o /dev/null "$1" && return 0
    sleep 3
  done
  fail "$2 did not come up. Check: docker compose logs"
}
wait_for "$FLIGHTDECK/actuator/health/liveness" "Flightdeck"
wait_for "$GATEWAY/actuator/health/liveness" "The gateway"

# --- 4. Seed Flightdeck ------------------------------------------------------------------
# bootstrap.yaml has already created the workspace. Everything else goes
# in through the Console's own endpoints, as a signed-in owner would: create the owner,
# sign in, then import seed-config.json (PII redaction, the MCP server, the deny policy).
JAR="$STATE/cookies"
rm -f "$JAR"
fd()   { curl -s -b "$JAR" -c "$JAR" "$@"; }
csrf() { grep -oE 'name="csrf-token" content="[^"]+"' | head -1 | cut -d'"' -f4; }

if [[ $(fd -o /dev/null -w '%{http_code}' "$FLIGHTDECK/setup") == 200 ]]; then
  say "Creating the Flightdeck owner ($OWNER_EMAIL)"
  token=$(fd "$FLIGHTDECK/setup" | csrf)
  fd -o /dev/null "$FLIGHTDECK/setup" --data-urlencode "_csrf=$token" \
    --data-urlencode first_name=Quickstart --data-urlencode last_name=Owner \
    --data-urlencode "email=$OWNER_EMAIL" --data-urlencode "password=$OWNER_PASSWORD" \
    --data-urlencode "confirmPassword=$OWNER_PASSWORD"
fi

token=$(fd "$FLIGHTDECK/login" | csrf)
landing=$(fd -o /dev/null -w '%{redirect_url}' "$FLIGHTDECK/login" --data-urlencode "_csrf=$token" \
  --data-urlencode "email=$OWNER_EMAIL" --data-urlencode "password=$OWNER_PASSWORD")
[[ $landing == *"/login"* ]] && fail "Could not sign in to Flightdeck as $OWNER_EMAIL. Run ./stop.sh --reset and start again."

# Since 1.15.0 a workspace's keys work on a gateway only through an environment of the
# gateway's cluster. Flightdeck registered the cluster at start (DVARA_CLUSTER_NAME, default
# main) with one environment of the same name; give it to the quickstart workspace.
CLUSTER="${DVARA_CLUSTER_NAME:-main}"
sql() { docker compose exec -T postgres psql -U dvara -d dvara -tAc "$1"; }
if [[ -z $(sql "select id from dvara_main.environments where workspace_id='quickstart' and platform_environment_id='$CLUSTER'") ]]; then
  say "Giving the $CLUSTER environment to the quickstart workspace"
  token=$(fd "$FLIGHTDECK/environments/all" | csrf)
  fd -o /dev/null "$FLIGHTDECK/environments/all/$CLUSTER/workspaces" --data-urlencode "_csrf=$token" \
    --data-urlencode workspaceId=quickstart
  [[ -n $(sql "select id from dvara_main.environments where workspace_id='quickstart' and platform_environment_id='$CLUSTER'") ]] \
    || fail "Could not give the $CLUSTER environment to the quickstart workspace. Do it under Runtime > Environments."
fi

# The key is made after the environment, so it belongs to it and the gateway serves it.
if [[ -z ${DEMO_API_KEY:-} ]]; then
  say "Creating the workspace API key"
  token=$(fd "$FLIGHTDECK/workspaces/quickstart/keys" | csrf)
  DEMO_API_KEY=$(fd "$FLIGHTDECK/workspaces/quickstart/keys" --data-urlencode "_csrf=$token" \
    --data-urlencode name=quickstart-key | grep -oE 'gw_[0-9a-f]{20,}' | head -1)
  [[ -n $DEMO_API_KEY ]] || fail "Could not create the workspace API key. Create one under Keys and set DEMO_API_KEY in .env."
  sed -i.bak "s/^DEMO_API_KEY=.*/DEMO_API_KEY=$DEMO_API_KEY/" .env && rm -f .env.bak
fi

say "Importing the MCP server, the deny policy and PII redaction"
token=$(fd "$FLIGHTDECK/config/import" | csrf)
fd "$FLIGHTDECK/config/import/preview" --data-urlencode "_csrf=$token" --data-urlencode mode=merge \
  --data-urlencode "payload@seed-config.json" > "$STATE/preview.html"
hash=$(grep -oE 'name="contentHash"[^>]*value="[^"]+"|value="[^"]+"[^>]*name="contentHash"' "$STATE/preview.html" \
  | grep -oE 'value="[^"]+"' | head -1 | cut -d'"' -f2)
[[ -n $hash ]] || fail "Flightdeck rejected seed-config.json; open $STATE/preview.html to see why."
token=$(csrf < "$STATE/preview.html")
fd -o /dev/null "$FLIGHTDECK/config/import/apply" --data-urlencode "_csrf=$token" --data-urlencode "contentHash=$hash"

# An import saves a policy as DRAFT, and a second person must approve its activation.
# start.sh makes that second person: a policy admin, whose invitation token it reads from
# the database (the stack sends no email).
POLICY_ID=no-destructive-tools
if [[ $(sql "select status from dvara_main.policies where id='$POLICY_ID'") != ACTIVE ]]; then
  say "Activating the deny policy, approved by a second Flightdeck user ($APPROVER_EMAIL)"
  if [[ -z $(sql "select id from dvara_main.users where lower(email)=lower('$APPROVER_EMAIL')") ]]; then
    token=$(fd "$FLIGHTDECK/users/new" | csrf)
    fd -o /dev/null "$FLIGHTDECK/users" --data-urlencode "_csrf=$token" \
      --data-urlencode first_name=Policy --data-urlencode last_name=Approver \
      --data-urlencode "email=$APPROVER_EMAIL" --data-urlencode roles=policy-admin
    invite=$(sql "select verification_token from dvara_main.users where lower(email)=lower('$APPROVER_EMAIL')")
    [[ -n $invite ]] || fail "Could not invite $APPROVER_EMAIL."
    REG="$STATE/cookies-register"; rm -f "$REG"
    token=$(curl -s -b "$REG" -c "$REG" "$FLIGHTDECK/register?token=$invite" | csrf)
    curl -s -b "$REG" -c "$REG" -o /dev/null "$FLIGHTDECK/register" --data-urlencode "_csrf=$token" \
      --data-urlencode "token=$invite" --data-urlencode first_name=Policy --data-urlencode last_name=Approver \
      --data-urlencode "password=$APPROVER_PASSWORD" --data-urlencode "confirmPassword=$APPROVER_PASSWORD"
  fi

  # Since 1.17.0 a policy version must be tested on a gateway before its activation can be
  # requested. Run one test on the policy's Test tab: a call to delete_customer, which it denies.
  token=$(fd "$FLIGHTDECK/policies/$POLICY_ID?tab=test" | csrf)
  fd -o /dev/null "$FLIGHTDECK/policies/$POLICY_ID/tests" --data-urlencode "_csrf=$token" \
    --data-urlencode mcpServer=demo-tools --data-urlencode mcpTool=delete_customer

  version=$(sql "select version from dvara_main.policies where id='$POLICY_ID'")
  token=$(fd "$FLIGHTDECK/policies/$POLICY_ID" | csrf)
  fd -o /dev/null "$FLIGHTDECK/policies/$POLICY_ID/activation-requests" --data-urlencode "_csrf=$token" \
    --data-urlencode "expectedVersion=$version" --data-urlencode "reason=MCP quickstart"
  request=$(sql "select id from dvara_main.policy_activation_requests
                 where policy_id='$POLICY_ID' and status='PENDING' order by requested_at desc limit 1")
  [[ -n $request ]] || fail "Flightdeck did not record the activation request for $POLICY_ID."

  APP="$STATE/cookies-approver"; rm -f "$APP"
  token=$(curl -s -b "$APP" -c "$APP" "$FLIGHTDECK/login" | csrf)
  curl -s -b "$APP" -c "$APP" -o /dev/null "$FLIGHTDECK/login" --data-urlencode "_csrf=$token" \
    --data-urlencode "email=$APPROVER_EMAIL" --data-urlencode "password=$APPROVER_PASSWORD"
  rversion=$(sql "select version from dvara_main.policy_activation_requests where id='$request'")
  token=$(curl -s -b "$APP" -c "$APP" "$FLIGHTDECK/policies/$POLICY_ID" | csrf)
  curl -s -b "$APP" -c "$APP" -o /dev/null "$FLIGHTDECK/policies/$POLICY_ID/activation-requests/$request/approve" \
    --data-urlencode "_csrf=$token" --data-urlencode "requestVersion=$rversion" --data-urlencode "reason=MCP quickstart"
  [[ $(sql "select status from dvara_main.policies where id='$POLICY_ID'") == ACTIVE ]] \
    || fail "The deny policy is not active. Sign in as $APPROVER_EMAIL and approve it under Policies."
fi

say "Reading the demo server's tools into the catalog"
token=$(fd "$FLIGHTDECK/mcp/servers" | csrf)
fd -o /dev/null -X POST -H "X-CSRF-TOKEN: $token" "$FLIGHTDECK/mcp/servers/$MCP_SERVER_ID/sync"

# The gateway reads its configuration from Flightdeck every few seconds.
say "Waiting for the gateway to pick up the configuration"
for _ in $(seq 1 30); do
  tools=$(curl -s "$GATEWAY/mcp" -H "Authorization: Bearer $DEMO_API_KEY" \
    -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
    -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | grep -o 'demo-tools__' | wc -l || true)
  (( tools > 0 )) && break
  sleep 2
done
(( tools > 0 )) || fail "The gateway does not list the demo tools yet. Check: docker compose logs dvara-gateway"

cat <<EOF

$(printf '\033[1;32m✓ Ready.\033[0m') DVARA is governing the demo MCP server.

  MCP endpoint   $GATEWAY/mcp   (Streamable HTTP)
  API key        $DEMO_API_KEY
  Flightdeck     $FLIGHTDECK   sign in as $OWNER_EMAIL / $OWNER_PASSWORD

  Next: ./demo.sh   sends four tool calls and shows what the gateway did with each.
EOF
