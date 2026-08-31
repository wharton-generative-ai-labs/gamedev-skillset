#!/usr/bin/env python3
"""gemini_video_analyze.py — Stage 1 of the hybrid AI-review pipeline for make-game.

Runs Gemini's native video understanding over a playtest recording, produces a structured
JSON timeline (events + audio cues + key frame timestamps + question-specific observations).
The Claude playtest-reviewer panel reads this JSON in Stage 2 and only Reads ~10 key frames
instead of 60-100 uniform extractions.

Usage:
    python gemini_video_analyze.py --video <path>   --out <json> [--questions <txt>] [--loop N] [--model NAME]
    python gemini_video_analyze.py --youtube <url>  --out <json> [--questions <txt>] [--loop N] [--model NAME]

Env:
    GEMINI_API_KEY (required) — if missing, exits with code 3 so video_prep.py can fall back.

Exit codes:
    0 = success                          5 = generation failed
    2 = bad args / missing input         6 = output not valid JSON
    3 = GEMINI_API_KEY not set           7 = SDK missing (install google-genai)
    4 = upload / processing failed
"""

import argparse
import datetime as _dt
import json
import os
import re
import sys
import time
from pathlib import Path


# ---- dependency probe ----

def _require_genai():
    try:
        from google import genai  # noqa: F401
        from google.genai import types  # noqa: F401
        return True
    except ImportError as e:
        print(f"FAIL: google-genai SDK not installed — {e}", file=sys.stderr)
        print("Install: pip install google-genai", file=sys.stderr)
        return False


# ---- API key resolution ----
#
# Matches the resolution order in AIConfig.cs (Unity side) shared with the image-gen tool's existing
# setup. Order:
#   1. GEMINI_API_KEY env var
#   2. ~/.gamescout/config.yaml → api_keys.gemini (add api_keys.gemini to that file)
#
# Minimal YAML reader — only supports the api_keys.<service>: <value> structure that
# gamescout writes. Same parser shape as AIConfig.cs's ReadGamescoutKey.

def _read_gamescout_key(service: str = "gemini") -> str:
    home = os.path.expanduser("~")
    path = Path(home) / ".gamescout" / "config.yaml"
    if not path.exists():
        return ""
    try:
        in_api_keys = False
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.rstrip()
            # Top-level key boundary detection — same logic as AIConfig.cs.
            if line and not line.startswith((" ", "\t")):
                in_api_keys = line.startswith("api_keys")
                continue
            if not in_api_keys:
                continue
            stripped = line.strip()
            prefix = f"{service}:"
            if stripped.startswith(prefix):
                val = stripped[len(prefix):].strip()
                # Strip optional quotes.
                if val.startswith(("'", '"')) and val.endswith(("'", '"')):
                    val = val[1:-1]
                return val
    except Exception as e:
        print(f"[gemini] gamescout yaml read failed: {e}", file=sys.stderr)
    return ""


def _resolve_api_key() -> tuple[str, str]:
    """Return (key, source) where source is 'env', 'gamescout', or '' (none)."""
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key, "env"
    gs_key = _read_gamescout_key("gemini")
    if gs_key:
        return gs_key, "gamescout"
    return "", ""


# ---- prompt ----

DEFAULT_PROMPT_TEMPLATE = """You are reviewing a game playtest video for the make-game pipeline.
Active loop: {loop_desc}

The user is being questioned on the following items. Your job is to OBSERVE what actually happened in the video so the downstream review panel can ground its verdict in evidence:

<questions>
{questions}
</questions>

Produce a STRICT JSON object with these keys (use MM:SS timestamps throughout):

{{
  "duration_sec": <number>,
  "model": "<model name>",
  "summary": "<2-3 sentence overview of the playtest>",
  "events": [
    {{"t": "MM:SS", "what": "<short factual observation>", "tags": [<lowercase strings>]}}
  ],
  "audio_notable": ["MM:SS: <cue>", ...],
  "question_specific_observations": {{
    "<question_short_id>": "<one-sentence observation, with timestamps>"
  }},
  "key_frame_timestamps": ["MM:SS", ...]
}}

Hard rules for your output:
  1. EVENTS must be factual. "Ball overshoots paddle at 00:11" — yes. "Player feels frustrated" — no, unless you can hear it on audio.
  2. AUDIO_NOTABLE includes player utterances, in-game SFX patterns, silence breaks. Skip empty if the recording has no audible signal.
  3. QUESTION_SPECIFIC_OBSERVATIONS — one bullet per question id given to you above. Anchor to timestamps from the events list.
  4. KEY_FRAME_TIMESTAMPS — 5-10 most-revealing moments. These will be selectively Re-extracted as still frames for the downstream Claude panel; pick the ones where a still image best conveys the observation.
  5. Don't hedge. Don't invent. If the video doesn't show evidence for a question, write "No direct evidence in this recording."

Output JSON only, no prose around it, no markdown code fences.
"""


