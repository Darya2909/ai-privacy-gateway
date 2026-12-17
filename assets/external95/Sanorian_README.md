---
language: ru
license: mit
task_categories:
- token-classification
tags:
- ner
- pii
- synthetic-data
- russian
- gliner
- anonymization
size_categories:
- 1K<n<10K
---

# ru-pii-synthetic

Синтетический датасет русскоязычных текстов с персональными данными (ПДн)
для дообучения NER-моделей под российские форматы документов, телефонов
и реквизитов.

## Состав

2 223 примера, 3 519 размеченных сущностей, 10 типов.

| файл | примеров | что внутри |
|---|---|---|
| `synth_domain.json` | 323 | сообщения с типовыми форматами ПДн: организации, номера групп, телефоны, email, URL |
| `synth_weak_v2.json` | 1 900 | слабая разметка (шаблоны-подстановки): паспорта, номера документов, СНИЛС, ИНН, телефоны, email, URL, ФИО |

Формат — GLiNER span:

```json
{
  "tokenized_text": ["Пишите", "на", "номер", "+", "7", "950", "..."],
  "ner": [[3, 8, "phone"]]
}
```

## Распределение меток

| метка | спанов |
|---|---|
| doc number | 971 |
| passport | 934 |
| url | 455 |
| phone | 296 |
| person | 209 |
| group code | 192 |
| inn | 155 |
| organization | 121 |
| email | 119 |
| snils | 67 |

## Как сгенерирована

Синтетика сгенерирована с помощью **GLM 5.3 Flash** (Z.AI): шаблоны
типичных сообщений — спам, объявления, уведомления, служебные записки —
с форматами российских ПДн. ФИО собраны из списков популярных русских
имён/фамилий/отчеств, идентификаторы (телефоны, паспорта, СНИЛС, ИНН,
номера документов) сгенерированы случайно с валидными контрольными
форматами.

**Реальные персональные данные не использовались.** Любые совпадения
имён, номеров и реквизитов с реальными случайны.

## Использование

```python
from huggingface_hub import hf_hub_download
import json

path = hf_hub_download(
    "Sanorian/ru-pii-synthetic", "synth_domain.json", repo_type="dataset",
)
data = json.load(open(path))
print(data[0]["tokenized_text"], data[0]["ner"])
```

Дообучение GLiNER принимает этот формат напрямую:

```python
from gliner import GLiNER

model = GLiNER.from_pretrained("Sanorian/gliner-ru-pii")
# train_model принимает список {"tokenized_text": [...], "ner": [[s, e, label], ...]}
```

## Связанные материалы

- Модели, обученные в том числе на этих данных:
  [Sanorian/gliner-ru-pii](https://huggingface.co/Sanorian/gliner-ru-pii),
  [Sanorian/slovnet-ner-ru-pii](https://huggingface.co/Sanorian/slovnet-ner-ru-pii)
- Комплекс защиты ПДн для LLM-агентов: [Sanorian/safety-pi-harness](https://github.com/Sanorian/safety-pi-harness)

## Автор

**Крайнов Александр Витальевич** — Fullstack/ML-разработчик ([Sanorian](https://huggingface.co/Sanorian))

## Лицензия

MIT
