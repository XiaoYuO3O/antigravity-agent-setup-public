#!/usr/bin/env python3
"""Generate or edit images via Google Gemini Interactions API with automatic Nano Banana model fallback.

Default downgrade ladder:
  gemini-nano-banana-3 -> gemini-nano-banana-2.1 -> gemini-3-pro-image
  -> gemini-3.1-flash-image -> gemini-3.1-flash-lite-image

Requires `google-genai >= 3.8.0` for live calls (e.g. `uv run --with "google-genai>=3.8.0" python ...`),
while `--dry-run` works offline with Python stdlib only.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

DEFAULT_MODEL_LADDER: Tuple[str, ...] = (
    "gemini-nano-banana-3",
    "gemini-nano-banana-2.1",
    "gemini-3-pro-image",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
)

MODEL_DISPLAY_NAMES: Dict[str, str] = {
    "gemini-nano-banana-3": "Nano Banana 3",
    "gemini-nano-banana-2.1": "Nano Banana 2.1",
    "gemini-3-pro-image": "Nano Banana Pro",
    "gemini-3.1-flash-image": "Nano Banana 2",
    "gemini-3.1-flash-lite-image": "Nano Banana 2 Lite",
}

VALID_THINKING_LEVELS: Tuple[str, ...] = ("minimal", "medium", "high")
VALID_IMAGE_SIZES: Tuple[str, ...] = ("1K", "2K", "4K", "8K")
DEFAULT_TIMEOUT_MS = 300_000


def resolve_model_ladder(
    start_model: Optional[str] = None,
    custom_models: Optional[Sequence[str]] = None,
) -> List[str]:
    """Resolve the ordered list of models to try for fallback."""
    if custom_models is not None:
        cleaned = [m.strip() for m in custom_models if m and m.strip()]
        if not cleaned:
            raise ValueError("自訂模型清單不可為空。")
        if start_model is None:
            return cleaned
        if start_model not in cleaned:
            raise ValueError(f"起始模型 '{start_model}' 不在模型清單中：{cleaned}")
        return cleaned[cleaned.index(start_model) :]

    ladder = list(DEFAULT_MODEL_LADDER)
    if start_model is None:
        return ladder
    if start_model not in ladder:
        raise ValueError(f"起始模型 '{start_model}' 不在預設降級階梯中：{ladder}")
    return ladder[ladder.index(start_model) :]


def build_request_spec(
    model: str,
    prompt: str,
    *,
    aspect_ratio: str = "16:9",
    image_size: str = "2K",
    background: Optional[str] = None,
    mime_type: Optional[str] = None,
    thinking_level: Optional[str] = None,
    ref_images: Optional[Sequence[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Build an Interactions API request spec with cross-generation parameter sanitization."""
    if not prompt or not prompt.strip():
        raise ValueError("提示詞（prompt）不可為空。")
    if image_size not in VALID_IMAGE_SIZES:
        raise ValueError(f"不支援的 image_size '{image_size}'，允許值：{VALID_IMAGE_SIZES}")
    if thinking_level is not None and thinking_level not in VALID_THINKING_LEVELS:
        raise ValueError(
            f"不支援的 thinking_level '{thinking_level}'，允許值：{VALID_THINKING_LEVELS}（禁用 'low'）"
        )

    is_nb3 = model == "gemini-nano-banana-3"
    sanitizations: List[str] = []

    if is_nb3 and background == "transparent" and mime_type == "image/jpeg":
        raise ValueError("Nano Banana 3 設為 background='transparent' 時不可搭配 mime_type='image/jpeg'。")

    effective_size = image_size
    if not is_nb3 and image_size == "8K":
        effective_size = "4K"
        sanitizations.append(f"{model} 不支援 8K，已自動降階為 4K")

    response_format: Dict[str, Any] = {
        "type": "image",
        "aspect_ratio": aspect_ratio,
        "image_size": effective_size,
    }

    uses_v1beta_fields = False
    if is_nb3:
        if background in ("transparent", "opaque"):
            response_format["background"] = background
            uses_v1beta_fields = True
        elif background == "auto":
            response_format["background"] = "auto"

        if mime_type:
            response_format["mime_type"] = mime_type
            if mime_type == "image/png":
                uses_v1beta_fields = True

        if effective_size == "8K":
            uses_v1beta_fields = True
    else:
        if background and background != "auto":
            sanitizations.append(f"{model} 不支援 v1beta background='{background}'，已移除該欄位")
        if mime_type:
            sanitizations.append(f"{model} 不支援指定 v1beta response_format.mime_type='{mime_type}'，已移除該欄位")

    api_version = "v1beta" if uses_v1beta_fields else "v1"

    if ref_images:
        input_payload: Any = [{"type": "text", "text": prompt}]
        for ref in ref_images:
            input_payload.append(
                {
                    "type": "image",
                    "mime_type": ref["mime_type"],
                    "data": ref["data"],
                }
            )
    else:
        input_payload = prompt

    params: Dict[str, Any] = {
        "model": model,
        "input": input_payload,
        "response_modalities": ["text", "image"],
        "response_format": response_format,
    }
    if thinking_level is not None:
        params["generation_config"] = {"thinking_level": thinking_level}

    return {
        "api_version": api_version,
        "timeout_ms": DEFAULT_TIMEOUT_MS,
        "params": params,
        "sanitizations": sanitizations,
    }


