"""Write each claim's text from claims.json into the elements of index.html that carry data-claim="Cn"."""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
PAGE = os.path.join(HERE, "..", "index.html")
TAGGED = re.compile(r'(<(p|li|span)\b[^>]*\bdata-claim="(C\d+)"[^>]*>)(.*?)(</\2>)', re.S)


def main():
    claims = {c["id"]: c["text"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    page = open(PAGE, encoding="utf-8").read()
    missing = sorted({m.group(3) for m in TAGGED.finditer(page)} - set(claims))
    if missing:
        raise SystemExit(f"index.html tags claims not in claims.json: {missing}")
    filled = TAGGED.sub(lambda m: m.group(1) + html.escape(claims[m.group(3)], quote=False) + m.group(5), page)
    if filled != page:
        open(PAGE, "w", encoding="utf-8").write(filled)
    print("filled", len(TAGGED.findall(filled)), "claim sentences in index.html")


if __name__ == "__main__":
    main()
