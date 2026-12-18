"""Voice input through Termux:API (install the Termux:API app, then: pkg install termux-api)."""
import json
import shutil
import subprocess


def listen():
    if not shutil.which("termux-speech-to-text"):
        raise RuntimeError("termux-speech-to-text not found. Install the Termux:API app "
                           "and run: pkg install termux-api")
    r = subprocess.run(["termux-speech-to-text"], capture_output=True, timeout=60)
    text = r.stdout.decode(errors="replace").strip()
    try:
        data = json.loads(text)
        text = data if isinstance(data, str) else data.get("text", "")
    except Exception:
        pass
    return text.strip()
