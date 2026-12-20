import argparse

from dotenv import load_dotenv

load_dotenv()

from youtube_agent.agent import YouTubeAgent  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Karyawan AI pengelola channel YouTube")
    parser.add_argument("--task", help="Satu perintah, lalu selesai")
    parser.add_argument("--read-only", action="store_true", help="Tanpa aksi ubah channel (untuk GitHub Actions)")
    args = parser.parse_args()

    agent = YouTubeAgent(read_only=args.read_only)

    if args.task:
        print(agent.run(args.task))
        return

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
