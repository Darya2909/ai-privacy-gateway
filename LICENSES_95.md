# Происхождение компонентов context95 и privacy95

Для [распознавания косвенных признаков](INDIRECT95.md) добавлены собственные алгоритмы анализа фраз и полей. Использованы ранее подключённые pymorphy3 и словарь OpenCorpora. Веса и состав сторонних зависимостей рабочего режима сохранены. Новые синтетические материалы предназначены только для локального тестирования.

## Дополнение от 17.12.2026

Внешние наборы используются локально только при разработке и проверке. В рабочий режим не добавлены файлы наборов, словари из них или новые веса. Ревизии в [загрузчике](fetch_external95.py) и контрольные суммы в локальном `assets/external95/manifest.json`. Карточки сохранены рядом с файлами. При копировании сохранять условия лицензий, атрибуцию и применимые уведомления. Проверены декларации авторов, полная цепочка прав на результаты генерации не подтверждена.

| Набор | Заявлено авторами | Использование |
|---|---|---|
| [alrosait/pii-synthetic-ru](https://huggingface.co/datasets/alrosait/pii-synthetic-ru/blob/f4ca8b47473e6130fb9ff5b84e41a2844644c9fd/README.md) | MIT | Синтетика проекта PIIDetector для разработки |
| [Sanorian/ru-pii-synthetic](https://huggingface.co/datasets/Sanorian/ru-pii-synthetic/blob/4a12c9325692ebb16c7b6556552f344194caf59a/README.md) | MIT, Александр Крайнов | Два синтетических файла для разработки |
| [hivetrace/pii-bench](https://huggingface.co/datasets/hivetrace/pii-bench/blob/cd6a18ace16daf23e79247ccf1e2b245d4054654/README.md) | Apache-2.0 | Только контрольная проверка, авторы просят не обучаться на наборе |

Для чтения Parquet при оценке использован локальный [PyArrow](https://github.com/apache/arrow/blob/main/LICENSE.txt) 24.0.0. Он не импортируется при работе детектора. [Meddies](https://huggingface.co/datasets/Meddies/meddies-pii/blob/main/README.md) с CC BY-NC-4.0, [копия HiveTrace](https://huggingface.co/datasets/Danili4/pii-bench/blob/main/README.md) с пометкой other, [RuDReC](https://github.com/cimm-kzn/RuDReC) и [NEREL-BIO](https://github.com/nerel-ds/NEREL-BIO) без подтверждённых в этой проверке коммерческих прав на тексты не подключены. Для последних двух нет полной разметки ПДн по принятой схеме.

Режим context95 использует те же веса и зависимости. Дополнительные правила написаны в проекте на стандартном модуле re, новых сторонних словарей и моделей нет.

Проверка для внутреннего коммерческого применения на 16.12.2026. Сфера проверки — выбранный режим и его прямые зависимости. Это не аудит всей поставки Windows и транзитивных зависимостей.

## Модель

* [redmadrobot-rnd/rubert-base-pii-ner](https://huggingface.co/redmadrobot-rnd/rubert-base-pii-ner) версии `c802e8cd26f85d1cf920973ea6f83965a0618d63`. Репозиторий с весами, конфигурацией и токенизатором помечен Apache-2.0. В карточке названа основа [ai-forever/ruBert-base](https://huggingface.co/ai-forever/ruBert-base) команды SberDevices, также Apache-2.0. Точный коммит основы при дообучении авторы не сообщили. Из основной модели отдельно файлы не берём.
* Локальная модификация AI Privacy Gateway — построчная симметричная квантизация матриц в INT8 с масштабами FP32 в `bert_trial.pack`. SHA-256 файла `weights/base.int8.safetensors` равен `f4298044c2ef514eccd66ee385295d0e28b4d74210c795b33d3e4bc0f898f533`. При передаче сохранить [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0), авторство, применимые уведомления и NOTICE при наличии, отметить изменения в производном файле или сопроводительной документации к нему. Лицензия разрешает коммерческое применение и модификации, права на товарные знаки не даёт.
* [pii_train](https://huggingface.co/datasets/redmadrobot-rnd/pii_train) `1a74b9f108bf8c4a5f06c00243ad3bc5c01d6aa5` и [pii_benchmark](https://huggingface.co/datasets/redmadrobot-rnd/pii_benchmark) `f77ea831274daf980cc45c61a93c226be9d978d6` от redmadrobot-rnd помечены MIT. Первый использован авторами для обучения и здесь для валидации. Второй здесь только контрольный по методике эксперимента. В поставку оба не входят. При копировании сохранять исходные авторские и лицензионные уведомления. Лицензия не даёт самостоятельного основания раскрывать содержащиеся в корпусе данные.

## Код и словари

Версии сверены с локальными пакетами. При распространении зависимостей хранить лицензии и уведомления из дистрибутивов, включая сторонние компоненты.

| Компонент | Условия |
|---|---|
| [Python 3.14.3](https://docs.python.org/3.14/license.html) | PSF и включённые уведомления |
| [PyTorch 2.12.1](https://github.com/pytorch/pytorch/blob/main/LICENSE), [NumPy 2.5.0](https://numpy.org/doc/stable/license.html) | BSD-3-Clause, сохранить условия, авторство и отказ от гарантий, без заявления об одобрении авторами. В NumPy также 0BSD, MIT, Zlib, CC0 и лицензии включённых библиотек |
| [Transformers 5.12.1](https://github.com/huggingface/transformers/blob/main/LICENSE), [Tokenizers 0.22.2](https://github.com/huggingface/tokenizers/blob/main/LICENSE), [Safetensors 0.8.0](https://github.com/huggingface/safetensors/blob/main/LICENSE) | Apache-2.0 |
| [pymorphy3 2.0.6](https://pypi.org/project/pymorphy3/2.0.6/), [DAWG2-Python 0.9.0](https://pypi.org/project/dawg2-python/0.9.0/), код [pymorphy3-dicts-ru 2.4.417150.4580142](https://pypi.org/project/pymorphy3-dicts-ru/2.4.417150.4580142/) | MIT, сохранять уведомления и текст разрешения |
| Данные словаря [OpenCorpora](https://opencorpora.org/), участники проекта, 0.92 rev. 417150, сборка 08.01.2022 | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), коммерческое использование допустимо. Указать источник, авторство, лицензию, изменения. При распространении адаптированного словаря сохранить совместимую ShareAlike-лицензию. Используется неизменённый пакет, формы имён строятся в памяти |

В новом режиме правила и локальные подстановки реализованы в проекте. Архив llm-anonymizer.zip без явной лицензии используется только старыми режимами. В privacy95 не нужны A1, tiny, CRF, spaCy, Slovnet или их веса. Не распространять весь рабочий каталог как готовый продукт. Данные и справочники заказчика используются только локально по заданию, разрешения на их публикацию нет. Для внешней поставки отдельно оформить права на проектный код, собрать уведомления и проверить полный состав поставляемых бинарных пакетов.
