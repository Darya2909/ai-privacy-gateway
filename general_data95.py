"""Second round with new development and prospective tests."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import json
import shutil
import subprocess
from generate_deepseek import PROMPT
from indirect_data95 import SPEC

DEV = dict(u="администрация ярмарки ремёсел, выдача аккредитаций, заявления участников, заявки и пропуска",
           v="кружки, творческие конкурсы и школьные поездки, документы участников, работа педагогов",
           w="сообщения по телефону, курьеры и выезды на дом, соседи и родственники")
HOLDOUT = dict(x="организаторы городского фестиваля науки, добровольцы, заявки и проход посетителей",
               y="сотрудники небольшого почтового отделения, выдача посылок, доставка корреспонденции")
RULES = (" Отмечай каждый повтор значения, включая одиночные имена. Не включай в теги "
         "подписи полей, предшествующие значениям, инструкцию отправителя или продолжение предложения. "
         "Каждое значение, включая номер документа с серией, размечай полностью. "
         "В косвенных описаниях отмечай также человека и все уточняющие его признаки.")


def task(k):
    return PROMPT.format((DEV | HOLDOUT)[k])+SPEC+RULES


def source(k):
    return Path(f"assets/general95_{k}.txt")


def request(k):
    prompt=task(k)
    if source(k).exists():
        raise FileExistsError(k)
    with source(k).with_suffix(".jsonl").open("a",encoding="utf8") as log:
        print(json.dumps({"prompt":prompt},ensure_ascii=False),file=log)
    with tempfile.TemporaryDirectory(prefix="fiction-") as work:
        if list(Path(work).iterdir()) or Path(work).resolve().is_relative_to(Path.cwd()):
            raise ValueError("Expected empty external temporary folder")
        proc=subprocess.run([shutil.which("node"),str(Path("deepseek_cli.mjs").resolve())],
                            cwd=work,input=prompt.encode(),capture_output=True,timeout=600)
    if proc.returncode:
        source(k).with_suffix(".log").write_bytes(proc.stderr)
        raise RuntimeError(f"CLI failed {k}")
    with source(k).open("xb") as f:
        f.write(proc.stdout)


def generate(keys):
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(request,keys))


if __name__=="__main__":
    generate(DEV)
