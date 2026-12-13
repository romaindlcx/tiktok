#!/usr/bin/env python3
"""Script JSON -> vidéo TikTok 1080x1920 (texte animé mot par mot, voix IA si dispo, barre de progression).
Usage : python3 pipeline/make_video.py scripts/queue/xxx.json
JSON : {"id","sujet","hook","legende","hashtags":[...],"voix":"fr-FR-HenriNeural",
        "scenes":[{"texte":"...","accent":["mot"],"voix":"texte lu (optionnel)"}]}
"""
import json, os, subprocess, sys, tempfile, shutil, csv, datetime
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = next((f for f in ["/usr/share/fonts/opentype/inter/Inter-Black.otf",
                         "C:/Windows/Fonts/ariblk.ttf", "/Library/Fonts/Arial Black.ttf"] if os.path.exists(f)), None)
BG1, BG2 = (10, 14, 12), (16, 40, 28)          # dégradé vert argent sombre
TXT, ACC = (255, 255, 255), (255, 214, 0)       # blanc / jaune accent
SAFE_TOP, SAFE_BOT, SAFE_X = 300, 1500, 150      # zones sûres UI TikTok


def font(sz):
    return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default(sz)


def bg():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(BG1[i] + (BG2[i] - BG1[i]) * t) for i in range(3)))
    return im


BG = None


def layout(words, f, maxw):
    lines, cur = [], []
    for i, w in enumerate(words):
        test = " ".join(x for _, x in cur + [(i, w)])
        if cur and f.getlength(test) > maxw:
            lines.append(cur); cur = []
        cur.append((i, w))
    if cur: lines.append(cur)
    return lines


def frame(words, shown, accents, size=110):
    im = BG.copy(); d = ImageDraw.Draw(im)
    f = font(size)
    lines = layout(words, f, W - 2 * SAFE_X)
    while len(lines) * size * 1.25 > SAFE_BOT - SAFE_TOP and size > 50:
        size -= 8; f = font(size); lines = layout(words, f, W - 2 * SAFE_X)
    lh = int(size * 1.25)
    y = (SAFE_TOP + SAFE_BOT) // 2 - len(lines) * lh // 2
    for ln in lines:
        lw = f.getlength(" ".join(w for _, w in ln)); x = (W - lw) / 2
        for i, w in ln:
            if i < shown:
                c = ACC if w.strip(".,!?:;…").lower() in accents else TXT
                d.text((x, y), w, font=f, fill=c, stroke_width=6, stroke_fill=(0, 0, 0))
            x += f.getlength(w + " ")
        y += lh
    return im


def tts(text, voice, out):
    try:
        cmd = ["edge-tts", "--voice", voice, "--rate", "+12%", "--text", text, "--write-media", out]
        px = os.environ.get("HTTPS_PROXY")
        if px: cmd[1:1] = ["--proxy", px]
        subprocess.run(cmd, check=True, capture_output=True, timeout=60)
        return os.path.getsize(out) > 0
    except Exception:
        return False


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def main(src):
    global BG
    BG = bg()
    s = json.load(open(src, encoding="utf-8"))
    tmp = tempfile.mkdtemp()
    voice_ok, concat, audios, total = True, [], [], 0.0
    for k, sc in enumerate(s["scenes"]):
        words = sc["texte"].split()
        acc = {a.lower() for a in sc.get("accent", [])}
        a = os.path.join(tmp, f"a{k}.mp3")
        if voice_ok and tts(sc.get("voix", sc["texte"]), s.get("voix", "fr-FR-HenriNeural"), a):
            d = dur(a) + 0.15; audios.append(a)
        else:
            voice_ok = False; d = max(1.3, len(words) * 0.36)
        step = min(0.22, d * 0.6 / len(words))           # révélation mot par mot sur 60 % max
        for i in range(1, len(words) + 1):
            p = os.path.join(tmp, f"f{k}_{i}.png"); frame(words, i, acc).save(p)
            concat.append((p, step if i < len(words) else d - step * (len(words) - 1)))
        total += d
    lst = os.path.join(tmp, "l.txt")
    with open(lst, "w") as fh:
        for p, t in concat: fh.write(f"file '{p}'\nduration {t:.3f}\n")
        fh.write(f"file '{concat[-1][0]}'\n")
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    out = os.path.join(ROOT, "out", f"{datetime.date.today()}_{s['id']}.mp4")
    if voice_ok and audios:
        al = os.path.join(tmp, "a.txt")
        open(al, "w").write("".join(f"file '{a}'\n" for a in audios))
        ain = ["-f", "concat", "-safe", "0", "-i", al]
    else:
        ain = ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
    vf = (f"fps=30,scale=1188:2112,crop={W}:{H}:'(iw-{W})/2+20*sin(t*2)':'(ih-{H})/2',"   # léger mouvement
          f"drawbox=x=0:y=ih-14:w='iw*t/{total:.2f}':h=14:color=0xFFD600:t=fill")   # barre progression
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, *ain,
                    "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-t", f"{total:.2f}", out], check=True)
    cap = out[:-4] + ".txt"
    open(cap, "w", encoding="utf-8").write(s["legende"] + "\n\n" + " ".join("#" + h for h in s["hashtags"]) + "\n")
    log = os.path.join(ROOT, "data", "videos.csv")
    with open(log, "a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow([s["id"], datetime.date.today(), s["sujet"], s["hook"], round(total, 1), "", "", "", "", "", ""])
    shutil.rmtree(tmp)
    dst = os.path.join(ROOT, "scripts", "done", os.path.basename(src))
    if os.path.abspath(src) != dst: shutil.move(src, dst)
    print(f"{out} | {total:.1f}s | voix={'oui' if voice_ok else 'non (ajouter un son TikTok)'}")


if __name__ == "__main__":
    for f in sys.argv[1:]: main(f)
