from pathlib import Path
p=Path("precision95.py")
s=p.read_text(encoding="utf8").replace(r'пер\.|оф\.|лит\.',r'пер\.|оф\.|лит\.|бульвар').replace('            detail = fmt.DETAIL', '''            if pattern == fmt.CLINICAL:
                prefix = fmt.MODIFIER.search(s, max(0, m.start()-60), m.start())
                if prefix:
                    yield prefix.start(), m.end()
            detail = fmt.DETAIL''')
p.write_text(s,encoding="utf8")