def _build_prompt(questions_text: str, loop: int | None) -> str:
    loop_desc = f"Loop {loop}" if loop else "(unspecified)"
    q = questions_text.strip() if questions_text else "(no specific questions provided — focus on overall pacing, friction points, audio cues, and any visible UX issues)"
    return DEFAULT_PROMPT_TEMPLATE.format(loop_desc=loop_desc, questions=q)


# ---- video upload (local) ----

def _upload_and_wait(client, video_path: Path, poll_timeout_sec: int = 600):
    """Upload via Files API and poll until state == ACTIVE. Returns the File handle."""
    print(f"[gemini] Uploading {video_path} ({video_path.stat().st_size / 1e6:.1f} MB)...", file=sys.stderr)
    file_obj = client.files.upload(file=str(video_path))

    deadline = time.time() + poll_timeout_sec
    while True:
        refreshed = client.files.get(name=file_obj.name)
        state = getattr(refreshed, "state", None)
        state_name = getattr(state, "name", str(state))
        if state_name == "ACTIVE":
            print(f"[gemini] File ACTIVE: {file_obj.name}", file=sys.stderr)
            return refreshed
        if state_name == "FAILED":
            raise RuntimeError(f"upload processing failed: {refreshed}")
        if time.time() > deadline:
            raise TimeoutError(f"upload still {state_name} after {poll_timeout_sec}s")
        print(f"[gemini] state={state_name} ... waiting", file=sys.stderr)
        time.sleep(5)


# ---- generation ----

def _generate(client, model: str, contents, force_json: bool = True) -> str:
    """Single generate_content call. Returns raw text output."""
    from google.genai import types
    config = None
    if force_json:
        # Ask the API for JSON natively — kills the "model answered in
        # markdown" failure mode at the source. (Same as gemini_directed_review.py.)
        config = types.GenerateContentConfig(response_mime_type="application/json")
    resp = client.models.generate_content(model=model, contents=contents, config=config)
    # New SDK exposes .text as a convenience; fall back to candidates[0].content.parts[0].text.
    text = getattr(resp, "text", None)
    if text:
        return text
    try:
        return resp.candidates[0].content.parts[0].text
    except Exception:
        raise RuntimeError(f"no text in response: {resp!r}")


