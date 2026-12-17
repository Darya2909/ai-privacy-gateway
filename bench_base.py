"""Paired CPU latency test, independent of the historical full-corpus runs."""

import json
import random
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import torch

from corpus import corpus
from evaluate import project
from local_ner import detector


def main():
    torch.set_num_threads(2)
    rng = random.Random(317)
    public = [text for text, _ in corpus("test")]
    messages = [text for group, text, _ in project() if group == "messages"]
    texts = rng.sample(public, 100) + rng.sample(messages, 100)
    rng.shuffle(texts)
    models = {k: detector(k) for k in ("base", "base8", "base8w")}
    timings = {k: [] for k in models}
    for predict in models.values():
        for text in texts[:5]:
            predict(text)
    for i, text in enumerate(texts):
        for k in list(models) if i % 2 else list(reversed(models)):
            start = perf_counter_ns()
            models[k](text)
            timings[k].append((perf_counter_ns() - start) / 1e6)
    report = {
        "texts": len(texts),
        "threads": torch.get_num_threads(),
        "backend": torch.backends.quantized.engine,
        "torch": str(torch.__version__),
    }
    for k, values in timings.items():
        report[k] = {
            "median_ms": round(median(values), 3),
            "p95_ms": round(sorted(values)[int(0.95 * len(values)) - 1], 3),
        }
    print(report)
    Path("results").mkdir(exist_ok=True)
    Path("results/paired_cpu.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    main()
