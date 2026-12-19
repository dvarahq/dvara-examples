# DVARA Industry AI Agent Blueprints

Clone-and-run enterprise AI agent blueprints built for the **DVARA Enterprise AI Agent Platform**.

Every blueprint uses deterministic rules, strict schema validation, SHA-256 request digests, and synthetic fixtures to demonstrate **safe `DRAFT` vs. human-escalated `REVIEW` routing**—with zero API keys required to test locally.

## Flagship Blueprints

| Industry | Blueprint | Run Happy Path (`DRAFT`) | Run Exception / Review Path (`REVIEW`) |
|---|---|---|---|
| **Healthcare** | [Prior Authorization & Referral Triage](healthcare-prior-auth/README.md) | `bash blueprints/healthcare-prior-auth/run.sh` | `bash blueprints/healthcare-prior-auth/run.sh blueprints/healthcare-prior-auth/exception.json` |
| **Banking** | [Business KYC & Ownership Verification](banking-business-kyc/README.md) | `bash blueprints/banking-business-kyc/run.sh` | `bash blueprints/banking-business-kyc/run.sh blueprints/banking-business-kyc/exception.json` |
| **Finance** | [Supplier Invoice Match & Reconciliation](finance-invoice-match/README.md) | `bash blueprints/finance-invoice-match/run.sh` | `bash blueprints/finance-invoice-match/run.sh blueprints/finance-invoice-match/exception.json` |
| **Supply Chain** | [Production Material Shortage Check](supply-chain-material-shortage/README.md) | `bash blueprints/supply-chain-material-shortage/run.sh` | `bash blueprints/supply-chain-material-shortage/run.sh blueprints/supply-chain-material-shortage/exception.json` |
| **Enterprise Ops** | [Policy-Grounded Support Triage Agent](enterprise-support-agent/README.md) | `bash blueprints/enterprise-support-agent/run.sh` | `bash blueprints/enterprise-support-agent/run.sh blueprints/enterprise-support-agent/exception.json` |

## Quick Start (60 Seconds)

Requires Python 3.10+.

```bash
git clone https://github.com/dvarahq/dvara-examples.git
cd dvara-examples

# Run any blueprint (happy path -> DRAFT)
bash blueprints/banking-business-kyc/run.sh

# Run the exception case (triggers human REVIEW with explicit reasons)
bash blueprints/banking-business-kyc/run.sh blueprints/banking-business-kyc/exception.json

# Verify all 5 blueprints at once
python3 -B blueprints/verify.py
```

## Connect to DVARA in Production

When you are ready to govern live model calls, MCP tools, Knowledge Hub RAG, FinOps budgets, human approvals, and tamper-evident HMAC audit records, pair these blueprints with the [DVARA Quickstart](https://dvarahq.com/docs/quickstart) or explore the [Blueprints Gallery](https://dvarahq.com/blueprints).
