"""Rebuild the analytical snapshot using a clean PostgreSQL session."""

import argparse
from src import analysis, database, prepare, validate, acquire


def main():
    """Run offline by default. Remote replay must match each reviewed checksum."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--replay",
        action="store_true",
        help="Verify originals and re-extract the study",
    )
    parser.add_argument(
        "--reports", action="store_true", help="Build the workbook and publications"
    )
    args = parser.parse_args()
    if args.replay:
        # Refuse changed source bytes instead of mixing vintages.
        import hashlib
        import time

        acquire.RAW.mkdir(parents=True, exist_ok=True)
        for key, entry in acquire.register.items():
            if entry["status"] == "downloaded" or entry["status"].startswith(
                "wrong chart"
            ):
                continue
            target = acquire.RAW / entry["sha256"]
            if not target.exists():
                time.sleep(1)
                r = acquire.session.get(entry["url"], timeout=60)
                r.raise_for_status()
                if hashlib.sha256(r.content).hexdigest() != target.name:
                    raise ValueError(f"Source drift: {key}")
                target.write_bytes(r.content)
            elif hashlib.sha256(target.read_bytes()).hexdigest() != target.name:
                raise ValueError(f"Cached source drift: {key}")
        prepare.prepare()
    database.build()
    validate.validate()
    analysis.analyse()
    validate.verify_exports()
    if args.reports:
        from src import workbook, publication, release

        workbook.build()
        publication.build()
        release.update()


if __name__ == "__main__":
    main()
