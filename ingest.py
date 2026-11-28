"""Index local documents before running the API (local Qdrant uses a directory lock)."""
import argparse
from pathlib import Path
from rag import build_service, load_chunks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="PDF, TXT, MD or saved HTML")
    args = parser.parse_args()
    if len({p.name for p in args.files}) != len(args.files):
        parser.error("Use unique file basenames as source identifiers")
    service = build_service()
    try:
        for path in args.files:
            count = service.ingest(load_chunks(path))
            print(f"{path.name}: indexed {count} chunks")
    finally:
        service.close()


if __name__ == "__main__":
    main()
