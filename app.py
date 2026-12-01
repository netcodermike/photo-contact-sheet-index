"""Number images in a manifest and optionally export a selectable HTML contact sheet."""

import argparse
from html import escape
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import quote


START = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Contact sheet</title>
<style>
  :root { color-scheme: dark; font: 16px system-ui, sans-serif; background: #1a1723; color: #f8f1ff }
  body { margin: auto; max-width: 1120px; padding: 24px }
  header { margin-bottom: 24px }
  h1 { margin: 0 0 8px }
  header p, figcaption { color: #d1c5df }
  output { display: block; min-height: 24px; color: #b8f0d5 }
  .sheet { display: grid; grid-template-columns: repeat(var(--columns), minmax(0, 1fr)); gap: 16px }
  figure { margin: 0; min-width: 0; padding: 12px; background: #272230; border: 1px solid #504663; border-radius: 14px }
  img { display: block; width: 100%; aspect-ratio: 3/2; object-fit: contain; background: #131019; border-radius: 8px }
  figcaption { overflow-wrap: anywhere; padding: 12px 0 4px }
  strong { color: #f8f1ff }
  label { display: flex; align-items: center; gap: 7px; padding-top: 7px }
  a { color: #b8f0d5 }
  a:focus-visible, input:focus-visible { outline: 2px solid #b8f0d5; outline-offset: 3px }
  @media (max-width: 660px) { .sheet { grid-template-columns: repeat(auto-fit, minmax(min(180px, 100%), 1fr)) } }
  @media print {
    :root { color-scheme: light; background: white; color: black }
    :is(header p, figcaption, strong, a, output) { color: black }
    figure { background: white; break-inside: avoid }
    label { display: none }
  }
</style>
<header><h1>Contact sheet</h1>
<p>Open a full image or mark frames for review.</p>
<output id="selection" aria-live="polite">No frames selected.</output>
</header>
"""

END = """</main>
<script>
  const sheet = document.querySelector('.sheet');
  const output = document.querySelector('#selection');
  sheet.addEventListener('change', () => {
    const frames = [...sheet.querySelectorAll('input:checked')].map(input => input.value);
    output.textContent = frames.length ? 'Selected frames: ' + frames.join(', ') : 'No frames selected.';
  });
</script>
</html>
"""


def whole(value, minimum, maximum, label):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{label} must be an integer from {minimum} through {maximum}")
    return value


def image_path(value):
    if not isinstance(value, str) or not value or re.search(r"[:\\\x00-\x1f]", value):
        raise ValueError("Each file must be a relative local image path using forward slashes")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or path.suffix.lower() not in {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".bmp",
    }:
        raise ValueError(f"Expected a relative local image path: {value!r}")
    return path.as_posix()


def sheet_index(data):
    first = whole(data.get("first_number", 1), 1, 999999, "First frame number")
    columns = whole(data.get("per_row", 3), 1, 8, "Frames per row")
    frames = data["frames"]
    if not isinstance(frames, list) or any(not isinstance(item, dict) for item in frames):
        raise ValueError("frames must be a list of objects")
    width = max(3, len(str(first + len(frames) - 1)))
    known = set()
    result = []
    for offset, item in enumerate(frames):
        image = image_path(item["file"])
        caption = item.get("caption", "")
        if image in known or not isinstance(caption, str):
            raise ValueError("Frame paths must be distinct and captions must be strings")
        known.add(image)
        result.append({"number": f"{first + offset:0{width}d}", "row": offset // columns + 1,
                       "column": offset % columns + 1, "file": image, "caption": caption})
    return {"frames": len(frames), "columns": columns,
            "rows": (len(frames) + columns - 1) // columns, "index": result}


def render_html(index, image_directory, destination):
    cards = []
    for item in index["index"]:
        source = image_directory / item["file"]
        relative = Path(os.path.relpath(source, start=destination.parent)).as_posix()
        href = escape(quote(relative, safe="/"), quote=True)
        number, caption = item["number"], escape(item["caption"])
        filename = escape(PurePosixPath(item["file"]).name)
        cards.append(
            f'<figure><a href="{href}" aria-label="Open frame {number}"><img src="{href}" alt=""></a>'
            f'<figcaption><strong>{number} · {filename}</strong><br>{caption}</figcaption>'
            f'<label><input type="checkbox" value="{number}"> Select frame {number}</label></figure>\n'
        )
    return START + f'<main class="sheet" style="--columns:{index["columns"]}">\n' + "".join(cards) + END


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--html", type=Path, help="write a standalone HTML contact sheet")
    args = parser.parse_args()
    try:
        report = sheet_index(json.loads(args.input.read_text(encoding="utf-8")))
        if args.html:
            target = args.html.absolute()
            if target.suffix.lower() not in {".html", ".htm"}:
                raise ValueError("The HTML output must use a .html or .htm extension")
            output = render_html(report, args.input.absolute().parent, target)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(output, encoding="utf-8", newline="\n")
            report["html_file"] = str(args.html)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        print(f"Invalid input: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
