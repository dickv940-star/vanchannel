# Karyawan AI Pengelola YouTube

Agent AI dengan satu tugas: mengelola channel YouTube-mu untuk menaikkan viewers dan subscriber. Kamu memberi perintah, dia bekerja.

**Yang bisa dia lakukan**
- Baca statistik channel, daftar video, dan analitik (views, watch time, retensi, subscriber, sumber traffic)
- Riset kata kunci dari pencarian YouTube
- Susun rencana konten, judul, deskripsi, tag, dan naskah
- Baca komentar dan usul balasan
- Ubah judul/deskripsi/tag dan balas komentar, **hanya setelah kamu setujui (y/n)**
- Ingat pelajaran antar sesi (`memory/notes.md`)

**Belum bisa:** mengunggah video, membuat thumbnail (dia hanya menyarankan konsepnya).

## 1. Pasang
```bash
pip install -r requirements.txt
cp .env.example .env      # lalu isi GEMINI_API_KEY (gratis: aistudio.google.com/apikey)
```

## 2. Siapkan akses YouTube (sekali saja)
1. Buka [Google Cloud Console](https://console.cloud.google.com), buat project baru.
2. Aktifkan **YouTube Data API v3** dan **YouTube Analytics API**.
3. OAuth consent screen: pilih External, tambahkan emailmu sebagai test user.
4. Credentials > Create Credentials > **OAuth client ID** > tipe **Desktop app** > download JSON.
5. Simpan sebagai `client_secret.json` di folder ini.

## 3. Jalankan
```bash
python main.py                                   # mode obrolan
python main.py --task "Analisis 28 hari terakhir dan beri 3 prioritas"
python main.py --read-only --task "..."          # tanpa aksi ubah channel
```
Run pertama membuka browser untuk login Google, lalu membuat `token.json`.

**Contoh perintah**
- "Video mana yang paling layak diperbaiki judulnya? Usulkan 3 alternatif tiap video."
- "Buat rencana konten 30 hari dan simpan ke file."
- "Cari kata kunci untuk topik [topik] dan buat 10 ide video."
- "Lihat komentar video X dan usulkan balasan."

## 4. Laporan mingguan otomatis (GitHub Actions)
Workflow `.github/workflows/weekly-report.yml` jalan tiap Senin 08:00 WIB (mode read-only) dan menyimpan laporan sebagai artifact.

1. Buat repo **private**, push semua file ini.
2. Settings > Secrets and variables > Actions, tambahkan:
   - `GEMINI_API_KEY`
   - `GOOGLE_TOKEN_JSON` = isi file `token.json` (setelah login sekali di laptop)
3. Tab Actions > "Laporan mingguan YouTube" > Run workflow untuk uji.

Catatan: jika OAuth consent screen masih berstatus *Testing*, token Google kedaluwarsa tiap 7 hari. Ubah ke *In production* (pemakaian pribadi, peringatan "unverified" boleh diabaikan) agar token tahan lama.

## Keamanan
- Jangan commit `.env`, `client_secret.json`, `token.json` (sudah ada di `.gitignore`).
- Gunakan repo private.
- Aksi yang mengubah channel selalu minta persetujuan; di GitHub Actions semua aksi ubah dinonaktifkan.

## Struktur
```
main.py                  # pintu masuk (obrolan / --task)
youtube_agent/agent.py   # otak: LLM + loop tool + persetujuan
youtube_agent/tools.py   # kemampuan: YouTube API, riset kata kunci, simpan file/catatan
youtube_agent/auth.py    # login Google
```
Ganti provider AI lewat `.env` (mis. `FALLBACK_*` untuk cadangan otomatis). Tambah kemampuan baru dengan membuat fungsi di `tools.py` lalu mendaftarkannya di `TOOL_SCHEMAS` dan `HANDLERS`.
