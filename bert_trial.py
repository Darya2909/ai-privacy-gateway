import json
import random
import torch
from tokenizers import Tokenizer
from safetensors.torch import load_file, save_file
from transformers import BertConfig, BertForTokenClassification
from corpus import ROOT, WEIGHTS, labels, train_data


def build(name):
    folder = ROOT / name
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tok.no_padding()
    tok.no_truncation()
    config = BertConfig(**json.loads((folder / "config.json").read_text()))
    return tok, BertForTokenClassification(config)


def batch(items):
    return torch.nn.utils.rnn.pad_sequence(
        [torch.tensor(x) for x in items], batch_first=True
    )


def pack(model, name="tiny"):
    if name not in ("base", "tiny"):
        raise ValueError(name)
    state = {}
    for k, v in model.state_dict().items():
        if v.ndim == 2:
            scale = v.abs().amax(dim=1, keepdim=True).clamp_min(1e-8) / 127
            state[k + ".scale"] = scale
            v = (v / scale).round().to(torch.int8)
        state[k] = v.contiguous()
    save_file(state, WEIGHTS / f"{name}.int8.safetensors")


class Int8Embedding(torch.nn.Module):
    """Keep the table compressed and expand only rows used by this request."""

    def __init__(self, weight, scale):
        super().__init__()
        self.register_buffer("weight", weight)
        self.register_buffer("scale", scale)

    def forward(self, ids):
        return self.weight[ids] * self.scale[ids]


def install_int8(model, state, mode):
    """Keep embeddings compressed in both modes. Only base8 quantizes activations."""
    # BERT regenerates these non-persistent buffers on construction. The meta
    # skeleton has no data, so materialize them without allocating FP32 weights.
    embeddings = model.bert.embeddings
    positions = torch.arange(model.config.max_position_embeddings).unsqueeze(0)
    embeddings.position_ids = positions
    embeddings.token_type_ids = torch.zeros_like(positions)
    for path, layer in list(model.named_modules()):
        if isinstance(layer, torch.nn.LayerNorm):
            layer.to_empty(device="cpu")
            continue
        if not isinstance(layer, (torch.nn.Linear, torch.nn.Embedding)):
            continue
        weight = state.pop(path + ".weight")
        scale = state.pop(path + ".weight.scale")
        if isinstance(layer, torch.nn.Embedding):
            replacement = Int8Embedding(weight, scale)
        elif mode == "base8w":
            replacement = layer.to_empty(device="cpu")
            state[path + ".weight"] = weight * scale
        else:
            quantized = torch._make_per_channel_quantized_tensor(
                weight, scale.flatten(), torch.zeros(len(weight), dtype=torch.long), 0
            )
            replacement = torch.ao.nn.quantized.dynamic.Linear(
                layer.in_features, layer.out_features
            )
            replacement.set_weight_bias(quantized, state.pop(path + ".bias"))
        model.set_submodule(path, replacement)
    # Copy norms and any projections that run in floating point.
    params = dict(model.named_parameters())
    if state.keys() != params.keys():
        raise ValueError("Unexpected parameters in quantized BERT checkpoint")
    with torch.no_grad():
        for key, param in params.items():
            param.copy_(state[key])


def load(name):
    if name in ("base8", "base8w"):
        with torch.device("meta"):
            tok, model = build("base")
        install_int8(model, load_file(WEIGHTS / "base.int8.safetensors"), name)
        return tok, model.eval()
    tok, model = build("base" if name == "base" else "tiny")
    if name == "base":
        state = load_file(ROOT / "base/model.safetensors")
        state = {
            k.replace(".beta", ".bias").replace(".gamma", ".weight"): v
            for k, v in state.items()
        }
    elif name == "tiny8":
        raw = load_file(WEIGHTS / "tiny.int8.safetensors")
        state = {
            k: v * raw[k + ".scale"] if v.dtype == torch.int8 else v
            for k, v in raw.items()
            if not k.endswith(".scale")
        }
    else:
        state = load_file(WEIGHTS / "tiny.safetensors")
    model.load_state_dict(state)
    return tok, model.eval()


def train():
    torch.manual_seed(317)
    torch.set_num_threads(5)
    tok, model = build("tiny")
    diff = model.load_state_dict(
        load_file(ROOT / "tiny/model.safetensors"), strict=False
    )
    print(diff, flush=True)
    assert set(diff.missing_keys) == {"classifier.bias", "classifier.weight"}
    model.bert.embeddings.word_embeddings.requires_grad_(False)
    opt = torch.optim.AdamW(
        [
            {"params": model.bert.parameters(), "lr": 0.00015},
            {"params": model.classifier.parameters(), "lr": 0.002},
        ]
    )
    tok.enable_truncation(max_length=96)
    data = [
        (e.ids, labels(e.offsets, spans))
        for s, spans in train_data()
        for e in [tok.encode(s)]
    ]
    data.sort(key=lambda x: len(x[0]))
    groups = [data[i : i + 32] for i in range(0, len(data), 32)]
    rng = random.Random(317)
    for epoch in range(3):
        rng.shuffle(groups)
        model.train()
        losses = []
        for g in groups:
            ids = batch([x for x, y in g])
            tags = batch([[z + 100 for z in y] for x, y in g]) - 100
            opt.zero_grad()
            logits = model(ids, attention_mask=ids.ne(0).long()).logits
            loss = torch.nn.functional.cross_entropy(
                logits.flatten(0, 1), tags.flatten(), weight=torch.tensor([1.0, 1.6])
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            losses.append(loss.item())
        print(epoch, sum(losses) / len(losses), flush=True)
        save_file(model.state_dict(), WEIGHTS / "tiny.safetensors")
        pack(model)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--quantize-base",
        action="store_true",
        help="Export RuBERT-base-PII as INT8 without training",
    )
    if parser.parse_args().quantize_base:
        torch.set_num_threads(2)
        pack(load("base")[1], "base")
    else:
        train()
