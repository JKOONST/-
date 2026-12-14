import sys, re
from lxml import etree
p = sys.argv[1]
tree = etree.parse(p)
root = tree.getroot()
NS = {'hp': 'http://www.hancom.co.kr/hwpml/2011/paragraph'}
HP = '{http://www.hancom.co.kr/hwpml/2011/paragraph}'

def ptext(el):
    return ''.join(t.text or '' for t in el.iter(HP + 't'))

def walk(el, depth, path):
    for i, ch in enumerate(el):
        tag = etree.QName(ch).localname
        if tag == 'p':
            # direct text only (not inside nested tbl)
            direct = ''.join((t.text or '') for r in ch.findall(HP + 'run') for t in r.findall(HP + 't'))
            ctrls = [etree.QName(c).localname for r in ch.findall(HP + 'run') for c in r if etree.QName(c).localname not in ('t', 'secPr', 'ctrl')]
            print('  ' * depth + f'P{path}.{i} [{",".join(ctrls)}] {direct[:70]!r}')
            for r in ch.findall(HP + 'run'):
                for c in r:
                    ln = etree.QName(c).localname
                    if ln in ('tbl', 'pic', 'rect', 'container', 'drawText', 'ellipse'):
                        walk_obj(c, depth + 1, f'{path}.{i}')
        elif tag in ('subList',):
            walk(ch, depth, path)

def walk_obj(o, depth, path):
    ln = etree.QName(o).localname
    if ln == 'tbl':
        print('  ' * depth + f'TBL rows={o.get("rowCnt")} cols={o.get("colCnt")}')
        for tr in o.findall(HP + 'tr'):
            for tc in tr.findall(HP + 'tc'):
                a = tc.find(HP + 'cellAddr'); s = tc.find(HP + 'cellSpan')
                sl = tc.find(HP + 'subList')
                txt = ' / '.join(ptext(pp)[:40] for pp in sl.findall(HP + 'p'))
                print('  ' * (depth + 1) + f'C({a.get("rowAddr")},{a.get("colAddr")}) span{s.get("rowSpan")}x{s.get("colSpan")} np={len(sl.findall(HP+"p"))}: {txt[:150]!r}')
                # nested objects
                for pp in sl.findall(HP + 'p'):
                    for r in pp.findall(HP + 'run'):
                        for c in r:
                            if etree.QName(c).localname in ('tbl', 'pic', 'rect', 'container'):
                                walk_obj(c, depth + 2, path)
    elif ln == 'pic':
        img = o.find('.//{http://www.hancom.co.kr/hwpml/2011/core}img')
        sz = o.find(HP + 'sz')
        print('  ' * depth + f'PIC {img.get("binaryItemIDRef") if img is not None else "?"} {sz.get("width") if sz is not None else ""}x{sz.get("height") if sz is not None else ""}')
    else:
        print('  ' * depth + f'{ln.upper()}')
        dt = o.find(HP + 'drawText')
        if dt is not None:
            sl = dt.find(HP + 'subList')
            print('  ' * (depth+1) + 'text: ' + ' / '.join(ptext(pp)[:50] for pp in sl.findall(HP + 'p')))
        for c in o.iter():
            if c is not o and etree.QName(c).localname in ('pic',):
                walk_obj(c, depth + 1, path)

walk(root, 0, '')
