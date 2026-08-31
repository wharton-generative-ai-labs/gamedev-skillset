#!/usr/bin/env python3
"""video_prep.py — prepare a user's playtest recording for review by the AI panel.

Usage:
    python ~/.claude/tools/video_prep.py <video_path> <out_dir> [--fps N] [--max-frames N] [--no-audio]

What it does:
  1. Probes video duration via ffprobe.
  2. Picks a sampling strategy per duration (see "Sampling strategy" below) unless --fps is given.
  3. Extracts frames as <out_dir>/frame_<HHMMSS>_<idx>.jpg via ffmpeg.
  4. Optionally extracts audio + transcribes via whisper (if available) to <out_dir>/transcript.txt.
  5. Writes <out_dir>/manifest.json listing frames with timestamps + transcript path.

The AI panel (playtest-reviewer agent) reads the manifest, then `Read`s each frame as image input,
then `Read`s the transcript. Each persona answers the questionnaire grounded in what it observed.

Sampling strategy (duration-adaptive, mirrors community Claude-video tools):
    ≤  30s : ~30 frames (~1 fps)
    ≤  60s : ~40 frames (~0.66 fps)
    ≤ 180s : ~60 frames (~0.33 fps)
    ≤ 600s : ~80 frames (~0.13 fps)
    else   : 100 frames (sparse)

Overrideable via --fps F (uniform F frames per second) or --max-frames N.

Dependencies: ffmpeg + ffprobe in PATH. whisper-cpp / openai-whisper / mlx-whisper optional for
audio. Falls back gracefully if whisper isn't installed (transcript = empty).
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def have(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def probe_duration(video: Path) -> float:
    """Return video duration in seconds via ffprobe. -1 on failure."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return float(out) if out else -1.0
    except Exception:
        return -1.0


def pick_strategy(duration: float, override_fps: float | None, override_max: int | None) -> tuple[float, int]:
    """Return (fps, max_frames) for extraction."""
    if override_fps and override_max:
        return override_fps, override_max
    if override_fps:
        return override_fps, max(10, int(duration * override_fps))
    if override_max:
        return max(0.05, override_max / max(duration, 1.0)), override_max

    # Adaptive defaults.
    if duration <= 30:
        return 1.0, 30
    if duration <= 60:
        return 0.66, 40
    if duration <= 180:
        return 0.33, 60
    if duration <= 600:
        return 0.13, 80
    return 0.1, 100


