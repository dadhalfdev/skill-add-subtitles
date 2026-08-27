"""Burn karaoke-style subtitles into a video with Mistral or OpenRouter STT."""
from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import requests

from styles import (
    FONT_DOWNLOAD_URLS,
    FONT_FAMILIES,
    FONT_FILES,
    LOCAL_FONTS_DIR,
    build_subtitle_css,
    parse_color,
)

log = logging.getLogger(__name__)

_SCRIPT_DIR = Path(__file__).resolve().parent
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
LANGUAGES = (
    "en", "es", "pt", "fr", "de", "it", "nl", "pl", "tr",
    "ru", "ja", "ko", "zh", "ar", "hi",
)
POSITIONS = ("bottom", "center", "top")
PROVIDERS = ("auto", "mistral", "openrouter")

MISTRAL_API_URL = "https://api.mistral.ai/v1/audio/transcriptions"
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/audio/transcriptions"
DEFAULT_MISTRAL_MODEL = "voxtral-mini-latest"
DEFAULT_OPENROUTER_MODEL = "openai/whisper-1"

# Voxtral can silently drop mid-file speech on long clips. 55s windows
# recover those chunks and also stay under OpenRouter's STT timeouts.
CHUNK_SECONDS = 55
MAX_RENDER_EDGE = 1920
PAUSE_THRESHOLD = 0.4


def _load_dotenv() -> None:
    env_path = _SCRIPT_DIR / ".env"
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(env_path)


def _read_env_file_key(path: Path, names: tuple[str, ...]) -> str:
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        if key.strip() in names:
            return value.strip().strip('"').strip("'")
    return ""


def resolve_provider_and_key(explicit_provider: str, explicit_key: str) -> tuple[str, str]:
    """Return (provider, api_key) without logging the secret."""
    _load_dotenv()
    names = ("OPENROUTER_API_KEY", "MISTRAL_API_KEY", "STT_API_KEY")
    env_openrouter = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    env_mistral = (os.environ.get("MISTRAL_API_KEY") or "").strip()
    env_generic = (os.environ.get("STT_API_KEY") or "").strip()
    if not any((explicit_key, env_openrouter, env_mistral, env_generic)):
        file_key = _read_env_file_key(Path.home() / ".hermes" / ".env", names)
        if file_key:
            env_generic = file_key

    key = (explicit_key or "").strip()
    provider = explicit_provider or "auto"

    if provider == "openrouter":
        key = key or env_openrouter or env_generic or env_mistral
        return "openrouter", key
    if provider == "mistral":
        key = key or env_mistral or env_generic or env_openrouter
        return "mistral", key

    if key:
        return ("openrouter" if key.startswith("sk-or-") else "mistral"), key
    if env_mistral:
        return "mistral", env_mistral
    if env_openrouter:
        return "openrouter", env_openrouter
    if env_generic:
        inferred = "openrouter" if env_generic.startswith("sk-or-") else "mistral"
        return inferred, env_generic
    return "mistral", ""


def default_model(provider: str) -> str:
    if provider == "openrouter":
        return DEFAULT_OPENROUTER_MODEL
    return DEFAULT_MISTRAL_MODEL


def is_url(value: str) -> bool:
    return value.startswith(("http://", "https://"))


def get_video_duration(video_path: str) -> float:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path,
        ],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def get_video_size(video_path: str) -> tuple[int, int]:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=p=0:s=x",
            video_path,
        ],
        capture_output=True, text=True, check=True,
    )
    width_str, height_str = result.stdout.strip().split("x")
    return int(width_str), int(height_str)


def download_or_copy(source: str, destination: Path) -> None:
    if not is_url(source):
        path = Path(source).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Video not found: {source}")
        shutil.copy(path, destination)
        return

    headers = {"User-Agent": "Mozilla/5.0 (compatible; AddSubtitles/1.0)"}
    with requests.get(source, stream=True, timeout=300, headers=headers) as response:
        response.raise_for_status()
        with open(destination, "wb") as handle:
            for chunk in response.iter_content(1024 * 256):
                if chunk:
                    handle.write(chunk)


def extract_audio_chunk(
    video_path: str, audio_path: str, start: float, duration: float
) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-ss", f"{start:.3f}",
            "-t", f"{duration:.3f}",
            "-i", video_path,
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            audio_path,
        ],
        capture_output=True, check=True,
    )


