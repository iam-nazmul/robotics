#!/usr/bin/env python3
"""Build a narrated tutorial video for the ESP32 MQ-6 Gas Leak Alarm project."""
import html, os, shutil, subprocess, sys, tempfile
from pathlib import Path

# Usage: python3 make_video.py [work_dir]   (needs Google Chrome, ffmpeg and macOS `say`)
PROJ = Path(__file__).resolve().parent
WORK = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "mq6_video_build"
OUT = PROJ / "ESP32 MQ-6 Gas Leak Alarm - Video Tutorial.mp4"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
VOICE = "Samantha"
W, H = 1920, 1080

if WORK.exists():
    shutil.rmtree(WORK)
(WORK / "html").mkdir(parents=True)
(WORK / "png").mkdir()
(WORK / "audio").mkdir()
(WORK / "clips").mkdir()

# webp -> png so every image loads the same way
img = {}
for f in (PROJ / "images").iterdir():
    dst = WORK / "html" / (f.stem.split("_")[0].split("-")[0].lower() + ".png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), str(dst)], check=True)
    img[f.name] = dst.name
IMG_ESP = img["ESP32-DEVKIT-V1-Feature_20261202_154420.jpg"]
IMG_WIRE = img["Female-to-femlae-jumper-wire---single_1.jpeg"]
IMG_MQ6 = img["Gas-Sensor-Module-(MQ-6).jpg"]
IMG_LED = img["LED-Red-5mm-Diffused_20250523_043922.jpg"]
IMG_LIGHTER = img["Lighter.webp"]

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;overflow:hidden}
body{font-family:-apple-system,'Helvetica Neue',Arial,sans-serif;color:#e8e9f3;
 background:radial-gradient(circle at 15% 10%,#2a2560 0%,#141632 45%,#0c0d1f 100%);}
.wrap{position:absolute;inset:0;padding:80px 110px}
.tag{font-size:26px;letter-spacing:4px;text-transform:uppercase;color:#a99cff;font-weight:600}
h1{font-size:72px;font-weight:800;margin-top:14px;line-height:1.1}
h2{font-size:60px;font-weight:800;margin-top:10px}
.sub{font-size:34px;color:#b9bbd6;margin-top:18px}
.footer{position:absolute;left:110px;right:110px;bottom:40px;display:flex;justify-content:space-between;
 font-size:22px;color:#6f7299}
.bar{position:absolute;left:0;bottom:0;height:8px;background:linear-gradient(90deg,#7b6cff,#ff9f43)}
ul.b{list-style:none;margin-top:46px}
ul.b li{font-size:38px;line-height:1.35;margin:0 0 26px 0;padding-left:56px;position:relative}
ul.b li:before{content:'';position:absolute;left:8px;top:16px;width:20px;height:20px;border-radius:50%;background:#7b6cff}
ul.b li.warn:before{background:#ff5e5e}
b,.hl{color:#ffb86b}
code,.mono{font-family:Menlo,'SF Mono',monospace}
code{background:#2b2d55;padding:2px 12px;border-radius:8px;font-size:.9em;color:#ffd59e}
table{border-collapse:collapse;margin-top:40px;width:100%;font-size:32px}
th{background:#2e2a6b;color:#cfc8ff;text-align:left;padding:18px 24px;font-weight:700}
td{padding:17px 24px;border-bottom:1px solid #2c2f5a}
tr:nth-child(even) td{background:rgba(255,255,255,.03)}
.card{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:24px}
.code{background:#0b0c1a;border:1px solid #2c2f5a;border-radius:22px;padding:34px 40px;margin-top:36px;
 font-family:Menlo,monospace;font-size:31px;line-height:1.5;white-space:pre;color:#d7d9f0}
.code .c{color:#6f7aa8}.code .k{color:#c792ea}.code .n{color:#f78c6c}.code .s{color:#c3e88d}.code .f{color:#82aaff}
.code .dim{opacity:.35}
.note{margin-top:34px;font-size:32px;line-height:1.45;color:#cfd1ea}
.callout{margin-top:36px;padding:28px 36px;border-left:10px solid #ff9f43;background:rgba(255,159,67,.1);
 border-radius:14px;font-size:34px;line-height:1.45}
.callout.red{border-color:#ff5e5e;background:rgba(255,94,94,.12)}
"""


def page(body, n, total, title):
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><div class="wrap">{body}</div>
<div class="footer"><span>ESP32 + MQ-6 Gas Leak Alarm</span><span>{html.escape(title)}</span></div>
<div class="bar" style="width:{100*n/total:.1f}%"></div></body></html>"""


# ---------- circuit diagram (redrawn from the PDF, wires can be highlighted) ----------
WIRES = {
    "vcc": ("#ff4d4d", "M300 200 H470", "VCC → VIN (5V)"),
    "gnd": ("#9a9aa8", "M300 280 H470", "GND → GND"),
    "ao":  ("#3d9bff", "M300 360 H470", "AO → D34"),
    "do":  ("#20c07a", "M300 440 H470", "DO → D35"),
    "led": ("#ffa53b", "M690 200 H850", "LED + → D12"),
    "ledg": ("#9a9aa8", "M910 200 H990 V440 H690", "LED – → GND"),
}


def circuit(show, focus=None, scale=1.0):
    parts = []
    for key, (col, d, _) in WIRES.items():
        if key not in show:
            continue
        op = 1 if (focus is None or key in focus) else 0.25
        w = 12 if focus and key in focus else 8
        parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" opacity="{op}"/>')
    led_on = "led" in show
    led_fill = "#ff3b3b" if focus and ("led" in focus or "ledg" in focus) else "#5a2430"
    svg = f"""
<svg viewBox="0 0 1060 560" width="{int(1500*scale)}" style="display:block;margin:30px auto 0">
 <rect x="60" y="60" width="240" height="440" rx="22" fill="#2b2a24" stroke="#8b8776" stroke-width="3"/>
 <text x="180" y="112" fill="#fff" font-size="34" font-weight="800" text-anchor="middle">MQ-6</text>
 <text x="180" y="142" fill="#a8a490" font-size="20" text-anchor="middle">Gas sensor</text>
 <rect x="470" y="60" width="220" height="440" rx="22" fill="#26246a" stroke="#7b6cff" stroke-width="3"/>
 <text x="580" y="112" fill="#fff" font-size="34" font-weight="800" text-anchor="middle">ESP32</text>
 <text x="580" y="142" fill="#a99cff" font-size="20" text-anchor="middle">DevKit</text>
 {''.join(parts)}
 <g font-size="24" fill="#e8e9f3" font-family="Menlo,monospace">
  <text x="282" y="208" text-anchor="end">VCC</text><text x="282" y="288" text-anchor="end">GND</text>
  <text x="282" y="368" text-anchor="end">AO</text><text x="282" y="448" text-anchor="end">DO</text>
  <text x="488" y="208">VIN</text><text x="488" y="288">GND</text>
  <text x="488" y="368">D34</text><text x="488" y="448">D35</text>
  <text x="672" y="208" text-anchor="end">D12</text><text x="672" y="448" text-anchor="end">GND</text>
 </g>
 {'' if not led_on else f'''<circle cx="880" cy="200" r="34" fill="{led_fill}" stroke="#ff7b7b" stroke-width="3"/>
 <text x="880" y="208" fill="#fff" font-size="20" font-weight="700" text-anchor="middle">LED</text>
 <text x="852" y="150" fill="#fff" font-size="28" text-anchor="middle">+</text>
 <text x="910" y="150" fill="#fff" font-size="28" text-anchor="middle">–</text>
 <text x="880" y="268" fill="#a6a8c8" font-size="19" text-anchor="middle">long leg (+) to D12</text>'''}
</svg>"""
    legend = "".join(
        f'<span style="display:inline-flex;align-items:center;margin:0 22px;font-size:26px;color:#b9bbd6">'
        f'<span style="width:44px;height:8px;border-radius:4px;background:{c};margin-right:12px"></span>{t}</span>'
        for c, t in [("#ff4d4d", "5V"), ("#9a9aa8", "GND"), ("#3d9bff", "AO signal"), ("#20c07a", "DO signal"), ("#ffa53b", "LED signal")])
    return svg + f'<div style="text-align:center;margin-top:10px">{legend}</div>'


def code_block(lines, hl=None):
    """lines: list of raw code strings. hl: set of line indices to keep bright (others dimmed)."""
    import re
    out = []
    for i, ln in enumerate(lines):
        e = html.escape(ln)
        e = re.sub(r"(//.*)$", r'<span class="c">\1</span>', e)
        e = re.sub(r"(&quot;[^&]*&quot;)", r'<span class="s">\1</span>', e)
        e = re.sub(r"\b(#include|#define|int|bool|void|if|for|return)\b", r'<span class="k">\1</span>', e)
        e = re.sub(r"(?<![\w#])(\d+)(?![\w])", r'<span class="n">\1</span>', e)
        if hl is not None and i not in hl:
            e = f'<span class="dim">{e}</span>'
        out.append(e)
    return '<div class="code">' + "\n".join(out) + "</div>"


# ---------- slides: (title, html body, narration) ----------
S = []

S.append(("Intro", f"""
<div style="display:flex;height:100%;align-items:center;gap:80px">
 <div style="flex:1.25">
  <div class="tag">ESP32 project tutorial</div>
  <h1 style="font-size:96px">Gas Leak Alarm<br>with <span style="color:#ffb86b">MQ-6</span></h1>
  <div class="sub" style="font-size:40px">Detect LPG and lighter gas, and light an LED alert on D12</div>
 </div>
 <div style="flex:1;position:relative;height:640px">
  <img src="{IMG_ESP}" style="position:absolute;right:220px;top:40px;width:420px;border-radius:28px;transform:rotate(-6deg);box-shadow:0 30px 60px #0008">
  <img src="{IMG_MQ6}" style="position:absolute;right:0;top:220px;width:380px;border-radius:28px;transform:rotate(5deg);box-shadow:0 30px 60px #0008">
 </div>
</div>""",
 "Welcome! In this tutorial we'll build a gas leak alarm using an E S P 32 and an M Q 6 gas sensor. "
 "It detects cooking gas or lighter gas, and turns on a warning L E D. Let's get started."))

S.append(("Overview", f"""
<div class="tag">1 · Overview</div><h2>How it works</h2>
<div style="display:flex;align-items:center;justify-content:space-between;margin-top:110px">
 {''.join(f'''<div class="card" style="width:330px;height:330px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:20px">
   <div style="font-size:110px">{ic}</div><div style="font-size:38px;font-weight:800;margin-top:14px">{t}</div>
   <div style="font-size:26px;color:#b9bbd6;margin-top:10px">{d}</div></div>
   {'<div style="font-size:70px;color:#7b6cff">➜</div>' if i<3 else ''}'''
   for i,(ic,t,d) in enumerate([("💨","Gas","LPG · propane · butane"),("🔍","MQ-6","senses gas level"),
                                 ("🧠","ESP32","reads AO + DO"),("🚨","Alert","LED on D12 for 5 s + Serial graph")]))}
</div>""",
 "Here's the idea. The M Q 6 sensor detects L P G, propane and butane. "
 "The E S P 32 reads the gas level, prints it to the Serial Monitor with a simple bar graph, "
 "and when gas is detected, it turns on an L E D on pin D 12 for five seconds."))

comp = [(IMG_ESP, "ESP32 DevKit", "× 1", "Board: ESP32 Dev Module"),
        (IMG_MQ6, "MQ-6 sensor", "× 1", "VCC · GND · AO · DO"),
        (IMG_LED, "LED", "× 1", "Any colour"),
        (IMG_WIRE, "Jumper wires", "× 5", "Female-to-female"),
        (None, "USB cable", "× 1", "Powers board + sensor")]
S.append(("Components", f"""
<div class="tag">2 · Components</div><h2>What you need</h2>
<div style="display:flex;gap:34px;margin-top:70px">
{''.join(f'''<div class="card" style="flex:1;padding:26px;text-align:center">
 <div style="height:250px;display:flex;align-items:center;justify-content:center;background:#fff;border-radius:16px">
  {f'<img src="{im}" style="max-width:90%;max-height:230px">' if im else '<div style="font-size:130px">🔌</div>'}</div>
 <div style="font-size:34px;font-weight:800;margin-top:24px">{n}</div>
 <div style="font-size:34px;color:#ffb86b;margin-top:6px">{q}</div>
 <div style="font-size:24px;color:#b9bbd6;margin-top:10px">{d}</div></div>''' for im,n,q,d in comp)}
</div>""",
 "You'll need five things: an E S P 32 DevKit board, an M Q 6 gas sensor module with four pins, "
 "one L E D in any colour, five jumper wires, and a U S B cable, which powers both the board and the sensor."))

S.append(("Circuit", f"""
<div class="tag">3 · Circuit diagram</div><h2>The full circuit</h2>{circuit(WIRES.keys(), scale=0.92)}""",
 "Here's the full circuit. The sensor's four pins go to the E S P 32, and the L E D connects to D 12 and ground. "
 "Let's wire it up one connection at a time."))

steps = [
    (["vcc"], "Power", "Connect MQ-6 <b>VCC</b> to ESP32 <b>VIN</b> (5V).",
     "First, power. Connect the sensor's V C C pin to V I N on the E S P 32. V I N gives five volts from the U S B port."),
    (["gnd"], "Ground", "Connect MQ-6 <b>GND</b> to ESP32 <b>GND</b>.",
     "Next, connect the sensor's ground to a ground pin on the E S P 32, so both share a common ground."),
    (["ao"], "Analog out", "Connect <b>AO</b> to <b>D34</b> — gas level from 0 to 4095.",
     "Now the analog output. Connect A O to D 34. This gives a gas level reading from zero to four thousand ninety five."),
    (["do"], "Digital out", "Connect <b>DO</b> to <b>D35</b> — reads LOW when gas is detected.",
     "Then the digital output. Connect D O to D 35. This pin is a simple yes or no signal, and it reads LOW when gas is detected."),
    (["led", "ledg"], "LED", "LED <b>long leg (+)</b> to <b>D12</b>, short leg (–) to <b>GND</b>.",
     "Finally, the L E D. Its long leg, the positive side, goes to D 12. The short leg goes to ground."),
]
shown = []
for keys, name, txt, narr in steps:
    shown += keys
    S.append((f"Wiring: {name}", f"""
<div class="tag">Wiring step {len(shown) if name!='LED' else 5} of 5</div><h2>{name}</h2>
<div class="sub" style="font-size:36px">{txt}</div>{circuit(list(shown), focus=keys, scale=0.8)}""", narr))

rows = [("MQ-6 VCC", "VIN (5V)", "Sensor power. Use VIN, not VN"), ("MQ-6 GND", "GND", "Common ground"),
        ("MQ-6 AO", "D34 (GPIO34)", "Analog gas level (0 – 4095)"), ("MQ-6 DO", "D35 (GPIO35)", "Gas yes/no (LOW = gas)"),
        ("LED long leg (+)", "D12 (GPIO12)", "LED signal"), ("LED short leg (–)", "GND", "LED ground")]
S.append(("Wiring table", f"""
<div class="tag">4 · Wiring table</div><h2>Check every wire</h2>
<table><tr><th>From</th><th>To (ESP32)</th><th>Purpose</th></tr>
{''.join(f'<tr><td>{a}</td><td class="mono" style="color:#ffd59e">{b}</td><td>{c}</td></tr>' for a,b,c in rows)}</table>""",
 "Here's the whole wiring as a table. Pause the video here and double check every wire before you power up."))

S.append(("VIN vs VN", """
<div class="tag">Common mistake</div><h2>VIN is not VN!</h2>
<div style="display:flex;gap:50px;margin-top:70px">
 <div class="card" style="flex:1;padding:50px;border-color:#20c07a">
  <div style="font-size:90px;font-weight:900;color:#20c07a" class="mono">VIN ✓</div>
  <div class="note" style="font-size:36px">5V power from USB.<br>Bottom corner of the board, next to the USB port and a GND pin.</div></div>
 <div class="card" style="flex:1;padding:50px;border-color:#ff5e5e">
  <div style="font-size:90px;font-weight:900;color:#ff5e5e" class="mono">VN ✗</div>
  <div class="note" style="font-size:36px">This is GPIO39 — an <b>input pin</b>.<br>It cannot power the sensor.</div></div>
</div>""",
 "Watch out for a common mistake. V I N and V N look alike, but they are very different. "
 "V N is G P I O 39, an input pin, and it cannot power the sensor. "
 "V I N is at the bottom corner of the board, next to the U S B port and a ground pin."))

CODE = open(PROJ / "gas_leak_alarm.ino").read().replace(
    "// AO er ei value er beshi hole LED jolbe", "// LED turns on above this AO value").splitlines()
CODE = [l for l in CODE]
def seg(a, b):
    return CODE[a:b]

# indexes into CODE
i_inc = CODE.index('#include "driver/gpio.h"')
i_setup = CODE.index("void setup() {")
i_loop = CODE.index("void loop() {")
i_if = next(i for i, l in enumerate(CODE) if "if (gasValue" in l)

S.append(("Code: pins", f"""
<div class="tag">5 · Arduino code</div><h2>Pins &amp; threshold</h2>
{code_block(seg(i_inc, i_setup-1))}
<div class="note">The LED turns on when the AO reading is above <code>gasThreshold</code>.</div>""",
 "Now the code. At the top we include the G P I O driver, and name our three pins: "
 "D 34 for the analog output, D 35 for the digital output, and D 12 for the L E D. "
 "The gas threshold variable sets the analog value above which the alarm goes off."))

S.append(("Code: setup", f"""
<div class="tag">5 · Arduino code</div><h2>setup()</h2>
{code_block(seg(i_setup, i_loop-1), hl={0,1,4,5,6,7,8,9,10})}
<div class="note"><code>GPIO_DRIVE_CAP_0</code> = lowest drive strength, which limits LED current (no resistor).</div>""",
 "In setup, we start the Serial Monitor at one hundred fifteen thousand two hundred baud. "
 "D 35 is set as an input, and D 12 as an output. "
 "We also set D 12 to its lowest drive strength. That limits the current to the L E D, since we aren't using a resistor. "
 "The L E D starts off."))

S.append(("Code: reading", f"""
<div class="tag">5 · Arduino code</div><h2>loop() — read &amp; print</h2>
{code_block(seg(i_loop, i_if-1))}""",
 "In the loop, we read the analog gas value from D 34, and check D 35. Remember, LOW means gas. "
 "Then we print the value and the digital status, followed by a bar graph: one hash symbol for every hundred units."))

S.append(("Code: alarm", f"""
<div class="tag">5 · Arduino code</div><h2>loop() — the alarm</h2>
{code_block(seg(i_if, len(CODE)))}
<div class="note">Triggers if the AO value is above the threshold <b>or</b> DO reports gas.</div>""",
 "Here's the alarm. If the gas value is above the threshold, or the digital pin reports gas, "
 "we print a warning, turn the L E D on for five seconds, then switch it off. "
 "The loop then waits half a second and reads again."))

S.append(("Uploading", """
<div class="tag">6 · Uploading</div><h2>Upload the sketch</h2>
<ul class="b">
<li>Arduino IDE: <b>Tools › Board › esp32 › ESP32 Dev Module</b>. Not “Metro ESP-32”.</li>
<li>Select the port, e.g. <code>/dev/cu.usbserial-0001</code></li>
<li>Click <b>Upload</b>. Stuck on “Connecting…”? Hold the <b>BOOT</b> button.</li>
<li>Open Serial Monitor at <b>115200 baud</b>, then press <b>EN/RST</b>.</li>
</ul>""",
 "To upload, open the Arduino I D E and choose Tools, Board, E S P 32, E S P 32 Dev Module. Don't pick Metro E S P 32. "
 "Select your port, then click Upload. If it hangs on Connecting, hold the BOOT button on the board. "
 "Finally, open the Serial Monitor at one hundred fifteen thousand two hundred baud, and press the E N or reset button."))

S.append(("Testing", f"""
<div class="tag">7 · Testing with lighter gas</div><h2>Test it</h2>
<div style="display:flex;gap:60px;align-items:flex-start">
<ul class="b" style="flex:1.3;margin-top:36px">
<li>Let the sensor warm up <b>3–5 min</b> (new MQ-6: best after 24 h)</li>
<li>Note the steady <b>clean-air</b> reading</li>
<li>Hold an <b>unlit</b> lighter 1–2 cm away, press 3–5 s</li>
<li>LED turns on for 5 s</li>
<li>Set <code>gasThreshold</code> between clean-air and gas values</li>
</ul>
<div style="flex:1;margin-top:40px">
 <div style="background:#fff;border-radius:22px;padding:20px;width:220px;margin:0 auto"><img src="{IMG_LIGHTER}" style="width:100%"></div>
 <div class="code" style="font-size:25px;padding:26px 30px">Gas: 620  ######  DO: clean
Gas: 2900 <span style="color:#ff9f43">##############…</span>
<span style="color:#ff5e5e">!! GAS DETECTED - LED ON 5 sec !!</span></div>
</div></div>""",
 "Time to test. Let the sensor heat up for three to five minutes. A brand new M Q 6 is most stable after twenty four hours powered on. "
 "Write down the steady clean air reading. Then hold an unlit lighter one to two centimetres from the sensor, and press the button for three to five seconds. "
 "The value should jump within a few seconds, and the L E D lights up for five seconds. "
 "Finally, set gas threshold somewhere between your clean air value and the gas value."))

tr = [("Strange symbols in Serial Monitor", "Baud rate / board mismatch", "115200 baud + ESP32 Dev Module"),
      ("Value always 0", "AO not connected / wrong pin", "Check the AO → D34 wire"),
      ("Value never changes", "Sensor not powered or not warm", "VCC to VIN; power LED on; let it warm"),
      ("LED always on", "Threshold too low (100)", "Raise gasThreshold above clean-air"),
      ("Value stuck at 4095", "Input voltage too high", "Check wiring; add a voltage divider")]
S.append(("Troubleshooting", f"""
<div class="tag">8 · Troubleshooting</div><h2>If something's wrong</h2>
<table style="font-size:30px"><tr><th>Problem</th><th>Cause</th><th>Fix</th></tr>
{''.join(f'<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>' for a,b,c in tr)}</table>""",
 "If something isn't working, check this table. Strange symbols usually mean the wrong baud rate or board. "
 "A value that's always zero means the A O wire isn't on D 34. If it never changes, the sensor isn't powered or isn't warm yet. "
 "If the L E D is always on, the threshold of one hundred is too low, so raise it above your clean air reading. "
 "And a value stuck at four thousand ninety five means the input voltage is too high."))

S.append(("Safety", """
<div class="tag">9 · Safety notes</div><h2>Stay safe ⚠️</h2>
<ul class="b">
<li class="warn"><b>Never light the lighter</b> near the sensor — its heater runs hot and can ignite the gas.</li>
<li class="warn">Test in a <b>ventilated room</b>, a few seconds at a time.</li>
<li class="warn">MQ-6 outputs up to 5V, ESP32 pins take 3.3V. For long-term use add a <b>10k + 20k divider</b> on AO and DO, and a <b>220 Ω resistor</b> on the LED.</li>
</ul>
<div class="callout red">This is a learning project. Don't rely on it as your only protection against a real gas leak — use a certified gas detector.</div>""",
 "A few important safety notes. Never light the lighter near the sensor. Its heater runs hot and can ignite the gas. "
 "Test in a ventilated room, a few seconds at a time. "
 "The M Q 6 outputs up to five volts, but E S P 32 pins accept three point three volts. "
 "So without resistors, this setup is for short testing only. For long term use, add a ten k and twenty k voltage divider on A O and D O, "
 "and a two hundred twenty ohm resistor in series with the L E D. "
 "And remember, this is a learning project. Don't rely on it as your only protection against a real gas leak. Use a certified gas detector."))

S.append(("Recap", f"""
<div style="display:flex;height:100%;flex-direction:column;justify-content:center;align-items:center;text-align:center">
 <div class="tag">Recap</div>
 <h1 style="font-size:84px">You built a gas leak alarm! 🎉</h1>
 <div class="sub" style="font-size:38px;margin-top:40px;line-height:1.6">
 VCC→VIN · GND→GND · AO→D34 · DO→D35 · LED→D12<br>Warm up · find clean-air value · tune <code>gasThreshold</code></div>
 <div class="sub" style="margin-top:60px;color:#a99cff">Thanks for watching!</div>
</div>""",
 "And that's it! You've wired the M Q 6 to the E S P 32, uploaded the code, and tuned the threshold. "
 "Thanks for watching, and happy building!"))

# ---------- render ----------
total = len(S)
clips = []
for i, (title, body, narr) in enumerate(S, 1):
    h = WORK / "html" / f"s{i:02d}.html"
    h.write_text(page(body, i, total, title))
    png = WORK / "png" / f"s{i:02d}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={W},{H}", "--virtual-time-budget=2000", f"--screenshot={png}", h.as_uri()],
                   check=True, capture_output=True)
    aiff = WORK / "audio" / f"s{i:02d}.aiff"
    subprocess.run(["say", "-v", VOICE, "-r", "175", "-o", str(aiff), narr], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(aiff)],
                               capture_output=True, text=True, check=True).stdout)
    lead, tail = 0.6, 1.0
    length = max(lead + dur + tail, 10.0 if title == "Wiring table" else 0)
    clip = WORK / "clips" / f"s{i:02d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", str(png), "-i", str(aiff),
                    "-filter_complex",
                    f"[0:v]scale={W}:{H},format=yuv420p,fade=t=in:st=0:d=0.4,fade=t=out:st={length-0.4:.2f}:d=0.4[v];"
                    f"[1:a]adelay={int(lead*1000)}|{int(lead*1000)},apad,aformat=sample_rates=48000:channel_layouts=stereo[a]",
                    "-map", "[v]", "-map", "[a]", "-t", f"{length:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-r", "30", "-c:a", "aac", "-b:a", "160k", str(clip)], check=True)
    clips.append(clip)
    print(f"[{i}/{total}] {title}: {length:.1f}s", flush=True)

lst = WORK / "list.txt"
lst.write_text("".join(f"file '{c}'\n" for c in clips))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                "-movflags", "+faststart", str(OUT)], check=True)
print("OUT", OUT)
