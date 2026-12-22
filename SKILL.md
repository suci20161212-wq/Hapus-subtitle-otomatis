# Hapus Subtitle Otomatis

## Cek hak dan jenis subtitle

- Pakai skill ini hanya untuk video milik pengguna sendiri atau video yang pengguna punya izin tertulis untuk mengedit dan memakai ulang.
- Tolak menghapus atau memblur subtitle dari video kreator lain untuk diunggah ulang, karena footage-nya tetap milik kreator itu dan berisiko kena pembatasan konten tidak original di Facebook.
- Tawarkan membuat versi original dari idenya saja bila pengguna mengirim video orang lain, seperti yang sudah disepakati untuk referensi RedNote.
- Periksa dulu apakah subtitle berupa track terpisah atau tertanam permanen di gambar, karena track terpisah bisa dibuang bersih tanpa re-encode sedangkan subtitle tertanam hanya bisa dipotong, diblur, diinterpolasi, atau ditutup bar.
- Jelaskan sejak awal bahwa subtitle tertanam tidak bisa dihapus sempurna karena piksel di balik teks sudah hilang, jadi hasil terbaik adalah zona yang bersih tanpa bekas teks terbaca.

## Deteksi zona dan buat preview

- Jalankan deteksi zona dulu dengan `python3 ~/workspace/custom-skills/hapus-subtitle-otomatis/scripts/hapus_subtitle.py <video> --detect` dan baca zona y yang terdeteksi.
- Buat preview sebelum dan sesudah dengan flag `--preview <gambar.jpg>` bila pengguna mau cek dulu, lalu buka gambarnya sendiri dengan `muse.read`.
- Periksa preview untuk memastikan zona menutup semua baris subtitle, subjek utama tidak ikut terpotong, dan tidak ada sisa teks terbaca di tepi zona.
- Perbaiki zona secara manual dengan `--zone y0:y1` dalam nilai relatif bila deteksi meleset, contoh `--zone 0.82:0.94` untuk subtitle dua baris di bawah.
- Pakai `--search full` bila subtitle berada di atas atau tengah frame, karena deteksi bawaan hanya mencari di bagian bawah.
- Render langsung tanpa preview bila pengguna bilang gas, dan pakai `--batch` dengan input folder dan output folder untuk memproses banyak video sekaligus.

## Pilih metode

- Pakai metode `soft` bila ada track subtitle terpisah, karena hasilnya identik dengan aslinya tanpa kehilangan kualitas.
- Pakai metode `crop` bila zona subtitle berada di bawah dan subjek utama tidak masuk zona itu, karena potongan bersih dan latar blur menjaga ukuran frame asli.
- Pakai metode `delogo` bila zona berada di tengah frame dan latar di balik teks sederhana, karena interpolasi terlihat seperti teks benar-benar dihapus.
- Pakai metode `blur` bila pengguna memang minta blur atau latar di balik teks ramai, karena delogo di latar ramai meninggalkan smear yang mengganggu.
- Pakai metode `bar` bila pengguna akan menimpa subtitle baru di tempat yang sama, karena bar hitam memberi alas teks yang rapi.
- Biarkan metode `auto` memilih bila pengguna tidak menentukan, dengan urutan soft lalu crop lalu delogo.

## Render dan verifikasi

- Render dengan `python3 ~/workspace/custom-skills/hapus-subtitle-otomatis/scripts/hapus_subtitle.py <video> <keluaran.mp4> --method <metode>` dan salin audio apa adanya tanpa re-encode ke AAC, karena encoder AAC bawaan ffmpeg di mesin ini hang.
- Potong video panjang menjadi segmen pendek dan render per segmen bila durasi di atas sekitar 60 detik, karena render panjang bisa mati kena restart dan segmen yang selesai bisa dilewati saat mengulang.
- Ekstrak frame di awal, tengah, dan akhir hasil render lalu buka sendiri untuk memastikan tidak ada sisa subtitle, subjek utuh, dan tidak ada bar hitam tak sengaja.
- Periksa durasi dan resolusi keluaran dengan ffprobe dan pastikan sama dengan masukan kecuali pengguna minta diubah.
- Kirim file hasil beserta cover bersih bila video akan diposting, dan ingatkan checklist label AI bila visualnya buatan AI.