def maybe_downscale_video(video_path: str, work_dir: str) -> str:
    width, height = get_video_size(video_path)
    if max(width, height) <= MAX_RENDER_EDGE:
        return video_path

    log.info("Downscaling %sx%s so the longest side is %spx", width, height, MAX_RENDER_EDGE)
    output_path = os.path.join(work_dir, "scaled-input.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", video_path,
            "-vf",
            (
                "scale="
                f"'if(gte(iw,ih),min({MAX_RENDER_EDGE},iw),-2)':"
                f"'if(gt(ih,iw),min({MAX_RENDER_EDGE},ih),-2)'"
            ),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "copy", "-movflags", "+faststart", "-pix_fmt", "yuv420p",
            output_path,
        ],
        capture_output=True, check=True,
    )
    return output_path


def ensure_font(font_family: str) -> None:
    family_name, _ = FONT_FAMILIES.get(font_family, FONT_FAMILIES["montserrat"])
    filenames = FONT_FILES.get(family_name, ())
    search_dirs = (LOCAL_FONTS_DIR, Path("/usr/local/share/fonts/caption-fonts"))
    for directory in search_dirs:
        for name in filenames:
            if (directory / name).exists():
                return
    if not filenames:
        return
    filename = filenames[0]
    url = FONT_DOWNLOAD_URLS.get(filename)
    if not url:
        return
    LOCAL_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    destination = LOCAL_FONTS_DIR / filename
    log.info("Downloading caption font %s", family_name)
    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        destination.write_bytes(response.content)
    except Exception as exc:
        log.warning("Could not download font %s (%s). Falling back to system fonts.", family_name, exc)


def transcribe_audio(audio_path: str, provider: str, api_key: str, model: str, language: str) -> dict:
    if provider == "openrouter":
        url = OPENROUTER_API_URL
        data = {
            "model": model,
            "language": language,
            "response_format": "verbose_json",
            "timestamp_granularities[]": "word",
        }
    else:
        url = MISTRAL_API_URL
        data = {
            "model": model,
            "language": language,
            "timestamp_granularities[]": "word",
        }

    with open(audio_path, "rb") as audio_file:
        response = requests.post(
            url,
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": (Path(audio_path).name, audio_file, "audio/wav")},
            data=data,
            timeout=180,
        )

    if response.status_code != 200:
        raise RuntimeError(f"STT failed: {response.status_code} — {response.text[:500]}")
    return response.json()


def extract_words(stt_result: dict) -> list[dict]:
    words = []
    raw_words = stt_result.get("words")
    if isinstance(raw_words, list) and raw_words:
        for item in raw_words:
            token = str(item.get("word") or item.get("text") or "").strip()
            if not token:
                continue
            words.append({
                "word": token,
                "start": float(item["start"]),
                "end": float(item["end"]),
            })
        return words

    for segment in stt_result.get("segments") or []:
        nested = segment.get("words")
        if isinstance(nested, list) and nested:
            for item in nested:
                token = str(item.get("word") or item.get("text") or "").strip()
                if not token:
                    continue
                words.append({
                    "word": token,
                    "start": float(item["start"]),
                    "end": float(item["end"]),
                })
            continue
        token = str(segment.get("text") or segment.get("word") or "").strip()
        if not token:
            continue
        words.append({
            "word": token,
            "start": float(segment["start"]),
            "end": float(segment["end"]),
        })
    return words


def stitch_words(chunks: list[list[dict]]) -> list[dict]:
    stitched: list[dict] = []
    for words in chunks:
        if not stitched:
            stitched.extend(words)
            continue
        last_end = stitched[-1]["end"]
        for item in words:
            start = max(float(item["start"]), last_end)
            end = float(item["end"])
            if end <= start:
                continue
            stitched.append({"word": item["word"], "start": start, "end": end})
            last_end = end
    return stitched


def transcribe_video_chunked(
    video_path: str,
    duration: float,
    work_dir: str,
    provider: str,
    api_key: str,
    model: str,
    language: str,
) -> list[dict]:
    chunks: list[list[dict]] = []
    start = 0.0
    index = 0
    while start < duration - 0.05:
        chunk_len = min(CHUNK_SECONDS, duration - start)
        audio_path = os.path.join(work_dir, f"audio-{index:03d}.wav")
        log.info("Transcribing %.1fs–%.1fs of %.1fs", start, start + chunk_len, duration)
        extract_audio_chunk(video_path, audio_path, start, chunk_len)
        result = transcribe_audio(audio_path, provider, api_key, model, language)
        words = []
        for item in extract_words(result):
            words.append({
                "word": item["word"],
                "start": item["start"] + start,
                "end": item["end"] + start,
            })
        chunks.append(words)
        start += CHUNK_SECONDS
        index += 1

    words = stitch_words(chunks)
    if not words:
        raise ValueError(
            "No spoken words found in this video. "
            "Use a clip with speech, or provide a transcript JSON."
        )
    return words


