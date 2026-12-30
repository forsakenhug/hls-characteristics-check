"""Check and normalize only ASCII whitespace in HLS EXT-X-MEDIA CHARACTERISTICS."""

import argparse
import json
import pathlib
import re
import sys

_TAG = "#EXT-X-MEDIA:"
_KEY = "CHARACTERISTICS="


def _fields(attributes):
    start = 0
    quoted = False
    fields = []
    for index, char in enumerate(attributes):
        if char == '"':
            quoted = not quoted
        elif char == "," and not quoted:
            fields.append(attributes[start:index])
            start = index + 1
    if quoted:
        raise ValueError("unclosed quoted attribute")
    fields.append(attributes[start:])
    return fields


def normalize(playlist):
    """Return (normalized text, number of changed CHARACTERISTICS attributes)."""
    parts = re.split(r"(\r\n|\r|\n)", playlist)
    if not parts or parts[0].removeprefix("\ufeff") != "#EXTM3U":
        raise ValueError("expected #EXTM3U header")
    changed = 0
    for index in range(0, len(parts), 2):
        line = parts[index]
        if not line.startswith(_TAG):
            continue
        fields = _fields(line[len(_TAG):])
        seen = False
        for i, field in enumerate(fields):
            if not field.startswith(_KEY):
                continue
            if seen:
                raise ValueError("duplicate CHARACTERISTICS attribute")
            seen = True
            value = field[len(_KEY):]
            if not (len(value) >= 2 and value[0] == value[-1] == '"' and '"' not in value[1:-1]):
                raise ValueError("CHARACTERISTICS must be a quoted list")
            values = [token.strip(" \t") for token in value[1:-1].split(",")]
            if any(not token for token in values):
                raise ValueError("empty CHARACTERISTICS item")
            fixed = _KEY + '"' + ",".join(values) + '"'
            if fixed != field:
                fields[i] = fixed
                changed += 1
        parts[index] = _TAG + ",".join(fields)
    return "".join(parts), changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("playlist")
    args = parser.parse_args(argv)
    try:
        original = pathlib.Path(args.playlist).read_bytes().decode("utf-8")
        result, changed = normalize(original)
    except (ValueError, OSError, UnicodeError) as error:
        print(str(error), file=sys.stderr)
        return 2
    if args.check:
        print(json.dumps({"attributes_with_whitespace": changed}))
        return int(changed > 0)
    sys.stdout.buffer.write(result.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
