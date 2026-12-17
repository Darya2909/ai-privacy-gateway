from pathlib import Path
p=Path("generate_deepseek.py")
s=p.read_text(encoding="utf8").replace('TOPICS = {','''TOPICS = {
    "i": "переписка небольших театров и зрителей, прокат костюмов, билеты, организация гастролей. Имена в разных падежах с опечатками, инициалы, адреса, контакты, документы и банковские реквизиты, здоровье, описания без имени, третьи лица",
    "j": "заявки городских садоводов и цветочных питомников, клубы по интересам. Смешай имена с опечатками, инициалы, адреса, контакты, документы РФ и банковские реквизиты, косвенную идентификацию, третьих лиц и медицинские обстоятельства",
    "k": "разговоры и письма работников фотостудий, клиентов, выпускников и организаторов выставок. Фамилии с опечатками, инициалы, контакты, документы, банковские реквизиты, адреса, сведения о здоровье, третьи лица и косвенные признаки",
''').replace('key in "fgh"','key in "fghijk"')
p.write_text(s,encoding="utf8")
p=Path("blind95.py")
s=p.read_text(encoding="utf8").replace('def validate():','def validate(keys="fgh"):').replace('for k in "abcde":','for k in ("abcdefgh" if keys=="ijk" else "abcde"):').replace('for key in "fgh":','for key in keys:').replace('def run(first=False, check=False):','def run(first=False, check=False, keys="fgh"):').replace('report = validate()','report = validate(keys)').replace('    if first:\n','    if first:\n        if keys != "ijk": raise ValueError("First round already recorded")\n').replace('    if first and dest.exists():','''    if keys=="ijk":
        dest=Path("results/independent95_first.json" if first else "results/independent95.json")
    if first and dest.exists():''').replace('    parser.add_argument("--first"', '    parser.add_argument("--keys", choices=["fgh","ijk"], default="fgh")\n    parser.add_argument("--first"')
p.write_text(s,encoding="utf8")
p=Path("verify_context95.py")
s=p.read_text(encoding="utf8").replace('    raise SystemExit(0 if original_ok and deepseek_ok else 1)','''    from blind95 import run
    regression_ok = run(keys="fgh")
    independent_ok = run(keys="ijk")
    raise SystemExit(0 if original_ok and deepseek_ok and regression_ok and independent_ok else 1)''')
p.write_text(s,encoding="utf8")