def _extract_status_code(exc: Exception) -> Optional[int]:
    for attr in ("code", "status_code", "status"):
        val = getattr(exc, attr, None)
        if isinstance(val, int):
            return val
        if isinstance(val, str) and val.isdigit():
            return int(val)
    return None


def classify_api_error(exc: Exception) -> Tuple[bool, str]:
    """Classify an API exception into (should_fallback, reason_code)."""
    code = _extract_status_code(exc)
    msg = str(exc).lower()

    if code == 401 or any(
        tok in msg for tok in ("authentication", "unauthenticated", "api_key_invalid", "invalid api key")
    ):
        return False, "authentication_error"

    if code == 400:
        if "model_not_found" in msg:
            return True, "model_not_found"
        return False, "invalid_request"

    if code == 429:
        return True, "quota_or_rate_limit"
    if code == 402:
        return True, "tier_or_billing_required"
    if code == 403:
        return True, "permission_or_tier_denied"
    if code == 404:
        return True, "model_not_found"
    if code == 503:
        return True, "service_unavailable"
    if code == 504:
        return True, "deadline_exceeded"

    if any(tok in msg for tok in ("invalid_request", "invalid_argument", "parameter_unknown")):
        return False, "invalid_request"

    if any(
        tok in msg
        for tok in ("rate_limit_exceeded", "quota_exceeded", "too_many_requests", "resource_exhausted")
    ):
        return True, "quota_or_rate_limit"

    if "permission_denied" in msg:
        return True, "permission_or_tier_denied"

    if any(tok in msg for tok in ("payment_required", "billing", "paid tier")):
        return True, "tier_or_billing_required"

    if any(tok in msg for tok in ("model_not_found", "not_found")):
        return True, "model_not_found"

    if any(tok in msg for tok in ("service_unavailable", "overloaded", "unavailable")):
        return True, "service_unavailable"

    if "deadline_exceeded" in msg:
        return True, "deadline_exceeded"

    return False, "unexpected_error"


def _decode_image_data(raw: Any) -> bytes:
    if isinstance(raw, (bytes, bytearray)):
        return bytes(raw)
    if isinstance(raw, str):
        return base64.b64decode(raw)
    raise RuntimeError("無法解析圖片位元資料。")


def extract_image_from_interaction(interaction: Any) -> Tuple[bytes, str]:
    """Extract the generated image bytes and MIME type from an Interaction response."""
    output_image = getattr(interaction, "output_image", None)
    if output_image is not None:
        data = getattr(output_image, "data", None)
        if data:
            mime = getattr(output_image, "mime_type", None) or "image/png"
            return _decode_image_data(data), mime

    last_bytes: Optional[bytes] = None
    last_mime = "image/png"
    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) != "model_output":
            continue
        for block in getattr(step, "content", None) or []:
            if getattr(block, "type", None) == "image" and getattr(block, "data", None):
                last_bytes = _decode_image_data(block.data)
                last_mime = getattr(block, "mime_type", None) or "image/png"

    if last_bytes is not None:
        return last_bytes, last_mime

    raise RuntimeError("Interactions API 回應中未包含圖片資料")


