# Prior Authorization & Referral Triage

Assemble a payer submission checklist and route incomplete or urgent referrals to staff.

Run from this directory with synthetic inputs.

    ./run.sh
    ./run.sh exception.json

[Sample input](sample.json) defines the JSON keys and types. [Expected fields](expected.json) are checked by the suite. [Exception input](exception.json) must return REVIEW. Amounts are integer minor units unless a different unit is named. Dates use ISO format. Rules and thresholds are examples for evaluation.

[Workflow logic](workflow.py) · [DVARA reference agent spec](agent.yaml) · [Live DVARA Gateway setup](../README.md)
