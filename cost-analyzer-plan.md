# Cloud Cost Anomaly Explainer Plan

Generated from `cost-analyzer.md`
Mode: Hackathon / demo
Status: DRAFT

## Problem Statement
Build a small AWS cost analyzer that spots an unexpected spend spike, explains it in plain English, and turns the result into something a customer could actually act on. The demo output is a digest email draft plus a ranked list of immediate recommendations.

This is for a customer visit and hackathon demo, so the winning move is speed, clarity, and a story that lands in under a minute.

## What Makes This Cool
The demo should feel like a FinOps assistant that notices the problem first, then explains it like a sharp operator, not a dashboard full of charts.

The user should be able to ask:
- Why did spend jump?
- What probably caused it?
- What should we do today?

And get a credible answer without digging through AWS console tabs.

## Constraints
- AWS only for the first version.
- One account or one business unit.
- One primary anomaly type first, daily spend spike.
- One output format first, digest email plus ranked action list.
- Must work with sample CSVs if live AWS access is unavailable.
- No auto-remediation, no multi-cloud, no “platform” scope.

## Premises
1. The customer cares more about a believable explanation than a fancy dashboard.
2. A simple baseline detector is good enough for a hackathon demo if the narrative is strong.
3. The demo must survive without live AWS credentials.
4. The output has to feel actionable, not academic.

## Approaches Considered
### Approach A: Single-App Demo
Summary: One Python app that ingests AWS Cost Explorer exports or CSVs, detects spikes, explains them, ranks actions, and renders a digest email. Use Streamlit or a simple local web UI so the story is visible immediately.
Effort: S
Risk: Low
Pros:
- Fastest path to a working demo, which matters more than architecture at a hackathon.
- Keeps ingestion, explanation, and output in one place, so the story is easy to follow live.
- Easy to swap between live data and canned fixtures when the network or credentials fail.
Cons:
- Not the cleanest long-term architecture if this becomes a product.
- Can get messy if every piece is crammed into one file without discipline.
- Demo quality depends on keeping the UI minimal and the copy sharp.
Reuses: Python data tooling, sample CSV fixtures, existing AWS Cost Explorer export format.

### Approach B: Modular Service
Summary: Split the pipeline into an ingestion layer, analysis engine, recommendation engine, and presentation layer. Expose the core logic through a small API and render it in a separate UI.
Effort: M
Risk: Medium
Pros:
- Cleaner separation between parsing, analysis, and presentation.
- Easier to reuse the analyzer later if the demo turns into a real product.
- Lets you test each stage independently.
Cons:
- Too much surface area for a hackathon unless the team is already moving fast.
- Slower to demo because the integration tax shows up early.
- More time spent on plumbing, less on the actual customer story.
Reuses: Standard API patterns, a small analysis module, and a thin UI shell.

### Approach C: Notebook-First Story
Summary: Build the analysis in a notebook with charts, text summaries, and a generated email draft. Use it as the demo artifact and optionally export the final result as markdown or HTML.
Effort: S
Risk: Low
Pros:
- Fastest possible prototype if the team is still figuring out the logic.
- Great for iterating on anomaly logic and explanation copy.
- Easy to show to a customer if the notebook output is polished.
Cons:
- Weak demo presence compared with a real app.
- Harder to present as a product, even if the analysis is good.
- Not great if you need a repeatable interaction for the customer visit.
Reuses: Jupyter, pandas, plotting, and markdown export.

## Recommended Approach
Choose Approach A, the single-app demo. For a hackathon, the best product is the one that tells the story cleanly, survives bad inputs, and finishes in time.

It gives you the fastest route to a real-looking result without betting the demo on infrastructure.

## Detailed Plan

### 1. Exact Components
Build five small pieces:

1. **Input adapter**
   - Reads AWS Cost Explorer exports or uploaded CSVs.
   - Also supports a bundled sample dataset so the demo never depends on live access.
   - Normalizes the raw data into a simple spend table.

2. **Spike detector**
   - Compares today or this week against a rolling baseline, like the last 7 days.
   - Flags total spend spikes first.
   - Breaks the spike down by service, linked account, region, and tag so the driver is obvious.

