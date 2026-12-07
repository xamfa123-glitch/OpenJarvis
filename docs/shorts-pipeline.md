# Shorts pipeline: topic to posted Short

Goal: post 2 Shorts a day on Cutout Shorts in the channel's best-performing
style (famous myth and literature subjects, 30 to 45 seconds, twist first).

## Flow

```
topic queue -> script (LLM) -> media (Artlist) -> render (MP4) -> upload (Zapier YouTube)
 topics.json    script.json     clip/audio per     short.mp4      video URL in run.json
                lines.json      scene
```

| Stage  | Code / contract | Status |
|--------|-----------------|--------|
| Topic  | `openjarvis/shorts/topics.py` | Done. File-backed queue seeded with 20 twist-first subjects (facts to double-check before going public). A topic is marked used only after a successful run. |
| Script | `openjarvis/shorts/script.py` | Done. Prompts the configured OpenJarvis LLM with the channel style guide, validates length (70 to 130 words, 6 to 12 lines, twist line under 14 words, a `video_prompt` on every scene) and re-asks with feedback up to 3 times. |
| Media  | `fetch_media(script: dict, out_dir) -> dict` | Plug-in, optional (`--media` / `JARVIS_SHORTS_MEDIA`). Should generate each scene's `video_prompt` with Artlist and fill `clip` (or `image`) and `audio` paths, plus optional `music`. Blocked until Artlist has credits. |
| Render | `render_short(script: dict, out_path, **opts) -> Path` | Plug-in. Default `openjarvis.shorts.render:render_short` (branch `claude/project-thread-sa1c7d`): assembles Artlist footage, voice-over, captions and music. Without media it falls back to Kokoro and a dark plate (dry runs only). |
| Upload | `upload_short(video_path, title, description, tags, privacy="private") -> str` | Plug-in. Default `openjarvis.shorts.upload:upload_short`. Hosts the MP4 at a public URL and calls the Zapier YouTube Upload Video action. |

`script.json` is the renderer input: `title`, `on_screen_title`, `hook` (the
twist line) and `scenes`, each with `narration` and `video_prompt` (cinematic,
photoreal, vertical), plus `clip` / `image` / `audio` once media has run.
`lines.json` is the plain list of narration lines.

Until a stage is installed, a run that needs it stops with a clear "not
installed" message; `--until script` works today.

## Commands

```
jarvis shorts topics list
jarvis shorts topics add "Medusa: she was punished for something done to her"
jarvis shorts run --until script            # write a script only
jarvis shorts run --topic "..." --privacy private
jarvis shorts schedule --at 10:00 --at 18:00 --tz Europe/Vilnius
jarvis scheduler start
```

`jarvis shorts schedule` creates cron tasks in the existing OpenJarvis
scheduler with metadata `{"action": "shorts_run", ...}`. The scheduler runs
these through the pipeline directly instead of sending a prompt to an agent.
Runs are written under `~/.openjarvis/shorts/runs/<timestamp>-<slug>/`
(override with `JARVIS_SHORTS_HOME`).

## Open items

1. Plug in the renderer and Zapier uploader once they land, and write the
   Artlist media step once Artlist has credits.
2. Uploads default to private. Switch to public only once a few runs look right.
3. Optional: an LLM step that refills the topic queue when it runs low.
4. Optional: a fact-check pass on the script before rendering.
