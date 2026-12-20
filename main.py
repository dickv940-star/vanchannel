import argparse
import json
import sys

from dotenv import load_dotenv

load_dotenv()

from youtube_agent.agent import YouTubeAgent  # noqa: E402


def format_audit(audit):
    lines = ["", "---", "**Aksi yang dijalankan di channel:**"]
    for item in audit:
        lines.append(f"- `{item['aksi']}`: {json.dumps(item['detail'], ensure_ascii=False)}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Karyawan AI pengelola channel YouTube")
    parser.add_argument("--task", help="Satu perintah, lalu selesai")
    parser.add_argument("--task-file", help="Baca perintah dari file (dipakai GitHub Actions)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--read-only", action="store_true", help="Tanpa aksi ubah channel; hanya usulan")
    mode.add_argument("--auto-approve", action="store_true", help="Bos sudah setuju; aksi ubah channel jalan tanpa tanya")
    args = parser.parse_args()

    mode_name = "read-only" if args.read_only else "auto-approve" if args.auto_approve else "ask"
    agent = YouTubeAgent(mode=mode_name)

    task = args.task
    if args.task_file:
        with open(args.task_file, encoding="utf-8", errors="replace") as f:
            task = f.read()

    if task:
        print(agent.run(task))
        if agent.audit:
            print(format_audit(agent.audit))
        return

    if not sys.stdin.isatty():
        sys.exit("Tidak ada perintah. Pakai --task atau --task-file.")

    print("Karyawan YouTube siap. Beri perintah (ketik 'keluar' untuk berhenti).")
    while True:
        try:
            text = input("\nBos > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"keluar", "exit", "quit"}:
            break
        if text:
            print("\nAgent >", agent.run(text))


if __name__ == "__main__":
    main()
