#!/usr/bin/env python3
"""Superwhisper (free) -> Ollama -> Obsidian.

Watches Superwhisper's recordings folder, formats each new transcript with a
local Ollama model, and writes it as a Markdown note into your vault.

Usage:
  python3 sw_to_obsidian.py            # process anything new, then exit
  python3 sw_to_obsidian.py --watch    # keep running, poll every 5s
  python3 sw_to_obsidian.py --watch --course "Intro to GenAI"   # append all chunks to one course note
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

# ---- config ---------------------------------------------------------------
RECORDINGS = Path("~/superwhisper/recordings").expanduser()      # Superwhisper: History > info > Open file location
VAULT_DIR  = Path("~/path/to/your-vault/Courses").expanduser()  # change me
MODEL      = "gemma4:26b"                                           # any pulled Ollama model
NUM_CTX    = 32768     # room for long lectures plus the model's thinking
OLLAMA_URL = "http://localhost:11434/api/generate"
STATE_FILE = Path("~/.sw_to_obsidian_done.json").expanduser()
PROMPT = """You turn a raw transcript chunk from an online course lecture into structured study notes in Markdown.
Rules:
- Start with a '## ' heading naming the main topic of this chunk.
- Group content under bold sub-headings ('**Heading:**') with nested '-' bullets: definitions, key concepts, examples (scenario / goal / mechanism), comparisons, lists of tools or products.
- Keep every concept, definition, example and named product or tool mentioned. Be concise; drop filler and the speaker's asides.
- Fix obvious speech-to-text errors from context (misheard technical terms). List any you are unsure of under '**Possible transcription errors:**'.
- Use LaTeX ($...$) for formulas.
- Do not add facts that are not in the transcript. Output Markdown only, no preamble or closing remarks.

Transcript:
\"\"\"{text}\"\"\""""
# ---------------------------------------------------------------------------

def load_done():
    try:
        return set(json.loads(STATE_FILE.read_text()))
    except Exception:
        return set()

def save_done(done):
    STATE_FILE.write_text(json.dumps(sorted(done)))

def ollama(text):
    body = json.dumps({"model": MODEL, "prompt": PROMPT.format(text=text),
                       "stream": False,
                       "options": {"temperature": 0.2, "num_ctx": NUM_CTX}}).encode()
    req = urllib.request.Request(OLLAMA_URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        d = json.loads(r.read())
    out = re.sub(r"<think>.*?</think>", "", d.get("response", ""), flags=re.S).strip()
    if not out:
        raise RuntimeError(
            f"empty response (done_reason={d.get('done_reason')}, "
            f"prompt_tokens={d.get('prompt_eval_count')}/{NUM_CTX}, "
            f"output_tokens={d.get('eval_count')}, thinking_chars={len(d.get('thinking') or '')})")
    return out

def course_arg():
    if "--course" in sys.argv:
        i = sys.argv.index("--course")
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None

def process(done):
    if not RECORDINGS.is_dir():
        sys.exit(f"Recordings folder not found: {RECORDINGS}")
    VAULT_DIR.mkdir(parents=True, exist_ok=True)
    for folder in sorted(RECORDINGS.iterdir()):
        meta = folder / "meta.json"
        if folder.name in done or not meta.is_file():
            continue
        if time.time() - meta.stat().st_mtime < 3:      # still being written
            continue
        try:
            data = json.loads(meta.read_text())
        except json.JSONDecodeError:
            continue
        text = (data.get("result") or data.get("rawResult") or "").strip()
        if not text:
            continue
        try:
            note = ollama(text)
        except Exception as e:
            print(f"Ollama failed for {folder.name}: {e}", file=sys.stderr)
            continue
        ts = datetime.fromtimestamp(meta.stat().st_mtime)
        raw = f"> [!quote]- Raw transcript ({ts:%H:%M})\n> {text.replace(chr(10), chr(10) + '> ')}\n"
        course = course_arg()
        if course:   # append every chunk to one note per course
            out = VAULT_DIR / f"{course}.md"
            if not out.exists():
                out.write_text(f"---\ncreated: {ts:%Y-%m-%d}\nsource: superwhisper\n"
                               f"tags: [course-notes]\n---\n\n# {course}\n")
            with out.open("a") as f:
                f.write(f"\n---\n\n{note}\n\n{raw}")
        else:        # one note per recording
            out = VAULT_DIR / f"{ts:%Y-%m-%d %H%M%S}.md"
            out.write_text(f"---\ncreated: {ts:%Y-%m-%dT%H:%M:%S}\nsource: superwhisper\n"
                           f"tags: [voice-note]\n---\n\n{note}\n\n{raw}")
        done.add(folder.name)
        save_done(done)
        print(f"Wrote {out}")

if __name__ == "__main__":
    done = load_done()
    if not done and RECORDINGS.is_dir():
        # first run: skip existing history, only handle new dictations
        done = {p.name for p in RECORDINGS.iterdir()}
        save_done(done)
        print(f"Initialised; skipping {len(done)} existing recordings.")
    while True:
        process(done)
        if "--watch" not in sys.argv:
            break
        time.sleep(5)