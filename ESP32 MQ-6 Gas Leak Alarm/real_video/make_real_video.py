#!/usr/bin/env python3
"""Slow, cinematic "real setup" animation of the ESP32 + MQ-6 gas leak alarm.

Usage (from anywhere):
  uv run --with playwright --with pillow --with numpy --with scipy python make_real_video.py [--preview T1,T2,...]

Needs Google Chrome, ffmpeg and macOS `say`. Frames are rendered from scene.html
at exact times (no real-time capture), so the output is smooth at any speed.
"""
import base64, json, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent
OUT = PROJ / "ESP32 MQ-6 Gas Leak Alarm - Real Setup Animation.mp4"
WORK = Path(tempfile.gettempdir()) / "mq6_real_video"
FPS = 30
VOICE, RATE = "Samantha", 160

WIDE = [960, 560, 1.0]
# id, chip, title, camera [cx, cy, zoom], focus (None = everything sharp), labels, min seconds, narration
SEGS = [
    dict(id="intro", cam=[900, 600, 1.0], camFrom=[960, 560, 1.12], camT=6, focus=None, dur=8,
         say="Let's build a gas leak alarm with an E S P 32 and an M Q 6 sensor. Here is everything on the bench."),
    dict(id="esp", chip="Part 1", title="ESP32 DevKit <span>— the brain</span>", cam=[1000, 500, 1.75], focus=["esp"], dur=9,
         say="This is the E S P 32 DevKit. It reads the gas sensor, and switches the alarm light."),
    dict(id="mq6", chip="Part 2", title="MQ-6 gas sensor <span>— LPG · propane · butane</span>", cam=[330, 690, 1.75], focus=["mq6"],
         labels=["mq_vcc", "mq_gnd", "mq_do", "mq_ao"], dur=12,
         say="This is the M Q 6 gas sensor. It detects L P G, propane, and butane. "
             "It has four pins: V C C, ground, D O, and A O. Always check the labels printed on your own module."),
    dict(id="led", chip="Part 3", title="Red LED <span>— the alarm light</span>", cam=[1360, 860, 1.9], focus=["led"],
         labels=["led_long", "led_short"], dur=9,
         say="A red L E D is our alarm light. The long leg is positive. The short leg is negative."),
    dict(id="jumper", chip="Part 4", title="Female-to-female jumper wires", cam=[1560, 270, 1.9], focus=["jumper"], dur=7,
         say="And female to female jumper wires, to connect everything together."),
    dict(id="plan", chip="Wiring", title="Six wires, one at a time", cam=[800, 650, 1.2], focus=None, dur=6,
         say="Now, let's wire it up. Slowly, one connection at a time."),
    dict(id="w_vcc", chip="Wire 1 of 6 · Power", title="MQ-6 <span>VCC</span> → ESP32 <span>VIN</span> (5V)", cam=[640, 780, 1.6],
         focus=["mq6", "esp", "w_vcc"], labels=["mq_vcc", "esp_vin"], dur=10,
         say="Red wire. The sensor's V C C pin goes to V I N on the E S P 32. V I N gives the sensor five volts from U S B. Not V N!"),
    dict(id="w_gnd", chip="Wire 2 of 6 · Ground", title="MQ-6 <span>GND</span> → ESP32 <span>GND</span>", cam=[640, 790, 1.6],
         focus=["mq6", "esp", "w_gnd"], labels=["mq_gnd", "esp_gnd"], dur=9,
         say="Black wire. Sensor ground, to ground on the E S P 32."),
    dict(id="w_ao", chip="Wire 3 of 6 · Analog", title="MQ-6 <span>AO</span> → ESP32 <span>D34</span>", cam=[590, 770, 1.65],
         focus=["mq6", "esp", "w_ao"], labels=["mq_ao", "esp_d34"], dur=10,
         say="Blue wire. A O, the analog output, goes to D 34. This is the gas level, from zero to four thousand ninety five."),
    dict(id="w_do", chip="Wire 4 of 6 · Digital", title="MQ-6 <span>DO</span> → ESP32 <span>D35</span>", cam=[590, 770, 1.65],
         focus=["mq6", "esp", "w_do"], labels=["mq_do", "esp_d35"], dur=10,
         say="Green wire. D O, the digital output, goes to D 35. It reads LOW when gas is detected."),
    dict(id="w_ledp", chip="Wire 5 of 6 · LED +", title="LED <span>long leg (+)</span> → ESP32 <span>D12</span>", cam=[1110, 730, 2.0],
         focus=["led", "esp", "w_ledp"], labels=["led_long", "esp_d12"], dur=9,
         say="Orange wire. The L E D's long leg, to D 12."),
    dict(id="w_ledg", chip="Wire 6 of 6 · LED –", title="LED <span>short leg (–)</span> → ESP32 <span>GND</span>", cam=[1220, 660, 1.8],
         focus=["led", "esp", "w_ledg"], labels=["led_short", "esp_gndTop"], dur=9,
         say="And the short leg, to the ground pin on the other side of the board."),
    dict(id="done", chip="Check", title="Circuit complete <span>— check every wire</span>", cam=[860, 640, 1.12], focus=None, dur=8,
         say="That's the complete circuit. Take a moment, and double check every wire, before you power it up."),
    dict(id="usb", chip="Power", title="Plug in USB <span>— power on</span>", cam=[1250, 560, 1.7], focus=["esp", "usb"], dur=11,
         say="Plug in the U S B cable. It powers the board and the sensor."),
    dict(id="ide_board", chip="Upload · step 1", title="Board: <span>ESP32 Dev Module</span>", lt="tr", cam=[1250, 560, 1.7], focus=None, dur=14,
         say="Now open the sketch in the Arduino I D E. Check the board first. Metro E S P 32 is the wrong board. "
             "Click the menu, and choose E S P 32 Dev Module."),
    dict(id="ide_thresh", chip="Upload · step 2", title="Set <span>gasThreshold</span> above clean air", lt="tr", cam=[1250, 560, 1.7], focus=None, dur=12,
         say="Next, gas threshold. One hundred is below the clean air reading, so the L E D would never turn off. Change it to fifteen hundred."),
    dict(id="ide_upload", chip="Upload · step 3", title="Click <span>Upload</span> → Done uploading", lt="tr", cam=[1250, 560, 1.7], focus=None, dur=13,
         say="Click Upload. The sketch compiles, and is written to the board. If it hangs on Connecting, hold the BOOT button. Wait for Done uploading."),
    dict(id="ide_serial", chip="Serial Monitor", title="<span>115200 baud</span> · live readings", lt="tr", cam=[1250, 560, 1.7], focus=None, dur=16,
         say="Now click Serial Monitor, and set the speed to one one five two zero zero baud. Press the E N button to restart. "
             "You'll see M Q 6 test started, then a new reading every half second, with a small bar graph."),
    dict(id="serial", chip="Warm up", title="Serial Monitor at <span>115200 baud</span>", cam=[1050, 560, 0.92], focus=None, dur=12,
         say="Back on the bench, the readings keep coming. Let the sensor warm up for a few minutes. "
             "In clean air, the reading stays low and steady, around six hundred. With gas threshold set to fifteen hundred, the L E D stays off."),
    dict(id="lighter", chip="Test", title="Unlit lighter, 1–2 cm from the sensor", cam=[420, 560, 1.6], focus=["mq6", "lighter", "gas"], dur=9,
         say="Now bring an unlit lighter, one to two centimetres from the sensor. Never light it."),
    dict(id="alarm", chip="Test", title="Gas detected <span>— LED on for 5 seconds</span>", cam=[1050, 560, 0.92], focus=None, dur=17,
         say="Press the button for about four seconds, to release a little gas. Watch the reading climb... "
             "The value jumps past the threshold, and the L E D turns on for five seconds. The alarm works!"),
    dict(id="outro", chip="Done", title="Tune <span>gasThreshold</span> between clean air and gas", cam=WIDE, focus=None, dur=14,
         say="Move the lighter away, and the reading slowly falls back. Set gas threshold between your clean air value and the gas value. "
             "Remember, this is a learning project. For real protection, use a certified gas detector. Thanks for watching!"),
]


