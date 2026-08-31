#!/usr/bin/env python3
"""gemini_analyzer_gui.py — desktop GUI for the Gemini video-analysis pipeline.

Pick a video, optionally type a question, hit a button:

  RUN ANALYSIS  — starts a FRESH session for the video. Shells out to video_prep.py
      (Gemini native ingest -> gemini_analysis.json event timeline + keyframes). If the
      directive box has text, that text is asked as the FIRST question of the session.
      Empty directive => naive analysis only.

  ASK FOLLOW-UP — asks another question about the SAME video WITHOUT re-uploading
      (the upload's file_uri lives ~48h). Answers build on the conversation so far, so
      you can drill in: "what about the death at 2:00?", "was that fair?", etc. Works
      even after restarting the app, as long as you point the output folder at a prior
      analysis (<48h old).

The directed / follow-up answers go DIRECTLY to the Gemini API (full, untruncated) and
are appended to conversation.md in the output folder.

Run:   python gemini_analyzer_gui.py       (or double-click Launch-Gemini-Analyzer.bat)

Requirements: ffmpeg + ffprobe on PATH · google-genai installed · a Gemini key in
              %GEMINI_API_KEY% or ~/.gamescout/config.yaml (api_keys.gemini).
"""

import json
import os
import queue
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox


