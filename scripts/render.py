#!/usr/bin/env python3
"""Turn a chat script (JSON) into a vertical chatbot demo video.

    python scripts/render.py examples/clinic-en.json -o demo.mp4
    python scripts/render.py examples/clinic-en.json --still 8 -o frame.png

Needs: pip install playwright && playwright install chromium, plus ffmpeg on PATH.
"""
import argparse
import base64
import json
import math
import mimetypes
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = ("harbor", "night", "citrus")
LANGS = ("en", "ar", "ur", "fa", "he", "es", "fr", "de", "pt", "id", "tr")
RATE = 44100


class ScriptError(ValueError):
    """The chat script has a problem the author can fix."""


def _need(ok, where, msg):
    if not ok:
        raise ScriptError(f"{where}: {msg}")


def _text(value, where):
    _need(isinstance(value, str) and value.strip(), where, "must be non-empty text")


def validate(s):
    """Raise ScriptError with a plain message if the chat script is not usable."""
    _need(isinstance(s, dict), "script", "must be a JSON object")
    _text(s.get("hook"), "hook")
    _need(isinstance(s.get("bot"), dict), "bot", 'must be an object like {"name": "Luna"}')
    _text(s["bot"].get("name"), "bot.name")
    _need(isinstance(s.get("cta"), dict), "cta", 'must be an object like {"line": "..."}')
    _text(s["cta"].get("line"), "cta.line")
    _need(s.get("theme", "harbor") in THEMES, "theme", f"pick one of {', '.join(THEMES)}")
    _need(s.get("lang", "en") in LANGS, "lang", f"pick one of {', '.join(LANGS)}")
    for key in ("accent", "accent_ink"):
        if key in s:
            _need(isinstance(s[key], str) and re.fullmatch(r"#[0-9a-fA-F]{6}", s[key]), key, "use a colour like #1D4D3A")
    speed = s.get("speed", 1)
    _need(_number(speed) and 0.5 <= speed <= 2, "speed", "must be between 0.5 and 2")
    msgs = s.get("messages")
    _need(isinstance(msgs, list) and msgs, "messages", "add at least one message")
    buttons = None
    for i, m in enumerate(msgs, 1):
        at = f"message {i}"
        _need(isinstance(m, dict), at, "must be an object")
        if "system" in m:
            _text(m["system"], f"{at}.system")
            continue
        _need(m.get("from") in ("user", "bot"), at, '"from" must be "user" or "bot"')
        if "tap" in m:
            _need(m["from"] == "user", at, 'only a "user" message can tap a button')
            _need(buttons is not None, at, "tap needs an earlier message with buttons")
            _need(isinstance(m["tap"], int) and not isinstance(m["tap"], bool) and 0 <= m["tap"] < len(buttons), at,
                  f"tap must be 0 to {len(buttons) - 1}")
            continue
        _need(any(k in m for k in ("text", "voice", "card", "image")), at, "needs text, voice, card, image or tap")
        if "text" in m:
            _text(m["text"], f"{at}.text")
        if m["from"] == "user" and any(k in m for k in ("card", "image", "buttons")):
            raise ScriptError(f"{at}: card, image and buttons are for bot messages")
        if "voice" in m:
            v = m["voice"]
            _need(isinstance(v, dict) and isinstance(v.get("seconds"), int) and 1 <= v["seconds"] <= 59, at,
                  "voice.seconds must be a whole number from 1 to 59")
        if "card" in m:
            c = m["card"]
            _need(isinstance(c, dict), at, "card must be an object")
            _text(c.get("title"), f"{at}.card.title")
            _need(isinstance(c.get("rows"), list) and c["rows"] and
                  all(isinstance(r, list) and len(r) == 2 and all(isinstance(x, str) for x in r) for r in c["rows"]), at,
                  'card.rows must look like [["Day", "Sunday"]]')
        if "buttons" in m:
            b = m["buttons"]
            _need(isinstance(b, list) and 1 <= len(b) <= 4 and all(isinstance(x, str) and x.strip() for x in b), at,
                  "buttons must be 1 to 4 short labels")
            buttons = b
        if "hold" in m:
            _need(_number(m["hold"]) and 0 <= m["hold"] <= 10, at, "hold must be 0 to 10 seconds")
    return s


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def load(path):
    path = Path(path)
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ScriptError(f"{path.name}: not valid JSON (line {e.lineno}: {e.msg})") from None
    validate(s)
    for i, m in enumerate(s["messages"], 1):
        if "image" in m:
            img = (path.parent / m["image"]).resolve()
            _need(img.is_file(), f"message {i}", f"image not found: {m['image']}")
            mime = mimetypes.guess_type(img.name)[0] or ""
            _need(mime.startswith("image/"), f"message {i}", "image must be a picture file")
            m["image"] = f"data:{mime};base64," + base64.b64encode(img.read_bytes()).decode()
    return s


