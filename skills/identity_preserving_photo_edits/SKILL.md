# Identity Preserving Photo Edits

## Choose the edit route before generating

- Separate what must stay identical from what may change before the first edit. Treat face shape, eyes, nose, mouth, smile and teeth, hairstyle, beard or fur pattern, glasses and body build as identity, and treat outfit, background, filter, crop and lighting as the changeable parts unless the user says otherwise.

- Use the original pixels when identity must not change at all and the change allows it. Filters, grain, clarity, crops and a background swap behind a full subject cutout belong in code with `muse.exec`, because they can leave the subject untouched.

- Say plainly before the first generated version that `media.image_gen` redraws the whole image and cannot copy a face exactly, whenever the user asks for the exact same face together with a generated change such as a new outfit, pose, angle or scene. Offer the exact pixel route where one exists, and generate anyway when the user insists on generation.

- Pass only the images the edit needs to `media.image_gen`, and name each one by its position in the prompt. Keep the reference that carries the identity, the reference that carries the outfit or background, and any example of the wanted look distinct, so one reference does not silently override another.

- Take outfits, hairstyles and backgrounds from the user's own reference photos when they ask for their real ones. Do not substitute a generic outfit, a different color or a stock hairstyle and present it as theirs.

- Change the face angle only a little when the user asks for a slight turn. A large turn redraws the nose, jaw and smile and is the fastest way to lose the likeness.

## Verify against the reference before presenting

- Open the result and the identity reference with `muse.read` and compare them before sending anything. Check the smile and teeth, hairstyle, beard or fur density and pattern, glasses, face angle, head size and position, and whether the subject sits naturally in the background light and scale.

- Check the frame as well as the subject. Look for cropped bodies, white borders or grid lines left from a contact sheet, a pasted-looking head, and a background that fights the subject instead of fitting it.

- Count a set before presenting it. When the user asks for all angles, all outfits or a stated number of versions, show every one separately and uncropped, and name any that failed instead of quietly showing fewer.

- Save a finished set in one folder with numbered names when the user asks to keep it, and leave earlier versions unmodified when they ask for a new set. A sheet that gathers the set is an extra, never a replacement for the separate images.

## Present honestly and stop the loop

- Never call a generated result the exact same face, fixed or final. Describe what actually changed, name any identity detail that still differs from the reference, and let the user judge the likeness.

- Change one named thing per retry and keep everything the user already approved. Restating the whole brief each time lets approved parts drift, such as a liked background, outfit or smile changing while another detail is fixed.

- Stop after two generated versions miss the same identity detail and say what the generator cannot hold, instead of sending near-identical retries. Offer the exact pixel route, a different reference photo or a smaller change, and wait for the user's choice.

- Stop at once when the user says to leave it. Do not send another version, a composite or a proactive retry after that, however close it looks.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask for one clear front-facing reference in good light when every version drifts. A sharper identity reference improves likeness more than another retry from a poor one.

- Shrink the change when likeness keeps breaking. Keeping the original background or outfit and changing only the filter, crop or lighting preserves far more identity than changing everything at once.

- Build a contact sheet only after the separate images pass the identity check. Sheet borders and grid lines then never reach the images the user keeps.
