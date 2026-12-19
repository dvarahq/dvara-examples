# Policy-Grounded Support Triage Agent

Triage service requests by urgency, route to the right team and draft a response grounded in an approved article.

Run from this directory with synthetic inputs.

    ./run.sh
    ./run.sh exception.json

[Sample input](sample.json) defines the JSON keys and types. [Expected fields](expected.json) are checked by the suite. [Exception input](exception.json) must return REVIEW. Amounts are integer minor units unless a different unit is named. Dates use ISO format. Rules and thresholds are examples for evaluation.

[Workflow logic](workflow.py) · [DVARA reference agent spec](agent.yaml) · [Live DVARA Gateway setup](../README.md)

## Service desk boundary

Accept one structured ticket with a classified topic, timer and article snapshot. The response is copied from the sole approved, unexpired article with an exact topic match. The workflow does not send messages, query live account balances or infer identity from the caller's text. Verify account identity through the host application before supplying that field.

| Signal | Behavior |
|---|---|
| Current unique article and no escalation | Draft with article ID and owning team |
| Missing identity for an account-specific request | Suppress reply, route to identity support |
| Urgent, repeated or late contact | Escalate with reasons and time remaining |
| Missing, expired or ambiguous guidance | Human specialist receives the case |

Replace synthetic articles with a scoped knowledge source. Finance can route remittance requests to receivables, insurance can route claim-status questions to adjusters, and HR can route policy questions to employee services. Keep substantive decisions with the relevant specialists.

Measure first-contact resolution, reassignment rate, reopen rate and minutes to first useful reply. Track unsupported responses and privacy incidents separately from speed.
