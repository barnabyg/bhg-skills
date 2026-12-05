---

name: minimax-ref2va

description: Build a MiniMax H3 Ref2VA (full-reference mode) prompt from supplied reference images, video, and/or audio plus a short description of the target video, following the project's MiniMax prompt-writing guides. Use when the user invokes /minimax-ref2va or wants character/scene/style/audio references carried into a generated video.

---



# MiniMax H3 — Ref2VA Prompt Builder (Full-Reference Mode)



Convert the user's reference assets (images, videos, audio) + intent into a complete **full-reference mode** prompt with all six sections in this order:



```text

subject_definitions:

...



summary: [task type] ...



retention_analysis:

...



detailed_description:

...



overall_soundscape: ...



non_diegetic_music: ...

```



Write all six sections in English; preserve the original language only for dialogue/lyrics inside `<d>` and for text visibly present in the scene.



## Step 1 — Consult the guides



- `VIDEO_PROMPT_WRITING_GUIDE_ref_en.md` — the full-reference format: reference labels, task types, retention markers, section rules, and the complete example. This is the primary reference.

- `VIDEO_PROMPT_WRITING_GUIDE_base_en.md` — the shared shot/camera/speaker/dialogue rules that `detailed_description` must follow.



## Step 2 — Inventory assets and choose task type(s)



Number assets in supply order: `<Picture N>`, `<Video N>`, `<Audio N>`. Choose task type(s); combine with ` + ` when multiple apply, never repeat a type:



| Task type | When to use it |

| --- | --- |

| `keyframe completion` | An image serves as a concrete frame anchor (first frame, keyframe, last frame) |

| `reference generation` | An asset guides a character, scene, style, action, or camera without being a frame or the source being edited/continued |

| `video editing` | An existing video is directly modified |

| `video continuation` | New content continues from an existing video |

| `audio reuse` | The same audio signal is reused in full or in part |

| `audio reference` | Only timbre, music style, dialogue/lyric content, beat, or texture is referenced |



## Step 3 — Write the six sections



**subject_definitions** — one line per referenced item that must be tracked separately; state what the label denotes, its reference role, and the main features to follow.

- `<Subject N>` = reusable visible content (people, animals, objects, scenes, clothing/props, styles/actions/poses). Cite source assets inside the definition: `<Subject 1> is the woman in <Picture 1>, with long dark hair and a blue cardigan.` If an image only defines a subject, do not give it a standalone line.

- Standalone `<Picture N>` only when the image itself is a frame anchor or storyboard reference.

- `<Video N>` = whole-video relationships (edit source, continuation start point, camera/cut/rhythm structure).

- `<Audio N>` = copied or referenced audio; if it maps to a speaker, reuse that speaker's global ID: `<Audio 1> is the voice-timbre reference for <Subject 1> (S1).`



**summary** — begins with the task-type prefix in brackets, then describes main subjects, shot flow, and asset roles using only already-defined labels. Do not introduce new labels here.



**retention_analysis** — one line per label, each with a fixed relationship marker:

- Visual: `fully_preserved` / `partially_preserved` / `attribute_transfer` / `weak_reference`

- Audio: `fully_copy` / `partially_copy` / `reference` / `weak_reference`

- Entry format: `<Subject 1> (appears in [Shot 1], [Shot 3]): fully_preserved - ...` · `<Audio 1>: reference - ...`



**detailed_description** — the main body, in playback order:

- Open with one or two English sentences establishing style before `[Shot 1]`.

- Follow the base guide's shared rules: `[Shot 1]` has no timestamp; later shots `[Shot N] At MM:SS.mmm`; camera movement as natural English (type, amplitude, speed); speakers `(S1)`, ...; dialogue `<d>[Language] ...</d>` in its original language; `<scenetrans>`/`<cutoff>` for speech crossing a cut or truncated at the end.

- Insert reference labels at first clear appearance and where their roles apply; reuse them without redefining. Frame anchors in natural phrasing: "the shot begins from <Picture 1>". A referenced subject who speaks is written `<Subject N> (Sx)`.

- For generation tasks target ~350–500 words; dialogue-dense content prioritizes fitting the complete spoken timeline over word count.



**overall_soundscape / non_diegetic_music** — shared definitions (ambience + physical sounds vs. audience-only music). When reference audio is involved, state its copy/reference relationship in the section matching the audible layer. Never repeat dialogue here.



## Output



One code block containing all six sections, followed by a short **Assumptions** list: which asset maps to which label, the task type(s) chosen, and anything you invented. Offer to adjust any element.
