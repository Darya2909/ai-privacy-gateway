from pathlib import Path
p=Path("precision95.py")
s=p.read_text(encoding="utf-8-sig").replace("    starts = {",'''    from speech95 import additions
    hits.extend(list(additions(s, hits, fmt.DATE)))
    starts = {''')
p.write_text(s,encoding="utf8")
p=Path('speech95.py')
p.write_text(p.read_text(encoding='utf-8-sig').replace(chr(173),''),encoding='utf8')
