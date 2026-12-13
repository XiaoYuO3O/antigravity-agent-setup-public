#!/usr/bin/env python3
"""Local offline media-to-SRT & Markdown transcription engine with optional ffmpeg subtitle embedding."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import site
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib import error as url_error
from urllib import request as url_request

_DLL_HANDLES: list[Any] = []


def register_nvidia_dll_dirs() -> list[Path]:
    """Register pip-installed NVIDIA cuBLAS/cuDNN DLL directories before importing ctranslate2."""
    registered: list[Path] = []
    seen: set[Path] = set()
    roots = [Path(sys.prefix)]
    for sp in site.getsitepackages():
        roots.append(Path(sp))

    sub_glob = "nvidia/*/bin" if sys.platform == "win32" else "nvidia/*/lib"
    for root in roots:
        for base in (root, root / "Lib" / "site-packages"):
            if not base.is_dir():
                continue
            for dll_dir in sorted(base.glob(sub_glob)):
                resolved = dll_dir.resolve()
                if resolved in seen or not resolved.is_dir():
                    continue
                seen.add(resolved)
                registered.append(resolved)
                if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
                    _DLL_HANDLES.append(os.add_dll_directory(str(resolved)))
                os.environ["PATH"] = str(resolved) + os.pathsep + os.environ.get("PATH", "")
    return registered


register_nvidia_dll_dirs()
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".ts", ".flv"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac", ".wma", ".opus"}
MEDIA_EXTS = VIDEO_EXTS | AUDIO_EXTS
GENERATED_SUFFIXES = ("_sub_soft", "_sub_hard")
GROQ_MAX_BYTES = 20 * 1024 * 1024
GROQ_ENDPOINT = "https://api.groq.com/openai/v1/audio/transcriptions"


@dataclass
class Segment:
    start: float
    end: float
    text: str


@dataclass
class MediaInfo:
    duration: float
    has_video: bool
    has_audio: bool


def default_hard_font() -> str:
    if sys.platform == "win32":
        return "Microsoft JhengHei"
    if sys.platform == "darwin":
        return "PingFang TC"
    return "Noto Sans CJK TC"


def format_srt_ts(seconds: float) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1_000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def format_readable_ts(seconds: float) -> str:
    total_s = max(0, int(seconds))
    hours, rem = divmod(total_s, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_duration_hms(seconds: float) -> str:
    total_s = max(0, int(round(seconds)))
    hours, rem = divmod(total_s, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def require_ffmpeg_tools() -> tuple[str, str]:
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        raise RuntimeError("找不到 `ffmpeg` 或 `ffprobe`，請確認已安裝並加入系統 PATH。")
    return ffmpeg_bin, ffprobe_bin


def probe_media(ffprobe_bin: str, media_path: Path) -> MediaInfo:
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type",
        "-of",
        "json",
        str(media_path),
    ]
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe 無法解析檔案 {media_path.name}：{res.stderr.strip()}")
    data = json.loads(res.stdout or "{}")
    duration = float(data.get("format", {}).get("duration") or 0.0)
    streams = data.get("streams") or []
    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    return MediaInfo(duration=duration, has_video=has_video, has_audio=has_audio)


def run_ffmpeg(cmd: list[str], cwd: Path | None = None) -> None:
    res = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if res.returncode != 0:
        tail = "\n".join(res.stderr.strip().splitlines()[-10:])
        raise RuntimeError(f"ffmpeg 執行失敗（exit={res.returncode}）：\n{tail}")


def extract_wav_16k(ffmpeg_bin: str, src: Path, dst_wav: Path) -> None:
    run_ffmpeg(
        [
            ffmpeg_bin,
            "-y",
            "-i",
            str(src),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(dst_wav),
        ]
    )


def collect_media_files(target: Path, recursive: bool) -> list[Path]:
    if target.is_file():
        if target.suffix.lower() not in MEDIA_EXTS:
            raise ValueError(f"不支援的影音副檔名：{target.name}")
        return [target.resolve()]
    if target.is_dir():
        iterator = target.rglob("*") if recursive else target.iterdir()
        files = [
            p.resolve()
            for p in iterator
            if p.is_file()
            and p.suffix.lower() in MEDIA_EXTS
            and not p.stem.endswith(GENERATED_SUFFIXES)
        ]
        return sorted(files)
    raise FileNotFoundError(f"找不到輸入路徑：{target}")


def resolve_local_runtime(device_arg: str, compute_arg: str) -> tuple[str, str]:
    import ctranslate2

    cuda_count = 0
    try:
        cuda_count = ctranslate2.get_cuda_device_count()
    except Exception:
        cuda_count = 0

    if device_arg == "auto":
        device = "cuda" if cuda_count > 0 else "cpu"
    else:
        device = device_arg

    if compute_arg == "auto":
        compute_type = "float16" if device == "cuda" else "int8"
    else:
        compute_type = compute_arg
    return device, compute_type


def load_whisper_model(model_name: str, device_arg: str, compute_arg: str) -> tuple[Any, str, str]:
    from faster_whisper import WhisperModel
    from faster_whisper.utils import download_model

    model_source = model_name if Path(model_name).is_dir() else download_model(model_name)
    device, compute_type = resolve_local_runtime(device_arg, compute_arg)
    try:
        model = WhisperModel(model_source, device=device, compute_type=compute_type)
        return model, device, compute_type
    except Exception as exc:
        if device_arg == "auto" and device == "cuda":
            print(
                f"[警告] CUDA 載入失敗（{exc}），自動降級至 CPU int8。",
                file=sys.stderr,
            )
            model = WhisperModel(model_source, device="cpu", compute_type="int8")
            return model, "cpu", "int8"
        raise


def transcribe_local(
    model_holder: dict[str, Any],
    wav_path: Path,
    model_name: str,
    device_arg: str,
    compute_arg: str,
    lang: str,
) -> tuple[list[Segment], str, str, str]:
    if "model" not in model_holder:
        model, device, compute_type = load_whisper_model(model_name, device_arg, compute_arg)
        model_holder["model"] = model
        model_holder["device"] = device
        model_holder["compute_type"] = compute_type

    model = model_holder["model"]
    device = model_holder["device"]
    compute_type = model_holder["compute_type"]

    lang_param = None if lang == "auto" else lang
    prompt = (
        "以下是繁體中文的語音內容，包含適當的標點符號。"
        if lang_param == "zh"
        else None
    )

    try:
        raw_segments, info = model.transcribe(
            str(wav_path),
            language=lang_param,
            vad_filter=True,
            initial_prompt=prompt,
        )
        segments = [
            Segment(start=float(s.start), end=float(s.end), text=s.text.strip())
            for s in raw_segments
            if s.text.strip()
        ]
    except Exception as exc:
        if device_arg == "auto" and device == "cuda":
            print(
                f"[警告] CUDA 推論失敗（{exc}），自動降級至 CPU int8 重試。",
                file=sys.stderr,
            )
            from faster_whisper import WhisperModel

            model = WhisperModel(model_name, device="cpu", compute_type="int8")
            model_holder["model"] = model
            model_holder["device"] = "cpu"
            model_holder["compute_type"] = "int8"
            device = "cpu"
            compute_type = "int8"
            raw_segments, info = model.transcribe(
                str(wav_path),
                language=lang_param,
                vad_filter=True,
                initial_prompt=prompt,
            )
            segments = [
                Segment(start=float(s.start), end=float(s.end), text=s.text.strip())
                for s in raw_segments
                if s.text.strip()
            ]
        else:
            raise

    detected_lang = getattr(info, "language", None) or (lang_param or "unknown")
    return segments, detected_lang, device, compute_type


def _post_groq_multipart(
    api_key: str,
    audio_path: Path,
    model_name: str,
    lang: str,
) -> dict[str, Any]:
    boundary = f"----MediaTranscribe{uuid.uuid4().hex}"
    parts: list[bytes] = []

    def add_field(name: str, value: str) -> None:
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )

    add_field("model", model_name)
    add_field("response_format", "verbose_json")
    if lang != "auto":
        add_field("language", lang)

    file_bytes = audio_path.read_bytes()
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{audio_path.name}"\r\n'
            f"Content-Type: audio/mpeg\r\n\r\n"
        ).encode("utf-8")
    )
    parts.append(file_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    req = url_request.Request(
        GROQ_ENDPOINT,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    try:
        with url_request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except url_error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Groq API 回傳錯誤（HTTP {exc.code}）：{err_body}") from exc
    except url_error.URLError as exc:
        raise RuntimeError(f"無法連線至 Groq API：{exc.reason}") from exc


def transcribe_groq(
    ffmpeg_bin: str,
    ffprobe_bin: str,
    src_path: Path,
    tmp_dir: Path,
    model_name: str,
    lang: str,
    api_key: str,
) -> tuple[list[Segment], str]:
    groq_model = (
        "whisper-large-v3-turbo"
        if model_name == "large-v3-turbo"
        else model_name
    )
    mp3_path = tmp_dir / "groq_audio.mp3"
    run_ffmpeg(
        [
            ffmpeg_bin,
            "-y",
            "-i",
            str(src_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-b:a",
            "32k",
            str(mp3_path),
        ]
    )

    chunks: list[Path]
    if mp3_path.stat().st_size <= GROQ_MAX_BYTES:
        chunks = [mp3_path]
    else:
        seg_pattern = tmp_dir / "groq_chunk_%03d.mp3"
        run_ffmpeg(
            [
                ffmpeg_bin,
                "-y",
                "-i",
                str(mp3_path),
                "-f",
                "segment",
                "-segment_time",
                "600",
                "-c",
                "copy",
                str(seg_pattern),
            ]
        )
        chunks = sorted(tmp_dir.glob("groq_chunk_*.mp3"))

    segments: list[Segment] = []
    offset = 0.0
    detected_lang = lang if lang != "auto" else "unknown"
    for chunk in chunks:
        payload = _post_groq_multipart(api_key, chunk, groq_model, lang)
        if payload.get("language"):
            detected_lang = str(payload["language"])
        chunk_segs = payload.get("segments") or []
        if chunk_segs:
            for item in chunk_segs:
                txt = str(item.get("text") or "").strip()
                if txt:
                    segments.append(
                        Segment(
                            start=offset + float(item.get("start") or 0.0),
                            end=offset + float(item.get("end") or 0.0),
                            text=txt,
                        )
                    )
        else:
            full_text = str(payload.get("text") or "").strip()
            chunk_info = probe_media(ffprobe_bin, chunk)
            if full_text:
                segments.append(
                    Segment(start=offset, end=offset + chunk_info.duration, text=full_text)
                )
        offset += probe_media(ffprobe_bin, chunk).duration

    return segments, detected_lang


def apply_opencc_if_needed(
    segments: list[Segment],
    detected_lang: str,
    requested_lang: str,
    disable_opencc: bool,
) -> tuple[list[Segment], str]:
    is_zh = requested_lang.startswith("zh") or detected_lang.lower().startswith("zh") or detected_lang.lower() in {"chinese", "mandarin"}
    if disable_opencc or not is_zh:
        return segments, "none"

    import opencc

    converter = opencc.OpenCC("s2twp")
    converted = [
        Segment(start=s.start, end=s.end, text=converter.convert(s.text))
        for s in segments
    ]
    return converted, "s2twp"


def write_srt(segments: list[Segment], srt_path: Path) -> None:
    lines: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        lines.append(str(idx))
        lines.append(f"{format_srt_ts(seg.start)} --> {format_srt_ts(seg.end)}")
        lines.append(seg.text)
        lines.append("")
    srt_path.write_text("\n".join(lines), encoding="utf-8")


def group_segments_for_md(segments: list[Segment], max_window: float = 50.0, pause_gap: float = 2.0) -> list[tuple[float, str]]:
    if not segments:
        return []
    paragraphs: list[tuple[float, str]] = []
    buf_start = segments[0].start
    prev_end = segments[0].end
    buf_texts = [segments[0].text]

    for seg in segments[1:]:
        gap = seg.start - prev_end
        span = seg.end - buf_start
        if gap >= pause_gap or span >= max_window:
            paragraphs.append((buf_start, " ".join(buf_texts)))
            buf_start = seg.start
            buf_texts = [seg.text]
        else:
            buf_texts.append(seg.text)
        prev_end = seg.end

    paragraphs.append((buf_start, " ".join(buf_texts)))
    return paragraphs


def write_markdown(
    md_path: Path,
    src_path: Path,
    duration: float,
    backend_label: str,
    model_name: str,
    device_label: str,
    compute_label: str,
    detected_lang: str,
    opencc_mode: str,
    srt_path: Path,
    segments: list[Segment],
) -> None:
    now_str = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    paragraphs = group_segments_for_md(segments)
    lines = [
        f"# 逐字稿：{src_path.name}",
        "",
        "## 基本資訊",
        f"- **來源檔案**：`{src_path}`",
        f"- **總時長**：`{format_duration_hms(duration)}`",
        f"- **轉錄時間**：`{now_str}`",
        f"- **引擎與模型**：`{backend_label}` / `{model_name}`（`device={device_label}`, `compute={compute_label}`）",
        f"- **語言與繁化**：`lang={detected_lang}`, `opencc={opencc_mode}`",
        f"- **對應字幕檔**：`{srt_path.name}`",
        "",
        "## 逐字稿內容（供 Agent 掃描）",
        "",
    ]
    if not paragraphs:
        lines.append("*(未偵測到語音內容)*")
    else:
        for ts, para in paragraphs:
            lines.append(f"**[{format_readable_ts(ts)}]** {para}")
            lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")


def embed_subtitles(
    ffmpeg_bin: str,
    src_video: Path,
    srt_path: Path,
    out_dir: Path,
    embed_mode: str,
    font_name: str,
    overwrite: bool,
) -> Path | None:
    if embed_mode == "none":
        return None
    suffix = "_sub_soft.mp4" if embed_mode == "soft" else "_sub_hard.mp4"
    out_video = out_dir / f"{src_video.stem}{suffix}"
    if out_video.exists() and not overwrite:
        print(f"[SKIP] 既有配字幕影片已存在（加 --overwrite 可覆寫）：{out_video.name}")
        return out_video

    if embed_mode == "soft":
        run_ffmpeg(
            [
                ffmpeg_bin,
                "-y",
                "-i",
                str(src_video.resolve()),
                "-i",
                str(srt_path.resolve()),
                "-map",
                "0:v",
                "-map",
                "0:a?",
                "-map",
                "1:0",
                "-c:v",
                "copy",
                "-c:a",
                "copy",
                "-c:s",
                "mov_text",
                "-metadata:s:s:0",
                "language=zho",
                str(out_video.resolve()),
            ]
        )
        print(f"[OK] 已封裝軟字幕影片：{out_video}")
        return out_video

    safe_font = font_name.replace("'", "")
    with tempfile.TemporaryDirectory(prefix="sub_burn_") as tmp_sub:
        tmp_dir = Path(tmp_sub)
        local_srt = tmp_dir / "sub.srt"
        shutil.copyfile(srt_path, local_srt)
        style = (
            f"FontName={safe_font},FontSize=20,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,"
            "Alignment=2,MarginV=24"
        )
        run_ffmpeg(
            [
                ffmpeg_bin,
                "-y",
                "-i",
                str(src_video.resolve()),
                "-vf",
                f"subtitles=sub.srt:force_style='{style}'",
                "-c:v",
                "libx264",
                "-crf",
                "20",
                "-preset",
                "veryfast",
                "-c:a",
                "copy",
                str(out_video.resolve()),
            ],
            cwd=tmp_dir,
        )
    print(f"[OK] 已燒錄硬字幕影片：{out_video}")
    return out_video


def process_one_file(
    src: Path,
    args: argparse.Namespace,
    ffmpeg_bin: str,
    ffprobe_bin: str,
    model_holder: dict[str, Any],
    groq_key: str,
) -> str:
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else src.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    srt_path = out_dir / f"{src.stem}.srt"
    md_path = out_dir / f"{src.stem}.md"

    info = probe_media(ffprobe_bin, src)
    if not info.has_audio:
        raise RuntimeError(f"檔案不含音軌，無法轉錄：{src.name}")

    already_transcribed = (
        srt_path.is_file()
        and srt_path.stat().st_size > 0
        and md_path.is_file()
        and md_path.stat().st_size > 0
    )

    status = "ok"
    if already_transcribed and not args.overwrite:
        print(f"[SKIP] 既有字幕與逐字稿已存在，跳過轉錄：{src.name}")
        status = "skipped"
    else:
        with tempfile.TemporaryDirectory(prefix="media_tr_") as tmp:
            tmp_dir = Path(tmp)
            if args.backend == "groq":
                segments, detected_lang = transcribe_groq(
                    ffmpeg_bin,
                    ffprobe_bin,
                    src,
                    tmp_dir,
                    args.model,
                    args.lang,
                    groq_key,
                )
                backend_label = "groq-api"
                used_model = "whisper-large-v3-turbo" if args.model == "large-v3-turbo" else args.model
                device_label = "cloud"
                compute_label = "api"
            else:
                wav_path = tmp_dir / "audio_16k.wav"
                extract_wav_16k(ffmpeg_bin, src, wav_path)
                segments, detected_lang, device_label, compute_label = transcribe_local(
                    model_holder,
                    wav_path,
                    args.model,
                    args.device,
                    args.compute_type,
                    args.lang,
                )
                backend_label = "faster-whisper"
                used_model = args.model

            segments, opencc_mode = apply_opencc_if_needed(
                segments,
                detected_lang,
                args.lang,
                args.no_opencc,
            )
            write_srt(segments, srt_path)
            write_markdown(
                md_path=md_path,
                src_path=src,
                duration=info.duration,
                backend_label=backend_label,
                model_name=used_model,
                device_label=device_label,
                compute_label=compute_label,
                detected_lang=detected_lang,
                opencc_mode=opencc_mode,
                srt_path=srt_path,
                segments=segments,
            )
            print(
                f"[OK] 轉錄完成：{src.name} -> {srt_path.name}, {md_path.name} "
                f"(backend={backend_label}, model={used_model}, device={device_label}, "
                f"compute={compute_label}, opencc={opencc_mode})"
            )

    if args.embed != "none":
        if not info.has_video:
            print(f"[INFO] 純音檔略過壓字幕（--embed {args.embed}）：{src.name}")
        else:
            embed_subtitles(
                ffmpeg_bin=ffmpeg_bin,
                src_video=src,
                srt_path=srt_path,
                out_dir=out_dir,
                embed_mode=args.embed,
                font_name=args.font,
                overwrite=args.overwrite,
            )

    return status


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Local offline video/audio to .srt + .md transcriber with optional ffmpeg subtitle embedding."
    )
    parser.add_argument("input", type=str, help="Input media file or directory path.")
    parser.add_argument("--out-dir", type=str, default=None, help="Output directory (defaults to source file directory).")
    parser.add_argument("--recursive", action="store_true", help="Recursively scan subdirectories when input is a folder.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing .srt/.md and embedded videos.")
    parser.add_argument("--backend", choices=("auto", "local", "groq"), default="auto", help="Transcription backend (default: auto -> local).")
    parser.add_argument("--model", type=str, default="large-v3-turbo", help="Whisper model name (default: large-v3-turbo).")
    parser.add_argument("--lang", type=str, default="zh", help="Language code or 'auto' (default: zh).")
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto", help="Local inference device (default: auto).")
    parser.add_argument(
        "--compute-type",
        choices=("auto", "float16", "int8_float16", "int8"),
        default="auto",
        help="CTranslate2 compute type (default: auto).",
    )
    parser.add_argument("--no-opencc", action="store_true", help="Disable OpenCC s2twp Simplified-to-Traditional conversion.")
    parser.add_argument(
        "--embed",
        choices=("none", "soft", "hard"),
        default="none",
        help="Optionally mux soft subtitles or burn hard subtitles into a new MP4 (default: none).",
    )
    parser.add_argument("--font", type=str, default=default_hard_font(), help="Font name for --embed hard.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if args.backend == "groq" and not groq_key:
        print(
            "[錯誤] 已指定 `--backend groq`，但環境變數 `GROQ_API_KEY` 未設定。\n"
            "請先於目前終端機設定 `GROQ_API_KEY`（例：PowerShell 執行 `$env:GROQ_API_KEY = \"...\"`），"
            "或改用預設本機離線模式。",
            file=sys.stderr,
        )
        return 2

    try:
        ffmpeg_bin, ffprobe_bin = require_ffmpeg_tools()
        files = collect_media_files(Path(args.input).expanduser(), recursive=args.recursive)
    except Exception as exc:
        print(f"[錯誤] {exc}", file=sys.stderr)
        return 2

    if not files:
        print(f"[警告] 目錄中找不到支援的影音檔：{args.input}", file=sys.stderr)
        return 1

    model_holder: dict[str, Any] = {}
    ok_count = 0
    skip_count = 0
    fail_count = 0

    for idx, fpath in enumerate(files, start=1):
        if len(files) > 1:
            print(f"\n=== [{idx}/{len(files)}] 處理：{fpath.name} ===", flush=True)
        try:
            res = process_one_file(fpath, args, ffmpeg_bin, ffprobe_bin, model_holder, groq_key)
            if res == "skipped":
                skip_count += 1
            else:
                ok_count += 1
        except Exception as exc:
            fail_count += 1
            print(f"[FAIL] {fpath.name}：{exc}", file=sys.stderr)

    print(
        f"\n[SUMMARY] 總計={len(files)}, 完成={ok_count}, 跳過={skip_count}, 失敗={fail_count}"
    )
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
