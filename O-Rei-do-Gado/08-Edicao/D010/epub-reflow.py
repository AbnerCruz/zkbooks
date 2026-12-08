"""Reflow only simple, wide EPUB tables; fail rather than discard structure."""
from copy import deepcopy
from pathlib import Path
import sys
from zipfile import ZipFile
from lxml import etree as E

NS = "http://www.w3.org/1999/xhtml"
def q(name):
    return f"{{{NS}}}{name}"

def plain(e):
    return " ".join("".join(e.itertext()).split())

def transfer_nonlayout(src, dst):
    for name, value in src.attrib.items():
        if name not in {"class", "style"}:
            dst.set(name, value)

def reflow(table):
    hrows = table.findall(f"./{q('thead')}/{q('tr')}")
    if not hrows or len(hrows[0]) < 3:
        return 0, 0
    rowsof = lambda box: box.findall(q("tr"))
    bodies = table.findall(q("tbody"))
    heads = list(hrows[0])
    n = len(heads)
    rows = rowsof(bodies[0]) if len(bodies) == 1 else []
    if (len(hrows) != 1 or len(bodies) != 1 or not rows
            or any(e.tag not in {q("colgroup"), q("thead"), q("tbody")} for e in table)
            or any(e.get("rowspan", "1") != "1" or e.get("colspan", "1") != "1"
                   for e in table.iter())
            or any(e.tag != q("th") or len(e) or not plain(e)
                   or set(e.attrib)-{"style"} for e in heads)
            or any(len(r) != n or any(c.tag != q("td") for c in r) for r in rows)
            or any(set(e.attrib)-{"class","style"} for name in ("thead", "tbody","colgroup","col") for e in table.iter(q(name)))):
        raise ValueError("Tabela complexa; editar explicitamente sem descartar semântica")
    wrapper = E.Element(q("div"), {"class": "quadro-leitura"})
    transfer_nonlayout(table, wrapper)
    wrapper.tail = table.tail
    keys = [plain(h) for h in heads]
    if len(set(keys)) != n:
        raise ValueError("Cabeçalhos repetidos não identificam as colunas")
    for row in rows:
        dl = E.SubElement(wrapper, q("dl"), {"class": "linha-quadro"})
        transfer_nonlayout(row, dl)
        for k, cell in zip(keys, row):
            label = E.SubElement(dl, q("dt"))
            label.text = k
            value = E.SubElement(dl, q("dd"))
            transfer_nonlayout(cell, value)
            value.text = cell.text
            for nchild in cell:
                value.append(deepcopy(nchild))
            assert plain(cell)==plain(value)
            assert [(v.tag, dict(v.attrib)) for v in cell.iterdescendants()] == [
                (v.tag, dict(v.attrib)) for v in value.iterdescendants()]
    table.getparent().replace(table, wrapper)
    return len(rows), n * len(rows)

def build(source, out):
    if source.resolve() == out.resolve():
        raise ValueError("Use uma saída distinta do EPUB bruto")
    stats = [0, 0, 0]
    with ZipFile(source) as read, ZipFile(out, "w") as write:
        for entry in read.infolist():
            content = read.read(entry)
            if entry.filename.endswith(".xhtml"):
                root = E.fromstring(content)
                changed = False
                for table in root.findall(f".//{q('table')}"):
                    rows, cells = reflow(table)
                    if rows:
                        stats[0] += 1
                        stats[1] += rows
                        stats[2] += cells
                        changed = True
                if changed:
                    content = E.tostring(root, encoding="utf-8", xml_declaration=True)
            write.writestr(entry, content)
    print("quadros=%d linhas=%d células=%d" % tuple(stats))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("uso: epub-reflow.py ENTRADA.epub SAIDA.epub")
    build(Path(sys.argv[1]), Path(sys.argv[2]))
