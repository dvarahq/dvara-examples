# Production Material Shortage Check

Check whether unreserved components cover a planned production run.

A planner needs 25 assemblies. Each takes two brackets and four bolts. After reservations, exactly 50 brackets and 110 bolts remain. The exception increases the order to 30 and exposes a shortage of ten of each part.

Provide one row per component in whole units. The report lists required units, free stock and the gap for each part. It excludes future receipts. A shortage goes to the planner for rescheduling or purchasing review.

Run from the repository root with synthetic data.

```sh
bash blueprints/supply-chain-material-shortage/run.sh
bash blueprints/supply-chain-material-shortage/run.sh blueprints/supply-chain-material-shortage/exception.json
```

Copy [sample.json](sample.json) to try your own scenario. Pass the copy path as the first argument to `./run.sh`. Compare the sample output with [expected.json](expected.json). See the [Live DVARA Gateway setup](../README.md) for running through DVARA AI Gateway.

The checks and sample data are DVARA examples. They perform no external actions.