def _default_client_factory(api_key: str) -> Callable[[str, int], Any]:
    from google import genai  # type: ignore[import-not-found]

    def _create(api_version: str, timeout_ms: int) -> Any:
        opts: Dict[str, Any] = {"timeout": timeout_ms}
        if api_version != "v1":
            opts["api_version"] = api_version
        return genai.Client(api_key=api_key, http_options=opts)

    return _create


def generate_with_fallback(
    *,
    prompt: str,
    output_path: Path,
    aspect_ratio: str = "16:9",
    image_size: str = "2K",
    background: Optional[str] = None,
    mime_type: Optional[str] = None,
    thinking_level: Optional[str] = None,
    ref_images: Optional[Sequence[Dict[str, str]]] = None,
    start_model: Optional[str] = None,
    custom_models: Optional[Sequence[str]] = None,
    client_factory: Callable[[str, int], Any],
) -> Dict[str, Any]:
    """Attempt image generation across the resolved model ladder until one succeeds."""
    ladder = resolve_model_ladder(start_model=start_model, custom_models=custom_models)
    attempts: List[Dict[str, Any]] = []
    all_sanitizations: List[str] = []

    for model in ladder:
        spec = build_request_spec(
            model=model,
            prompt=prompt,
            aspect_ratio=aspect_ratio,
            image_size=image_size,
            background=background,
            mime_type=mime_type,
            thinking_level=thinking_level,
            ref_images=ref_images,
        )
        all_sanitizations.extend(spec["sanitizations"])
        try:
            client = client_factory(spec["api_version"], spec["timeout_ms"])
            interaction = client.interactions.create(**spec["params"])
            img_bytes, actual_mime = extract_image_from_interaction(interaction)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(img_bytes)

            downgraded = bool(attempts) or (model != DEFAULT_MODEL_LADDER[0])
            return {
                "status": "ok",
                "selected_model": model,
                "selected_model_name": MODEL_DISPLAY_NAMES.get(model, model),
                "downgraded": downgraded,
                "attempts": attempts,
                "sanitizations": all_sanitizations,
                "output_path": str(output_path.resolve()),
                "mime_type": actual_mime,
                "bytes_written": len(img_bytes),
            }
        except Exception as exc:
            should_fallback, reason = classify_api_error(exc)
            attempts.append(
                {
                    "model": model,
                    "model_name": MODEL_DISPLAY_NAMES.get(model, model),
                    "reason": reason,
                    "fallback": should_fallback,
                    "error": str(exc),
                }
            )
            if not should_fallback:
                return {
                    "status": "error",
                    "fatal": True,
                    "attempts": attempts,
                    "sanitizations": all_sanitizations,
                }

    return {
        "status": "exhausted",
        "fatal": False,
        "attempts": attempts,
        "sanitizations": all_sanitizations,
    }