def group_words_into_segments(
    words: list[dict],
    max_words_per_segment: int = 5,
    pause_threshold: float = PAUSE_THRESHOLD,
) -> list[list[dict]]:
    if not words:
        return []
    segments = []
    current_chunk = [words[0]]
    for previous, current in zip(words, words[1:]):
        gap = current["start"] - previous["end"]
        if gap >= pause_threshold or len(current_chunk) >= max_words_per_segment:
            segments.append(current_chunk)
            current_chunk = [current]
        else:
            current_chunk.append(current)
    if current_chunk:
        segments.append(current_chunk)
    return segments


def cover_full_video(segments: list[dict], duration: float) -> list[dict]:
    """Keep a caption on screen from 0s through the last frame."""
    if not segments:
        return segments
    duration = max(duration, float(segments[-1]["end"]))
    segments[0]["start"] = 0.0
    segments[0]["words"][0]["start"] = 0.0
    for index, segment in enumerate(segments):
        if index + 1 < len(segments):
            next_start = float(segments[index + 1]["start"])
            if segment["end"] < next_start:
                segment["end"] = next_start
                segment["words"][-1]["end"] = next_start
        elif segment["end"] < duration:
            segment["end"] = duration
            segment["words"][-1]["end"] = duration
    return segments


def build_transcript_payload(
    words: list[dict],
    duration: float,
    language: str,
    max_words_per_caption: int,
) -> dict:
    grouped = group_words_into_segments(words, max_words_per_caption)
    segments = []
    for chunk in grouped:
        segments.append({
            "text": " ".join(item["word"] for item in chunk),
            "start": chunk[0]["start"],
            "end": chunk[-1]["end"],
            "words": [
                {"word": item["word"], "start": item["start"], "end": item["end"]}
                for item in chunk
            ],
        })
    segments = cover_full_video(segments, duration)
    return {
        "language": language,
        "text": " ".join(item["word"] for item in words),
        "segments": segments,
    }


