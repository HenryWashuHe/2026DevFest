# AuscultAI — Hardware Build Guide

**Components purchased:** Acoustic stethoscope, USB microphone, Raspberry Pi 4, SD card

---

## Bill of Materials

| Item | Purpose |
|------|---------|
| Acoustic stethoscope | Acoustic amplification via chest piece diaphragm |
| USB microphone | Digital audio capture (plug-and-play, no GPIO wiring needed) |
| Raspberry Pi 4 (4GB) | Local processing, DSP pipeline, backend server |
| MicroSD card (32GB+) | Pi operating system and project files |
| USB-C power supply (5V 3A) | Pi power — must be rated 3A, underpowered supplies cause instability |
| USB SD card reader | Required to flash SD card from a MacBook (no built-in SD slot) |
| Hot glue gun | Airtight mic-to-tube seal |
| Small flathead screwdriver | Disassemble USB mic housing |

---

## Phase 1 — Flash the SD Card

**Step 1.** Download Raspberry Pi Imager on your laptop.
> https://www.raspberrypi.com/software/

**Step 2.** Insert your microSD card into the USB card reader and plug it into your Mac.

**Step 3.** Open Imager. Select:
- Device: **Raspberry Pi 4**
- OS: **Raspberry Pi OS Lite (64-bit)** — do not use the Desktop version, you don't need a GUI
- Storage: your SD card

**Step 4.** Click **Next**. When asked "Would you like to apply OS customisation settings?", click **Edit Settings**.

**Step 5.** In the settings panel, fill in:
- Hostname: `eric`
- Username: `eric`
- Password: something you will remember
- WiFi SSID: **your phone hotspot name** (exactly, case-sensitive)
- WiFi password: your hotspot password
- Check **Set locale settings**: timezone and keyboard layout

> **Important — use your phone hotspot, not campus WiFi.** University networks (WashU, eduroam) block mDNS and device-to-device connections. `eric.local` will never resolve on campus WiFi. Phone hotspot creates a private network where everything works.

**Step 6.** Click the **Services** tab. Check **Enable SSH** → **Use password authentication**.

**Step 7.** Click **Save**, then **Yes**, then **Yes** to erase and flash. Wait 3–5 minutes for flashing and verification to complete.

**Step 8.** Eject the SD card from your Mac.

---

## Phase 2 — Boot the Pi and SSH In

**Step 1.** Turn on your phone hotspot.

**Step 2.** Connect your Mac to the phone hotspot.

**Step 3.** Insert the SD card into the Pi (slot is on the underside of the board). Plug in the USB-C power supply.

**Step 4.** Watch for LEDs on the Pi:
- Solid red = power is good
- Blinking green = actively booting

**Step 5.** Wait 2 full minutes for first boot (longer than usual — Pi is expanding the filesystem).

**Step 6.** From your Mac terminal, SSH in:
```bash
ssh eric@eric.local
```

If it connects and shows a terminal prompt, Phase 2 is complete.

> **If `eric.local` fails:** Your Pi may not have joined the hotspot yet. Run `arp -a` on your Mac to find all devices on the network. Look for an unfamiliar IP (e.g. `10.x.x.x`). Then SSH by IP: `ssh eric@10.x.x.x`

> **If nothing appears in `arp -a`:** The WiFi credentials were wrong. Pull the SD card, re-flash (Phase 1), and double-check the hotspot name and password character by character.

---

## Phase 3 — Physical Hardware Assembly

**Step 1.** Locate the Y-split on the stethoscope tubing — the point where the single tube from the chest piece forks into two tubes going to the earpieces.

**Step 2.** Cut both earpiece branches off at the Y-split with scissors, leaving a single open tube coming from the chest piece.

**Step 3.** Disassemble the USB mic housing. Unscrew or gently pry open the casing with a flathead screwdriver to expose the bare mic capsule and its attached cable. You only need the capsule — the plastic housing can be discarded.

