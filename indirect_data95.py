"""Generate unique synthetic data using only isolated CLI sessions."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import shutil
import subprocess
import tempfile

from generate_deepseek import PROMPT

DEV = dict(q="служба находок и обращения в администрацию парка аттракционов",
           r="бытовые сообщения жильцов, обращения в товарищество собственников жилья")
HOLDOUT = dict(s="работа районного дома культуры, организация выставок, конкурсов и праздников",
               t="заказы по ремонту и доставке техники, выезды мастеров, клиентская поддержка")
SPEC = (" В каждой партии не менее 25 разных текстов с INDIRECT и 12 с DOC. "
        "Среди описаний используй внешность, узнаваемые привычки, должности, родство, "
        "уникальные обстоятельства и места, сочетания этих признаков. Отмечай описание целиком. "
        "В большинстве положительных сообщений должно быть несколько значений. "
        "Включи документы РФ, адреса, контакты, инициалы, реквизиты, имена в разных падежах, "
        "даты рождения, другие идентификаторы. Фокус на идентификации людей без имени. "
        "Медицинская тематика не обязательна. Если встретится здоровье, разметь как обычно. "
        "В отрицательных примерах используй суммы, даты мероприятий, номера заказов и артикулы. "
        "Чередуй разговорную речь и деловой стиль. Не оставляй ПДн без разметки.")


def task(k):
    return PROMPT.format((DEV | HOLDOUT)[k]) + SPEC


def source(k):
    return Path(f"assets/indirect95_{k}.txt")


def request(k):
    prompt = task(k)
    if source(k).exists():
        raise FileExistsError(k)
    with source(k).with_suffix(".jsonl").open("a", encoding="utf8") as log:
        print(json.dumps({"prompt":prompt}, ensure_ascii=False), file=log)
    with tempfile.TemporaryDirectory(prefix="fiction-") as work:
        if list(Path(work).iterdir()) or Path(work).resolve().is_relative_to(Path.cwd()):
            raise ValueError("Expected empty external temporary folder")
        proc = subprocess.run([shutil.which("node"),str(Path("deepseek_cli.mjs").resolve())],
                              cwd=work,input=prompt.encode(),capture_output=True,timeout=600)
    if proc.returncode:
        source(k).with_suffix(".log").write_bytes(proc.stderr)
        raise RuntimeError(f"CLI failed {k}")
    with source(k).open("xb") as f:
        f.write(proc.stdout)


def generate(keys):
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(request,keys))


if __name__ == "__main__":
    generate(DEV)
