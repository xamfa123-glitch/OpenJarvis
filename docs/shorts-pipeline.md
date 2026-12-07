# Shorts pipeline: topic to posted Short

Goal: post 2 Shorts a day on Cutout Shorts in the channel's best-performing
style (famous myth and literature subjects, 30 to 45 seconds, twist first).

## Flow

```
topic queue ──> script (LLM) ──> render (MP4) ──> upload (Zapier YouTube)
 topics.json     script.json      short.mp4        video URL in run.json
                 lines.json
```

| Stage  | Code                                   | Status |
|--------|----------------------------------------|--------|
| Topic  | `openjarvis/shorts/topics.py`          | Done. File-backed queue seeded with 20 twist-first subjects. A topic is marked used only after a successful run. |
| Script | `openjarvis/shorts/script.py`          | Done. Prompts the configured OpenJarvis LLM with the channel style guide, validates length (70 to 130 words, 6 to 12 lines, twist line under 14 words) and re-asks with feedback up to 3 times. |
| Render | `render_short(script: dict, out_path, **opts) -> Path` | Plug-in. Default `openjarvis.shorts.render:render_short` (branch `claude/project-thread-sa1c7d`). Being made reusable from `shorts-pipeline/pinocchio` (Kokoro TTS + PIL cut-outs + ffmpeg). |
| Upload | `upload_short(video_path, title, description, tags, privacy="private") -> str` | Plug-in. Default `openjarvis.shorts.upload:upload_short`. Hosts the MP4 at a public URL and calls the Zapier YouTube Upload Video action. |

Render and upload can be swapped without code changes using
`--renderer module:function` / `--uploader module:function` or the
`JARVIS_SHORTS_RENDERER` / `JARVIS_SHORTS_UPLOADER` env vars. Until they are
installed, a run that needs them stops with a clear "not installed" message;
`--until script` works today.

`script.json` is the renderer input: `title`, `hook` (the twist line) and
`scenes`, each with `narration` plus optional `props` (emoji drawn as paper
cut-outs), `stamp` (e.g. "1881"), `motion` (pop, slide, drop, swing, rain,
cards) and `bg` (warm, dark, blue, red). The LLM is asked for all of these.
`lines.json` is the plain list of narration lines the Pinocchio scripts read.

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

1. Plug in the reusable renderer and Zapier uploader once they land.
2. Uploads default to private. Switch to public only once a few runs look right.
3. Optional: an LLM step that refills the topic queue when it runs low.
4. Optional: a fact-check pass on the script before rendering.