> **Alternative (no disassembly):** Press the mic's input hole firmly against the open tube end and wrap tightly with electrical tape. Less clean but functional for demo.

**Step 4.** Insert the mic capsule into the open end of the stethoscope tube so the capsule faces inward toward the chest piece.

**Step 5.** Apply hot glue around the joint to create an airtight seal. Hold it in place for 30 seconds and let it cure for 5 minutes before testing.

**Step 6.** Plug the USB mic cable into a USB port on the Pi.

**Principle:** The stethoscope diaphragm amplifies and filters body sounds acoustically. The mic captures whatever travels through the tube. The airtight seal prevents sound leakage so signal strength is maximized.

---

## Phase 4 — Verify Audio Capture

**Step 1.** SSH into the Pi. Check the USB mic is detected:
```bash
arecord -l
```
You should see a line like `card 1: Device [USB Audio Device]`. Note the card number.

**Step 2.** Check the mic input level is not muted:
```bash
alsamixer
```
Press F4 to switch to Capture view. Use arrow keys to raise the capture level to ~80%. Press Escape to exit.

**Step 3.** Record a 5-second test clip. Place the stethoscope chest piece against your chest or inner wrist:
```bash
arecord -D hw:1,0 -f S16_LE -r 44100 -c 1 -d 5 test.wav
```
Replace `hw:1,0` with your actual card and device numbers from `arecord -l` if different.

**Step 4.** Copy the file to your Mac and listen:
```bash
# Run on your Mac
scp eric@eric.local:~/test.wav .
open test.wav
```
You should hear tapping or heartbeat sound clearly. If recording is silent, check the mic seal and re-check `alsamixer` capture level.

---

## Phase 5 — Install Software on the Pi

**Step 1.** SSH into the Pi. Update the system packages:
```bash
sudo apt update && sudo apt install -y python3-pip python3-venv portaudio19-dev libsndfile1 git
```

**Step 2.** Copy your project from your Mac to the Pi:
```bash
# Run this on your Mac (not on the Pi)
scp -r /Users/eric/Desktop/2026DevFestHackathon/2026DevFest eric@eric.local:~/auscultai
```
This will take 1–2 minutes depending on file size.

**Step 3.** Back on the Pi, create the Python virtual environment:
```bash
cd ~/auscultai
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> This will take 5–10 minutes. TensorFlow Lite (`ai-edge-litert`), librosa, and LangGraph are large packages. Full TensorFlow will not install on Pi 4 — the project uses TFLite only, which is correct.

**Step 4.** Add your Gemini API key:
```bash
echo "GEMINI_API_KEY=your-actual-key-here" > .env
```

**Step 5.** Verify the key is saved:
```bash
cat .env
```

---

## Phase 6 — Configure the USB Mic Device Index

The audio capture code needs the correct device index for your USB mic.

**Step 1.** On the Pi, activate the venv and query devices:
```bash
source .venv/bin/activate
python3 -c "import sounddevice; print(sounddevice.query_devices())"
```

Find your USB mic in the output. Note the integer at the start of its line (e.g. `1`).

**Step 2.** Edit `audio/capture.py` on the Pi:
```bash
nano ~/auscultai/audio/capture.py
```

Find the `record_audio` function and update the default device index:
```python
def record_audio(duration=15, sample_rate=44100, device=1):
    audio = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype='float32',
        device=device
    )
    sd.wait()
    return audio.flatten(), sample_rate
