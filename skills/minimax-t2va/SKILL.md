---

name: minimax-t2va

description: Build a MiniMax H3 T2VA (text-to-video with audio) prompt from a short description, following the project's MiniMax prompt-writing guides. Use when the user invokes /minimax-t2va or asks for a text-only MiniMax H3 video prompt with no reference image, video, or audio.

---



# MiniMax H3 — T2VA Prompt Builder



Convert the user's short description into a complete, ready-to-paste **T2VA** prompt (text → video + audio; no reference assets).



## Step 1 — Consult the guide



Before writing, retrieve and follow the project guide `VIDEO_PROMPT_WRITING_GUIDE_base_en.md`, especially:

- "Final Prompt Structure" — T2VA has no image-alignment instruction and begins directly with the three core fields.

- "How to Write the Three Shared Core Sections"

- "Cases → Case 1: T2VA" — the model for tone, detail level, and pacing.



## Step 2 — Plan the shots



Extract from the user's input: subject(s), action(s), setting, style, dialogue/voice, sound, length, shot count. Fill gaps with consistent, genre-appropriate defaults (style, camera work, ambience, music). Keep it simple: one to three shots unless the user asks for more. You may add scene, character, action, and sound details that stay consistent with the user's intent.



## Step 3 — Write the prompt in exactly this structure



```text

integrated_multimodal_description: [Shot 1] ...



overall_soundscape: ...



non_diegetic_music: ...

```



### Hard format rules (from the base guide)



- Open `[Shot 1]` with overall style + initial composition, e.g. "Live-action, cinematic, a medium-wide shot frames...". Common styles: Cinematic, live-action, 2D-animated, 3D CG, claymation, watercolor, vintage film.

- Every detail must correspond to something visible or audible: subject appearance and position, scene and key props, actions and reactions, shot changes, speech, synchronized diegetic sound.

- `[Shot 1]` has no timestamp. Later shots begin with a strictly increasing cut time within the video duration: `[Shot 2] At 00:03.500, the camera cuts to...`. Cut phrasing: "the shot cuts to / transitions to / changes to / switches to". A cut should introduce new information (subject, space, state, viewpoint, or time); if only distance or a slight angle changes, prefer camera motion.

- Camera movement is written as natural English inside the shot, including type, amplitude, and speed when relevant ("the camera pushes in with small amplitude at slow speed").

- Vocal sources get stable IDs `(S1)`, `(S2)`, ... with a brief voice description on first use. Dialogue and lyrics are written as `<d>[Language] ...</d>`.

- `overall_soundscape`: ambient sound, physical action sounds, and non-verbal human sounds across the whole video (no dialogue).

- `non_diegetic_music`: background music only the audience hears — state instrumentation, tempo, and dynamic development. If no music is intended, say so plainly.



## Output



One code block containing only the final prompt, followed by a short **Assumptions** list (style, length, shot count, anything you invented). Offer to adjust any element.