def extract_frames(video: Path, out_dir: Path, fps: float, max_frames: int) -> list[dict]:
    """Run ffmpeg to extract frames at `fps`, capped at `max_frames`. Returns list of frame dicts
    with {path, t_sec} for the manifest.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = str(out_dir / "frame_%04d.jpg")
    # Use a scaling filter so frames aren't full 4K (waste of tokens). Cap longest edge to 1280.
    vf = f"fps={fps},scale='if(gt(iw,ih),min(1280,iw),-2)':'if(gt(ih,iw),min(1280,ih),-2)'"
    cmd = ["ffmpeg", "-y", "-i", str(video), "-vf", vf, "-frames:v", str(max_frames),
           "-q:v", "3", pattern]
    print(f"[video_prep] ffmpeg fps={fps:.3f} max_frames={max_frames}")
    subprocess.run(cmd, check=True, capture_output=True)

    frames = []
    for p in sorted(out_dir.glob("frame_*.jpg")):
        idx = int(p.stem.split("_")[-1])
        t = (idx - 1) / fps  # ffmpeg's -vf fps generates frame 1 at t≈0
        frames.append({"path": str(p.resolve()), "t_sec": round(t, 3), "idx": idx})
    return frames


def extract_transcript(video: Path, out_dir: Path) -> str | None:
    """Try multiple whisper backends. Return path to transcript.txt or None if all fail."""
    transcript = out_dir / "transcript.txt"

    # Backend 1: openai-whisper CLI
    if have("whisper"):
        try:
            subprocess.run(
                ["whisper", str(video), "--model", "small.en", "--output_dir", str(out_dir),
                 "--output_format", "txt", "--language", "en"],
                check=True, capture_output=True, timeout=600,
            )
            # whisper writes <stem>.txt; rename
            candidate = out_dir / (video.stem + ".txt")
            if candidate.exists():
                candidate.replace(transcript)
                return str(transcript.resolve())
        except Exception as e:
            print(f"[video_prep] openai-whisper failed: {e}", file=sys.stderr)

    # Backend 2: mlx-whisper (Apple Silicon)
    if have("mlx_whisper"):
        try:
            subprocess.run(
                ["mlx_whisper", str(video), "--model", "mlx-community/whisper-small.en",
                 "--output-dir", str(out_dir), "--output-format", "txt"],
                check=True, capture_output=True, timeout=600,
            )
            candidate = out_dir / (video.stem + ".txt")
            if candidate.exists():
                candidate.replace(transcript)
                return str(transcript.resolve())
        except Exception as e:
            print(f"[video_prep] mlx_whisper failed: {e}", file=sys.stderr)

    # Backend 3: ffmpeg extracts WAV, leave transcription to caller.
    if have("ffmpeg"):
        wav = out_dir / "audio.wav"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(video), "-vn", "-ar", "16000", "-ac", "1", str(wav)],
                check=True, capture_output=True,
            )
            print(f"[video_prep] audio extracted to {wav} (no transcript — install whisper)")
        except Exception as e:
            print(f"[video_prep] audio extract failed: {e}", file=sys.stderr)

    return None


def _mmss_to_sec(t: str) -> float:
    """Convert MM:SS or H:MM:SS to seconds. Returns -1 on parse failure."""
    parts = t.strip().split(":")
    try:
        parts = [int(p) for p in parts]
    except ValueError:
        return -1.0
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return -1.0


def try_gemini_first(video: Path, out_dir: Path, questions_path: Path | None,
                     loop: int | None, gemini_model: str) -> dict | None:
    """Try the Gemini stage. The subprocess (gemini_video_analyze.py) resolves the API key from
    GEMINI_API_KEY env var or ~/.gamescout/config.yaml — same order as AIConfig.cs uses on the
    Unity side. If the key isn't found in either, the subprocess exits 3 and we fall back.
    Returns the parsed analysis dict on success, None on any failure path.
    """
    script = Path(__file__).with_name("gemini_video_analyze.py")
    if not script.exists():
        print(f"[video_prep] gemini_video_analyze.py not found at {script}", file=sys.stderr)
        return None

    out_json = out_dir / "gemini_analysis.json"
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [sys.executable, str(script),
           "--video", str(video),
           "--out", str(out_json),
           "--model", gemini_model]
    if questions_path is not None:
        cmd += ["--questions", str(questions_path)]
    if loop is not None:
        cmd += ["--loop", str(loop)]

    print(f"[video_prep] Running Gemini stage: {' '.join(cmd)}", file=sys.stderr)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.stderr:
        # Forward Gemini's stderr so failure modes are visible.
        sys.stderr.write(proc.stderr)
    if proc.returncode != 0:
        print(f"[video_prep] Gemini stage failed with exit={proc.returncode} — falling back", file=sys.stderr)
        return None
    if not out_json.exists():
        print(f"[video_prep] Gemini stage produced no output at {out_json} — falling back", file=sys.stderr)
        return None

    try:
        return json.loads(out_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"[video_prep] Gemini output not valid JSON: {e} — falling back", file=sys.stderr)
        return None


def extract_key_frames(video: Path, out_dir: Path, timestamps_sec: list[float]) -> list[dict]:
    """Extract one frame per timestamp via ffmpeg -ss. Returns frame dicts with {path, t_sec, idx}.
    Used in Gemini mode — replaces extract_frames() with a sparse list keyed off Gemini's
    key_frame_timestamps.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    # Scale longest edge to 1280 to control token cost downstream.
    vf = "scale='if(gt(iw,ih),min(1280,iw),-2)':'if(gt(ih,iw),min(1280,ih),-2)'"
    for idx, t_sec in enumerate(timestamps_sec, start=1):
        out_path = out_dir / f"keyframe_{idx:02d}_{int(t_sec):04d}s.jpg"
        cmd = ["ffmpeg", "-y", "-ss", str(t_sec), "-i", str(video),
               "-frames:v", "1", "-vf", vf, "-q:v", "3", str(out_path)]
        proc = subprocess.run(cmd, capture_output=True)
        if proc.returncode == 0 and out_path.exists():
            frames.append({"path": str(out_path.resolve()), "t_sec": round(t_sec, 3), "idx": idx})
        else:
            print(f"[video_prep] key-frame extract failed at t={t_sec}: {proc.stderr.decode(errors='replace')[:200]}",
                  file=sys.stderr)
    return frames


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--fps", type=float, default=None, help="Override sampling fps")
    ap.add_argument("--max-frames", type=int, default=None, help="Override max frame count")
    ap.add_argument("--no-audio", action="store_true", help="Skip transcript generation")
    # ---- Gemini hybrid path ----
    ap.add_argument("--no-gemini", action="store_true",
                    help="Force-disable the Gemini stage even if GEMINI_API_KEY is set")
    ap.add_argument("--questions", type=Path, default=None,
                    help="Text file listing questionnaire questions (passed to Gemini for context)")
    ap.add_argument("--loop", type=int, default=None,
                    help="Active loop number (passed to Gemini for prompt context)")
    ap.add_argument("--gemini-model", type=str, default="gemini-2.5-pro",
                    help="Gemini model name; default gemini-2.5-pro")
    args = ap.parse_args(argv[1:])

    if not args.video.exists():
        print(f"video not found: {args.video}", file=sys.stderr)
        return 2
    if not have("ffmpeg") or not have("ffprobe"):
        print("ffmpeg and ffprobe must be installed and in PATH", file=sys.stderr)
        return 2

    duration = probe_duration(args.video)
    if duration <= 0:
        print(f"could not probe duration; assuming 60s", file=sys.stderr)
        duration = 60.0

    # ---- Gemini stage (preferred path) ----
    gemini_analysis = None
    if not args.no_gemini:
        gemini_analysis = try_gemini_first(
            args.video, args.out_dir, args.questions, args.loop, args.gemini_model)

    if gemini_analysis is not None:
        # Extract only the key frames Gemini flagged.
        raw_ts = gemini_analysis.get("key_frame_timestamps", [])
        ts_sec = []
        for t in raw_ts:
            sec = _mmss_to_sec(t) if isinstance(t, str) else float(t)
            if sec >= 0:
                ts_sec.append(min(sec, duration - 0.1))
        if not ts_sec:
            print("[video_prep] Gemini returned no key_frame_timestamps — falling back to adaptive", file=sys.stderr)
        else:
            print(f"[video_prep] Gemini mode: extracting {len(ts_sec)} key frames", file=sys.stderr)
            frames = extract_key_frames(args.video, args.out_dir, ts_sec)
            manifest = {
                "video": str(args.video.resolve()),
                "duration_sec": round(duration, 2),
                "frame_count": len(frames),
                "frames": frames,
                # ---- new hybrid fields ----
                "gemini_mode": True,
                "gemini_analysis_path": str((args.out_dir / "gemini_analysis.json").resolve()),
                "gemini_model": gemini_analysis.get("model", args.gemini_model),
                # Stage-2 directed reviews (gemini_directed_review.py) reuse the cached file URI
                # without re-uploading. Gemini's Files API holds ~48h.
                "gemini_file_uri": gemini_analysis.get("gemini_file_uri"),
                "gemini_file_uri_expires_at": gemini_analysis.get("gemini_file_uri_expires_at"),
                # Transcript is implicit in gemini_analysis.audio_notable; no separate Whisper needed.
                "transcript": None,
            }
            manifest_path = args.out_dir / "manifest.json"
            manifest_path.write_text(json.dumps(manifest, indent=2))
            print(f"[video_prep] DONE (gemini mode) — {len(frames)} key frames, "
                  f"analysis at {manifest['gemini_analysis_path']}")
            if manifest["gemini_file_uri"]:
                print(f"[video_prep] file_uri preserved for directed reviews: {manifest['gemini_file_uri']} "
                      f"(expires {manifest['gemini_file_uri_expires_at']})")
            print(f"[video_prep] manifest: {manifest_path.resolve()}")
            return 0

    # ---- Fallback: existing adaptive ffmpeg path ----
    fps, max_frames = pick_strategy(duration, args.fps, args.max_frames)
    frames = extract_frames(args.video, args.out_dir, fps, max_frames)

    transcript_path = None if args.no_audio else extract_transcript(args.video, args.out_dir)

    manifest = {
        "video": str(args.video.resolve()),
        "duration_sec": round(duration, 2),
        "fps_sampled": round(fps, 3),
        "frame_count": len(frames),
        "max_frames_target": max_frames,
        "transcript": transcript_path,
        "frames": frames,
        "gemini_mode": False,
        "gemini_analysis_path": None,
        "gemini_file_uri": None,
        "gemini_file_uri_expires_at": None,
    }
    manifest_path = args.out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))

    print(f"[video_prep] DONE (ffmpeg fallback) — {len(frames)} frames, transcript={transcript_path or 'none'}")
    print(f"[video_prep] manifest: {manifest_path.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
