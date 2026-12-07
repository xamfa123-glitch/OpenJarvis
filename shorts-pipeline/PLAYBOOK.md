# Cutout Shorts daily playbook

Channel: Cutout Shorts (@cutoutshorts-t4n), channel id UCzwJVl7ccKmtbL28zKwbWtQ.
Upload path: Zapier connector, YouTube app (selected_api YouTubeV4CLIAPI), action `upload_video`
(tool_name `youtube_upload_video`). The `video` field must be a PUBLIC mp4 URL: push the mp4 to a
branch of xamfa123-glitch/OpenJarvis and use
`https://raw.githubusercontent.com/xamfa123-glitch/OpenJarvis/<branch>/<path>`.

## What to make (from the growth plan)
- Subject people already know and search for: classic books, myths, fairy tales, famous real events.
  Tie to something popular now when it fits (anime, films, games). No anonymous anecdotes.
- 30 to 45 seconds. The twist is the FIRST line. 8 to 10 short sentences.
- Every claim must be true; check facts with web search before rendering.
- End with a question viewers answer in comments (e.g. "Comment 1 or 2").
- Each video gets its own cut-out characters and props; never reuse the same scene layout.
- Never use footage, art or music you don't own. Everything is drawn in code.

## How to render
1. Copy `pinocchio/` to a new folder. Edit `lines.json` (one sentence per item).
2. TTS: kokoro-onnx in a venv (`pip install kokoro-onnx soundfile`), model files from
   https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
   and .../voices-v1.0.bin (huggingface is blocked). Run tts.py → vo.wav + timing.json.
3. Rewrite the cut-out drawing functions and the per-sentence scene block in render.py for the new
   story. Keep: paper background, white-bordered cut-outs with shadow, wobble/pop/slide motion,
   3-word bold captions at y=1500, small title at top (font size so it fits 1080 px).
4. Run render.py, look at the chk_*.png frames, fix anything cut off or overlapping.

## Upload
- Title: under 70 chars, names the famous subject and the twist. Description: 2 lines naming the
  work, author, characters + 4-5 hashtags incl. #Shorts. tags list, default_language en,
  made_for_kids false, notify_subscribers false while private.
- privacy_status: `private` until 2026-12-14 (Vilnius time); from 2026-12-14 on, `public`.
- Check the channel's existing titles first (Zapier `find_video`, channel_id above, order date,
  max_results 50) and never repeat a subject.
