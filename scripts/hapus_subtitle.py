#!/usr/bin/env python3
"""Hapus subtitle otomatis dari video milik sendiri / berizin.

Metode:
  soft   - subtitle track terpisah: dibuang tanpa re-encode (paling bersih)
  crop   - potong zona subtitle di bawah, latar blur mengisi ukuran asli
  blur   - blur zona subtitle saja
  delogo - interpolasi zona subtitle (ffmpeg delogo), terlihat seperti dihapus
  bar    - tutup zona dengan bar hitam (siap ditimpa subtitle baru)
  auto   - soft bila ada track; crop bila zona di bawah; selain itu delogo

Zona subtitle dideteksi otomatis dari kepadatan tepi teks di sepertiga
bawah frame, atau ditentukan manual dengan --zone y0:y1 (relatif 0-1).
"""
import argparse, json, os, subprocess, sys, tempfile

import numpy as np
from PIL import Image


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height", "-show_entries", "format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True).stdout
    data = json.loads(out)
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    return {
        "width": video["width"], "height": video["height"],
        "duration": float(data["format"].get("duration", 0)),
        "has_subtitle_track": any(s["codec_type"] == "subtitle" for s in data["streams"]),
        "has_audio": any(s["codec_type"] == "audio" for s in data["streams"]),
    }


def detect_zone(path, duration, search="bottom"):
    """Return (y0, y1) relatif zona subtitle dari sampel frame."""
    with tempfile.TemporaryDirectory() as tmp:
        step = max(duration / 8, 1)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", path,
             "-vf", f"fps=1/{step:.2f},scale=270:-2", f"{tmp}/f%03d.png"],
            check=True)
        frames = sorted(os.listdir(tmp))
        if not frames:
            return 0.82, 0.94, "fallback (tidak ada frame sampel)"
        energies = []
        for name in frames:
            img = np.asarray(Image.open(f"{tmp}/{name}").convert("L"), dtype=np.float32)
            edge = np.abs(np.diff(img, axis=1)).mean(axis=1)
            energies.append(edge)
        energy = np.median(np.stack(energies), axis=0)
        h = len(energy)
        start = int(h * (0.55 if search == "bottom" else 0.03))
        band = energy[start:]
        if band.max() < 2.0:
            return 0.82, 0.94, "fallback (sinyal teks lemah)"
        thresh = band.max() * 0.35
        rows = np.where(band > thresh)[0]
        # Ambil gugus baris terpadat di sekitar puncak energi
        peak = int(np.argmax(band))
        y0 = peak
        while y0 > 0 and band[y0 - 1] > thresh:
            y0 -= 1
        y1 = peak
        while y1 < len(band) - 1 and band[y1 + 1] > thresh:
            y1 += 1
        pad = int(h * 0.015)
        # Pad ekstra ke atas: subtitle dua baris baris pertamanya lebih tinggi
        ry0 = max((start + y0 - pad) / h - 0.025, 0.5 if search == "bottom" else 0.02)
        ry1 = min((start + y1 + pad) / h, 0.99)
        if ry1 - ry0 < 0.03:
            ry1 = min(ry0 + 0.08, 0.99)
        return round(ry0, 3), round(ry1, 3), "deteksi otomatis"


def build_filter(method, w, h, y0, y1):
    zy = int(h * y0)
    zh = max(int(h * (y1 - y0)), 8)
    zx = int(w * 0.04)
    zw = int(w * 0.92)
    if method == "crop":
        # Potong zona bawah lalu zoom mengisi frame (tanpa band hitam)
        return f"crop={w}:{zy}:0:0,scale=-2:{h}:flags=lanczos,crop={w}:{h}"
    if method == "blur":
        return (f"split=2[base][zone];"
                f"[zone]crop={zw}:{zh}:{zx}:{zy},gblur=sigma=40[zone2];"
                f"[base][zone2]overlay={zx}:{zy}")
    if method == "delogo":
        return f"delogo=x={zx}:y={zy}:w={zw}:h={zh}"
    if method == "bar":
        return f"drawbox=x=0:y={zy}:w={w}:h={zh}:color=black@1.0:t=fill"
    raise ValueError(method)


