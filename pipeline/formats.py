#!/usr/bin/env python3
"""Formats "non-IA" : notes (écran téléphone tapé en direct + clics clavier), graph (courbes animées),
facecam (montage auto de ta vidéo : coupe silences + zooms). Usage : python3 pipeline/formats.py fichier.json"""
import json, os, subprocess, sys, wave, random, datetime, csv, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = "/usr/share/fonts/opentype/inter/"
def F(sz, w="Bold"):
    p = FD + f"Inter-{w}.otf"
    return ImageFont.truetype(p if os.path.exists(p) else FD + "Inter-Bold.otf", sz)


def encode(frames_iter, n, audio_wav, out):
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", audio_wav, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                          "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    for fr in frames_iter: p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()


def wav(samples, path):
    s = np.clip(samples, -1, 1)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
        w.writeframes((s * 32767).astype(np.int16).tobytes())


def click(rng):
    n = int(44100 * 0.025)
    return rng.uniform(-1, 1, n) * np.exp(-np.linspace(0, 9, n)) * rng.uniform(0.15, 0.3)


# ---------- NOTES : écran d'appli notes tapé en direct ----------
def notes(s, out):
    rng = np.random.default_rng(1)
    title, lines = s["titre"], s["lignes"]
    ft, fb, fs = F(64, "ExtraBold"), F(48, "Medium"), F(34, "Medium")
    base = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(base)
    d.text((60, 70), datetime.datetime.now().strftime("%H:%M"), font=fs, fill=(0, 0, 0))
    d.text((60, 170), "< Notes", font=F(42, "Medium"), fill=(227, 160, 8))
    d.text((W - 130, 170), "OK", font=F(42, "SemiBold"), fill=(227, 160, 8))
    d.text((60, 260), datetime.date.today().strftime("%d/%m/%Y"), font=fs, fill=(150, 150, 150))
    full = [(title, ft)] + [(l, fb) for l in lines]
    seq = []  # états (ligne, nb_car)
    for li, (t, _) in enumerate(full):
        for c in range(1, len(t) + 1): seq.append((li, c))
        seq.append((li, len(t)))  # pause fin de ligne
    frames_per = 2  # ~15 car/s
    total = len(seq) * frames_per + FPS * 3
    audio = np.zeros(int(44100 * total / FPS) + 44100)
    def gen():
        for k in range(total):
            li, c = seq[min(k // frames_per, len(seq) - 1)]
            if k % frames_per == 0 and k // frames_per < len(seq) and c > 0:
                pos = int(44100 * k / FPS); cl = click(rng); audio[pos:pos + len(cl)] += cl
            im = base.copy(); dr = ImageDraw.Draw(im); y = 340
            for j in range(li + 1):
                t, f = full[j]; txt = t[:c] if j == li else t
                col = (0, 0, 0)
                if j == len(full) - 1 and j == li and c == len(t): col = (0, 150, 70)
                dr.text((60, y), txt, font=f, fill=col)
                if j == li and (k // 15) % 2 == 0:
                    x = 60 + f.getlength(txt); dr.rectangle([x + 4, y + 4, x + 8, y + f.size + 6], fill=(227, 160, 8))
                y += int(f.size * 1.55) + (20 if j == 0 else 0)
            yield np.asarray(im)
    frames = list(gen())  # l'audio est rempli pendant la génération
    a = out[:-4] + ".wav"; wav(audio, a); encode(frames, total, a, out); os.remove(a)
    return total / FPS


# ---------- GRAPH : courbes d'épargne animées ----------
def graph(s, out):
    m, yrs, ser = s["mensuel"], s["annees"], s["series"]
    cols = [(170, 170, 170), (0, 200, 120), (255, 214, 0), (80, 160, 255)]
    vals = []
    for se in ser:
        r = se["taux"] / 100 / 12; v, arr = 0, [0]
        for _ in range(yrs * 12): v = v * (1 + r) + m; arr.append(v)
        vals.append(arr)
    vmax = max(a[-1] for a in vals) * 1.08
    X0, X1, Y0, Y1 = 120, 960, 1450, 520
    dur = s.get("duree", 10); total = FPS * (dur + 3)
    bg = Image.new("RGB", (W, H), (12, 12, 14)); d = ImageDraw.Draw(bg)
    tf = F(66, "Black"); tw = d.multiline_textbbox((0, 0), s["titre"], font=tf)[2]
    d.multiline_text(((W - tw) / 2, 230), s["titre"], font=tf, fill=(255, 255, 255), align="center")
    for g in range(5):
        y = Y0 - (Y0 - Y1) * g / 4; d.line([(X0, y), (X1, y)], fill=(40, 40, 45), width=2)
        d.text((X0 - 10, y - 20), f"{int(vmax*g/4/1000)}k", font=F(30), fill=(120, 120, 120), anchor="ra")
    d.text((W / 2, 1830), s.get("mention", "Illustration, rendements non garantis"), font=F(30, "Medium"),
           fill=(110, 110, 110), anchor="ma")
    rng = np.random.default_rng(2); audio = np.zeros(int(44100 * total / FPS) + 44100)
    frames = []
    for k in range(total):
        p = min(1, k / (FPS * dur)); p = 1 - (1 - p) ** 2; n = max(1, int(p * yrs * 12))
        im = bg.copy(); dr = ImageDraw.Draw(im)
        dr.text((W / 2, Y0 + 40), f"Année {n // 12}", font=F(44, "ExtraBold"), fill=(255, 255, 255), anchor="ma")
        for i, a in enumerate(vals):
            pts = [(X0 + (X1 - X0) * j / (yrs * 12), Y0 - (Y0 - Y1) * a[j] / vmax) for j in range(0, n + 1, 2)]
            if len(pts) > 1: dr.line(pts, fill=cols[i], width=10, joint="curve")
            x, y = pts[-1]; dr.ellipse([x - 12, y - 12, x + 12, y + 12], fill=cols[i])
            lab = f"{ser[i]['nom']} : {int(a[n]):,} €".replace(",", " ")
            dr.text((W / 2, 1570 + i * 80), lab, font=F(46, "ExtraBold"), fill=cols[i], anchor="ma")
        if k % 6 == 0 and p < 1:
            pos = int(44100 * k / FPS); cl = click(rng) * 0.6; audio[pos:pos + len(cl)] += cl
        frames.append(np.asarray(im))
    a = out[:-4] + ".wav"; wav(audio, a); encode(frames, total, a, out); os.remove(a)
    return total / FPS


# ---------- FACECAM : ta vidéo -> coupe des silences + zooms alternés ----------
def facecam(s, out):
    src = os.path.join(ROOT, s["rush"])
    r = subprocess.run(["ffmpeg", "-i", src, "-af", "silencedetect=n=-32dB:d=0.35", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    st = [float(l.split("silence_start: ")[1]) for l in r.splitlines() if "silence_start" in l]
    en = [float(l.split("silence_end: ")[1].split()[0]) for l in r.splitlines() if "silence_end" in l]
    D = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                             capture_output=True, text=True).stdout)
    keep, t = [], 0.0
    for a, b in zip(st, en + [D]):
        if a - t > 0.2: keep.append((max(0, t - 0.05), a + 0.08))
        t = b
    if D - t > 0.2: keep.append((t, D))
    fc, parts = [], []
    for i, (a, b) in enumerate(keep):
        z = 1.0 if i % 2 == 0 else 1.15   # zoom une coupe sur deux
        fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,scale={int(W*z)}:{int(H*z)}:force_original_aspect_ratio=increase,"
                  f"crop={W}:{H}[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{i}]")
        parts.append(f"[v{i}][a{i}]")
    fc.append("".join(parts) + f"concat=n={len(keep)}:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", out], check=True)
    return sum(b - a for a, b in keep)


def main(src):
    s = json.load(open(src, encoding="utf-8"))
    out = os.path.join(ROOT, "out", f"{datetime.date.today()}_{s['id']}.mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    if s.get("format", "texte") == "texte":
        return subprocess.run([sys.executable, os.path.join(ROOT, "pipeline", "make_video.py"), src])
    dur = {"notes": notes, "graph": graph, "facecam": facecam}[s["format"]](s, out)
    open(out[:-4] + ".txt", "w", encoding="utf-8").write(s["legende"] + "\n\n" + " ".join("#" + h for h in s["hashtags"]) + "\n")
    with open(os.path.join(ROOT, "data", "videos.csv"), "a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow([s["id"], datetime.date.today(), s["sujet"], s["hook"], round(dur, 1)] + [""] * 6)
    shutil.move(src, os.path.join(ROOT, "scripts", "done", os.path.basename(src)))
    print(f"{out} | {dur:.1f}s | {s['format']}")


if __name__ == "__main__":
    for f in sys.argv[1:]: main(f)