3. **Explanation generator**
   - Turns the spike into a plain-English summary.
   - Answers three questions: what changed, where it changed, and why it probably changed.
   - Keeps certainty language honest by using “likely” when the evidence is incomplete.

4. **Recommendation ranker**
   - Scores candidate actions by savings, speed, and confidence.
   - Produces a top 3 list with a “do this today” and “do this this week” split.
   - Focuses on actions a FinOps or cloud ops person would actually take.

5. **Digest email composer**
   - Generates a subject line, short body, the anomaly summary, and the ranked recommendations.
   - Makes the result easy to forward to a stakeholder.
   - Gives the demo a clean finish instead of ending on a chart.

### 2. Data Schema
Normalize everything into one row per cost line item or daily aggregate.

**Input fields**
- `date`
- `linked_account_id`
- `linked_account_name`
- `service`
- `region`
- `usage_type`
- `operation`
- `tag_env`
- `tag_owner`
- `unblended_cost`
- `amortized_cost`
- `usage_amount`
- `usage_unit`

**Analysis fields**
- `baseline_cost`
- `delta_cost`
- `delta_percent`
- `anomaly_flag`
- `anomaly_score`
- `driver_type` such as service, account, region, or tag
- `driver_value`
- `confidence`

**Output fields**
- `spike_summary`
- `likely_cause`
- `top_recommendations`
- `estimated_savings`
- `email_subject`
- `email_body`

Keep the schema boring. Boring is good here. The demo should not spend attention on parsing.

### 3. Demo Script
Use this exact flow in the live demo:

1. Open the app with a sample dataset already loaded.
2. Show the total spend chart with one obvious spike.
3. Click or inspect the spike explanation.
4. Show the breakdown that points to the service or account driving the jump.
5. Show the ranked recommendation list.
6. Generate the digest email draft.
7. End by reading the subject line and first paragraph out loud.

**Talking track**
- “We spotted a spend spike.”
- “Here is the most likely driver.”
- “Here are the three actions worth taking first.”
- “Here is the email you could send today.”

That sequence matters more than the visuals. The audience should understand the answer before they understand the tool.

### 4. Cut List
Do not build these:

- Multi-cloud support.
- Reserved instance purchase automation.
- Auto-remediation or change execution.
- Full cost explorer clone.
- Custom ML model training.
- Long-term forecasting.
- Complex user management.
- Multi-step onboarding.
- Alerting infrastructure.
- “AI platform” branding.

If it does not help explain one spike and recommend one action, it is scope creep.

## Open Questions
- Will the demo use real AWS Cost Explorer data or a curated CSV with realistic numbers?
- Do you want the output to be a browser UI, a notebook, or both?
- Is the customer more interested in a narrative email or a more visual breakdown?

## Success Criteria
- The app ingests spend data successfully.
- It identifies at least one believable anomaly.
- It explains the anomaly in plain English.
- It ranks the top 3 actions clearly.
- It generates a digest email draft that sounds usable.
- The demo works even if live AWS access is unavailable.

## Distribution Plan
For the hackathon, ship it as a local browser app with sample data and an optional live AWS path.

The smallest sane delivery plan is:
- run locally with `python` and a single command
- show the app in a browser
- bundle sample data in the repo
- document the AWS credentials path as optional, not required

No heavy CI/CD is needed for the demo version. If this becomes a product later, the next step is a proper deploy path.

## UI Plan
This is an app UI, not a marketing page. The screen should read like a focused analyst workspace, not a grid of cards.

### Information Hierarchy
The user should see the answer in this order:
1. What happened, one sentence and one number.
2. What caused it, with the top driver highlighted.
3. What to do next, ranked by value.
4. The email draft, ready to copy.

