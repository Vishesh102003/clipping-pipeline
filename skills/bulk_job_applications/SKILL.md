# Bulk Job Applications

## Start at the scale and breadth the user asked for

- Extract the working constraints before applying anywhere. Note the location rule, the pay floor for each kind of work, the role families in scope, how far beyond the resume title the user is willing to go, any target count or deadline, and the preferred sign-in method.

- Treat words like all, everywhere, any role and as soon as possible as the scope, not as enthusiasm to trim, unless the user named a narrower scope. A shortlist of a few best matches in the resume title alone is a different, smaller task, and the user will have to push it wider.

- Build a platform matrix across kinds of source before the first application. Cover AI training and data annotation platforms, freelance and contract marketplaces, remote job boards, general job boards, startup boards and direct company boards, and search for smaller or less crowded platforms as well as the obvious names.

- Discover new platform kinds yourself instead of waiting for the user to surface them. Search beyond job boards for paid categories the user can do, such as language and conversation work, voice and data collection, user research panels, product testing and customer support pools, and verify each on its official site before applying.

- Apply a changed constraint the moment the user changes it. When the user lowers or removes a pay floor, widens role families or adds a category, update the matrix and the running tasks in the same turn instead of filtering by the old rule.

- Order the matrix by speed to paid work. Put direct roles with no assessment first, then assessment-gated roles with high pay, then talent pools and proper full-time roles.

- Apply truthfully to adjacent roles. Use only skills and experience the user claims or the resume shows, tailor the pitch to the role, and never invent grades, years, employers or credentials to clear a form.

- Ask only for facts that block a submission, and batch them into one short list. Keep applying everywhere that is not blocked while waiting for the answer.

- Keep a named scope named. When the user names specific companies, locations or platforms, check only those and go deep inside them, and do not widen to other employers or places until the user asks.

## Run in parallel without losing the count

- Open a ledger at the start and update it as work lands. Record the platform, role, pay, and a status that separates submitted applications from bids, ready profiles, pending assessments, blocked sign-ins and items waiting on the user.

- Run platforms in parallel with separate `browser.browse` tasks so one stuck sign-in never stalls the rest. Carry the full constraints and the resume facts into each task, since a browser task cannot see the conversation.

- Report progress as numbers from the ledger, split by status. A vague update forces the user to ask how many are done, and a single blended count hides how much is only a profile or a bid.

- Watch the target count against work still in flight. Stop launching new applications as the count approaches a cap the user set, because parallel tasks that land after the cap overshoot it.

- Stop everything at once when the user says enough or stop for today. Close or cancel the running work, report anything that submitted before the stop took effect with the honest final count, and do not schedule, resume or keep runs going in the background unless the user asks for that.

- Never convert keep applying now into a scheduled job. Scheduling is a separate choice the user makes, not a way to pace work they asked to run immediately.

## Keep the queue labeled and verify before reporting

- Use the user's preferred sign-in method on every platform that offers it, and state that preference in each browser task. When a platform does not offer it, name the platform and the available alternative before asking the user to act.

- Label every approval card, popup and code request with the platform, the purpose and what happens next. The user may face several at once, and an unlabeled request reads as a card they cannot find.

- Send sign-in prompts to the device the user named and confirm the prompt arrived there. When the user reports no prompt, resend it to that device and say so, rather than assuming another device they own received it.

- Trigger a fresh labeled card when the user says they cannot find one. Do not tell them to scroll up and hunt for an earlier card while other platforms wait.

- Never ask for a bare code. Name the platform and the step it unlocks, and when the user sends a code while more than one platform is waiting, confirm which platform it belongs to instead of guessing and entering it in the wrong place.

- Keep the user's own queue short and explicit. Approvals, codes only they receive, identity checks, assessments and interviews belong on it, and everything else stays with you.

- Prepare the user for assessments and interviews instead of taking them. Build a prep pack in priority order, and warn before any one-shot assessment with no retake so the first attempt is a prepared one.

- Give the direct link to each test, task or profile step, not a general platform page. When the user defers the remaining tests, list them by name, keep them intact for the day they chose, track status changes on the one already submitted, and do not push the deferred tests that night.

- Verify a profile change before reporting it done. Reload the saved profile and check the fields are visible, including soft skills beside technical ones when the user asked for both, because an unsaved edit reported as added sends the user hunting for work that is not there.

- Read all of the inbox or message threads when the user asks for a review, not a recent sample. A missed questionnaire or reply can be the one with a deadline.

## Finish with a dashboard and next steps

- Deliver a dashboard or list of everything when the push ends or the user asks for status, following [Pipeline Tracking Dashboards](~/workspace/custom-skills/pipeline_tracking_dashboards/SKILL.md) for its counts, queue and layout. Group it by submitted, bids, profiles ready, assessments pending, blocked and waiting on the user, with the count for each group reconciled against the ledger.

- Give each pending assessment its platform, pay, deadline and rough effort, ordered by deadline and value. That order is the user's next-steps list, so make it usable without reopening every platform.

- Name uncertainty honestly. Mark applications whose submission could not be confirmed, platforms that hit a limit or a lock, and counts that moved after the last report, rather than presenting a clean total the evidence does not support.

- State the realistic odds once, in plain terms. Advertised hourly rates are usually the top of a range, pool membership guarantees no project, volume guarantees nothing by a date, and no legitimate platform charges the user to apply.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Add referral and direct outreach routes beside platform applications when the user wants speed. A referral into a contract role often moves faster than another open application in a crowded pool.

- Widen role families before suggesting a lower pay floor. Adjacent roles the user can genuinely do usually add more real options than the same role at pay they already ruled out, and a lower-paid direct role with no assessment is worth naming separately when the user asks for fast income.

- Reuse one verified profile summary across platforms and tailor only the opening lines per role. Consistent facts prevent contradictions between applications, and the saved time goes into more submissions.
