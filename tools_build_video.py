
import asyncio, json, subprocess, re
from pathlib import Path
import edge_tts
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/workspace/earning-system/hackathons/beyondtomorrow")
W = BASE / "video_build"; W.mkdir(exist_ok=True)
VOICE = "en-US-AndrewNeural"

md = (BASE / "demo_script.md").read_text()
sections = re.split(r"^## ", md, flags=re.M)[1:]
narr = []
for s in sections:
    lines = [l for l in s.splitlines()[1:] if l.strip()]
    narr.append(" ".join(lines).strip())
assert len(narr) == 8, len(narr)

async def tts():
    for i, t in enumerate(narr):
        (W / f"n{i}.txt").write_text(t)
        for attempt in range(4):
            try:
                await edge_tts.Communicate(t, VOICE).save(str(W / f"n{i}.mp3"))
                break
            except Exception as e:  # noqa: BLE001
                print("tts retry", i, e)
                await asyncio.sleep(3)
        else:
            subprocess.run([str(BASE / ".venv/bin/edge-tts"), "--voice", VOICE, "-f", str(W / f"n{i}.txt"),
                            "--write-media", str(W / f"n{i}.mp3")], check=True)
asyncio.run(tts())

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode())

def font(size, bold=False):
    for cand in ["/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if Path(cand).exists():
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()

NAVY = (15, 30, 61)
def card(path, title, lines, footer=None):
    im = Image.new("RGB", (1440, 900), NAVY)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 18, 900], fill=(229, 72, 77))
    d.text((110, 250), title, font=font(110, True), fill="white")
    y = 410
    for ln in lines:
        d.text((112, y), ln, font=font(40), fill=(201, 211, 230)); y += 60
    if footer:
        d.text((112, 760), footer, font=font(30), fill=(150, 165, 195))
    im.save(path)

card(W / "title.png", "MuleWatch", ["Explainable detection of money-mule accounts", "and payment-fraud patterns"],
     "BeyondTomorrow Summit - Chapter 02  |  FinTech track  |  Umar Akhmedov")
card(W / "end.png", "Thank you", ["MuleWatch - explainable mule-account detection", "Python, pandas, Streamlit, Plotly, NetworkX"],
     "Umar Akhmedov  |  github.com/akhmedov33")

marks = json.loads((BASE / "video_raw/marks.json").read_text())
webm = next((BASE / "video_raw").glob("*.webm"))
order = ["overview", "queue", "account", "network", "evaluation", "scoring"]
starts = [marks[k] for k in order] + [marks["end"]]

segs = []
def still(img, seconds, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(img), "-t", f"{seconds:.2f}",
                    "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", str(out)], check=True)

def clip(src, ss, length, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.2f}", "-i", str(src), "-t", f"{length:.2f}",
                    "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-an", str(out)], check=True)

GAP = 0.6
plan = []  # (video segment path, audio path, segment duration)
# title
nd = dur(W / "n0.mp3"); sd = nd + 1.2
still(W / "title.png", sd, W / "v0.mp4"); plan.append((W / "v0.mp4", W / "n0.mp3", sd))
for i, name in enumerate(order, start=1):
    ss, se = starts[i - 1], starts[i]
    avail = se - ss
    nd = dur(W / f"n{i}.mp3")
    sd = max(avail, nd + GAP)
    out = W / f"v{i}.mp4"
    if sd <= avail + 0.01:
        clip(webm, ss, sd, out)
    else:
        # narration longer than recorded footage: play footage, then freeze last frame
        part = W / f"p{i}.mp4"; clip(webm, ss, avail, part)
        last = W / f"l{i}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.3", "-i", str(part), "-frames:v", "1", str(last)], check=True)
        frz = W / f"f{i}.mp4"; still(last, sd - avail, frz)
        lst = W / f"c{i}.txt"; lst.write_text(f"file '{part}'\nfile '{frz}'\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    plan.append((out, W / f"n{i}.mp3", sd))
    print(name, "footage", round(avail, 1), "narration", round(nd, 1), "segment", round(sd, 1))

nd = dur(W / "n7.mp3"); sd = nd + 1.5
still(W / "end.png", sd, W / "v7.mp4"); plan.append((W / "v7.mp4", W / "n7.mp3", sd))

# audio: pad each narration to its segment length
alist = []
for j, (v, a, sd) in enumerate(plan):
    ao = W / f"a{j}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-af", f"adelay=300|300,apad,atrim=0:{sd:.2f}",
                    "-ar", "44100", "-ac", "2", str(ao)], check=True)
    alist.append(ao)
vl = W / "vlist.txt"; vl.write_text("".join(f"file '{p[0]}'\n" for p in plan))
al = W / "alist.txt"; al.write_text("".join(f"file '{p}'\n" for p in alist))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(vl), "-c", "copy", str(W / "video.mp4")], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(al), "-c:a", "aac", "-b:a", "160k", str(W / "audio.m4a")], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(W / "video.mp4"), "-i", str(W / "audio.m4a"), "-c:v", "copy",
                "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(BASE / "demo.mp4")], check=True)
print("demo.mp4 duration", dur(BASE / "demo.mp4"))