```
┌──────────────────────────────────────────────────────────────────┐
│ Header: Cloud Cost Anomaly Explainer                             │
│ Small status line: data source, date range, last refresh         │
├──────────────────────────────────────────────────────────────────┤
│ Spike summary                                                     │
│ "Spend is up 28% vs the last 7 days"                             │
│ Confidence, account, and driver chips                             │
├───────────────────────────────┬──────────────────────────────────┤
│ Left: spend chart             │ Right: driver breakdown          │
│ - baseline vs current         │ - service / account / region     │
│ - one highlighted anomaly     │ - top 3 contributors             │
├───────────────────────────────┴──────────────────────────────────┤
│ Recommendations                                                     │
│ 1. Right-size EC2                                                │
│ 2. Buy savings plan                                              │
│ 3. Check idle volumes                                            │
├──────────────────────────────────────────────────────────────────┤
│ Digest email draft                                                 │
│ Subject, short intro, bullet actions, owner note                  │
└──────────────────────────────────────────────────────────────────┘
```

### Visual Direction
- Use a light background, slate text, and one amber accent for the anomaly callout.
- Use `IBM Plex Sans` for body and `IBM Plex Mono` for numeric labels and cost values.
- Keep spacing generous, with clear vertical rhythm and no decorative card grid.
- Let the chart be the strongest visual object, not the chrome.
- Use red and green only for deltas, not as the whole palette.

### Interaction States

| Feature | Loading | Empty | Error | Success | Partial |
|---|---|---|---|---|---|
| Dataset upload / selection | Spinner with “Reading cost data…” | Prompt to use the sample CSV and explain why it exists | Clear parse error with the failing column named | Data loads and the current date range is visible | Some rows parse, some fail, and the user sees a warning banner |
| Spike summary | Skeleton text and placeholder metrics | “No anomaly detected” with the top movers summary and sample fixture hint | “We could not score this data” with a retry action | One highlighted anomaly, one-sentence summary, confidence chip | We detected a weak spike, show lower confidence and narrower claims |
| Driver breakdown | Table skeleton or ghost bars | “No clear driver yet” with a pointer back to the sample data | Breakdown failed, but the chart and summary still render | Ranked contributors by service, account, and region | Some dimensions available, missing ones called out explicitly |
| Recommendations | Three gray placeholder rows | No anomaly means recommendations become “watch list” items | Recommendation engine failed, show the explanation and skip action ranking | Ranked top 3 actions with savings, speed, and confidence | Partial confidence is labeled and tie-breakers are deterministic |
| Digest email draft | Loading copy block | Draft hidden until a summary exists | Draft omitted with a recovery note | Full subject + body ready to copy | Draft uses the weaker language and explains the uncertainty |

### User Journey

| Step | User does | User feels | What the plan must specify |
|---|---|---|---|
| 1 | Opens the app on the sample dataset | Curious, slightly skeptical | Show the answer fast, no onboarding wall |
| 2 | Sees the spike summary | Reassured that the app found something real | Put the main number and anomaly sentence first |
| 3 | Checks the driver breakdown | Focused, looking for proof | Show the evidence that supports the explanation |
| 4 | Reviews recommendations | Ready to act | Make the top action obvious and credible |
| 5 | Reads the email draft | Confident enough to forward it | Keep the draft short, specific, and usable |

### Responsive and Accessibility
- Desktop: two-column analysis area with the chart on the left and evidence on the right.
- Tablet: stack the evidence under the chart, keep the summary sticky at the top.
- Mobile: single-column layout, chart first, then breakdown, then recommendations, then email.
- Touch targets should be at least 44px tall.
- Contrast should stay above 4.5:1 for body text and labels.
- Keyboard focus must be visible on every interactive control.
- Do not use color alone to indicate anomalies, always pair it with text.
- The summary region should be announced politely to screen readers when refreshed.

### Design Principles to Keep
- No generic 3-column feature grid.
- No centered-everything hero treatment.
- No purple gradient backgrounds.
- No decorative blobs or floating shapes.
- No placeholder-as-label inputs.
- No card grid unless the card itself is the interaction.

