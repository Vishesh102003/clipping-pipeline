# Messaging Voice and Coverage

This amendment adds three things to the shipped messaging skill, which still supplies everything else: coverage that matches the ask, a voice built across many chats and matched to each recipient, and batched approvals with honest reporting.

## Match coverage to the ask

- Treat words like all, everyone and full history as a coverage requirement. Page through the whole thread or inbox the connector allows, and report how many messages, threads and pages you actually read, with the date range they cover.

- State the sample plainly when a limit, error or rate stop cuts coverage short. Never present a recent page or a capped sample as the full history, and never answer a full-history question from the first page alone.

- Build a picture of the user's style from many chats, not the longest or loudest one. An outlier thread with heavy banter, slang or roasting is one mode among several, not the template for everyone else.

- Classify each recipient's chat before writing, using that thread's own history. Common modes include banter, link or reel sharing with short reactions, ordinary conversation, and softer or more formal chats, and the same user can use a different mode with each person.

- Show the numbers behind a style or behaviour claim, such as chats sampled, messages per chat and how many chats fall in each mode. A claim drawn from one person does not describe the user's other relationships.

## Write in the user's voice, enhanced

- Use plain chat formatting when sending as the user. Skip headings, bold, bullet lists and essay-length paragraphs unless that thread itself uses them, because polished formatting is the fastest tell that the user did not type it.

- Mirror the observed shape of the user's messages in that mode, such as burst length, casing, language mix and how often they use slang or emoji. Keep signature words at the density that thread shows rather than in every line.

- Enhance instead of copying. Add a callback to something real in that thread, make the sharp line cleaner, and write links, times and plans clearly, while keeping the message recognisably the user's.

- Match the other person's energy in that thread. Tease or roast only where the history shows it is mutual with that person, and never import banter from another chat into a quieter one.

- Read any saved style guide for the user before drafting, and check the draft against the recipient's mode in it. Update the guide when the user corrects the voice, in the same turn.

## Batch approvals and report honestly

- Combine the actions the user asked for in one message into a single batch where the connector allows it, so one approval covers the batch instead of a card per send or reaction. Prepare the whole batch before starting it.

- Add no extra confirmation question in chat on top of a connector approval card for an action the user already requested. The card is the confirmation.

- Verify a permission setting exists before telling the user to change it, from the connector doc, the app documentation or a screenshot the user shared. Never promise that a note in memory, or a setting you have not verified, removes approval cards, and never direct the user to an Allow option that may only be Ask or Deny.

- Stop the batch when the user declines an approval, and report exactly what sent, what failed and what remains. Never retry a declined batch or resubmit original text after an edited send fails.

- Respect platform rate limits inside a batch. When a limit stops the work, report the count completed and remaining, save progress so nothing repeats, and offer a scheduled continuation rather than pushing past the limit.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Draft the message for the user to paste when the channel cannot send as them, keeping the same per-recipient voice and plain formatting.

- Ask which mode or tone the user wants only when the thread history is too thin to classify, and say that is why you are asking.
