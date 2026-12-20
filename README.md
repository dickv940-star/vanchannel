# Karyawan AI Pengelola YouTube

Agent AI dengan satu tugas: mengelola channel YouTube-mu untuk menaikkan viewers dan subscriber. Dia bekerja **langsung di GitHub**: kamu beri perintah lewat Issue, dia membalas di komentar dan menyimpan hasilnya ke repo.

## Cara memberi perintah
1. Buka tab **Issues > New issue**, tulis perintah. Contoh:
   - "Analisis 28 hari terakhir dan beri 3 prioritas."
   - "Video mana yang paling layak diperbaiki judulnya? Usulkan 3 alternatif tiap video."
   - "Buat rencana konten 30 hari."
   - "Cari kata kunci untuk topik [topik] dan buat 10 ide video."
2. Tunggu 1-3 menit. Agent membalas di komentar. Rencana/naskah panjang disimpan di folder `output/`, pelajaran penting di `memory/notes.md` (agent membacanya di tugas berikutnya).
3. Kalau agent mengusulkan perubahan di channel (judul, deskripsi, tag, balasan komentar), balas komentar **`/setuju`**. Dia menjalankan hanya yang sudah diusulkan, lalu melaporkan aksinya.
4. Mau lanjut atau revisi? Tulis komentar baru di issue yang sama.

Setiap Senin 08:00 WIB agent juga membuat issue "Laporan YouTube" otomatis. Bisa dijalankan manual lewat Actions > Karyawan YouTube > Run workflow.

**Belum bisa:** mengunggah video dan membuat thumbnail (dia hanya menyarankan konsepnya).

## Pengaturan awal (sekali saja)
**1. Secrets.** Settings > Secrets and variables > Actions > New repository secret:
- `GEMINI_API_KEY`: gratis dari aistudio.google.com/apikey
- `GOOGLE_TOKEN_JSON`: isi file `token.json` (dibuat di langkah 3)

**2. Akses YouTube di Google Cloud.**
1. Buka [Google Cloud Console](https://console.cloud.google.com), buat project baru.
2. Aktifkan **YouTube Data API v3** dan **YouTube Analytics API**.
3. OAuth consent screen: pilih External, tambahkan emailmu sebagai test user, lalu ubah status ke **In production** (pemakaian pribadi; peringatan "unverified" boleh diabaikan). Jika tetap *Testing*, token kedaluwarsa tiap 7 hari.
4. Credentials > Create Credentials > **OAuth client ID** > **Desktop app** > download JSON, simpan sebagai `client_secret.json`.

**3. Login Google sekali.** Ini satu-satunya langkah di luar GitHub, karena login butuh browser:
```bash
pip install -r requirements.txt
python main.py --read-only --task "Tampilkan statistik channel"
```
Browser terbuka untuk login, lalu `token.json` terbuat. Salin isinya ke secret `GOOGLE_TOKEN_JSON`. Jangan commit file itu (sudah di `.gitignore`).

**4. Tes.** Buat issue dengan isi "Tampilkan statistik channel dan 3 video terbaru". Kalau ada error, agent menuliskannya di komentar.

## Keamanan
- Hanya **pemilik repo** yang bisa memerintah lewat Issue/komentar; orang lain diabaikan. Tetap gunakan repo **private**, karena hasil kerja disimpan di repo.
- Aksi ubah channel hanya jalan setelah `/setuju`, maksimal 10 aksi per run, dan semuanya dilaporkan.
- Isi komentar penonton diperlakukan sebagai data, bukan perintah.
- Jangan commit `.env`, `client_secret.json`, `token.json`.

## Jalan di laptop (opsional)
```bash
cp .env.example .env              # isi GEMINI_API_KEY
python main.py                    # mode obrolan, tiap aksi ubah channel ditanya y/n
python main.py --task "..."       # satu perintah
python main.py --read-only --task "..."
```

## Struktur
```
.github/workflows/agent.yml   # Issue/komentar/jadwal -> agent -> balasan + commit hasil
main.py                       # pintu masuk (obrolan, --task, --task-file)
youtube_agent/agent.py        # otak: LLM + loop tool + mode persetujuan
youtube_agent/tools.py        # kemampuan: YouTube API, riset kata kunci, simpan file/catatan
youtube_agent/auth.py         # login Google
```
Ganti provider AI lewat Variables/Secrets: `GEMINI_MODEL`, dan `FALLBACK_API_KEY` + `FALLBACK_BASE_URL` + `FALLBACK_MODEL` untuk cadangan otomatis. Tambah kemampuan baru dengan membuat fungsi di `tools.py` lalu mendaftarkannya di `TOOL_SCHEMAS` dan `HANDLERS`.
