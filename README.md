# Hapus Subtitle Otomatis

Skill untuk menghapus subtitle dari video **milik sendiri atau yang kamu punya
izin tertulis** untuk mengedit dan memakai ulang. Jangan pakai untuk
menghapus subtitle video kreator lain lalu mengunggahnya ulang.

## Cara kerja

1. Deteksi otomatis zona subtitle dari kepadatan tepi teks di bagian bawah frame.
2. Preview sebelum/sesudah untuk memastikan zona dan metode tepat.
3. Render dengan metode terpilih:
   - `soft` — buang track subtitle terpisah tanpa re-encode (paling bersih)
   - `crop` — potong zona bawah, latar blur menjaga ukuran frame
   - `delogo` — interpolasi zona teks (terlihat seperti dihapus)
   - `blur` — blur zona teks saja
   - `bar` — tutup dengan bar hitam, siap ditimpa subtitle baru
   - `auto` — pilih otomatis: soft, lalu crop, lalu delogo

Subtitle yang tertanam permanen di gambar tidak bisa dihapus sempurna karena
piksel di balik teks sudah hilang. Hasil terbaik adalah zona bersih tanpa
sisa teks terbaca.

## Pemakaian

```bash
python3 scripts/hapus_subtitle.py video.mp4 --detect
python3 scripts/hapus_subtitle.py video.mp4 --preview preview.jpg
python3 scripts/hapus_subtitle.py video.mp4 hasil.mp4 --method auto
python3 scripts/hapus_subtitle.py video.mp4 hasil.mp4 --method delogo --zone 0.82:0.94
```

Kebutuhan: Python 3, numpy, Pillow, ffmpeg di PATH.

Deteksi bisa mencari di seluruh frame dengan `--search full` (subtitle di
atas/tengah), dan satu folder video bisa diproses sekaligus dengan `--batch`:

```bash
python3 scripts/hapus_subtitle.py folder-video folder-hasil --batch --method auto
```
