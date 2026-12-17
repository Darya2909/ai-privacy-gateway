"""Download public model files only. No project data is read."""

import concurrent.futures as cf
import argparse
from pathlib import Path
import urllib.request as web
import shutil

repos = {
    "tiny": "cointegrated/rubert-tiny",
    "train": "datasets/redmadrobot-rnd/pii_train",
    "test": "datasets/redmadrobot-rnd/pii_benchmark",
    "a1": "Powpowpow23/ru-pii-ner-a1",
    "base": "redmadrobot-rnd/rubert-base-pii-ner",
    "spacy": "spacy/ru_core_news_sm",
}
revisions = {
    "tiny": "5441c5ea8026d4f6d7505ec004845409f1259fb1",
    "train": "1a74b9f108bf8c4a5f06c00243ad3bc5c01d6aa5",
    "test": "f77ea831274daf980cc45c61a93c226be9d978d6",
    "a1": "67a6270bf24661bf62ea0e93582d02edcc8ee517",
    "base": "c802e8cd26f85d1cf920973ea6f83965a0618d63",
    "spacy": "9daa631bf70fde7e15f4154ea06f92afbb90e4be",
}


def download(key, *, tokenizer_only=False):
    repo = repos[key]
    folder = Path("assets") / key
    folder.mkdir(parents=True, exist_ok=True)
    revision = revisions[key]
    print(key, revision, flush=True)
    files = ["config.json", "tokenizer.json", "model.safetensors"]
    if tokenizer_only:
        files = ["config.json", "tokenizer.json"]
    if key in ["test", "train"]:
        files = [key + ".csv"]
    if key == "a1":
        files = [
            "inference_config.json",
            "tokenizer.json",
            "onnx/model.int8.onnx",
            "onnx/model.onnx",
        ]
    if key == "spacy":
        files = ["ner/cfg", "ner/moves", "ner/model", "config.cfg"]
    for name in files:
        dest = folder / Path(name).name
        if dest.exists():
            continue
        for attempt in range(3):
            try:
                with (
                    web.urlopen(
                        f"https://huggingface.co/{repo}/resolve/{revision}/{name}",
                        timeout=90,
                    ) as r,
                    dest.with_suffix(".part").open("wb") as f,
                ):
                    shutil.copyfileobj(r, f)
                dest.with_suffix(".part").replace(dest)
                break
            except Exception as e:
                print(key, name, e, flush=True)
                if attempt == 2:
                    raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Fetch selected assets, or all if omitted"
    )
    parser.add_argument("keys", nargs="*", help=", ".join(repos))
    parser.add_argument(
        "--tokenizer-only",
        action="store_true",
        help="Download only BERT tokenizer and configuration",
    )
    args = parser.parse_args()
    if set(args.keys) - repos.keys():
        parser.error("unknown model")
    if args.tokenizer_only:
        if not args.keys or set(args.keys) - {"tiny", "base"}:
            parser.error("--tokenizer-only requires base or tiny")
        for key in args.keys:
            download(key, tokenizer_only=True)
    else:
        with cf.ThreadPoolExecutor(6) as pool:
            list(pool.map(download, args.keys or repos))
