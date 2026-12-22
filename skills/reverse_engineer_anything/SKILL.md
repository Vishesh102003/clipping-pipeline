# Reverse Engineer Anything

## Scope the investigation first

- Name the exact target and question before touching tools. Write down the artifact path or URL, the feature or behavior in question, and what a good answer looks like, such as an explanation, evidence, or a rebuilt version.
- Confirm the user has the artifact legitimately and the goal is understanding, interoperability, security review of their own software, or building their own version. Refuse work whose point is bypassing licensing, DRM, paywalls, authentication, or anti-cheat, stealing credentials or data, or cloning a product to pass it off as the original.
- Treat the target as untrusted. Run unknown binaries only in a sandbox or VM, never with the user's real accounts, keys, or network access, and prefer static inspection over execution.
- Keep analysis local by default. Do not upload the artifact, its strings, or extracted code to hosted services, and strip secrets, tokens, and personal data from every report and snippet.

## Use REA when it fits

- Prefer REA from morluto/rea when it is installed, because it gives one CLI and MCP surface across native binaries, JavaScript and Electron apps, .NET assemblies, websites, Android apps, firmware, and recorded runtime or network activity.
- Get REA only from the morluto/rea GitHub repository, rea.tools, or the rea-agents npm package. Do not run install scripts piped from unknown mirrors, and do not run setup that installs system tools or registers MCP servers without the user's explicit approval for that step.
- Check the environment before promising REA results. REA setup targets macOS with a current Node.js, and deep native analysis needs a licensed decompiler such as Hopper, or Ghidra or IDA if the user already has one. On a Linux VM without those, say so plainly and fall back to the local tools below.
- Use the one-off CLI form for a single question when available, such as analyzing an extracted JavaScript or Electron app tree with JSON output, and save the structured result as evidence. Run the doctor command first when an integration looks broken instead of guessing.
- Never claim REA recovered original source code. It recovers readable clues, pseudocode, strings, names, and module relationships, and the report must separate observed evidence from inference.

## Fall back to safe local inspection

- Start with file type, hashes, size, and metadata using read-only tools, then strings, symbols, imports, and embedded resources. Record exact commands and outputs so the finding is reproducible.
- For JavaScript and Electron targets, inspect the bundle structure, package metadata, source maps when present, routes, IPC channels, and native add-on relationships before reading minified code line by line.
- For websites, inspect page structure, scripts, and network observations from public pages or the user's own session. Do not scrape behind logins the user did not authorize, and do not harvest other people's data.
- For native binaries, use a decompiler the user is licensed for and read function dossiers around the feature in question. Follow call references from user-visible strings, error messages, and API names instead of reading the whole program.
- For APK, .NET, firmware, and WASM targets, decode manifests and metadata first, then decompile only the modules tied to the question. Keep extracted trees in a scratch folder outside any repository that will be published.

## Build the evidence record

- Keep an evidence log for every claim. Each entry names the artifact, the tool and command, the location such as a function, module, string, or request, what was observed, and how confident the conclusion is.
- Mark each finding as observed, inferred, or unknown. A plausible story with no pointer into the artifact is a guess, and the report must label it that way.
- Cross-check a finding with a second angle before building on it, such as a string plus a call site, or a network request plus the module that sends it. One clue is a lead, not a conclusion.
- Note the limits of the examination, including packed or obfuscated code, missing symbols, server-side logic that cannot be seen locally, and versions or platforms not tested.

## Rebuild clean, do not copy

- Rebuild the feature from the observed behavior and interface, in the user's stack and style. Write original code that matches the behavior, and do not paste decompiled code, assets, text, or branding into the user's product.
- Start from the smallest working slice that proves the mechanism, test it against the observed behavior, then expand. Keep a test list drawn from the evidence log so regressions are visible.
- Respect licenses and terms for any open-source parts found inside the target. Attribute where required, and flag proprietary components that must be replaced rather than reused.
- Present the result as what the feature does, how it works with evidence, what was rebuilt, what differs, and what remains unknown. Offer the evidence log as a file when the investigation was long.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask the user for a screen recording, HAR capture, or the exact version of the app when the artifact alone cannot answer the question. Runtime evidence often settles what static inspection cannot.

- Search public documentation, changelogs, and open-source equivalents before deep decompilation. Many features are documented or already rebuilt openly, and that route is faster and cleaner.
