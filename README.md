# SpendLens

Small demo app for spotting AWS spend spikes, explaining likely causes, and drafting a digest email.

## What it does

- Loads AWS Cost Explorer CSVs or the bundled sample dataset.
- Compares the latest day against a rolling baseline.
- Breaks the spike down by service, account, region, and environment tag.
- Ranks immediate actions by estimated savings, speed, and confidence.
- Generates a copy-ready digest email.

## Run the demo

```bash
pip install -r requirements.txt
streamlit run app.py
```

If you want a terminal version, run:

```bash
python -m cost_analyzer
```

You can also point the CLI at any CSV that matches the expected schema:

```bash
python -m cost_analyzer path/to/export.csv
```

## Test the core logic

```bash
python -m unittest
```

## Expected CSV columns

`date`, `linked_account_id`, `linked_account_name`, `service`, `region`,
`usage_type`, `operation`, `tag_env`, `tag_owner`, `unblended_cost`,
`amortized_cost`, `usage_amount`, `usage_unit`
