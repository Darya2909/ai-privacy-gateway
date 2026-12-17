"""Print comparable quality and CPU latency columns from saved runs."""

from pathlib import Path
import json

sizes = {
    "rules": 0,
    "small": 0.41696,
    "crf": 1.01,
    "cnn": 1.08,
    "student": 1.08,
    "spacy": 6.14,
    "tiny8": 11.87,
    "slovnet": 29.02,
    "tiny": 46.75,
    "a1": 99.29,
    "base8": 178.960144,
    "base8w": 178.960144,
    "a1fp": 392.39761,
    "base": 711.02,
}


def read(name):
    return json.loads(Path("results", name + ".json").read_text(encoding="utf8"))


if __name__ == "__main__":
    print(
        "| Вариант | МБ | Сам | С правилами | Полностью, % | Точность символов, % | Имена сам / с правилами | мс p50 / p95 |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for key, size in sizes.items():
        data = read(key)
        names = read(key + ".names")
        stats = data["stats"]
        raw = stats["public_alone"]["all_full"]
        c = stats["public_combined"]
        count = c["all_full"]
        precision = c["correct_chars"] / c["masked_chars"]
        print(
            f"| {key} | {size:.2f} | {raw} | {count} | {100 * count / c['all']:.2f} | {100 * precision:.2f} | {names['alone']} / {names['combined']} | {data['median_ms']} / {data['p95_ms']} |"
        )
