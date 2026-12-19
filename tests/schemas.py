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


def validate_visual_styles(theme_path):
    """Cross-check literal visual properties against Microsoft's versioned theme vocabulary.

    PBIR's object bags are open-ended. A valid container alone will accept a
    misspelled card setting. Dynamic field expressions are checked separately.
    """
    schema = json.loads(theme_path.read_text(encoding="utf-8-sig"))
    definitions = schema["definitions"]
    validator = Draft7Validator(schema)
    shipped = Path("powerbi/themes/GridFlex.json").read_bytes()
    resource = Path(
        "powerbi/GridFlex.Report/StaticResources/RegisteredResources/GridFlex.json"
    )
    if shipped != resource.read_bytes():
        raise ValueError("The report theme and its published copy disagree")
    validator.validate(json.loads(shipped))
    units = {v["const"]: v["title"] for v in definitions["labelDisplayUnits"]["oneOf"]}
    if units[1] != "None" or units[0] != "Auto":
        raise ValueError("Unexpected display unit mapping")

    def unpack(value):
        """Map the literals emitted by the PBIR generator to their JSON theme types."""
        if "solid" in value:
            return {"solid": {"color": unpack(value["solid"]["color"])}}
        if "Literal" not in value["expr"]:
            raise LookupError
        token = value["expr"]["Literal"]["Value"]
        if token.startswith("'"):
            return token[1:-1].replace("''", "'")
        return json.loads(token.removesuffix("D"))

    n = 0
    for file in Path("powerbi").rglob("visual.json"):
        visual = json.loads(file.read_text())["visual"]
        kind = visual["visualType"]
        for key in ["objects", "visualContainerObjects"]:
            if key == "objects" and kind == "textbox":
                continue  # Rich text runs are PBIR content, outside the theme vocabulary.
            styles = definitions[
                "commonCards" if key == "visualContainerObjects" else "visual-" + kind
            ]
            allowed = {
                k: v
                for section in styles.get("allOf", [styles])
                for k, v in section.get("properties", {}).items()
            }
            for group, items in visual.get(key, {}).items():
                types = allowed[group]["items"]["properties"]
                for item in items:
                    for name, value in item["properties"].items():
                        definition = types[name]
                        try:
                            literal = unpack(value)
                        except LookupError:
                            continue
                        errors = list(validator.descend(literal, definition))
                        if errors:
                            raise ValueError(
                                (
                                    file,
                                    kind,
                                    group,
                                    name,
                                    literal,
                                    errors[0].message[:100],
                                )
                            )
                        n += 1
    print("Checked theme and literal visual properties", n)


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
    if len(sys.argv) > 2:
        validate_visual_styles(Path(sys.argv[2]))
