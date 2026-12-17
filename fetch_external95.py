"""Public, pinned evaluation inputs only."""
from pathlib import Path
import hashlib
import json
import urllib.request

ROOT = Path("assets/external95")
SOURCES = {
    "alrosait/pii-synthetic-ru": ("f4ca8b47473e6130fb9ff5b84e41a2844644c9fd", "synthetic_pii.jsonl"),
    "Sanorian/ru-pii-synthetic": ("4a12c9325692ebb16c7b6556552f344194caf59a", "synth_domain.json", "synth_weak_v2.json"),
    "hivetrace/pii-bench": ("cd6a18ace16daf23e79247ccf1e2b245d4054654", "data/domain-00000-of-00001.parquet", "data/entity-00000-of-00001.parquet"),
}


def fetch():
    ROOT.mkdir(exist_ok=True, parents=True)
    manifest = {}
    for repo, (rev, *files) in SOURCES.items():
        for name in ["README.md", *files]:
            url = f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{name}"
            path = ROOT / (repo.split("/")[0] + "_" + Path(name).name)
            if not path.exists():
                with (ROOT / "requests.jsonl").open("a") as log:
                    print(json.dumps(dict(method="GET", url=url)), file=log)
                with urllib.request.urlopen(url, timeout=90) as response:
                    data = response.read()
                if data.startswith((b"version https://git-lfs", b"<!DOCTYPE")):
                    raise ValueError(name)
                with path.open("xb") as out:
                    out.write(data)
            manifest[url] = hashlib.sha256(path.read_bytes()).hexdigest()
            print(path.name, path.stat().st_size, flush=True)
    target = ROOT / "manifest.json"
    if target.exists() and json.loads(target.read_text()) != manifest:
        raise ValueError("Source checksum mismatch")
    if not target.exists():
        target.write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    fetch()
