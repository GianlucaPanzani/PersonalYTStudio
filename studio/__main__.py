import argparse
import asyncio
import json
import socket
import sqlite3
import sys
from pathlib import Path

import uvicorn
from pydantic import ValidationError
from . import __version__
from .bootstrap import build_app
from .core import Settings, StudioError
from .diagnostics import inspect
from .library import Catalog


def serve(settings):
    # Riservare la porta prima di aprire il registro dei lavori.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        option = socket.SO_EXCLUSIVEADDRUSE if sys.platform == "win32" else socket.SO_REUSEADDR
        listener.setsockopt(socket.SOL_SOCKET, option, 1)
        try:
            listener.bind(("127.0.0.1", 8765))
            listener.listen(128)
        except OSError:
            print("Porta 8765 occupata o non disponibile. Chiudi l'altra istanza.", file=sys.stderr)
            return 2
        config = uvicorn.Config(build_app(settings), host="127.0.0.1", port=8765,
                                workers=1, proxy_headers=False, access_log=False,
                                lifespan="on", ws="none")
        server = uvicorn.Server(config)
        print("YT Studio su http://127.0.0.1:8765 · Ctrl+C per uscire", flush=True)
        if sys.platform == "win32":
            # Con Proactor i reset delle connessioni video di WebKit possono
            # lasciare trasporti aperti durante server.wait_closed().
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                runner.run(server.serve(sockets=[listener]))
        else:
            server.run(sockets=[listener])
        return 0 if server.started else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m studio", description="YT Studio locale")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("command", choices=["doctor", "serve"])
    parser.add_argument("--root", required=True, type=Path, help="Cartella YT esistente")
    parser.add_argument("--cache-base", type=Path)
    parser.add_argument("--whisper-model", type=Path)
    args = parser.parse_args(argv)
    options = {name: getattr(args,name) for name in ("cache_base","whisper_model") if getattr(args,name)}
    try:
        settings = Settings(yt_root=args.root, **options)
        if args.command == "doctor":
            print(json.dumps(inspect(settings, Catalog(settings)), ensure_ascii=False, indent=2))
            return 0
        return serve(settings)
    except KeyboardInterrupt:
        return 0
    except StudioError as exc:
        print(exc.message, file=sys.stderr)
    except (OSError, sqlite3.Error, ValidationError):
        print("Verifica configurazione e permessi della cache locale.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
