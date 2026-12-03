from __future__ import annotations

import argparse
import logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-customs-stats")
    parser.add_argument("--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog")
    fetch = sub.add_parser("fetch")
    fetch.add_argument("--force", action="store_true")
    sub.add_parser("build")
    sub.add_parser("translate")
    sub.add_parser("docs")
    sub.add_parser("snapshot")
    decompress = sub.add_parser("decompress")
    decompress.add_argument("--force", action="store_true")
    sub.add_parser("verify")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "catalog":
        from .catalog import crawl
        crawl()
    elif args.command == "fetch":
        from .fetch import download
        download(force=args.force)
    elif args.command == "build":
        from .build import build
        build()
    elif args.command == "translate":
        from .translations_store import refresh_database_translations
        refresh_database_translations()
    elif args.command == "docs":
        from .docs import generate
        generate()
    elif args.command == "snapshot":
        from .snapshot import create_snapshot
        create_snapshot()
    elif args.command == "decompress":
        from .snapshot import decompress_database
        decompress_database(force=args.force)
    elif args.command == "verify":
        from .verify import verify
        verify()
