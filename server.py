import os
from pathlib import Path
import sys

from app import create_server


def load_env(path):
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


def main():
    load_env(Path(__file__).resolve().parent / ".env")
    if not os.environ.get("FINNHUB_KEY"):
        print(
            "Missing FINNHUB_KEY. Copy .env.example to .env and add your key.",
            file=sys.stderr,
        )
        sys.exit(1)

    port = int(os.environ.get("PORT") or "3000")
    server = create_server(port=port)
    print(f"Running on http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
