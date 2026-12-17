import hashlib
import json
from corpus import corpus, ROOT


def validation():
    return (
        (s, sp)
        for s, sp in corpus("train")
        if hashlib.sha256(s.encode()).digest()[0] < 18
    )


def scorer():
    import torch
    from bert_trial import load

    torch.set_num_threads(2)
    tok, model = load("base8w")
    tok.enable_truncation(max_length=512, stride=64)

    @torch.inference_mode()
    def score(s):
        enc = tok.encode(s)
        for part in [enc] + enc.overflowing:
            logits = model(torch.tensor([part.ids])).logits[0]
            probs = (1 - logits.softmax(-1)[:, 0]).tolist()
            for (a, b), p in zip(part.offsets, probs):
                if a < b:
                    yield a, b, p

    return score


if __name__ == "__main__":
    score = scorer()
    for name, data in [("val", validation()), ("test", corpus("test"))]:
        with (ROOT / (name + "95.jsonl")).open("w") as f:
            for s, _ in data:
                print(json.dumps(list(score(s))), file=f)
        print(name, flush=True)
