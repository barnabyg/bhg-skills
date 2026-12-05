---

name: minimax-i2va

description: Build a MiniMax H3 I2VA (image-to-video with audio) prompt from a supplied first-frame image plus a short description of how the scene develops, following the project's MiniMax prompt-writing guides. Use when the user invokes /minimax-i2va or wants to animate a reference image as the video's first frame.

---



# MiniMax H3 — I2VA Prompt Builder



Convert the user's first-frame image + intent into a complete **I2VA** prompt (image → video + audio; the supplied image is the actual first frame at 0.00 seconds).



## Step 1 — Consult the guide



Before writing, retrieve and follow the project guide `VIDEO_PROMPT_WRITING_GUIDE_base_en.md`, especially:

- "Final Prompt Structure" — the fixed I2VA instruction line.

- "How to Incorporate Keyframes → I2VA: Begin from the Image and Develop Forward"

- "Cases → Case 2: I2VA" — the model for tone, detail level, and pacing.



## Step 2 — Anchor on the first frame



If the user attached an image, establish its key content: subject appearance, clothing, colors, composition, setting, lighting. If no image is available yet, anchor everything to `<Picture 1>` and ask the user for a brief description of it (or keep invented details minimal and flag them as assumptions). Then extract the intended development from the user's request and fill gaps with consistent defaults.



## Step 3 — Write the prompt in exactly this structure



```text

For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.



integrated_multimodal_description: [Shot 1] ...



overall_soundscape: ...



non_diegetic_music: ...

```



### Hard format rules (from the base guide)



- The instruction line above is fixed — copy it verbatim as the first line of the prompt, followed by one blank line before the core fields.

- Body structure: **first-frame anchor → action onset → continuous development → result or reaction**.

- Open `[Shot 1]` with style + composition, then restate the image's anchors and what must stay consistent (identity, clothing, colors, key objects, spatial relationships), e.g. "the young woman shown in <Picture 1> remains beside the rain-covered train window, preserving her appearance, clothing, seat position, and the carriage layout."

- Then describe the next action developing forward from that anchor. Shared shot rules apply: `[Shot N] At MM:SS.mmm` for later shots, cut phrasing, camera movement in natural English with type/amplitude/speed.

- Speakers `(S1)`, ... and dialogue `<d>[Language] ...</d>` follow the shared rules.

- `overall_soundscape` (ambience, physical sounds, non-verbal human sounds) and `non_diegetic_music` (audience-only music) follow the shared definitions.



## Output



One code block containing only the final prompt, followed by a short **Assumptions** list. Offer to adjust any element.