### Design System Alignment
No DESIGN.md exists yet, so the plan should define its own small, explicit token set instead of drifting into ad hoc styles later.
- Color tokens: background, surface, text, muted text, accent, danger, success.
- Type tokens: body, numeric, label, headline.
- Spacing tokens: 8, 12, 16, 24, 32.
- Radius tokens: 8 and 12 only.
- This keeps the app consistent even without a project-wide design system file.

## Next Steps
1. Lock the sample dataset and define one realistic spike.
2. Implement the normalization layer.
3. Add the baseline spike detector.
4. Write the explanation and recommendation templates.
5. Compose the digest email output.
6. Polish the demo script and screenshots.

## What I noticed about how you think
- You started with a customer visit and a hackathon, which is the right instinct. That forces the demo to be legible to a real human, not just “technically complete.”
- You kept asking for the concrete pieces, not just the idea. That usually means you care about whether it can actually ship.
- The phrasing “do all 4” is the right move here. It keeps the plan grounded in components, data, story, and scope control.

## GSTACK REVIEW REPORT

### Summary
- Architecture: 2 issues, both need a decision before implementation.
- Code quality: 2 issues, mostly around determinism and stack choice.
- Test coverage: no existing tests, so the plan needs an explicit test matrix.
- Performance: 1 issue, cache the expensive parts of the pipeline.

### What already exists
- `cost-analyzer.md` already defines the problem statement, use-case, and output format.
- No implementation code or test suite exists in this folder yet.

### NOT in scope
- Multi-cloud support, auto-remediation, full cost explorer clone, long-term forecasting, production CI/CD, and live-AWS-only demo mode.

### Locked defaults
- Canonical metric: `unblended_cost` for spike detection, with `amortized_cost` shown as a secondary reference when needed.
- UI stack: Streamlit, because it is the fastest path to a reliable demo with the least plumbing.
- No-spike fallback: show a top-movers summary with explicit “no anomaly detected” messaging instead of an empty state.
- Ranker weights: savings first, then speed, then confidence, with deterministic tie-breakers on `driver_type` and `driver_value`.

### Test requirements
- `tests/test_ingestion.py` for CSV parsing, missing columns, and empty files.
- `tests/test_detector.py` for spike detection, flat baselines, and sparse history.
- `tests/test_explainer.py` for driver text, certainty language, and no-spike messaging.
- `tests/test_ranker.py` for deterministic ordering and tie-breakers.
- `tests/test_email.py` for subject/body formatting and recommendation inclusion.
- `tests/test_demo_flow.py` or an E2E test for the full sample-data demo path.

### Failure modes
- Malformed CSV input, covered by ingestion tests, should render a clear error instead of a blank page.
- No spike detected, not yet covered, should fall back to a top-movers summary instead of an empty dashboard.
- Non-deterministic recommendation ordering, covered by ranker tests, should never change between runs on the same data.
- Slow rerender on large exports, not yet covered, should be handled with caching so the UI stays responsive.

## GSTACK DESIGN REVIEW REPORT

### Summary
- Initial design completeness: 4/10.
- Final design completeness: 8/10.
- Main gaps fixed: information hierarchy, interaction states, user journey, responsive behavior, accessibility, and visual direction.

### What already exists
- `cost-analyzer.md` defines the problem, audience, and output.
- The plan already assumes a Streamlit app, a CSV fallback, and a sample-data demo path.
- There is no `DESIGN.md`, so the plan now carries its own minimal design tokens.

### NOT in scope
- Marketing landing-page polish, multi-view navigation, complex auth flows, advanced motion, and a custom design system file.

### Decisions made
- The screen is a focused analyst workspace, not a card mosaic.
- The primary hierarchy is summary, driver, recommendations, then email draft.
- The color system is light, slate-based, and uses amber for the anomaly callout.
- The responsive model is single-column on mobile and two-column on desktop.
- Accessibility rules are explicit, including contrast, keyboard focus, and 44px touch targets.

### Decisions deferred
- Exact chart library choice, because the plan already constrains the layout well enough for implementation.
- Exact email composer interaction model, because the content and hierarchy matter more than the editing chrome for this demo.
- Visual mockups, because the design binary is not available in this workspace.

### Overall design score
4/10 → 8/10
