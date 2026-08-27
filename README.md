# 🎬 Add Subtitles to Videos

> Burn karaoke-style captions onto any talking video — word highlighting, your font, your colors. Bring your own Mistral or OpenRouter key. ✨

Give AI agents and automation harnesses a simple way to caption a clip. Point the skill at a **local file or a direct URL**, pick a typeface and highlight color, and get a captioned MP4 plus an SRT and a word-level transcript. Captions stay on screen for the **full video**, not just the first minute of speech.

---

## 🤖 Perfect for

- **Creators:** Caption TikToks, Reels, and Shorts so the hook still lands on mute.
- **UGC and brands:** Subtitle product demos, testimonials, and shoppable clips.
- **Agencies:** Caption client videos from a script instead of editing by hand.
- **Podcasts and YouTube:** Burn captions onto clips, trailers, and audiograms.
- **Courses:** Make lessons readable without the sound on.
- **Avatar videos:** Overlay karaoke-style subtitles on generated talking heads.
- **Agent workflows:** Run it from Cursor, Hermes, or any harness that can call a Python script.

---

## 🚀 What it does

1. 📥 Loads your video (file or URL)
2. 🎙️ Transcribes speech in short windows so no chunk of audio is dropped
3. ⏱️ Stretches caption timing so a subtitle covers **the whole clip**
4. 🎨 Burns karaoke-style highlighting with your font and colors
5. 💾 Writes an MP4, an SRT, and a transcript JSON you can edit and re-run

---

## 🧠 What the skill gives

- 🔑 **Your key, your provider:** Mistral Voxtral out of the box, or any OpenRouter STT model (Whisper by default).
- 📺 **Full-video captions:** Timing is filled from 0s to the last frame — no silent holes in the middle.
- 🎤 **Word highlighting:** The spoken word gets a color overlay, karaoke-style.
- 🔤 **20 typefaces:** Montserrat, Poppins, Oswald, Inter, and friends.
- ✏️ **Fix once, re-render:** Edit the transcript JSON and skip speech-to-text on the next pass.
- 💾 **Three outputs:** Captioned MP4 + SRT + word-level JSON.

---

## 🔑 Credentials

Set **one** environment variable. Never commit it, never paste it into chat.

| Variable | When to use | Default model |
|----------|-------------|---------------|
| `MISTRAL_API_KEY` | Direct Mistral account | `voxtral-mini-latest` |
| `OPENROUTER_API_KEY` | OpenRouter (Whisper or another STT model) | `openai/whisper-1` |

Copy `.env.example` to `.env` and fill in a single key.

If both variables are set, Mistral is used unless you pass `--provider openrouter`.

Don't want to bring an API key? Skip this local script and run the hosted actor through the **Apify MCP** (section below).

---

## 📦 Prerequisites

- Python 3.x
- FFmpeg with `libx264`
- Dependencies from `requirements.txt`:

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

> The `pycaps` package on PyPI is the **wrong** library. This skill installs Franco Zanardi's subtitle renderer from GitHub. If import fails, see `references/install.md`.

---

## 🖥️ Install

Clone the repo into your Hermes skills folder (or any directory you like):

```bash
mkdir -p ~/.hermes/skills/creative
git clone https://github.com/dadhalfdev/skill-add-subtitles.git \
  ~/.hermes/skills/creative/add-subtitles
```

---

## ▶️ Run

```bash
cd ~/.hermes/skills/creative/add-subtitles
python add_subtitles.py talking-head.mp4
```

With style options:

```bash
python add_subtitles.py talking-head.mp4 \
  --font-family montserrat \
  --highlight-color "#003399" \
  --position bottom \
  --output subtitled-video.mp4
```

From a config file (same field names as the Apify actor):

```bash
python add_subtitles.py --config input.example.json
```

Already have a transcript? Skip the API call:

```bash
python add_subtitles.py talking-head.mp4 \
  --transcript subtitled-video-transcript.json
```

---

## 🎨 What you can control

- 🎥 **Video** — local path or direct URL
- 🔤 **Font** — family, size, uppercase on/off
- 🎨 **Colors** — idle text, spoken-word highlight, outline
- 📍 **Layout** — top / center / bottom, words per caption
- 🌍 **Language** — hint for speech-to-text
- 🔌 **Provider** — Mistral or OpenRouter, plus an optional model slug
- 📄 **Transcript** — optional JSON so you can fix wording without re-transcribing

The full flag list lives in `SKILL.md`.

---

## ✅ Verify it worked

Open the MP4: you should see uppercase captions with a highlight jumping from word to word. The SRT's last timestamp should reach the end of the clip.

(Want the nerdy check? Compare `ffprobe` duration with the last `end` value in `*-transcript.json`. More in `SKILL.md`.)

---

## ☁️ Hosted Apify / MCP Option

This local skill does **not** require Apify, but it does need a Mistral or OpenRouter API key. If you want to caption a video **without your own STT key** — or you prefer hosted runs, scheduling, cloud storage, or MCP tool access — run the hosted actor through the **Apify MCP**:

👉 [www.apify.com/dadhalfdev/add-subtitles-to-videos](https://www.apify.com/dadhalfdev/add-subtitles-to-videos)

For MCP harnesses, connect the Apify actor as a tool and pass the same core input fields: `video`, `fontFamily`, `fontSize`, `textColor`, `highlightColor`, `outlineColor`, `uppercase`, `position`, `maxWordsPerCaption`, and `language`. Each hosted run is one video, at most 3 minutes and 50 MB.

---

## 🤔 Stuck?

- `CapsPipelineBuilder` import error → you installed PyPI `pycaps`. See `references/install.md`.
- `STT failed: 401` → the env var is missing or is for the other provider. Check `--provider`.
- Captions look like the system font → the first run downloads the typeface into `fonts/`.
- A brand name is wrong → edit `word` in the transcript JSON (leave timings), then re-run with `--transcript`.

---

## 🗂️ File layout

```
skill-add-subtitles/
├── add_subtitles.py      # Main script
├── styles.py             # Fonts, colors, caption CSS
├── input.example.json    # Sample config (no secrets)
├── .env.example          # Key placeholders only
├── requirements.txt      # Python dependencies
├── references/install.md # pycaps / FFmpeg setup
├── SKILL.md              # Agent instructions
├── LICENSE               # MIT
└── README.md             # This file ✨
```

---

## 📄 License

MIT.

---

Happy captioning! 🎬✨