def _load_ref_images(ref_paths: Sequence[str]) -> List[Dict[str, str]]:
    refs: List[Dict[str, str]] = []
    for raw_path in ref_paths:
        path = Path(raw_path)
        if not path.is_file():
            raise FileNotFoundError(f"找不到參考圖片：{path}")
        guessed_mime, _ = mimetypes.guess_type(str(path))
        mime = guessed_mime if guessed_mime in ("image/png", "image/jpeg", "image/webp") else "image/png"
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        refs.append({"mime_type": mime, "data": b64})
    return refs


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="使用 Google Gemini Interactions API 生圖，觸頂時依 Nano Banana 模型階梯自動降級。"
    )
    parser.add_argument("--prompt", help="生圖提示詞")
    parser.add_argument("--prompt-file", help="從 UTF-8 檔案讀取提示詞")
    parser.add_argument("--output", help="輸出圖片路徑（非 --dry-run 時必填）")
    parser.add_argument("--aspect-ratio", default="16:9", help="圖片長寬比（預設 16:9）")
    parser.add_argument("--image-size", default="2K", choices=VALID_IMAGE_SIZES, help="解析度（預設 2K）")
    parser.add_argument("--background", choices=("auto", "transparent", "opaque"), help="背景設定（NB3 v1beta）")
    parser.add_argument("--mime-type", choices=("image/png", "image/jpeg"), help="輸出 MIME 類型")
    parser.add_argument(
        "--thinking-level", choices=VALID_THINKING_LEVELS, help="思考等級（minimal/medium/high）"
    )
    parser.add_argument("--ref", action="append", default=[], help="參考圖片路徑（可重複指定）")
    parser.add_argument("--start-model", help="起始嘗試模型 ID（例：gemini-nano-banana-2.1）")
    parser.add_argument("--models", help="以逗號分隔的自訂降級模型清單")
    parser.add_argument("--dry-run", action="store_true", help="離線預覽降級階梯與請求規格（不呼叫 API）")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式輸出結果")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    prompt = args.prompt
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8").strip()
    if not prompt or not prompt.strip():
        print("錯誤：請提供 --prompt 或 --prompt-file。", file=sys.stderr)
        return 2

    if not args.dry_run and not args.output:
        print("錯誤：執行生圖時必須指定 --output。", file=sys.stderr)
        return 2

    custom_models = [m.strip() for m in args.models.split(",")] if args.models else None

    try:
        ref_images = _load_ref_images(args.ref) if args.ref else []
        ladder = resolve_model_ladder(start_model=args.start_model, custom_models=custom_models)
        specs = [
            build_request_spec(
                model=m,
                prompt=prompt,
                aspect_ratio=args.aspect_ratio,
                image_size=args.image_size,
                background=args.background,
                mime_type=args.mime_type,
                thinking_level=args.thinking_level,
                ref_images=ref_images,
            )
            for m in ladder
        ]
    except (ValueError, FileNotFoundError) as exc:
        print(f"參數錯誤：{exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        payload = {
            "status": "dry_run",
            "api": "interactions",
            "ladder": [
                {"model": m, "display_name": MODEL_DISPLAY_NAMES.get(m, m)} for m in ladder
            ],
            "requests": [
                {
                    "model": s["params"]["model"],
                    "api_version": s["api_version"],
                    "response_format": s["params"]["response_format"],
                    "sanitizations": s["sanitizations"],
                }
                for s in specs
            ],
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print("降級階梯：", " -> ".join(f"{m} ({MODEL_DISPLAY_NAMES.get(m, m)})" for m in ladder))
            for s in specs:
                print(
                    f"  - {s['params']['model']} [{s['api_version']}] "
                    f"format={s['params']['response_format']} sanitizations={s['sanitizations']}"
                )
        return 0

    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print(
            "錯誤：未偵測到環境變數 GEMINI_API_KEY（或 GOOGLE_API_KEY）。請先於環境變數設定後再執行。",
            file=sys.stderr,
        )
        return 2

    try:
        factory = _default_client_factory(api_key)
    except ImportError:
        print(
            '錯誤：缺少 google-genai 套件，請改用：uv run --with "google-genai>=3.8.0" python <skill_dir>/scripts/generate_image.py ...',
            file=sys.stderr,
        )
        return 2

    result = generate_with_fallback(
        prompt=prompt,
        output_path=Path(args.output),
        aspect_ratio=args.aspect_ratio,
        image_size=args.image_size,
        background=args.background,
        mime_type=args.mime_type,
        thinking_level=args.thinking_level,
        ref_images=ref_images,
        start_model=args.start_model,
        custom_models=custom_models,
        client_factory=factory,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if result["status"] == "ok":
            print(
                f"[OK] 使用模型：{result['selected_model']} ({result['selected_model_name']}) "
                f"| downgraded={result['downgraded']} | 檔案：{result['output_path']}"
            )
        else:
            print(f"[FAIL] 狀態：{result['status']} | 嘗試紀錄：{result['attempts']}", file=sys.stderr)

    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
