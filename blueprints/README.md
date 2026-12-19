# DVARA Enterprise Agent Blueprints

Five runnable industry blueprints that pair **deterministic decision-routing starters** (pure Python stdlib, strict schema validation, SHA-256 input digest) with a **live DVARA Open Source AI Gateway stack** (`docker-compose.yml` + `gateway.yaml`) configured for `pii.action: REDACT`, `guardrail.action: BLOCK`, policy checks, and HMAC-signed tamper-evident audit logs.

## Included Blueprints

| Blueprint | Industry | What It Checks |
|---|---|---|
| [`healthcare-prior-auth`](./healthcare-prior-auth) | Healthcare | Prior Authorization & Referral Triage |
| [`banking-business-kyc`](./banking-business-kyc) | Banking | Business KYC & Ownership Verification |
| [`finance-invoice-match`](./finance-invoice-match) | Finance | Supplier Invoice Match & Reconciliation |
| [`supply-chain-material-shortage`](./supply-chain-material-shortage) | Supply Chain | Production Material Shortage Check |
| [`enterprise-support-agent`](./enterprise-support-agent) | Enterprise Ops | Policy-Grounded Support Triage Agent |

## 1. Quick Offline Verification (No Docker Required)

Run all 5 blueprints (10 test cases: `sample.json` + `exception.json`) with zero dependencies:

```bash
python3 -B blueprints/verify.py
```

Or run a single blueprint:

```bash
./blueprints/healthcare-prior-auth/run.sh
./blueprints/banking-business-kyc/run.sh blueprints/banking-business-kyc/exception.json
```

> **Strict schema check:** Inputs are validated strictly against each blueprint's `sample.json` (required keys, no unexpected keys, matching types, and `YYYY-MM-DD` date strings). Invalid inputs return `route: "REVIEW"` with the validation reason instead of crashing.

## 2. Run With Live DVARA Open Source AI Gateway (PII Redaction + Tamper-Evident Audit)

Start the bundled DVARA Open Source AI Gateway (`ghcr.io/dvarahq/dvara-gateway-oss:1.13.0`, Mock provider, no external API key required):

```bash
cd blueprints
docker run --rm ghcr.io/dvarahq/dvara-gateway-oss:1.13.0 \
  --generate-key --name blueprints-demo --workspace blueprints
cp .env.example .env
# Paste the printed sha256:... hash into DVARA_KEY_HASH and a 32+ char secret into DVARA_AUDIT_HMAC_SECRET
docker compose up -d
curl http://localhost:8080/actuator/health
```

Then run any blueprint with `DVARA_BASE_URL` and `DVARA_API_KEY` set:

```bash
export DVARA_BASE_URL=http://localhost:8080/v1
export DVARA_API_KEY='gw_<your-generated-key>'
./healthcare-prior-auth/run.sh
```

The runner sends a governed `/v1/chat/completions` call through DVARA, prints the redacted model reply and `response_id`, and writes an HMAC-signed entry to the audit log. Verify the tamper-evident hash chain:

```bash
docker compose exec dvara-gateway --verify-audit --audit-file /var/log/dvara/audit.jsonl
```

## Reference Agent Spec (`agent.yaml`)

Each blueprint includes an `agent.yaml` reference specification showing how the workflow maps onto DVARA AgentRun. Full AgentRun, MCPRun, and Flightdeck controls are part of DVARA Enterprise.
