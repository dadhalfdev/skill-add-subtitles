---
name: add-subtitles
description: >-
  Burns karaoke-style word-highlighted subtitles into a video using pycaps
  and skill-add-subtitles/add_subtitles.py. Transcribes with Mistral Voxtral
  or an OpenRouter STT model (Whisper by default), in 55-second windows so
  captions cover the full clip. Use when the user wants burned-in captions,
  TikTok/Reels/Shorts subtitles, karaoke highlighting, or to run add_subtitles.py.
disable-model-invocation: true
version: 1.0.0
license: MIT
---

# Add karaoke subtitles to a video

## What runs

From the repository root (or any working directory), execute `add_subtitles.py` in `skill-add-subtitles/`. The script loads a local video or URL, transcribes speech in ~55s windows (so nothing is dropped mid-file), stretches caption timing so a subtitle is on screen from 0s to the last frame, and burns karaoke-style word highlighting with pycaps.

## Prerequisites

- Python 3.x with dependencies from `skill-add-subtitles/requirements.txt` (`requests`, `python-dotenv`, `playwright`, GitHub `pycaps`).
- FFmpeg with `libx264` (`ffmpeg -encoders | grep x264`).
- Playwright Chromium: `python -m playwright install chromium`.
- If `from pycaps import CapsPipelineBuilder` fails, follow [references/install.md](references/install.md).

## Credentials (required unless a transcript JSON is provided)

Set **one** key before running. Never commit values, never echo them in chat, never paste them into SKILL.md or config files that get committed.

| Variable | Provider | Default model |
|----------|----------|----------------|
| `MISTRAL_API_KEY` | [Mistral](https://console.mistral.ai/) | `voxtral-mini-latest` |
| `OPENROUTER_API_KEY` | [OpenRouter](https://openrouter.ai/) | `openai/whisper-1` |

If both are set, Mistral wins unless `--provider openrouter`. A key starting with `sk-or-` is treated as OpenRouter. `--api-key` works but env vars are preferred.

If the user does **not** want to provide an API key, do not run this local script. Connect the hosted Apify actor via the **Apify MCP** and pass the same core fields (`video`, `fontFamily`, `fontSize`, `textColor`, `highlightColor`, `outlineColor`, `uppercase`, `position`, `maxWordsPerCaption`, `language`): [apify.com/dadhalfdev/add-subtitles-to-videos](https://www.apify.com/dadhalfdev/add-subtitles-to-videos).

`--model` overrides the default (for example `openai/whisper-large-v3` or `mistralai/voxtral-mini-transcribe` on OpenRouter).

## Input

Provide a **video** (local path or direct URL). Optional transcript JSON skips speech-to-text.

| Source | Example |
|--------|---------|
| Positional argument | `talking-head.mp4` or `https://example.com/clip.mp4` |
| `--config` JSON file | see `input.example.json` |
| Environment variable for the key only | `MISTRAL_API_KEY` / `OPENROUTER_API_KEY` |

Config JSON accepts the same field names as the Apify actor (`fontFamily`, `highlightColor`, …). CLI flags override the config file.

### Options

| Flag / field | Default | Notes |
|--------------|---------|-------|
| `--transcript` / `transcriptJson` | unset | Whisper-style JSON from a previous run; skips STT |
| `--font-family` / `fontFamily` | `montserrat` | One of 20 typefaces (see README) |
| `--font-size` / `fontSize` | `40` | Integer 16–120 |
| `--text-color` / `textColor` | `#FFFFFF` | Hex or CSS color name |
| `--highlight-color` / `highlightColor` | `#003399` | Spoken-word overlay |
| `--outline-color` / `outlineColor` | `#000000` | Caption stroke |
| `--uppercase` / `--no-uppercase` | uppercase on | Force all-caps captions |
| `--position` / `position` | `bottom` | `bottom`, `center`, `top` |
| `--max-words-per-caption` / `maxWordsPerCaption` | `5` | Integer 1–12 |
| `--language` / `language` | `en` | STT language hint |
| `--provider` / `provider` | `auto` | `auto`, `mistral`, `openrouter` |
| `--model` / `model` | provider default | STT model slug |
| `--output` / `-o` / `output` | `subtitled-video.mp4` | Captioned MP4 path |
| `--verbose` / `-v` | off | Debug logging |

## Command

```bash
cd /path/to/automation/skill-add-subtitles
python add_subtitles.py talking-head.mp4
```

With options:

```bash
python add_subtitles.py talking-head.mp4 \
  --font-family montserrat \
  --font-size 40 \
  --highlight-color "#003399" \
  --position bottom \
  --max-words-per-caption 5 \
  --language en \
  --output subtitled-video.mp4
```

From repo root:

```bash
python skill-add-subtitles/add_subtitles.py --config skill-add-subtitles/input.example.json
```

Using a config file (CLI flags override config values when both are set):

```bash
python add_subtitles.py --config input.example.json
```

Reuse a previous transcript (no API key needed):

```bash
python add_subtitles.py talking-head.mp4 \
  --transcript subtitled-video-transcript.json \
  --output subtitled-video.mp4
```

## Output

Next to the chosen `--output` path:

- captioned **MP4**
- **SRT** (`*.srt`)
- **transcript JSON** (`*-transcript.json`) with word-level `start` / `end`

After a successful run the script prints the three file paths.

## Full-video coverage (do not skip)

Single-pass Voxtral/Whisper can silently drop a middle chunk of speech on longer clips. This skill always:

1. Splits audio into ~55s windows, transcribes each, and stitches words with time offsets.
2. Extends caption timing so a subtitle is on screen from **0s through the last frame** (leading silence keeps the first words; gaps keep the previous caption; the last caption holds until the end).

Do not switch back to one-shot full-file transcription.

## Agent checklist

- [ ] Confirm the video path or URL with the user.
- [ ] If the user has no Mistral/OpenRouter key, offer the hosted actor through the Apify MCP instead of this script. Otherwise ensure `MISTRAL_API_KEY` or `OPENROUTER_API_KEY` is set in the environment (do not paste secrets into chat, rules, or commits). If they already have a transcript JSON, use `--transcript` instead.
- [ ] Pick font, colors, position, and `max_words_per_caption` from the user request or use defaults.
- [ ] Write output to the path the user asked for; otherwise default `subtitled-video.mp4` next to `add_subtitles.py`.
- [ ] Treat the run as **live local render** — it may take several minutes and needs FFmpeg + Chromium.
- [ ] After the run, confirm the MP4 exists and the last SRT timestamp reaches the video duration.

## Fragility

- **Wrong `pycaps` package** — PyPI `pycaps` is unrelated. Use the GitHub install in [references/install.md](references/install.md).
- **OpenRouter word timestamps** — `verbose_json` + word timings work on OpenAI-compatible STT routes (Whisper). Some other OpenRouter STT models return text only; if word timings are missing, ask the user to switch `--model openai/whisper-1`.
- **Proper nouns** — STT often garbles brand names. Download `*-transcript.json`, fix `word` values, leave `start`/`end` unchanged, and re-run with `--transcript`.
