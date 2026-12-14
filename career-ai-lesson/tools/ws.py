import sys, re
from lxml import etree
HP = '{http://www.hancom.co.kr/hwpml/2011/paragraph}'
root = etree.parse(sys.argv[1]).getroot()
top = root.findall(HP + 'p')
el = top[int(sys.argv[2])]

def ptxt(p):
    return ''.join(t.text or '' for t in p.iter(HP + 't'))

def objs(p):
    out = []
    for r in p.findall(HP + 'run'):
        for c in r:
            ln = etree.QName(c).localname
            if ln != 't':
                out.append(ln)
    return out

cont = el.find('.//' + HP + 'container')
for i, ch in enumerate(cont):
    ln = etree.QName(ch).localname
    if ln in ('rect', 'pic'):
        sz = ch.find(HP + "curSz"); off = ch.find(HP + 'offset')
        print(f'#{i} {ln} sz={sz.get("width")}x{sz.get("height")} off={off.get("x")},{off.get("y")}')
        dt = ch.find(HP + 'drawText')
        if dt is not None:
            for j, p in enumerate(dt.find(HP + 'subList').findall(HP + 'p')):
                print(f'   p{j} para={p.get("paraPrIDRef")} char={[r.get("charPrIDRef") for r in p.findall(HP+"run")]} objs={objs(p)} {ptxt(p)[:60]!r}')
                for tbl in p.iter(HP + 'tbl'):
                    print('     TBL', tbl.get('rowCnt'), tbl.get('colCnt'))
                    for tc in tbl.iter(HP + 'tc'):
                        a = tc.find(HP + 'cellAddr'); s = tc.find(HP + 'cellSpan'); cs = tc.find(HP + 'cellSz')
                        print(f'       C({a.get("rowAddr")},{a.get("colAddr")}) {s.get("rowSpan")}x{s.get("colSpan")} {cs.get("width")}x{cs.get("height")} np={len(tc.find(HP+"subList").findall(HP+"p"))} {" / ".join(ptxt(q) for q in tc.find(HP+"subList").findall(HP+"p"))!r}')
                    break
