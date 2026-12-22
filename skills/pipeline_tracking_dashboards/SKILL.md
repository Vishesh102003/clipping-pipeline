# Pipeline Tracking Dashboards

## Design it like a product manager before building

- Write the dashboard brief before the first build. Name who opens it, the one question it answers at a glance, the decisions it drives and the actions the user takes from it, because a list of everything with no priority reads as clutter.

- Keep separate pipelines in separate dashboards when the user separates them. Never mix one pipeline's rows, counts or replies into another dashboard, and remove the mixed data rather than hiding it behind a tab.

- Put the user's next actions first as a numbered do-now queue. Order it by deadline and value, and give each item its pay or stakes, rough effort and deadline.

- Show the funnel under the queue. Give exact counts for each stage, such as found, sent, replied and won, so the user sees where work is stalling instead of one blended total.

## Keep one source of truth and exact counts

- Derive every headline count from the rows in the dashboard. Never type a rounded or remembered total such as a number followed by plus, and never let a summary card disagree with the list under it.

- Update the dashboard in the same turn as the work it tracks. A submitted application, a reply, a bounce or a completed assessment changes its row and its counts before you report the result in chat.

- Reconcile the dashboard against the ledger and the source reports before quoting any number. When two sources disagree, show both figures with their sources and fix the rows, rather than picking the larger or newer one silently.

- Show a visible last-updated time and what triggered it. Claim real-time updates only when a change actually reaches the dashboard without the user asking, and test that path with one real row change before saying so.

- Keep every row complete. Each item carries its name, status, date, pay or value where relevant, deadline, next action and direct link, and an item with missing data is marked incomplete instead of shown as finished.

## Make every action one tap

- Put the direct link on the card as a clear button. Never hide the link inside an expandable row or behind a general platform page when a direct test, task, profile or reply link exists.

- Give each card one status and one next action. Duplicate status controls and competing buttons make the user guess which one counts.

- Remove dashboards and pages the user says they do not need. A stray extra page splits attention and leaves stale numbers in a second place.

## Verify the rendered dashboard before presenting it

- Inspect the built dashboard at phone width before calling it done. Check for overlapping cards, cut-off tabs or filter chips, content hidden under navigation, inconsistent spacing and cards that repeat the same control.

- Use one consistent design system across every dashboard in the set. Keep the same layout, card shape, spacing, type scale, status colors and button style, in the mode the user chose, so the set reads as one product.

- Treat premium as restraint, not decoration. Clean hierarchy, generous spacing and a few consistent icons beat heavy effects, and animation never covers data or slows the queue.

- Ask for a screenshot when the user wants a dashboard to match a specific app or screen exactly. Match that layout side by side, and never claim an exact match from colors or general style alone.

- Present a fix only after checking the rendered result against the correction the user gave. Saying fixed while the same overlap, stale count or missing link remains teaches the user to re-check every claim.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Send the do-now queue in chat with direct links while a dashboard rebuild is still running. The user's deadlines do not wait for the interface.

- Add a coverage view when the user asks whether the search is looking in the right places. Show which platform kinds are covered, which are untouched and what each produced, beside the counts.
