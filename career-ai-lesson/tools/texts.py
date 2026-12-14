import sys
from lxml import etree
HP = '{http://www.hancom.co.kr/hwpml/2011/paragraph}'
root = etree.parse(sys.argv[1]).getroot()
top = root.findall(HP + 'p')
for idx in map(int, sys.argv[2].split(',')):
    el = top[idx]
    print(f'===== P.{idx}')
    for t in el.iter(HP + 't'):
        anc = []
        a = t.getparent()
        while a is not None and a is not el:
            ln = etree.QName(a).localname
            if ln in ('container', 'rect', 'tbl', 'pic', 'drawText', 'tc', 'ellipse', 'polygon'):
                anc.append(ln)
            a = a.getparent()
        if (t.text or '').strip():
            print('/'.join(reversed(anc)), '|', repr(t.text))
    # list shapes in container with sizes
    for c in el.iter():
        ln = etree.QName(c).localname
        if ln in ('rect', 'pic', 'ellipse', 'polygon', 'line', 'container'):
            sz = c.find(HP + 'sz'); off = c.find(HP + 'offset')
            img = c.find('.//{http://www.hancom.co.kr/hwpml/2011/core}img') if ln == 'pic' else None
            print('  shape', ln, img.get('binaryItemIDRef') if img is not None else '', 'sz', sz.get('width') if sz is not None else '', sz.get('height') if sz is not None else '', 'off', off.get('x') if off is not None else '', off.get('y') if off is not None else '')