```
Replace `device=1` with your actual index. Save with `Ctrl+X → Y → Enter`.

---

## Phase 7 — Start the Backend on the Pi

**Step 1.** On the Pi, start the backend:
```bash
cd ~/auscultai
source .venv/bin/activate
uvicorn api.server:app --host 0.0.0.0 --port 8000
```

`--host 0.0.0.0` is required — without it the backend only accepts connections from the Pi itself, not your laptop.

You should see:
```
INFO: Uvicorn running on http://0.0.0.0:8000
INFO: Application startup complete.
```

**Step 2.** Confirm the backend is reachable from your Mac:
```bash
curl http://eric.local:8000/api/health
```
Expected response: `{"status":"ok","service":"AuscultAI"}`

---

## Phase 8 — Point the Frontend at the Pi

**Step 1.** On your Mac, open [frontend/vite.config.js](frontend/vite.config.js) and add a proxy so API calls go to the Pi:
```js
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://eric.local:8000'
    }
  }
})
```

**Step 2.** Restart the frontend:
```bash
cd /Users/eric/Desktop/2026DevFestHackathon/2026DevFest/frontend
npm run dev
```

**Step 3.** Open `http://localhost:5173`. Upload a test WAV file. The frontend runs on your Mac; the backend (DSP, classifier, Gemini agents) runs on the Pi. If the report appears, the full hardware stack is working.

---

## Phase 9 — Test Live Recording from Stethoscope

**Step 1.** SSH into the Pi. Run a live capture test:
```bash
cd ~/auscultai
source .venv/bin/activate
python3 -c "
from audio.capture import record_audio
import scipy.io.wavfile as wav
import numpy as np
print('Recording 5 seconds — place stethoscope on chest now...')
audio, sr = record_audio(duration=5)
wav.write('live_test.wav', sr, (audio * 32767).astype(np.int16))
print('Done. File saved to live_test.wav')
"
```

**Step 2.** Copy to your Mac and listen:
```bash
scp eric@eric.local:~/auscultai/live_test.wav .
open live_test.wav
```

**Step 3.** If you can hear heartbeat or tapping, upload `live_test.wav` through the frontend and confirm the full pipeline produces a report.

---

## Phase 10 — Demo Day Checklist

- [ ] Phone hotspot is on
- [ ] Mac is connected to hotspot
- [ ] Pi boots and `ssh eric@eric.local` connects
- [ ] USB mic appears in `arecord -l`
- [ ] `alsamixer` capture level is set (not zero)
- [ ] Test recording captures audible sound through stethoscope
- [ ] `sounddevice.query_devices()` shows USB mic at correct index
- [ ] `capture.py` has the correct device index set
- [ ] Backend starts on Pi with `--host 0.0.0.0 --port 8000`
- [ ] `curl http://eric.local:8000/api/health` returns `{"status":"ok"}`
- [ ] `vite.config.js` proxy points to `http://eric.local:8000`
- [ ] Frontend on Mac produces a full Gemini report using the Pi backend
- [ ] Live stethoscope recording produces an audible WAV
- [ ] Pre-recorded backup WAV on hand (from PhysioNet) in case live capture is noisy

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `eric.local` not resolving | Run `arp -a` on Mac to find Pi's IP, SSH by IP instead. Or re-flash with correct hotspot credentials. |
| Pi not appearing in `arp -a` | WiFi credentials were wrong. Re-flash SD card — double-check hotspot name and password character by character. |
| No red LED on Pi | Power supply is insufficient. Must be USB-C 5V 3A. Phone chargers are often 5V 1A and will not work reliably. |
| USB mic not in `arecord -l` | Try a different USB port on the Pi. Run `lsusb` to confirm the Pi detects the device at all. |
| Recording is silent | Run `alsamixer`, press F4 (Capture view), raise level to ~80%. Check airtight seal at mic joint. |
| `portaudio` import error | Run `sudo apt install portaudio19-dev`, then `pip install sounddevice` inside the venv again. |
| TFLite model not loading | Run `python3 -c "from ai_edge_litert.interpreter import Interpreter"` — if it fails, run `pip install ai-edge-litert` again. |
| Gemini API timeout | Confirm hotspot has cellular data. Confirm `cat .env` shows the correct API key. |
| Backend unreachable from Mac | Confirm you used `--host 0.0.0.0` when starting uvicorn. Confirm both Mac and Pi are on the same hotspot. |
| Frontend still hitting localhost backend | Confirm `vite.config.js` proxy is set and you restarted `npm run dev` after the change. |