def normalize_edited_transcript(payload: dict, duration: float | None = None) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Subtitle JSON must be an object.")
    segments = payload.get("segments")
    if not isinstance(segments, list) or not segments:
        raise ValueError("Subtitle JSON must include a non-empty `segments` array.")

    normalized_segments = []
    all_words = []
    for index, segment in enumerate(segments, start=1):
        if not isinstance(segment, dict):
            raise ValueError(f"Segment {index} is invalid.")
        words = segment.get("words")
        if not isinstance(words, list) or not words:
            raise ValueError(f"Segment {index} must include a `words` array.")
        clean_words = []
        for word_index, item in enumerate(words, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"Segment {index}, word {word_index} is invalid.")
            token = str(item.get("word") or item.get("text") or "").strip()
            if not token:
                raise ValueError(f"Segment {index}, word {word_index} is missing `word`.")
            try:
                start = float(item["start"])
                end = float(item["end"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(
                    f"Segment {index}, word {word_index} needs numeric `start` and `end`."
                ) from exc
            clean_words.append({"word": token, "start": start, "end": end})
        all_words.extend(clean_words)
        normalized_segments.append({
            "text": " ".join(word["word"] for word in clean_words),
            "start": float(segment.get("start", clean_words[0]["start"])),
            "end": float(segment.get("end", clean_words[-1]["end"])),
            "words": clean_words,
        })

    if duration is not None:
        normalized_segments = cover_full_video(normalized_segments, duration)

    return {
        "language": payload.get("language") or "en",
        "text": " ".join(word["word"] for word in all_words),
        "segments": normalized_segments,
    }


def load_transcript(source: str | dict, duration: float) -> dict:
    if isinstance(source, dict):
        return normalize_edited_transcript(source, duration)
    if isinstance(source, str) and source.strip().startswith("{"):
        return normalize_edited_transcript(json.loads(source), duration)
    path = Path(source).expanduser()
    if is_url(str(source)):
        response = requests.get(source, timeout=60)
        response.raise_for_status()
        return normalize_edited_transcript(response.json(), duration)
    with open(path, encoding="utf-8") as handle:
        return normalize_edited_transcript(json.load(handle), duration)


def whisper_json_to_srt(payload: dict, output_path: str) -> str:
    def seconds_to_srt(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    with open(output_path, "w", encoding="utf-8") as handle:
        for index, segment in enumerate(payload.get("segments") or [], start=1):
            handle.write(f"{index}\n")
            handle.write(
                f"{seconds_to_srt(segment['start'])} --> "
                f"{seconds_to_srt(segment['end'])}\n"
            )
            handle.write(f"{segment['text']}\n\n")
    return output_path


def render_captions(
    video_path: str,
    output_path: str,
    work_dir: str,
    transcript: dict,
    options: dict,
) -> None:
    from pycaps import CapsPipelineBuilder, LimitByCharsSplitter, TranscriptFormat
    from pycaps.layout import SubtitleLayoutOptions, VerticalAlignment, VerticalAlignmentType

    json_path = os.path.join(work_dir, "transcript.json")
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(transcript, handle, indent=2, ensure_ascii=False)

    css = build_subtitle_css(
        font_family=options["font_family"],
        font_size=options["font_size"],
        text_color=options["text_color"],
        highlight_color=options["highlight_color"],
        outline_color=options["outline_color"],
        uppercase=options["uppercase"],
    )
    align = {
        "top": VerticalAlignmentType.TOP,
        "center": VerticalAlignmentType.CENTER,
        "bottom": VerticalAlignmentType.BOTTOM,
    }.get(options["position"], VerticalAlignmentType.BOTTOM)

    render_input = maybe_downscale_video(video_path, work_dir)
    if os.path.exists(output_path):
        os.remove(output_path)

    log.info("Rendering captions onto the video")
    builder = (
        CapsPipelineBuilder()
        .with_input_video(render_input)
        .with_output_video(output_path)
        .with_layout_options(
            SubtitleLayoutOptions(
                max_width_ratio=0.85,
                max_number_of_lines=2,
                vertical_align=VerticalAlignment(align=align),
            )
        )
        .add_css_content(css)
        .with_transcription_file(json_path, TranscriptFormat.WHISPER_JSON)
    )
    if not options.get("used_transcript_json"):
        builder.add_segment_splitter(
            LimitByCharsSplitter(
                min_limit=8,
                max_limit=max(12, options["max_words_per_caption"] * 6),
            )
        )
    builder.build().run()


def add_subtitles(options: dict) -> dict:
    ensure_font(options["font_family"])
    output_path = Path(options["output"]).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = tmp
        local_input = Path(work_dir) / "input.mp4"
        download_or_copy(options["video"], local_input)
        duration = get_video_duration(str(local_input))
        log.info("Video duration: %.2fs", duration)

        used_transcript_json = False
        if options.get("transcript"):
            log.info("Using provided transcript JSON (skipping speech-to-text)")
            transcript = load_transcript(options["transcript"], duration)
            used_transcript_json = True
        else:
            if not options["api_key"]:
                raise SystemExit(
                    "An API key is required unless you pass --transcript. "
                    "Set MISTRAL_API_KEY or OPENROUTER_API_KEY (never commit it)."
                )
            words = transcribe_video_chunked(
                video_path=str(local_input),
                duration=duration,
                work_dir=work_dir,
                provider=options["provider"],
                api_key=options["api_key"],
                model=options["model"],
                language=options["language"],
            )
            log.info("Aligned %s words across the full %.1fs", len(words), duration)
            transcript = build_transcript_payload(
                words,
                duration,
                options["language"],
                options["max_words_per_caption"],
            )

        options["used_transcript_json"] = used_transcript_json
        srt_path = output_path.with_suffix(".srt")
        json_out = output_path.with_name(output_path.stem + "-transcript.json")
        whisper_json_to_srt(transcript, str(srt_path))
        json_out.write_text(json.dumps(transcript, indent=2, ensure_ascii=False), encoding="utf-8")

        render_captions(
            video_path=str(local_input),
            output_path=str(output_path),
            work_dir=work_dir,
            transcript=transcript,
            options=options,
        )

    word_count = sum(len(segment.get("words") or []) for segment in transcript.get("segments") or [])
    log.info("Saved subtitled video to %s", output_path)
    return {
        "output": str(output_path),
        "srt": str(srt_path),
        "transcript": str(json_out),
        "duration_seconds": round(duration, 2),
        "word_count": word_count,
        "language": transcript.get("language") or options["language"],
        "provider": options["provider"] if not used_transcript_json else None,
        "used_transcript_json": used_transcript_json,
    }


def load_config(config_path: Path) -> dict:
    with open(config_path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Config must be a JSON object: {config_path}")
    return data


def _pick(mapping: dict, *keys, default=None):
    for key in keys:
        if key in mapping and mapping[key] not in (None, ""):
            return mapping[key]
    return default


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Burn karaoke-style word-highlighted subtitles into a video. "
            "Transcribe with Mistral Voxtral or an OpenRouter STT model."
        ),
    )
    parser.add_argument("video", nargs="?", help="Local video path or direct URL")
    parser.add_argument("--config", type=Path, help="JSON file with the same fields as the Apify actor")
    parser.add_argument("--transcript", "--transcript-json", dest="transcript", help="Optional transcript JSON path or URL")
    parser.add_argument("--font-family", choices=list(FONT_FAMILIES), default=None)
    parser.add_argument("--font-size", type=int, default=None)
    parser.add_argument("--text-color", default=None)
    parser.add_argument("--highlight-color", default=None)
    parser.add_argument("--outline-color", default=None)
    parser.add_argument("--uppercase", dest="uppercase", action="store_true", default=None)
    parser.add_argument("--no-uppercase", dest="uppercase", action="store_false")
    parser.add_argument("--position", choices=POSITIONS, default=None)
    parser.add_argument("--max-words-per-caption", type=int, default=None)
    parser.add_argument("--language", choices=LANGUAGES, default=None)
    parser.add_argument("--provider", choices=PROVIDERS, default="auto", help="STT provider (default: auto)")
    parser.add_argument("--model", default=None, help="Override STT model slug")
    parser.add_argument("--api-key", default=None, help="STT API key (prefer env vars instead)")
    parser.add_argument("--output", "-o", type=Path, default=None)
    parser.add_argument("--verbose", "-v", action="store_true")
    return parser


def resolve_options(args: argparse.Namespace) -> dict:
    config = {}
    if args.config is not None:
        config_path = args.config.expanduser().resolve()
        if not config_path.is_file():
            raise SystemExit(f"Config file not found: {config_path}")
        config = load_config(config_path)

    video = args.video or _pick(config, "video", "videos")
    if not video:
        raise SystemExit("Provide a video path or URL as a positional argument or in --config.")

    font_size = args.font_size if args.font_size is not None else int(_pick(config, "fontSize", "font_size", default=40))
    if font_size < 16 or font_size > 120:
        raise SystemExit("font_size must be between 16 and 120.")

    max_words = (
        args.max_words_per_caption
        if args.max_words_per_caption is not None
        else int(_pick(config, "maxWordsPerCaption", "max_words_per_caption", default=5))
    )
    if max_words < 1 or max_words > 12:
        raise SystemExit("max_words_per_caption must be between 1 and 12.")

    uppercase = args.uppercase
    if uppercase is None:
        uppercase = bool(_pick(config, "uppercase", default=True))

    provider, api_key = resolve_provider_and_key(
        args.provider,
        args.api_key or _pick(config, "apiKey", "mistralApiKey", "openrouterApiKey", default=""),
    )
    model = args.model or _pick(config, "model", default="") or default_model(provider)

    output = args.output
    if output is None:
        configured = _pick(config, "output")
        output = Path(configured) if configured else _SCRIPT_DIR / "subtitled-video.mp4"

    transcript = args.transcript or _pick(
        config, "transcriptJson", "transcript_json", "transcriptJsonContent", "transcript"
    )

    return {
        "video": str(video).strip(),
        "transcript": transcript,
        "font_family": args.font_family or _pick(config, "fontFamily", "font_family", default="montserrat"),
        "font_size": font_size,
        "text_color": parse_color(args.text_color or _pick(config, "textColor", "text_color"), "#FFFFFF"),
        "highlight_color": parse_color(
            args.highlight_color or _pick(config, "highlightColor", "highlight_color"),
            "#003399",
        ),
        "outline_color": parse_color(
            args.outline_color or _pick(config, "outlineColor", "outline_color"),
            "#000000",
        ),
        "uppercase": uppercase,
        "position": args.position or _pick(config, "position", default="bottom"),
        "max_words_per_caption": max_words,
        "language": args.language or _pick(config, "language", default="en"),
        "provider": provider,
        "model": model,
        "api_key": api_key,
        "output": Path(output),
    }


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    options = resolve_options(args)
    result = add_subtitles(options)
    print(f"Saved subtitled video to {result['output']}")
    print(f"Saved SRT to {result['srt']}")
    print(f"Saved transcript to {result['transcript']}")


if __name__ == "__main__":
    main()