# name: (start Hz, end Hz, seconds, volume)
SOUNDS = {"in": (520, 700, 0.13, 0.30), "out": (700, 480, 0.10, 0.22), "tap": (1150, 900, 0.045, 0.20), "end": (392, 588, 0.45, 0.26)}


def write_sound(path, duration, events):
    """Synthesised message sounds, so there is no licensed audio to worry about."""
    buf = [0.0] * int(duration * RATE)
    for at, name in events:
        f0, f1, length, vol = SOUNDS[name]
        n, phase, start = int(length * RATE), 0.0, int(at * RATE)
        for i in range(n):
            if start + i >= len(buf):
                break
            p = i / n
            phase += 2 * math.pi * (f0 + (f1 - f0) * p) / RATE
            env = min(1, i / 90) * (1 - p) ** 2.2
            buf[start + i] += (math.sin(phase) + 0.25 * math.sin(2 * phase)) * env * vol
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x)) * 32000)) for x in buf))


def launch(pw):
    try:
        return pw.chromium.launch()
    except Exception as first:
        try:
            return pw.chromium.launch(channel="chrome")
        except Exception:
            raise SystemExit(f"No browser found. Run: playwright install chromium\n({str(first).splitlines()[0]})") from None


def render(script, out, fps=30, still=None, sound=True, gif=None):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit("Missing dependency. Run: pip install playwright && playwright install chromium") from None
    if still is None and not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is not installed or not on PATH.")
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = launch(pw)
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page.goto((ROOT / "assets" / "player.html").as_uri())
        info = page.evaluate("s => build(s)", script)
        if still is not None:
            page.evaluate("t => { seek(t) }", min(still, info["duration"]))
            page.screenshot(path=str(out))
            browser.close()
            return info["duration"]
        total = round(info["duration"] * fps)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps), "-i", "-"]
        if sound:
            wav = Path(tmp) / "sound.wav"
            write_sound(wav, info["duration"], info["sounds"])
            cmd += ["-i", str(wav), "-c:a", "aac", "-b:a", "160k"]
        cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                "-color_trc", "bt709", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-movflags", "+faststart", str(out)]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        last, frame, drawn = None, b"", 0
        for i in range(total):
            state = page.evaluate("t => seek(t)", i / fps)
            if state != last:  # frames where nothing moved are reused, not redrawn
                frame, last, drawn = page.screenshot(type="jpeg", quality=94), state, drawn + 1
            ff.stdin.write(frame)
            if i % (fps * 2) == 0:
                print(f"\r{100 * i // total}%", end="", file=sys.stderr, flush=True)
        ff.stdin.close()
        browser.close()
        if ff.wait():
            raise SystemExit("ffmpeg failed, see the message above.")
        print(f"\r100%  {total} frames, {drawn} drawn", file=sys.stderr)
    if gif:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-vf",
                        "fps=12,scale=360:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
                        str(gif)], check=True)
    return info["duration"]


def main():
    ap = argparse.ArgumentParser(description="Turn a chat script into a vertical chatbot demo video.")
    ap.add_argument("script", help="chat script (JSON)")
    ap.add_argument("-o", "--out", help="output file (default: script name with .mp4 or .png)")
    ap.add_argument("--fps", type=int, default=30, choices=(24, 25, 30, 60))
    ap.add_argument("--still", type=float, metavar="SEC", help="save one frame as PNG instead of a video")
    ap.add_argument("--gif", help="also save a small GIF, for a README")
    ap.add_argument("--no-sound", action="store_true")
    ap.add_argument("--check", action="store_true", help="only check the script")
    a = ap.parse_args()
    try:
        s = load(a.script)
    except (ScriptError, OSError) as e:
        raise SystemExit(f"Problem in the script. {e}") from None
    if a.check:
        print("Script is fine.")
        return
    out = Path(a.out or Path(a.script).with_suffix(".png" if a.still is not None else ".mp4").name)
    secs = render(s, out, a.fps, a.still, not a.no_sound, a.gif)
    print(f"{out}  ({secs:.1f}s demo)")


if __name__ == "__main__":
    main()