def tts():
    (WORK / "audio").mkdir(parents=True, exist_ok=True)
    for s in SEGS:
        f = WORK / "audio" / f"{s['id']}.aiff"
        subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", str(f), s["say"]], check=True)
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                 capture_output=True, text=True, check=True).stdout)
        s["audio"], s["lead"] = f, 1.0
        s["dur"] = round(max(s["dur"], s["lead"] + d + 1.4), 2)


def assets():
    cut = WORK / "cut"
    subprocess.run([sys.executable, str(HERE / "cutout.py"), str(cut)], check=True, capture_output=True)
    return {k: "data:image/png;base64," + base64.b64encode((cut / f"{k}.png").read_bytes()).decode()
            for k in ["esp", "mq6", "led", "wire"]} | {
        "code": "data:image/png;base64," + base64.b64encode((PROJ / "code.png").read_bytes()).decode()}


def page_for(p):
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    pg.goto((HERE / "scene.html").as_uri())
    segs = [{k: v for k, v in s.items() if k not in ("audio", "say")} for s in SEGS]
    total = pg.evaluate("([a, s]) => init(a, s)", [assets(), segs])
    return b, pg, total


def build_audio(total):
    parts = []
    for s in SEGS:
        o = WORK / "audio" / f"{s['id']}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(s["audio"]), "-af",
                        f"adelay={int(s['lead']*1000)}:all=1,apad,atrim=0:{s['dur']},aformat=sample_rates=48000:channel_layouts=stereo",
                        str(o)], check=True)
        parts.append(o)
    lst = WORK / "audio" / "list.txt"
    lst.write_text("".join(f"file '{x}'\n" for x in parts))
    a = WORK / "narration.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(a)], check=True)
    return a


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    preview = None
    if "--preview" in sys.argv:
        preview = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
    tts()
    with sync_playwright() as p:
        b, pg, total = page_for(p)
        print(f"total {total:.1f}s", flush=True)
        if "--debug" in sys.argv: pg.evaluate("debugPins()")
        if preview is not None:
            for t in preview:
                pg.evaluate(f"render({t})")
                pg.screenshot(path=str(WORK / f"preview_{t:06.1f}.jpg"), type="jpeg", quality=88)
                print(WORK / f"preview_{t:06.1f}.jpg")
            starts, acc = [], 0
            for s in SEGS: starts.append((s["id"], round(acc, 1))); acc += s["dur"]
            print(starts)
            b.close(); return
        audio = build_audio(total)
        n = int(total * FPS)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "25",
                                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(OUT)],
                               stdin=subprocess.PIPE)
        for f in range(n):
            pg.evaluate(f"render({f / FPS})")
            enc.stdin.write(pg.screenshot(type="jpeg", quality=93))
            if f % 300 == 0:
                print(f"frame {f}/{n}", flush=True)
        enc.stdin.close(); enc.wait(); b.close()
    print("OUT", OUT)


if __name__ == "__main__":
    main()