def main():
    ap = argparse.ArgumentParser(description="Hapus subtitle otomatis dari video")
    ap.add_argument("input")
    ap.add_argument("output", nargs="?", help="file keluaran (wajib kecuali --preview/--detect)")
    ap.add_argument("--method", default="auto",
                    choices=["auto", "soft", "crop", "blur", "delogo", "bar"])
    ap.add_argument("--zone", help="zona manual y0:y1 relatif, contoh 0.82:0.94")
    ap.add_argument("--detect", action="store_true", help="hanya deteksi zona, jangan render")
    ap.add_argument("--preview", help="tulis gambar sebelum/sesudah ke path ini, jangan render penuh")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--search", default="bottom", choices=["bottom", "full"],
                    help="area deteksi zona: bawah saja atau seluruh frame")
    ap.add_argument("--batch", action="store_true",
                    help="input adalah folder video, output adalah folder hasil")
    args = ap.parse_args()

    if args.batch:
        os.makedirs(args.output, exist_ok=True)
        exts = (".mp4", ".mov", ".mkv", ".webm", ".avi")
        files = [f for f in sorted(os.listdir(args.input)) if f.lower().endswith(exts)]
        print(f"batch: {len(files)} video")
        for name in files:
            out = os.path.join(args.output, os.path.splitext(name)[0] + "-bersih.mp4")
            cmd = [sys.executable, os.path.abspath(__file__),
                   os.path.join(args.input, name), out,
                   "--method", args.method, "--search", args.search]
            if args.zone:
                cmd += ["--zone", args.zone]
            print(f"--- {name}")
            r = subprocess.run(cmd)
            if r.returncode != 0:
                print(f"GAGAL: {name}")
        return
    info = probe(args.input)
    w, h = info["width"], info["height"]
    print(f"video {w}x{h} durasi {info['duration']:.1f}s "
          f"track_subtitle={'ada' if info['has_subtitle_track'] else 'tidak'}")

    if args.zone:
        y0, y1 = (float(v) for v in args.zone.split(":"))
        source = "manual"
    else:
        y0, y1, source = detect_zone(args.input, info["duration"], args.search)
    print(f"zona subtitle y={y0:.3f}-{y1:.3f} ({source})")
    if args.detect:
        return

    method = args.method
    if method == "auto":
        if info["has_subtitle_track"]:
            method = "soft"
        elif y0 >= 0.78:
            method = "crop"
        else:
            method = "delogo"
    print(f"metode: {method}")

    if args.preview:
        # Pilih waktu contoh dengan teks terkuat di zona subtitle
        t, best = max(info["duration"] / 2, 0.5), -1
        with tempfile.TemporaryDirectory() as scan:
            for frac in (0.08, 0.2, 0.35, 0.5, 0.7, 0.85):
                cand = max(info["duration"] * frac, 0.5)
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(cand),
                                "-i", args.input, "-vf", "scale=270:-2",
                                "-frames:v", "1", f"{scan}/c.jpg"], check=True)
                img = np.asarray(Image.open(f"{scan}/c.jpg").convert("L"), dtype=np.float32)
                rows = img[int(img.shape[0] * y0):int(img.shape[0] * y1)]
                score = float(np.abs(np.diff(rows, axis=1)).mean()) if rows.size else 0
                if score > best:
                    t, best = cand, score
        print(f"preview di detik {t:.1f}")
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", args.input,
                            "-frames:v", "1", f"{tmp}/before.jpg"], check=True)
            vf = build_filter(method, w, h, y0, y1) if method != "soft" else "null"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", args.input,
                            "-vf", vf, "-frames:v", "1", f"{tmp}/after.jpg"], check=True)
            before = Image.open(f"{tmp}/before.jpg").resize((540, int(540 * h / w)))
            after = Image.open(f"{tmp}/after.jpg").resize((540, int(540 * h / w)))
            sheet = Image.new("RGB", (1080, before.height), (0, 0, 0))
            sheet.paste(before, (0, 0)); sheet.paste(after, (540, 0))
            sheet.save(args.preview, quality=90)
        print(f"preview sebelum/sesudah: {args.preview}")
        return

    if not args.output:
        ap.error("output wajib diisi untuk render")
    if method == "soft":
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", args.input,
               "-map", "0:v", "-map", "0:a?", "-c", "copy", args.output]
    else:
        # Audio disalin apa adanya. Encoder AAC bawaan ffmpeg di VM ini hang,
        # jadi jangan re-encode audio ke AAC di sini.
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", args.input,
               "-vf", build_filter(method, w, h, y0, y1),
               "-map", "0:v", "-map", "0:a?",
               "-c:v", "libx264", "-preset", "ultrafast", "-crf", str(args.crf),
               "-c:a", "copy", args.output]
    subprocess.run(cmd, check=True)
    print(f"selesai: {args.output}")


if __name__ == "__main__":
    main()
