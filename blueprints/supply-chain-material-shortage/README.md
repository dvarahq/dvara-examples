# Material Shortage

Check whether unreserved components cover a planned production run.

A planner needs 25 assemblies. Each takes two brackets and four bolts. After reservations, exactly 50 brackets and 110 bolts remain. The exception increases the order to 30 and exposes a shortage of ten of each part.

Provide one row per component in whole units. The report lists required units, free stock and the gap for each part. It excludes future receipts. A shortage goes to the planner for rescheduling or purchasing review.

Run from the repository root with synthetic data.

```sh
bash blueprints/supply-chain-material-shortage/run.sh
bash blueprints/supply-chain-material-shortage/run.sh blueprints/supply-chain-material-shortage/exception.json
```

Copy [sample.json](sample.json) to try your own scenario. Pass the copy as the argument after `local`. Compare the sample output with [expected.json](expected.json). See the [runtime guide](../README.md) for setup.

[Amoga’s production planning example](https://amoga.io/applications/production-planning) inspired this scenario. The checks and sample data are Dvara examples. They perform no external actions.