def _strip_fence(s: str) -> str:
    """Strip ```json ... ``` markdown fences if the model added them despite instructions."""
    s = s.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)```\s*$", s, re.DOTALL)
    return m.group(1).strip() if m else s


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
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--video", type=Path, help="local video file path")
    src.add_argument("--youtube", type=str, help="YouTube URL (owned or public)")
    ap.add_argument("--out", type=Path, required=True, help="output JSON path")
    ap.add_argument("--questions", type=Path, default=None, help="text file listing questionnaire questions")
    ap.add_argument("--loop", type=int, default=None, help="active loop number (for prompt context)")
    ap.add_argument("--model", type=str, default="gemini-2.5-pro", help="Gemini model name")
    ap.add_argument("--cleanup", action="store_true",
                    help="Delete the uploaded file after generation. Default OFF so the file persists "
                         "~48h for stage-2 directed reviews via gemini_directed_review.py.")
    args = ap.parse_args(argv[1:])

    api_key, key_source = _resolve_api_key()
    if not api_key:
        print("Gemini API key not found (checked GEMINI_API_KEY env var + ~/.gamescout/config.yaml). "
              "Skipping Gemini stage — video_prep.py should fall back. "
              "Set up via: `setx GEMINI_API_KEY <key>` (Windows) / `export GEMINI_API_KEY=<key>` (POSIX), or add api_keys.gemini to ~/.gamescout/config.yaml.",
              file=sys.stderr)
        return 3
    print(f"[gemini] Using API key from: {key_source}", file=sys.stderr)

    if not _require_genai():
        return 7

    from google import genai
    from google.genai import types

    if args.video and not args.video.exists():
        print(f"video not found: {args.video}", file=sys.stderr)
        return 2

    questions_text = ""
    if args.questions:
        if not args.questions.exists():
            print(f"questions file not found: {args.questions}", file=sys.stderr)
            return 2
        questions_text = args.questions.read_text(encoding="utf-8")

    prompt = _build_prompt(questions_text, args.loop)

    client = genai.Client(api_key=api_key)

    file_obj = None
    try:
        # ---- prepare content parts ----
        if args.video:
            file_obj = _upload_and_wait(client, args.video)
            contents = [file_obj, prompt]
        else:
            yt_part = types.Part(file_data=types.FileData(file_uri=args.youtube, mime_type="video/*"))
            contents = [yt_part, prompt]

        # ---- generate ----
        print(f"[gemini] Generating with model={args.model}...", file=sys.stderr)
        try:
            raw = _generate(client, args.model, contents)
        except Exception as e:
            print(f"FAIL: generation error — {e}", file=sys.stderr)
            return 5

        # ---- parse + write ----
        cleaned = _strip_fence(raw)
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            parsed = _extract_json_object(cleaned)

        if parsed is None:
            # NEVER discard the analysis (the old behavior printed only the first
            # 2000 chars to stderr and exited 6, losing the full output every
            # markdown run). Preserve the complete raw text so the downstream
            # panel still gets it; video_prep falls back to adaptive frame
            # extraction when key_frame_timestamps is absent.
            if not raw.strip():
                print("FAIL: model returned empty output", file=sys.stderr)
                return 6
            print("WARN: output is not valid JSON — preserving FULL raw text in out file "
                  f"({len(raw)} chars) under format=raw_text", file=sys.stderr)
            parsed = {"format": "raw_text", "raw": raw}
        if not isinstance(parsed, dict):
            parsed = {"format": "json_array", "items": parsed}

        # Force the canonical "model" field to reflect what we actually called.
        parsed["model"] = args.model

        # Save the cached Files API URI so stage-2 directed reviews (gemini_directed_review.py) can
        # reuse the same upload without re-uploading. Gemini's Files API holds ~48h.
        if file_obj is not None:
            parsed["gemini_file_uri"] = file_obj.name  # e.g. "files/abc123"
            expires_at = _dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(hours=48)
            parsed["gemini_file_uri_expires_at"] = expires_at.isoformat()
        else:
            # YouTube URL path — there's no Files API URI; downstream tools should skip directed mode.
            parsed["gemini_file_uri"] = None
            parsed["gemini_file_uri_expires_at"] = None

        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
        print(f"[gemini] OK — wrote {args.out} ({len(parsed.get('events', []))} events, "
              f"{len(parsed.get('key_frame_timestamps', []))} key frames)", file=sys.stderr)
        if parsed.get("gemini_file_uri"):
            print(f"[gemini] file_uri preserved for stage-2 directed reviews: {parsed['gemini_file_uri']} "
                  f"(expires {parsed['gemini_file_uri_expires_at']})", file=sys.stderr)
        return 0

    except Exception as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 4
    finally:
        # ONLY delete the upload if the caller explicitly asked. Default is to keep the file alive
        # ~48h so stage-2 directed reviews (gemini_directed_review.py) can reuse it cheaply.
        if args.cleanup and file_obj is not None:
            try:
                client.files.delete(name=file_obj.name)
                print(f"[gemini] cleaned up uploaded file: {file_obj.name}", file=sys.stderr)
            except Exception:
                pass


if __name__ == "__main__":
    sys.exit(main(sys.argv))
