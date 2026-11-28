"""Run the server: `uv run python -m codex_hack`, then open http://localhost:8000."""

import logging
import os

import uvicorn
from dotenv import load_dotenv

from codex_hack.server import create_app


def main() -> None:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s", datefmt="%H:%M:%S")
    port = int(os.getenv("PORT") or "8000")
    print(f"Bangkok emergency line: http://localhost:{port}", flush=True)
    uvicorn.run(create_app(), host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
