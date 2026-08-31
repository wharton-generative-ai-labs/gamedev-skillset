#!/usr/bin/env python3
"""gemini_directed_review.py — Per-persona directed Gemini analysis using a cached file URI.

Stage 2 of the hybrid AI-review pipeline. Where gemini_video_analyze.py uploads + does a generic
baseline pass, this tool reuses the cached file URI (Files API holds 48h) and runs a focused
persona-specific directive prompt. Same uploaded video, N different lenses.

Usage:
    python gemini_directed_review.py --file-uri <uri> --directive "<text>" --out <json> [--model NAME]
    python gemini_directed_review.py --file-uri <uri> --directive-file <path> --out <json> [--model NAME]

Env:
    GEMINI_API_KEY (env var) OR ~/.gamescout/config.yaml > api_keys.gemini (same resolution
    order as gemini_video_analyze.py and AIConfig.cs).

Exit codes:
    0 = success                          5 = generation failed
    2 = bad args / missing input         6 = output not valid JSON
    3 = no Gemini API key                7 = SDK missing (install google-genai)
    4 = file URI expired / invalid (caller should re-upload via gemini_video_analyze.py)
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path


# ---- API key resolution (mirror of gemini_video_analyze.py) ----

def _read_gamescout_key(service: str = "gemini") -> str:
    home = os.path.expanduser("~")
    path = Path(home) / ".gamescout" / "config.yaml"
    if not path.exists():
        return ""
    try:
        in_api_keys = False
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.rstrip()
            if line and not line.startswith((" ", "\t")):
                in_api_keys = line.startswith("api_keys")
                continue
            if not in_api_keys:
                continue
            stripped = line.strip()
            prefix = f"{service}:"
            if stripped.startswith(prefix):
                val = stripped[len(prefix):].strip()
                if val.startswith(("'", '"')) and val.endswith(("'", '"')):
                    val = val[1:-1]
                return val
    except Exception as e:
        print(f"[gemini-directed] gamescout yaml read failed: {e}", file=sys.stderr)
    return ""


def _resolve_api_key() -> tuple[str, str]:
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key, "env"
    gs_key = _read_gamescout_key("gemini")
    if gs_key:
        return gs_key, "gamescout"
    return "", ""


# ---- dependency probe ----

def _require_genai():
    try:
        from google import genai  # noqa: F401
        from google.genai import types  # noqa: F401
        return True
    except ImportError as e:
        print(f"FAIL: google-genai SDK not installed — {e}", file=sys.stderr)
        return False


# ---- output helpers ----

def _strip_fence(s: str) -> str:
    s = s.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)```\s*$", s, re.DOTALL)
    return m.group(1).strip() if m else s


def _generate(client, model: str, contents, force_json: bool = True) -> str:
    from google.genai import types
    config = None
    if force_json:
        # Ask the API for JSON natively — kills the "model answered in
        # markdown" failure mode at the source.
        config = types.GenerateContentConfig(response_mime_type="application/json")
    resp = client.models.generate_content(model=model, contents=contents, config=config)
    text = getattr(resp, "text", None)
    if text:
        return text
    try:
        return resp.candidates[0].content.parts[0].text
    except Exception:
        raise RuntimeError(f"no text in response: {resp!r}")


def _extract_json_object(s: str):
    """Salvage pass: parse the largest {...} substring (models sometimes wrap
    JSON in prose even when asked not to). Returns dict/list or None."""
    start = s.find("{")
    end = s.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(s[start:end + 1])
    except json.JSONDecodeError:
        return None


# ---- main ----

def main(argv) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file-uri", type=str, required=True,
                    help="Cached Files API name (e.g. 'files/abc123') from manifest.gemini_file_uri")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--directive", type=str, help="Inline directive prompt")
    src.add_argument("--directive-file", type=Path, help="Path to a text file containing the directive")
    ap.add_argument("--out", type=Path, required=True, help="Output JSON path")
    ap.add_argument("--model", type=str, default="gemini-2.5-flash",
                    help="Default gemini-2.5-flash (cheap). Override to gemini-2.5-pro for nuance.")
    args = ap.parse_args(argv[1:])

    api_key, key_source = _resolve_api_key()
    if not api_key:
        print("Gemini API key not found (env GEMINI_API_KEY OR ~/.gamescout/config.yaml > api_keys.gemini). "
              "Cannot run directed review.", file=sys.stderr)
        return 3
    print(f"[gemini-directed] Using API key from: {key_source}", file=sys.stderr)

    if not _require_genai():
        return 7

    from google import genai
    from google.genai import types

    # Resolve directive text
    if args.directive_file:
        if not args.directive_file.exists():
            print(f"directive file not found: {args.directive_file}", file=sys.stderr)
            return 2
        directive_text = args.directive_file.read_text(encoding="utf-8").strip()
    else:
        directive_text = args.directive.strip()

    if not directive_text:
        print("Empty directive", file=sys.stderr)
        return 2

    client = genai.Client(api_key=api_key)

    # Verify the cached file URI is still alive.
    try:
        file_obj = client.files.get(name=args.file_uri)
    except Exception as e:
        print(f"FAIL: file URI '{args.file_uri}' could not be retrieved — likely expired (Files API holds 48h). "
              f"Caller should re-upload via gemini_video_analyze.py. Error: {e}", file=sys.stderr)
        return 4

    state = getattr(file_obj, "state", None)
    state_name = getattr(state, "name", str(state))
    if state_name != "ACTIVE":
        print(f"FAIL: file URI state={state_name} (expected ACTIVE)", file=sys.stderr)
        return 4

    print(f"[gemini-directed] file URI confirmed ACTIVE: {args.file_uri}", file=sys.stderr)
    print(f"[gemini-directed] Generating with model={args.model}, directive_len={len(directive_text)} chars",
          file=sys.stderr)

    try:
        raw = _generate(client, args.model, [file_obj, directive_text])
    except Exception as e:
        print(f"FAIL: generation error — {e}", file=sys.stderr)
        return 5

    cleaned = _strip_fence(raw)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        parsed = _extract_json_object(cleaned)

    if parsed is None:
        # NEVER discard the review (the old behavior truncated to 2000 chars
        # on stderr and exited 6, losing the full output every markdown run).
        # Preserve the complete raw text so downstream readers still get it.
        if not raw.strip():
            print("FAIL: model returned empty output", file=sys.stderr)
            return 6
        print("WARN: output is not valid JSON — preserving FULL raw text in out file "
              f"({len(raw)} chars) under format=raw_text", file=sys.stderr)
        parsed = {"format": "raw_text", "raw": raw}
    if not isinstance(parsed, dict):
        parsed = {"format": "json_array", "items": parsed}

    # Tag what we ran for traceability
    parsed.setdefault("model", args.model)
    parsed.setdefault("file_uri", args.file_uri)
    parsed.setdefault("directive_chars", len(directive_text))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(parsed, indent=2), encoding="utf-8")

    obs_count = len(parsed.get("observations", []))
    print(f"[gemini-directed] OK — wrote {args.out} ({obs_count} observations)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
