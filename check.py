"""Exercise the runnable sample and edge cases."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sample = json.loads((ROOT / "sample.json").read_text(encoding="utf-8"))


def invoke(*args, success=True):
    command = [sys.executable, "app.py", *args]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=30)
    if success:
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    assert result.returncode == 2 and result.stderr.startswith("Invalid input:"), result


report = invoke("sample.json")

assert [record["number"] for record in report["index"]] == ["397", "398", "399", "400"]
assert (report["index"][-1]["row"], report["index"][-1]["column"]) == (2, 1)
assert report["frames"] == 4 and report["rows"] == 2
assert all((ROOT / record["file"]).exists() for record in report["index"])
with TemporaryDirectory() as directory:
    manifest = Path(directory) / "safe.json"
    target = Path(directory) / "output" / "index.html"
    manifest.write_text(json.dumps({"frames": [{"file": "test image#1.png", "caption": "<script>unsafe</script>"}]}),
                        encoding="utf-8")
    html_report = invoke(str(manifest), "--html", str(target))
    document = target.read_text(encoding="utf-8")
    assert html_report["frames"] == 1 and 'value="001"' in document
    assert "../test%20image%231.png" in document
    assert "&lt;script&gt;unsafe&lt;/script&gt;" in document and "<script>unsafe</script>" not in document
    manifest.write_text('{"frames": [{"file": "../elsewhere.png"}]}', encoding="utf-8")
    invoke(str(manifest), success=False)

print("Sample and edge cases passed.")
