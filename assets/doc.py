from pathlib import Path
p=Path('README.md')
s=p.read_text(encoding="utf8")
s=s[:s.index('[Проверка')]+'''В режиме по умолчанию `context95` действуют три порога для каждой полностью размеченной выборки. Нужно скрыть целиком больше 95% значений, защитить целиком не менее 95% текстов с ПДн и получить точность скрытых символов не менее 95%. [Новый отчёт, слепые проверки и команды](PRECISION95.md) · [Лицензии](LICENSES_95.md). Данные и результаты маскировки остаются локально. Автоматическая отправка свободного текста в облако не разрешена.

'''+s[s.index('В [отчёте'):]
p.write_text(s,encoding="utf8")
for f in ['DEEPSEEK_TESTS.md','CONTEXT95.md']:
 p=Path(f)
 s=p.read_text(encoding="utf8")
 s=s.replace('\n\n','\n\nАрхив. [Текущий отчёт](PRECISION95.md). Счётчики до изменения критерия сохранены в [снимке](results/precision95_before.json). Одноимённые файлы в results обновляются при повторной проверке.\n\n',1)
 p.write_text(s,encoding="utf8")
