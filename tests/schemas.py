"""Validate report JSON against a checked-out Microsoft json-schemas tree."""

import json, sys
from pathlib import Path
from referencing import Registry, Resource
from jsonschema import Draft7Validator


def validate(root):
    """Resolve embedded cross-schema links locally, with no hidden network access."""
    base = "https://developer.microsoft.com/json-schemas/"

    def retrieve(uri):
        """Resolve both spellings used for embedded schema files."""
        file = root / uri.removeprefix(base).replace(
            "schema.embedded", "schema-embedded"
        )
        return Resource.from_contents(json.loads(file.read_text()))

    registry = Registry(retrieve=retrieve)
    checked = 0
    for path in Path("powerbi").rglob("*"):
        if not path.is_file() or path.suffix not in (
            ".json",
            ".pbip",
            ".pbir",
            ".pbism",
        ):
            continue
        doc = json.loads(path.read_text())
        if "$schema" not in doc:
            continue
        validator = Draft7Validator(
            retrieve(doc["$schema"]).contents, registry=registry
        )
        for error in validator.iter_errors(doc):
            raise ValueError((path, error.json_path, error.message[:400]))
        checked += 1
    print("Validated definitions", checked)


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
