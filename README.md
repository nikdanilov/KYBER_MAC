# KYBER Mac (macOS Edition)

**K**inetic **Y**ammering and **B**ehavioral **E**ngine **R**outines. A local, fully offline conversational AI brain for Galaxy's Edge Droid Depot droids, repurposed for **macOS**.

This repository is a macOS port forked from **[Randall1028/KYBER_PC](https://github.com/Randall1028/KYBER_PC)** (originally written by Randall1028).

KYBER turns your Droid Depot droid into a voice-driven companion: it listens, talks back with a personality you shape, and reacts with real motion and sound — all running locally on your Mac with **no cloud accounts and no API keys.**

This is a hobbyist build for the *Star Wars* fan/maker community. It's free, and it's meant to stay that way (see [License](#license)).

> ⚠️ **Beta (v0.87.1 — macOS port).** This macOS edition ports the Windows beta to CoreBluetooth, Core Audio, AppKit `NSStatusBar`, and the macOS Ollama runtime. It compiles and bundles cleanly, though live testing on physical Droid Depot hardware is ongoing. Bug reports and PRs are welcome!

---

## What it does

- **Real conversation:** a persistent voice pipeline (wake-free listening, voice-activity detection, local speech-to-text, and a local LLM that produces both the reply and a live emotion read) drives everything else.
- **Com Uplink:** a live read on what your droid is hearing and feeling. A quiet dock sits at the bottom of every screen showing its current mood; tap it and it opens into a running log of what the droid *heard* (your words) and what it *said back* (an emoji reaction).
- **Your droid's own face:** set a photo of your actual droid, rename it, or swap its personality and sound profile from the **Droid Identity** page on the Mainframe.
- **A personality you control:** five trait sliders (brave, curious, sassy, playful, sensitive) shape how your droid talks, independent of which sound bank it plays from.
- **Built-in character personalities:** ready-to-use profiles for **R2-D2, BB-8, Chopper, and BD-1**, plus five blank neutral slots you can customize.
- **Custom moods:** beyond the built-in emotions, invent your own moods (a name and an emoji), map sounds to them, and the droid will react to them.
- **Chassis-aware movement:** R, BB, C, A, and BD chassis each get appropriately scaled motor behavior for every gesture.
- **Calibration wizard:** tune gesture timing to compensate for battery levels and floor surfaces.
- **Autonomous modes**, triggered by voice:
  - **Pet Entertainer:** fast, erratic movement bursts.
  - **Expressive Mode:** more animated, frequent gesture movement during conversation.
  - **Hotel Sentry:** a small, deliberate movement roughly every 15 minutes for up to 8 hours.
- **Beacon Relay (scan-only on macOS):** scans for other droids and official Disney location beacons via CoreBluetooth. (Custom manufacturer-data BLE advertising is restricted by macOS CoreBluetooth; see [macOS-specific notes](#macos-specific-notes).)

---

## Talking to your droid: voice commands (beta)

Matching is loose: the phrase just has to appear *somewhere* in what you say.

**Hotel Sentry:** periodic movement to keep a hotel room's motion-sensing AC/lights awake
- On: *"you're on duty"* · *"activate hotel mode"* · *"start hotel mode"*
- Off: *"you're off duty"* · *"end hotel mode"* · *"deactivate hotel mode"*

**Pet Entertainer:** fast, erratic movement to give a pet something to chase
- On: *"go play"* · *"activate pet mode"*
- Off: *"end pet mode"* · *"stop pet mode"*

**Expressive Mode:** more animated body movement during normal conversation
- On: *"move around"* · *"roll around"* · *"start expressive mode"*
- Off: *"stop moving"* · *"end expressive mode"* · *"deactivate expressive mode"*

**Quick moves** *(only while Expressive Mode is on)*
- Come toward you: *"come here"*
- Back away: *"back up"*

---

## Requirements

- **macOS 13 (Ventura) or newer**
- **Apple Silicon (M1/M2/M3/M4+)** recommended (Ollama uses Metal GPU acceleration automatically); Intel Macs are also supported
- **8 GB of RAM** or more
- About **5 GB of free disk space**, plus broadband for the one-time first-run model download
- A **microphone** (built-in, USB, or Bluetooth)
- A **Galaxy's Edge Droid Depot droid** (any RC-style unit), powered on and nearby
- **Python 3.12** (or [`uv`](https://docs.astral.sh/uv/), which installs Python 3.12 automatically) if running from source

---

## Quick start (from source)

```bash
git clone https://github.com/nikdanilov/KYBER_MAC.git
cd KYBER_MAC
./run_mac.sh
```

`run_mac.sh` creates `.venv`, installs `requirements-mac.txt`, and launches KYBER in your macOS menu bar.

On first launch, KYBER opens the **first-run setup window**, downloads the macOS Ollama runtime (`ollama-darwin.tgz`), pulls the local Qwen model, downloads `faster-whisper` (`small`), and then walks you through claiming and activating your droid.

When running from source, mutable data and downloaded models are stored inside the repo folder (`runtime/`, `personality_maps/`, `.env`).

---

## Building `KYBER.app` (and `.dmg`)

```bash
./build_mac.sh
```

To also package a disk image:

```bash
./build_mac.sh --dmg
```

This creates:
- `dist/KYBER.app` (with `kyber.icns` and macOS privacy descriptions baked into `Info.plist`)
- `dist/KYBER_Mac_<VERSION>.dmg` (when passing `--dmg`)

When running as `KYBER.app`, all user data, config, and downloaded models live in:

```
~/Library/Application Support/KYBER
```

### Using an external SSD for models & Ollama

To keep the ~5 GB Ollama runtime, Qwen model, and Whisper weights off your internal SSD, set `KYBER_RUNTIME_DIR` in your `.env` (or export it before launching):

```bash
KYBER_RUNTIME_DIR=/Volumes/MySSD/KYBER/runtime
```

You can also set `KYBER_DATA_DIR` to relocate all mutable KYBER config/state (`personality_maps/`, `.env`, worker handshakes).

### Opening an unsigned `KYBER.app`

Because this is an unsigned community build, macOS Gatekeeper may warn on first launch. Either Right-click → **Open** in Finder, or remove the quarantine attribute in Terminal:

```bash
xattr -cr /Applications/KYBER.app
```

---

## macOS Permissions

KYBER needs two macOS privacy permissions:

1. **Microphone** (`System Settings → Privacy & Security → Microphone`) — for wake-free voice listening and the onboarding Mic Check.
2. **Bluetooth** (`System Settings → Privacy & Security → Bluetooth`) — to discover, connect to, and control your Droid Depot droid via CoreBluetooth.

If you run from source via `./run_mac.sh`, grant those permissions to your Terminal app. If you run the bundled `KYBER.app`, grant them to **KYBER**.

---

## macOS-specific notes

- **CoreBluetooth UUIDs instead of MAC addresses:** macOS does not expose raw Bluetooth MAC addresses to apps. Instead, CoreBluetooth assigns a stable per-Mac UUID (e.g., `XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX`). KYBER stores this UUID in `DROID_MAC` and connects directly via the live `BleakDevice` handle.
- **Beacon Relay is scan-only:** macOS CoreBluetooth does not allow apps to broadcast arbitrary custom manufacturer-data advertisements, so Beacon Relay listens for nearby droid/location beacons without transmitting custom advertisements.
- **Menu bar app:** KYBER replaces Windows `pystray` with a native AppKit `NSStatusBar` icon integrated directly onto `pywebview`'s Cocoa main thread (blue = idle, green = listening, red = glitched). Closing the Mainframe window keeps KYBER running in the menu bar.
- **Audio input:** KYBER uses your macOS **Core Audio** default input device (`System Settings → Sound → Input`). No Windows WASAPI/MME shims are used on macOS.
- **`pyDroidDepot` handshake compatibility:** `ble_compat.py` wraps the initial `0x000d` handshake write so that if CoreBluetooth reports the handle unavailable on a peripheral, it automatically falls back to the command characteristic UUID (`09b600b1-3e42-41fc-b474-e9c0c8f0c801`).
- **Ollama runtime:** First-run provisioning downloads `ollama-darwin.tgz` from GitHub Releases and extracts it to `runtime/ollama` under `PROJECT_DIR`, managing `ollama serve` cleanly via POSIX process groups.

---

## Disclaimer

KYBER is an **unofficial, non-commercial fan project**. It is **not affiliated with, authorized by, endorsed by, or sponsored by** The Walt Disney Company, Lucasfilm Ltd., or any of their affiliates. *Star Wars*, *R2-D2*, *BB-8*, *Chopper*, *BD-1*, *Droid Depot*, *Galaxy's Edge*, and all related names, marks, and imagery are trademarks of their respective owners, referenced here only to describe hardware compatibility. Use this software with your own hardware at your own risk.

---

## License

Released under the [MIT License](LICENSE): free to use, modify, and share. Original work © 2026 Randall1028 ([`KYBER_PC`](https://github.com/Randall1028/KYBER_PC)).

---

## Acknowledgments

- **[`KYBER_PC`](https://github.com/Randall1028/KYBER_PC)** by **Randall1028** — the Windows edition this macOS port is forked from.
- **Baptiste Laget** — originally reverse-engineered and documented the Droid Depot BLE protocol.
- **[`pyDroidDepot`](https://github.com/thetestgame/pyDroidDepot)** & **[`pydBeacon`](https://github.com/thetestgame/pydBeacon)** by **Jordan Maxwell** ([thetestgame](https://github.com/thetestgame)).
- **[Qwen3](https://ollama.com/library/qwen3)**, **[Whisper](https://github.com/openai/whisper)** via **[`faster-whisper`](https://github.com/SYSTRAN/faster-whisper)**, and **[Ollama](https://ollama.com)**.
- **[`bleak`](https://github.com/hbldh/bleak)**, **[`pywebview`](https://pywebview.flowrl.com/)**, and **PyObjC** (native macOS AppKit / CoreBluetooth / WebKit integration).
