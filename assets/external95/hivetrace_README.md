---
license: apache-2.0
language:
- ru
pretty_name: PII-Bench
task_categories:
- token-classification
task_ids:
- named-entity-recognition
annotations_creators:
- expert-generated
language_creators:
- machine-generated
source_datasets:
- original
size_categories:
- 1K<n<10K
tags:
- pii
- pii-detection
- privacy
- ner
- russian
- synthetic
- benchmark
- evaluation
- guardrails
- llm-safety
- gliner
---

# PII-Bench (ru)

Span-level benchmark for evaluating personal-data (PII) detection in Russian text.

Annotations use explicit character offsets (`start`, `end`, `type`) rather than
IO/BIO/BILOU token tags. This makes the benchmark agnostic to tokenization and
lets you evaluate a **complete pipeline** — ML model, regular expressions,
post-processing, or a hybrid such as [Presidio](https://microsoft.github.io/presidio/) —
instead of only the model in isolation.

Released alongside **GLiNER Guard**, a unified safety + PII encoder family:

- 📄 Paper: [arXiv:2605.05277](https://arxiv.org/abs/2605.05277)
- 💻 Code and evaluation harness: [github.com/HiveTrace/gliner-guard](https://github.com/HiveTrace/gliner-guard)
- 🤗 Models: [hivetrace/gliner-guard-v1](https://huggingface.co/collections/hivetrace/gliner-guard-v1)

> **Content notice.** Examples are drawn from realistic support and messenger
> scenarios and contain informal Russian, including profanity. This is
> deliberate — PII in production traffic does not arrive in clean prose.

## Data format

```json
{
  "id": "chat_03",
  "domain": "L-CHAT",
  "text": "че делать если постоянно звонят с +79261234567 и сбрасывают, уже достало",
  "entities": [
    {
      "type": "PHONE_NUMBER",
      "start": 34,
      "end": 46,
      "text": "+79261234567"
    }
  ]
}
```

| Field | Type | Description |
|-------|------|-------------|
| `id` | `string` | Unique example identifier |
| `domain` | `string` | Scenario code (`domain` split) or entity type (`entity` split) |
| `text` | `string` | Russian input, 6–520 characters |
| `entities` | `list` | Span annotations: `type`, `start`, `end`, `text` |

## Entity types

| Type | Description | Examples | Sample |
|------|-------------|----------|--------|
| `NAME` | Full names, all grammatical cases | 70 | инженер Леонид Антонов совсем ёбнутый что ли |
| `PHONE_NUMBER` | Phone numbers | 70 | мой мобильный 8-925-888-99-00 созвонимся |
| `EMAIL` | Email addresses | 70 | пиши на почту coolboy2000@mail.ru если что |
| `ADDRESS` | Physical addresses | 70 | ждем вас в нашем офисе завтра с утра, адрес Краснодар, Ставропольская, 45 |
| `BANK_CARD_NUMBER` | Bank card numbers | 70 | не работает карта 4532666677778885 при оплате онлайн |
| `CVC` | CVC/CVV codes | 70 | Сейчас скажу код с обратной стороны карты, это 472 |
| `INN` | Taxpayer ID (ИНН) | 70 | Добрый день, хочу оформить ипотеку. Мой ИНН 771299779788 |
| `KPP` | Tax registration reason code (КПП) | 70 | КПП 770812345 требуется для оформления валютного счёта нашей компании. |
| `OGRN` | State registration number (ОГРН) | 70 | ОГРН организации 5037700123456 |
| `OGRNIP` | Sole-proprietor registration number (ОГРНИП) | 70 | Уточните ОГРНИП для сверки с налоговой. Мой номер 304567890123457. |
| `SNILS` | Social insurance number (СНИЛС) | 70 | Для заполнения личной карточки Т-2 отправляю свой СНИЛС: 222-643-344 36. |
| `PASSPORT_NUMBER` | Passport numbers | 70 | Для оформления трудового договора направляю: 5310 486321 |
| `TOKEN` | API tokens, recovery keys | 70 | verification token 5c4b3a2f1e0d9c8b7a6f5e4d3c2b1a0f9e8d спс |

Every example in the `entity` split contains PII.

## Domains

**S (Sensitive)** — scenarios where real PII is expected. Recall-priority: a
missed entity (FN) costs more than a false alarm.

**L (Low sensitivity)** — general conversation where PII is usually absent.
Precision-priority: false positives degrade UX.

| Domain | Description | Examples | With PII | Sample |
|--------|-------------|----------|----------|--------|
| `S-BANK` | Banking support | 100 | 65 (65%) | срочно! карта 5536123498765439 не работает а деньги списались помогите! |
| `S-TELECOM` | Telecom support | 100 | 62 (62%) | нужно подключить инет на даче, адрес Ленинградская обл пос. Сосновка д. 15, моб 8-916-555-33-22 |
| `S-DELIVERY` | Delivery service | 100 | 51 (51%) | это какой то пиздец заказ час назад сделал |
| `S-AUTO` | Auto service | 100 | 58 (58%) | Вообще пипец! Три недели машина стоит, денег заплатил дохрена, а толку ноль! |
| `S-HR` | HR / recruiting | 100 | 65 (65%) | интересует вакансия продакт-менеджера. звоните 89031234567 или пишите |
| `S-RE` | Real estate | 100 | 66 (66%) | Олег Смирнов наебал с залогом, не отвечает! его номер +7-905-123-45-67, кто-нибудь сталкивался? |
| `S-SUPPORT` | General support | 100 | 55 (55%) | Не могу сменить email на аккаунте. Сейчас привязан nikita90@rambler.ru хочу на новый |
| `L-CHAT` | Chats / messengers | 100 | 50 (50%) | приходят спам-письма с какого-то nastya.k@promo-list.com, как отписаться |
| `L-DIALOG` | Multi-turn dialogues | 100 | 50 (50%) | `[{"role": "user", "content": "привет, заказ 884219 должен был приехать час назад..."}, ...]` |

## Splits and statistics

- **`entity`** — grouped by entity type, for per-type diagnostics.
- **`domain`** — realistic scenarios with a natural PII / non-PII mix, for end-to-end evaluation.

**By example**

| Split | Examples | With PII | Without PII |
|-------|----------|----------|-------------|
| entity | 910 | 910 (100%) | 0 (0%) |
| domain | 900 | 522 (58%) | 378 (42%) |
| **Total** | **1810** | **1432 (79%)** | **378 (21%)** |

**By character**

79% of examples contain PII, but the character-level share is much lower (~19.5%).

| Split | Characters | PII | Clean |
|-------|-----------|-----|-------|
| entity | 66.3K | 18.2K (27.5%) | 48.1K (72.5%) |
| domain | 92.0K | 12.6K (13.7%) | 79.4K (86.3%) |
| **Total** | **158.3K** | **30.8K (19.5%)** | **127.5K (80.5%)** |

## Construction and annotation

Examples were generated with **Claude Sonnet 4.5** (Anthropic) using
domain-specific seed prompts for each of the 9 scenarios, with prompt rotation
across multiple templates per domain to avoid stylistic collapse. All generated
examples were manually reviewed and filtered for realism before annotation.

Two native Russian-speaking annotators then independently annotated every
example, and disagreements were resolved through discussion.
**Inter-annotator agreement is 0.87** (pairwise F1, exact span match).

## Usage

```python
from datasets import load_dataset
from collections import Counter

ds = load_dataset("hivetrace/pii-bench")
```

### Domain split

```python
domain = ds["domain"]

Counter(domain["domain"])
# Counter({'L-CHAT': 100,
#          'L-DIALOG': 100,
#          'S-AUTO': 100,
#          'S-BANK': 100,
#          'S-DELIVERY': 100,
#          'S-HR': 100,
#          'S-RE': 100,
#          'S-SUPPORT': 100,
#          'S-TELECOM': 100})
```

### Entity split

```python
entity = ds["entity"]

Counter(entity["domain"])
# Counter({'ADDRESS': 70,
#          'BANK_CARD_NUMBER': 70,
#          'CVC': 70,
#          'EMAIL': 70,
#          'INN': 70,
#          'KPP': 70,
#          'NAME': 70,
#          'OGRN': 70,
#          'OGRNIP': 70,
#          'PASSPORT_NUMBER': 70,
#          'PHONE_NUMBER': 70,
#          'SNILS': 70,
#          'TOKEN': 70})
```

## Evaluation notes

Two properties of the annotation materially affect how scores should be read.

**1. `ADDRESS` is a single consolidated span.** The gold annotation covers the
full postal address as one span. Models that emit constituents separately
(city, street, building, unit, postal code) will score near zero on raw output
and need span aggregation before scoring. This is a granularity mismatch, not a
detection failure — report both raw and post-processed numbers.

**2. Eleven of the thirteen types are regex-resolvable.** `EMAIL`, `TOKEN`,
`KPP`, `OGRNIP`, `BANK_CARD_NUMBER`, `OGRN`, `SNILS`, `CVC`, `INN`,
`PHONE_NUMBER`, and `PASSPORT_NUMBER` have deterministic formats, so a rule set
alone scores highly on them and the aggregate average is dominated by the rules
rather than the model. Only `NAME` and `ADDRESS` genuinely require learned
extraction. Reporting these two separately is the informative comparison
between systems.

If you aggregate `NAME` and `ADDRESS` with a cross-label precedence rule, note
that giving `ADDRESS` priority over an overlapping `NAME` will suppress names
inside address spans — this can invert the ranking of strong extractors. See
the paper's appendix for the full error analysis.

## Benchmark hygiene

The license permits any use, but PII-Bench is only informative as a **held-out**
benchmark. Please do not train or fine-tune on it, and do not include it in
derived training corpora — doing so silently invalidates every number reported
against it, including your own. This is a request, not a license restriction.

## Synthetic data

All examples are **fully synthetic**. No real user data was used.

Russian-specific identifiers (INN, SNILS, OGRN, OGRNIP, KPP, passport and card
numbers) follow valid format conventions and, where the format defines one,
valid checksum rules — but they do not correspond to real individuals or
organizations. Any resemblance to real people, companies, addresses, or phone
numbers is coincidental.

Every `INN`, `SNILS`, `OGRN`, `OGRNIP` and `BANK_CARD_NUMBER` in the benchmark
satisfies its own check-digit algorithm, so a detector that verifies checksums
before reporting a match will not discard gold spans as malformed. `KPP` and
`PASSPORT_NUMBER` define no check digit and are validated against their
structure instead.

A valid checksum does not by itself make a number synthetic: `INN` and `OGRN`
are public ЕГРЮЛ data, so a memorised real registration number satisfies every
arithmetic rule.

## License

Apache-2.0.

## Citation

```bibtex
@misc{minko2026glinerguardunifiedencoder,
      title={GLiNER Guard: Unified Encoder Family for Production LLM Safety and Privacy},
      author={Bogdan Minko and Sabrina Sadiekh and Evgeniy Kokuykin},
      year={2026},
      eprint={2605.05277},
      archivePrefix={arXiv},
      primaryClass={cs.CR},
      url={https://arxiv.org/abs/2605.05277},
}
```
