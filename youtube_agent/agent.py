"""Otak agent: LLM + tools. Default pakai Gemini (gratis) lewat API kompatibel OpenAI."""
import json
import os
from datetime import date

from openai import OpenAI

from . import tools

MAX_STEPS = 12

SYSTEM_PROMPT = """Kamu adalah karyawan pengelola channel YouTube milik bos. Satu tugasmu: menumbuhkan viewers dan subscriber.

Cara kerja:
- Cek data dulu lewat tools sebelum menyimpulkan atau menyarankan. Jangan mengarang angka.
- Jawab dalam bahasa Indonesia: singkat, padat, langsung ke tindakan. Beri prioritas (paling berdampak dulu).
- Rencana, naskah, atau laporan panjang disimpan dengan save_file, di chat cukup ringkasannya.
- Pelajaran penting (apa yang berhasil/gagal, keputusan bos) dicatat dengan save_note.
- Mengubah channel (judul, deskripsi, tag, balasan komentar) hanya lewat tool dan harus disetujui bos. Jika ditolak atau mode read-only, tulis usulannya di laporan.
- Patuhi kebijakan YouTube: tanpa beli subscriber/views, tanpa spam komentar, tanpa judul/thumbnail menipu.
- Jika tool gagal, jelaskan penyebab dan langkah perbaikannya dalam 1-2 kalimat.
- Kamu belum bisa mengunggah video; siapkan judul, deskripsi, tag, dan naskah agar bos tinggal unggah.
"""


def _build_providers():
    providers = []
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        providers.append(
            {
                "name": "gemini",
                "client": OpenAI(api_key=gemini_key, base_url="https://generativelanguage.googleapis.com/v1beta/openai/"),
                "model": os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
            }
        )
    fallback_key = os.getenv("FALLBACK_API_KEY")
    if fallback_key:
        providers.append(
            {
                "name": "fallback",
                "client": OpenAI(api_key=fallback_key, base_url=os.environ["FALLBACK_BASE_URL"]),
                "model": os.environ["FALLBACK_MODEL"],
            }
        )
    if not providers:
        raise SystemExit("Isi GEMINI_API_KEY di file .env (lihat .env.example).")
    return providers


class YouTubeAgent:
    def __init__(self, read_only=False):
        self.read_only = read_only
        self.providers = _build_providers()
        notes = tools.load_notes()
        system = f"{SYSTEM_PROMPT}\nTanggal hari ini: {date.today()}."
        if notes:
            system += f"\n\nCatatan dari sesi sebelumnya:\n{notes}"
        self.messages = [{"role": "system", "content": system}]

    def _chat(self):
        last_error = None
        for p in self.providers:  # coba provider berikutnya jika gagal (mis. kuota habis)
            try:
                resp = p["client"].chat.completions.create(
                    model=p["model"], messages=self.messages, tools=tools.TOOL_SCHEMAS, tool_choice="auto"
                )
                return resp.choices[0].message
            except Exception as e:  # noqa: BLE001
                last_error = e
                print(f"[{p['name']}] gagal: {e}")
        raise RuntimeError(f"Semua provider AI gagal: {last_error}")

    def _approve(self, name, args):
        if self.read_only:
            return False
        print(f"\n>>> Agent minta izin: {name}")
        print(json.dumps(args, ensure_ascii=False, indent=2))
        return input("Setujui? (y/n): ").strip().lower() in {"y", "ya", "yes"}

    def _execute(self, name, raw_args):
        try:
            args = json.loads(raw_args or "{}")
        except json.JSONDecodeError:
            return json.dumps({"error": "Argumen bukan JSON valid"})
        handler = tools.HANDLERS.get(name)
        if handler is None:
            return json.dumps({"error": f"Tool {name} tidak ada"})
        if name in tools.WRITE_TOOLS and not self._approve(name, args):
            return json.dumps({"status": "ditolak", "catatan": "Tidak disetujui atau mode read-only. Masukkan sebagai usulan."})
        try:
            return json.dumps(handler(**args), ensure_ascii=False, default=str)
        except Exception as e:  # noqa: BLE001
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    def run(self, user_text):
        self.messages.append({"role": "user", "content": user_text})
        for _ in range(MAX_STEPS):
            msg = self._chat()
            # model_dump menjaga field tambahan (mis. thought signature Gemini)
            self.messages.append(msg.model_dump(exclude_none=True))
            if not msg.tool_calls:
                return msg.content or ""
            for call in msg.tool_calls:
                result = self._execute(call.function.name, call.function.arguments)
                self.messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        return "Batas langkah tercapai. Pecah perintahnya jadi lebih kecil."
