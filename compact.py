import re
import sys
import zlib
from corpus import WEIGHTS, ROOT, train_data, labels

sys.path.insert(0, str(ROOT / "libs"))
import pycrfsuite

TOKEN = re.compile(r"\w+|[^\w\s]")


def features(w):
    s = w.lower()
    shape = re.sub("[а-яёa-z]", "a", re.sub("[А-ЯЁA-Z]", "A", re.sub(r"\d", "0", w)))
    return [
        s,
        "shape=" + shape[:12],
        "start=" + s[:2],
        "end=" + s[-3:],
        "end2=" + s[-2:],
    ]


def encode(s):
    found = list(TOKEN.finditer(s))
    return [m.span() for m in found], [features(m[0]) for m in found]


def context(feats):
    return [
        [
            f"{j - i}:{feature}"
            for j in range(max(0, i - 1), min(len(feats), i + 2))
            for feature in feats[j]
        ]
        for i in range(len(feats))
    ]


def ids(feats):
    return [[1 + zlib.crc32(f.encode()) % 8191 for f in word] for word in feats]


def network():
    from torch import nn

    class CNN(nn.Module):
        def __init__(self):
            super().__init__()
            self.emb = nn.Embedding(8192, 32, padding_idx=0)
            self.conv = nn.Sequential(
                nn.Conv1d(32, 64, 3, padding=1),
                nn.ReLU(),
                nn.Dropout(0.15),
                nn.Conv1d(64, 2, 3, padding=1),
            )

        def forward(self, x):
            emb = self.emb(x).sum(2)
            return self.conv(emb.transpose(1, 2)).transpose(1, 2)

    return CNN()


def teacher_targets():
    import torch
    from bert_trial import load

    tok, model = load("tiny")
    tok.enable_truncation(max_length=512, stride=32)

    @torch.inference_mode()
    def targets(text, offsets):
        enc = tok.encode(text)
        pieces = []
        for part in [enc] + enc.overflowing:
            logits = model(torch.tensor([part.ids])).logits[0]
            probs = (logits / 2).softmax(-1)[:, 1].tolist()
            pieces.extend(zip(part.offsets, probs))
        return [
            max((p for (a, b), p in pieces if a < j and b > i), default=0.0)
            for i, j in offsets
        ]

    return targets


def train_small_crf():
    trainer = pycrfsuite.Trainer(verbose=False)
    for s, spans in train_data():
        offsets, feats = encode(s)
        if feats:
            trainer.append(context(feats), list(map(str, labels(offsets, spans))))
    trainer.set_params(
        {"max_iterations": 65, "c1": 1.0, "c2": 0.05, "feature.minfreq": 8.0}
    )
    trainer.train(str(WEIGHTS / "small.crf"))


def train(distill=False):
    import torch
    from torch import nn

    torch.manual_seed(317)
    torch.set_num_threads(3)
    trainer = pycrfsuite.Trainer(verbose=False)
    teacher = teacher_targets() if distill else None
    data = []
    for s, spans in train_data():
        offsets, feats = encode(s)
        if not feats:
            continue
        tags = labels(offsets, spans)
        if not distill:
            trainer.append(context(feats), list(map(str, tags)))
        soft = teacher(s, offsets) if teacher else tags
        data.append((torch.tensor(ids(feats)), torch.tensor(tags), torch.tensor(soft)))
    torch.manual_seed(317)
    net = network()
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.004)
    pad = nn.utils.rnn.pad_sequence
    for epoch in range(10):
        for chunk in torch.randperm(len(data)).split(64):
            x, y, soft = zip(*(data[i] for i in chunk))
            logits = net(pad(x, batch_first=True))
            target = pad(y, batch_first=True, padding_value=-100)
            loss = nn.functional.cross_entropy(
                logits.flatten(0, 1), target.flatten(), weight=torch.tensor([1.0, 1.6])
            )
            if distill:
                valid = target.ne(-100)
                diff = (logits[..., 1] - logits[..., 0]) / 2
                kd = nn.functional.binary_cross_entropy_with_logits(
                    diff[valid], pad(soft, batch_first=True)[valid]
                )
                loss = 0.7 * loss + 0.3 * 4 * kd
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    torch.save(net.state_dict(), WEIGHTS / ("student.pt" if distill else "cnn.pt"))
    if distill:
        return
    trainer.set_params(
        {"max_iterations": 65, "c1": 0.25, "c2": 0.05, "feature.minfreq": 2.0}
    )
    trainer.train(str(WEIGHTS / "redact.crf"))


def predictor(name):
    if name in ("crf", "small"):
        crf = pycrfsuite.Tagger()
        crf.open(str(WEIGHTS / ("redact.crf" if name == "crf" else "small.crf")))

        def predict_crf(s):
            offsets, feats = encode(s)
            if not feats:
                return []
            tags = crf.tag(context(feats))
            return [span for span, tag in zip(offsets, tags) if tag == "1"]

        return predict_crf
    import torch

    net = network()
    net.load_state_dict(torch.load(WEIGHTS / (name + ".pt"), weights_only=True))
    net.eval()

    @torch.inference_mode()
    def predict(s):
        offsets, feats = encode(s)
        if not feats:
            return []
        tags = net(torch.tensor([ids(feats)]))[0].argmax(-1).tolist()
        return [span for span, tag in zip(offsets, tags) if tag]

    return predict


if __name__ == "__main__":
    if "--small" in sys.argv:
        train_small_crf()
    else:
        train("--distill" in sys.argv)
