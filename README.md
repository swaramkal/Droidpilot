# DroidPilot

**Talk, it taps.** A voice + screen agent for Android that works with any AI model.

DroidPilot looks at your phone screen, asks an AI model what to do, and taps, swipes
and types for you. It is free and open source (MIT).

> Inspired by [Freefall](https://github.com/walidboulanouar/freefall) (MIT), a voice and
> screen agent for macOS. DroidPilot is an independent Android project with its own code.

## Status

- **Phase 1 (this release):** Python agent for Termux, controlling your phone over
  wireless ADB. Dry-run by default. Safety gate included.
- **Phase 2 (planned):** native Android app (AccessibilityService, floating button,
  push-to-talk), built as an APK with GitHub Actions.

## Install (Termux, no laptop needed)

```
pkg update
pkg install python android-tools git
git clone https://github.com/YOUR_USERNAME/droidpilot && cd droidpilot
pip install -e .
```

Optional voice input: install the **Termux:API** app, then `pkg install termux-api`.

## Connect Termux to your own phone (one time)

1. Settings > About phone > tap Build number 7 times (turns on Developer options).
2. Developer options > turn on **Wireless debugging**.
3. Tap **Pair device with pairing code**. Note the pairing port and the code.
4. In Termux: `adb pair localhost:PAIR_PORT` and enter the code.
5. Back on the Wireless debugging screen, note the main port, then:
   `adb connect localhost:MAIN_PORT`
6. Check everything: `droidpilot doctor`

Wireless debugging may need to be turned on again after a reboot.

## Use

```
droidpilot run --fake --text "test"                 # simulated phone, no model, safe demo
droidpilot run --text "open Settings"               # DRY-RUN on your phone: shows what it would do
droidpilot run --live --text "open Settings"        # really acts (asks you first)
droidpilot run --voice --live                       # speak the task
```

Pick a model with `--provider vendor:model`:

| Provider | Needs |
| --- | --- |
| `fake:demo` | nothing (offline demo) |
| `anthropic:<model>` | `ANTHROPIC_API_KEY` |
| `openrouter:<model>` | `OPENROUTER_API_KEY` |
| `openai:<model>` | `OPENAI_API_KEY` |
| `ollama:<model>` | a running Ollama server (`OLLAMA_URL`) |
| `openai-compatible:<model>` | `OPENAI_COMPATIBLE_URL` (+ optional `OPENAI_COMPATIBLE_API_KEY`) |

Use a model that can read images. Keys are read from environment variables and never
written to disk.

## Command grammar

The model writes one command per line:

```
tap X Y            swipe X1 Y1 X2 Y2 [ms]      scroll up|down
type "text"        key home|back|enter|recents|delete|tab|search
open com.package   wait MS                      say "message"
risky "why"        done "summary"
```

## Safety

- **Dry-run by default.** Nothing is touched unless you pass `--live`.
- **Asks before risky steps** (sending, deleting, paying) and before opening payment or banking apps. No answer means no.
- **Blocks** typing that looks like a card number, password, OTP, PIN or CVV.
- **Step limit** (default 12). **Ctrl+C** stops immediately.
- Your screen is sent to the model provider you choose. Use a local model (Ollama) if that is not acceptable.

## Develop

```
python -m unittest discover -s tests -v
```

No third-party Python packages are needed.

## License

MIT. See [LICENSE](LICENSE).