# ----------------------------------------------------------------------------
# Config
# ----------------------------------------------------------------------------
TOOLS_DIR = Path(__file__).resolve().parent
VIDEO_PREP = TOOLS_DIR / "video_prep.py"
MODELS = ["gemini-2.5-pro", "gemini-2.5-flash"]
DEFAULT_MODEL = "gemini-2.5-pro"
API_TIMEOUT_MS = 600_000       # 10 min ceiling per Gemini request so a hang can't lock the UI
MAX_STAGE1_SECONDS = 1200      # hard cap on the video_prep subprocess (upload+ingest) so it can't hang forever
VIDEO_TYPES = [("Video files", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v"), ("All files", "*.*")]

FIRST_TURN_PREAMBLE = (
    "You are a senior game / UX designer reviewing this playtest video. Answer the "
    "user's question THOROUGHLY, grounded strictly in what is visible and audible in the "
    "video, citing MM:SS timestamps for every claim. Be concrete and skeptical; if the "
    "video shows no evidence for something, say so plainly. Markdown is fine.\n\n"
    "=== QUESTION ===\n"
)

DONE = object()          # sentinel: worker finished
STATUS = "__STATUS__"    # ("__STATUS__", text): update the status label


# ----------------------------------------------------------------------------
# Gemini API key resolution  (mirrors gemini_video_analyze.py / AIConfig.cs)
# ----------------------------------------------------------------------------
def read_gamescout_key(service: str = "gemini") -> str:
    path = Path(os.path.expanduser("~")) / ".gamescout" / "config.yaml"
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
                if len(val) >= 2 and val[0] in "'\"" and val[-1] in "'\"":
                    val = val[1:-1]
                return val
    except Exception:
        return ""
    return ""


def resolve_key() -> str:
    env = os.environ.get("GEMINI_API_KEY", "").strip()
    return env if env else read_gamescout_key("gemini")


# ----------------------------------------------------------------------------
# Pure helpers (unit-testable without a display)
# ----------------------------------------------------------------------------
def default_out_dir(video_path: str) -> str:
    p = Path(video_path)
    return str(p.parent / f"{p.stem}_gemini")


def count_prior_turns(out_dir: str) -> int:
    """How many Q&A turns are already in this folder's conversation.md (so follow-ups
    after reloading a folder continue the numbering instead of restarting at Q1)."""
    conv = Path(out_dir) / "conversation.md"
    if not conv.exists():
        return 0
    try:
        return sum(1 for line in conv.read_text(encoding="utf-8").splitlines()
                   if line.startswith("## Q"))
    except Exception:
        return 0


def safe_for_tk(text) -> str:
    """Tk (Tcl 8.6, which Python ships) cannot render characters above U+FFFF and raises
    TclError on insert. LLM output routinely contains emoji (astral plane), so replace them
    for DISPLAY only — the full untouched text is still saved to disk (conversation.md)."""
    try:
        return "".join(ch if ord(ch) <= 0xFFFF else "�" for ch in str(text))
    except Exception:
        return str(text).encode("ascii", "replace").decode("ascii")


def render_naive(analysis: dict) -> str:
    out = [f"DURATION: {analysis.get('duration_sec', '?')}s     MODEL: {analysis.get('model', '?')}"]
    if analysis.get("summary"):
        out.append("\nSUMMARY\n  " + str(analysis["summary"]))
    events = analysis.get("events", []) or []
    if events:
        out.append("\nEVENTS")
        for e in events:
            tags = ",".join(e.get("tags", []) or [])
            line = f"  {e.get('t', '--:--')}   {e.get('what', '')}"
            if tags:
                line += f"      [{tags}]"
            out.append(line)
    audio = analysis.get("audio_notable", []) or []
    if audio:
        out.append("\nAUDIO")
        out += [f"  {a}" for a in audio]
    qso = analysis.get("question_specific_observations", {}) or {}
    if qso:
        out.append("\nOBSERVATIONS")
        out += [f"  [{k}] {v}" for k, v in qso.items()]
    kf = analysis.get("key_frame_timestamps", []) or []
    if kf:
        out.append("\nKEY FRAMES: " + ", ".join(str(x) for x in kf))
    if analysis.get("gemini_file_uri"):
        out.append(f"\nfile_uri: {analysis['gemini_file_uri']}  "
                   f"(expires {analysis.get('gemini_file_uri_expires_at', '?')})")
    return "\n".join(out)


def extract_response_text(resp) -> str:
    text = getattr(resp, "text", None)
    if text:
        return text
    try:
        return resp.candidates[0].content.parts[0].text
    except Exception as e:
        raise RuntimeError(f"no text in Gemini response: {e}")


def make_client(key):
    """genai.Client with an explicit request timeout so a stalled call raises, never hangs."""
    from google import genai
    from google.genai import types
    return genai.Client(api_key=key, http_options=types.HttpOptions(timeout=API_TIMEOUT_MS))


# ----------------------------------------------------------------------------
# Stage 1 (naive) — shells out to video_prep.py.  Returns the analysis dict or None.
# ----------------------------------------------------------------------------
def run_naive(video: str, out_dir: str, model: str, log) -> dict | None:
    video_p = Path(video)
    if not video_p.exists():
        log(f"ERROR: video not found: {video}")
        return None
    if not VIDEO_PREP.exists():
        log(f"ERROR: video_prep.py not found at {VIDEO_PREP}")
        return None

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    log(f"[stage 1] Naive analysis — uploading + Gemini native ingest ({model}).")
    log(f"          video : {video_p}")
    log(f"          out   : {out}")
    log("          (upload + processing can take 1-3 min for a large file)\n")

    cmd = [sys.executable, str(VIDEO_PREP), str(video_p), str(out), "--gemini-model", model]
    analysis_path = out / "gemini_analysis.json"
    run_started = time.time()   # freshness marker: only trust a JSON written by THIS run
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1, cwd=str(TOOLS_DIR))
    except Exception as e:
        log(f"ERROR: could not launch video_prep.py: {e}")
        return None

    # Watchdog: kill the subprocess if it exceeds the hard cap, so a stalled upload/
    # ingest can't block the worker forever (which would strand the UI with no DONE).
    killed = {"v": False}

    def _watchdog():
        killed["v"] = True
        try:
            proc.kill()
        except Exception:
            pass

    wd = threading.Timer(MAX_STAGE1_SECONDS, _watchdog)
    wd.daemon = True
    wd.start()
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            log(line.rstrip("\n"))
        rc = proc.wait()
    finally:
        wd.cancel()

    if killed["v"]:
        log(f"\nERROR: stage 1 exceeded {MAX_STAGE1_SECONDS // 60} min and was cancelled "
            "(stuck upload/ingest?). Check your connection and try again.")
        return None

    fresh = analysis_path.exists() and analysis_path.stat().st_mtime >= run_started - 2
    if not fresh:
        if analysis_path.exists():
            log(f"\nERROR: video_prep.py exited {rc} and did NOT write a fresh gemini_analysis.json "
                f"this run — refusing to show stale output from a previous run. See the log above.")
        else:
            log("\nERROR: no gemini_analysis.json was produced. The Gemini stage likely failed or "
                "fell back to ffmpeg (missing key / SDK / ffmpeg). See the log above.")
        return None
    if rc != 0:
        log(f"\n[stage 1] note: video_prep.py exited {rc} but a fresh analysis was written — continuing.")

    try:
        analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    except Exception as e:
        log(f"\nERROR: could not read gemini_analysis.json: {e}")
        return None

    log("\n" + "=" * 60)
    log("NAIVE ANALYSIS")
    log("=" * 60)
    log(render_naive(analysis))
    log(f"\nfiles written to: {out}")
    return analysis


# ----------------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------------
class AnalyzerGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.q: "queue.Queue" = queue.Queue()
        self.running = False
        self._auto_out = ""          # last output-folder value WE auto-filled (vs a user edit)
        self._shown_prior = ""       # last folder whose prior results we displayed (dedup)

        # per-video chat session state (mutated only by the single active worker)
        self.client = None
        self.chat = None
        self.chat_uri = None         # file_uri the current chat is bound to
        self._pending_file = None    # file handle to attach on the chat's first message
        self.turn = 0
        self.session_uri = None
        self.session_out = ""
        self.session_video = ""

        root.title("Gemini Video Analyzer")
        root.geometry("940x800")
        root.minsize(760, 580)
        pad = dict(padx=10, pady=4)

        vrow = ttk.Frame(root); vrow.pack(fill="x", **pad)
        ttk.Label(vrow, text="Video file:", width=12).pack(side="left")
        self.video_var = tk.StringVar()
        ttk.Entry(vrow, textvariable=self.video_var).pack(side="left", fill="x", expand=True)
        ttk.Button(vrow, text="Browse…", command=self.browse_video).pack(side="left", padx=(6, 0))

        orow = ttk.Frame(root); orow.pack(fill="x", **pad)
        ttk.Label(orow, text="Output folder:", width=12).pack(side="left")
        self.out_var = tk.StringVar()
        ttk.Entry(orow, textvariable=self.out_var).pack(side="left", fill="x", expand=True)
        ttk.Button(orow, text="Browse…", command=self.browse_out).pack(side="left", padx=(6, 0))

        mrow = ttk.Frame(root); mrow.pack(fill="x", **pad)
        ttk.Label(mrow, text="Model:", width=12).pack(side="left")
        self.model_var = tk.StringVar(value=DEFAULT_MODEL)
        ttk.Combobox(mrow, textvariable=self.model_var, values=MODELS,
                     state="readonly", width=22).pack(side="left")
        ttk.Label(mrow, text="  (pro = nuance · flash = cheap/fast · applies to a NEW session)").pack(side="left")

        drow = ttk.Frame(root); drow.pack(fill="both", **pad)
        ttk.Label(drow, text="Question / directive   "
                             "(empty + Run Analysis = naive only · type text for the first question or a follow-up):"
                  ).pack(anchor="w")
        self.directive = scrolledtext.ScrolledText(drow, height=7, wrap="word")
        self.directive.pack(fill="both", expand=True)

        crow = ttk.Frame(root); crow.pack(fill="x", **pad)
        self.run_btn = ttk.Button(crow, text="Run Analysis  (new video)", command=self.on_run)
        self.run_btn.pack(side="left")
        self.followup_btn = ttk.Button(crow, text="Ask follow-up  (same video)", command=self.on_followup)
        self.followup_btn.pack(side="left", padx=6)
        ttk.Button(crow, text="Open output folder", command=self.open_out).pack(side="left")
        ttk.Button(crow, text="Clear log", command=self.clear_log).pack(side="left", padx=6)
        self.progress = ttk.Progressbar(crow, mode="indeterminate", length=160)
        self.progress.pack(side="right")

        srow = ttk.Frame(root); srow.pack(fill="x", padx=10)
        self.status = ttk.Label(srow, text="idle — pick a video and Run Analysis")
        self.status.pack(side="left")

        lrow = ttk.Frame(root); lrow.pack(fill="both", expand=True, **pad)
        self.log_text = scrolledtext.ScrolledText(lrow, wrap="word", height=18, font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)

        self.video_var.trace_add("write", self._maybe_fill_out)
        self.out_var.trace_add("write", self._maybe_show_prior)
        self.root.after(120, self._poll)

    # ---- widget callbacks ----
    def browse_video(self):
        path = filedialog.askopenfilename(title="Choose a video", filetypes=VIDEO_TYPES)
        if path:
            self.video_var.set(path)

    def browse_out(self):
        path = filedialog.askdirectory(title="Choose an output folder")
        if path:
            self.out_var.set(path)

    def _maybe_fill_out(self, *_):
        v = self.video_var.get().strip()
        if not v:
            return
        cur = self.out_var.get().strip()
        # Fill when empty OR when the field still holds a value WE auto-derived (so switching
        # videos re-points the folder). A genuine user edit is preserved.
        if cur and cur != self._auto_out:
            return
        try:
            derived = default_out_dir(v)
            self.out_var.set(derived)
            self._auto_out = derived
        except Exception:
            pass

    def _maybe_show_prior(self, *_):
        # When the output folder points at an existing analysis, show what's already there
        # so a reloaded session has full context: the NAIVE analysis first, then the
        # directed review + follow-ups (conversation.md). Guarded + deduped so typing /
        # auto-fill doesn't re-show. Display only — follow-ups continue via the file_uri.
        out = self.out_var.get().strip()
        if not out or out == self._shown_prior:
            return
        naive = Path(out) / "gemini_analysis.json"
        conv = Path(out) / "conversation.md"
        if not naive.exists() and not conv.exists():
            return
        self._shown_prior = out
        self._append("\n" + "#" * 60 + f"\nLOADED PRIOR ANALYSIS  ({out})\n" + "#" * 60 + "\n")

        if naive.exists():
            try:
                analysis = json.loads(naive.read_text(encoding="utf-8"))
                self._append("\n===== NAIVE ANALYSIS =====\n")
                self._append(render_naive(analysis) + "\n")
            except Exception as e:
                self._append(f"(could not read gemini_analysis.json: {e})\n")

        if conv.exists():
            try:
                text = conv.read_text(encoding="utf-8").strip()
            except Exception:
                text = ""
            if text:
                self._append("\n===== DIRECTED REVIEW + FOLLOW-UPS =====\n")
                self._append(text + "\n")

        self._append("=" * 60 + "\n(ask a follow-up to continue on this video)\n")

    def open_out(self):
        d = self.out_var.get().strip()
        if d and Path(d).exists():
            try:
                os.startfile(d)  # Windows
            except Exception as e:
                messagebox.showinfo("Open folder", f"Could not open: {e}")
        else:
            messagebox.showinfo("Open folder", "Output folder doesn't exist yet — run an analysis first.")

    def clear_log(self):
        self.log_text.delete("1.0", "end")

    # ---- run buttons ----
    def on_run(self):
        if self.running:
            return
        video = self.video_var.get().strip()
        if not video:
            messagebox.showwarning("Pick a video", "Choose a video file first.")
            return
        if not Path(video).exists():
            messagebox.showwarning("Video not found", f"That file doesn't exist:\n{video}")
            return
        out = self.out_var.get().strip() or default_out_dir(video)
        self.out_var.set(out)
        directive = self.directive.get("1.0", "end").strip()
        model = self.model_var.get() or DEFAULT_MODEL
        mode = "directed" if directive else "naive"
        self._append(f"\n########## RUN ANALYSIS ({mode}) ##########\n")
        self._start(self._work_analysis, video, out, directive, model)

    def on_followup(self):
        if self.running:
            return
        question = self.directive.get("1.0", "end").strip()
        if not question:
            messagebox.showwarning("Type a question", "Type a follow-up question in the box first.")
            return
        out = self.out_var.get().strip() or self.session_out
        if not out:
            messagebox.showwarning("No video loaded",
                                   "Run Analysis on a video first (a follow-up reuses that upload). "
                                   "Or set the output folder to a prior analysis (<48h old).")
            return
        self.out_var.set(out)
        model = self.model_var.get() or DEFAULT_MODEL
        self._append("\n########## ASK FOLLOW-UP ##########\n")
        self._start(self._work_followup, question, out, model)

    # ---- worker plumbing ----
    def _start(self, target, *args):
        self.running = True
        self.run_btn.config(state="disabled")
        self.followup_btn.config(state="disabled")
        self.progress.start(12)
        self.status.config(text="working…")
        try:
            threading.Thread(target=self._guarded, args=(target,) + args, daemon=True).start()
        except Exception as e:
            # Thread creation failed — enqueue DONE so _poll re-enables the UI (never strand it).
            self.q.put(f"ERROR: could not start worker thread: {e}")
            self.q.put(DONE)

    def _guarded(self, target, *args):
        try:
            target(*args)
        except Exception:
            self.q.put("UNEXPECTED ERROR:\n" + traceback.format_exc())
        finally:
            self.q.put(DONE)

    # ---- workers (off the UI thread; talk to the UI only via self.q) ----
    def _work_analysis(self, video, out, directive, model):
        # Fresh video session — drop any prior chat.
        self.chat = None
        self.chat_uri = None
        self._pending_file = None
        self.turn = 0
        self.session_uri = None
        self.session_video = video
        self.session_out = out
        self.session_model = model

        analysis = run_naive(video, out, model, self.q.put)
        if analysis is None:
            return
        self.session_uri = analysis.get("gemini_file_uri")

        name = Path(video).name
        if not directive:
            self.q.put((STATUS, f"{name} · loaded · type a question → Ask follow-up"))
            self.q.put("\nDONE (naive only). Type a question and hit 'Ask follow-up' to dig into this video.")
            return
        # Directive present -> ask it as the first turn of the session.
        self._chat_turn(directive, out, model)

    def _work_followup(self, question, out, model):
        self._chat_turn(question, out, model)

    def _chat_turn(self, question, out, model):
        log = self.q.put

        # Resolve which uploaded video to ask about. The OUTPUT FOLDER is the source
        # of truth (it's what the user sees + where the answer is written); session_uri
        # is only trusted when the folder matches the session. Otherwise a follow-up
        # after repointing the folder (even implicitly, by Browsing a new video, which
        # re-derives the folder) would answer about the WRONG video.
        folder_uri = None
        aj = Path(out) / "gemini_analysis.json"
        if aj.exists():
            try:
                folder_uri = json.loads(aj.read_text(encoding="utf-8")).get("gemini_file_uri")
            except Exception:
                folder_uri = None

        if folder_uri:
            uri = folder_uri
            if out != self.session_out or self.session_uri != folder_uri:
                # Folder points at a different analysis -> a different video. Adopt it
                # (the chat_uri != uri check below rebuilds the chat for the new video).
                self.session_out = out
                self.session_uri = folder_uri
                self.session_video = ""   # name unknown from the JSON; status shows the folder
        elif out == self.session_out and self.session_uri:
            uri = self.session_uri
        else:
            uri = None

        if not uri:
            log("ERROR: no uploaded video to ask about in this output folder. Run Analysis on a "
                "video first, or point the output folder at a prior analysis (<48h old) that has a "
                "gemini_analysis.json.")
            return

        key = resolve_key()
        if not key:
            log("ERROR: no Gemini key found ($GEMINI_API_KEY or ~/.gamescout/config.yaml).")
            return
        try:
            from google import genai  # noqa
        except ImportError as e:
            log(f"ERROR: google-genai not installed in this Python ({sys.executable}).\n"
                f"       pip install google-genai\n       ({e})")
            return

        # (Re)create the chat if this is a new/changed video.
        if self.chat is None or self.chat_uri != uri:
            try:
                self.client = make_client(key)
                fobj = self.client.files.get(name=uri)
            except Exception as e:
                log(f"ERROR: uploaded video not retrievable (expired? Files API holds ~48h): {e}\n"
                    "       Re-run Analysis to re-upload the video.")
                return
            try:
                self.chat = self.client.chats.create(model=model)
            except Exception as e:
                log(f"ERROR: could not start chat session: {e}")
                return
            self.chat_uri = uri
            self._pending_file = fobj      # attach the video on the first message
            # Continue numbering from any prior conversation in this folder (reload case).
            self.turn = count_prior_turns(out)

        self.turn += 1
        log(f"\n----- Q{self.turn} -----\n{question}\n")
        try:
            if self._pending_file is not None:
                # First turn: attach the video + preamble so answers stay grounded + cited.
                resp = self.chat.send_message([self._pending_file, FIRST_TURN_PREAMBLE + question])
                self._pending_file = None
            else:
                resp = self.chat.send_message(question)
            answer = extract_response_text(resp)
        except Exception as e:
            log(f"ERROR: generation failed: {e}")
            return

        log(answer)

        try:
            conv = Path(out) / "conversation.md"
            with conv.open("a", encoding="utf-8") as f:
                f.write(f"\n## Q{self.turn}\n{question}\n\n{answer}\n")
            log(f"\n(appended to {conv})")
        except Exception as e:
            log(f"(warning: could not append conversation.md: {e})")

        name = Path(self.session_video).name if self.session_video else Path(out).name
        self.q.put((STATUS, f"{name} · {self.turn} Q&A · ask another follow-up"))

    # ---- queue pump (UI thread only) ----
    def _poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item is DONE:
                    self.running = False
                    self.run_btn.config(state="normal")
                    self.followup_btn.config(state="normal")
                    self.progress.stop()
                elif isinstance(item, tuple) and item and item[0] == STATUS:
                    try:
                        self.status.config(text=str(item[1]))
                    except Exception:
                        pass
                else:
                    self._append(str(item) + "\n")
        except queue.Empty:
            pass
        except Exception:
            # The pump must NEVER die — a dead pump would strand DONE and freeze the UI.
            pass
        finally:
            self.root.after(120, self._poll)

    def _append(self, text):
        safe = safe_for_tk(text)
        try:
            self.log_text.insert("end", safe)
            self.log_text.see("end")
        except Exception:
            try:
                self.log_text.insert("end", safe.encode("ascii", "replace").decode("ascii") + "\n")
                self.log_text.see("end")
            except Exception:
                pass


def main():
    root = tk.Tk()
    try:
        AnalyzerGUI(root)
    except Exception:
        traceback.print_exc()
        raise
    root.mainloop()


if __name__ == "__main__":
    main()
