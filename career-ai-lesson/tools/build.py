# -*- coding: utf-8 -*-
"""수업안틀_피드백반영.hwpx 양식에 '내 꿈 더빙툰 만들기' 내용을 채워 새 hwpx를 만든다.
usage: python3 -I build.py <extracted_template_dir> <comic.png> <out.hwpx>
"""
import sys, os, copy, re, shutil, zipfile, struct
from lxml import etree

SRC, COMIC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
HP = '{http://www.hancom.co.kr/hwpml/2011/paragraph}'
HC = '{http://www.hancom.co.kr/hwpml/2011/core}'

tree = etree.parse(os.path.join(SRC, 'Contents/section0.xml'))
root = tree.getroot()
TOP = root.findall(HP + 'p')          # 원본 최상위 문단 목록 (인덱스 고정용)

# ---------------- 공통 도우미 ----------------
_id = [1900000000]
def renumber(el):
    for e in el.iter():
        ln = etree.QName(e).localname
        if ln == 'p':
            continue
        if e.get('id') and e.get('id').isdigit() and ln in ('tbl', 'pic', 'rect', 'container', 'ellipse', 'line', 'polygon', 'curve', 'arc'):
            _id[0] += 1; e.set('id', str(_id[0]))
        if e.get('instid'):
            _id[0] += 1; e.set('instid', str(_id[0]))

def strip_lseg(el):
    for l in list(el.iter(HP + 'linesegarray')):
        l.getparent().remove(l)

def direct_ts(p):
    return [t for r in p.findall(HP + 'run') for t in r.findall(HP + 't')]

def drop_fields(p):
    for r in p.findall(HP + 'run'):
        for c in list(r):
            if etree.QName(c).localname == 'ctrl' and (c.find(HP + 'fieldBegin') is not None or c.find(HP + 'fieldEnd') is not None):
                r.remove(c)

def set_ptext(p, text):
    drop_fields(p)
    ts = direct_ts(p)
    if not ts:
        runs = p.findall(HP + 'run')
        if not runs:
            r = etree.SubElement(p, HP + 'run'); r.set('charPrIDRef', '0')
            p.remove(r); p.insert(0, r)
        else:
            r = runs[0]
        t = etree.SubElement(r, HP + 't'); ts = [t]
    full = lambda t: ''.join(t.itertext())
    target = next((t for t in ts if full(t).strip()), ts[-1])
    for t in ts:
        if t is target or full(t).strip() or len(t):
            for ch in list(t):
                t.remove(ch)
            t.text = ''
    target.text = text
    # 텍스트만 있는 나머지 run 의 빈 t 정리는 하지 않음(서식 유지)
    strip_lseg(p)
    return p

def ptxt(p):
    return ''.join(t.text or '' for t in p.iter(HP + 't'))

def has_obj(p, name, img=None):
    for r in p.findall(HP + 'run'):
        for c in r:
            if etree.QName(c).localname == name:
                if img is None:
                    return True
                i = c.find('.//' + HC + 'img')
                if i is not None and i.get('binaryItemIDRef') == img:
                    return True
    return False

def cell(tbl, r, c):
    for tc in tbl.iter(HP + 'tc'):
        if tc.getparent().getparent() is not tbl:
            continue
        a = tc.find(HP + 'cellAddr')
        if a.get('rowAddr') == str(r) and a.get('colAddr') == str(c):
            return tc.find(HP + 'subList')
    raise KeyError((r, c))

def first_tbl(el):
    for r in el.findall(HP + 'run'):
        for c in r:
            if etree.QName(c).localname == 'tbl':
                return c
    return el.find('.//' + HP + 'tbl')

def set_lines(sub, lines, proto=None):
    """subList 안 문단을 lines 로 교체 (proto 문단 서식 복제)."""
    ps = sub.findall(HP + 'p')
    proto = proto if proto is not None else ps[0]
    proto = copy.deepcopy(proto)
    for p in ps:
        sub.remove(p)
    for line in lines:
        np_ = copy.deepcopy(proto)
        set_ptext(np_, line)
        renumber(np_)
        sub.append(np_)

def set_box(p, lines):
    """1x1 표가 들어 있는 문단의 표 내용 교체."""
    tbl = p.find('.//' + HP + 'tbl')
    sub = cell(tbl, 0, 0)
    ps = sub.findall(HP + 'p')
    set_lines(sub, lines, ps[1] if len(ps) > 1 and lines and lines[0].startswith('<') is False else ps[0])
    # 첫 줄(제목줄) 서식은 원래 첫 문단 서식을 유지
    if len(ps) > 1 and lines and lines[0].startswith('<'):
        newps = sub.findall(HP + 'p')
        for i, q in enumerate(newps[1:], 1):
            repl = copy.deepcopy(ps[1]); set_ptext(repl, lines[i]); renumber(repl)
            sub.replace(q, repl)
    strip_lseg(p)

# ---------------- 1. 표지 ----------------
cover = TOP[16]
cont = cover.find('.//' + HP + 'container')
for rect in cont.findall(HP + 'rect'):
    sub = rect.find(HP + 'drawText/' + HP + 'subList')
    txt = ''.join(ptxt(p) for p in sub.findall(HP + 'p'))
    if '대상' in txt and sub.find('.//' + HP + 'tbl') is not None:
        tbl = sub.find('.//' + HP + 'tbl')
        set_lines(cell(tbl, 0, 1), ['중학교 2~3학년'])
        set_lines(cell(tbl, 1, 1), ['인공지능교육(중등)'])
        set_lines(cell(tbl, 2, 1), ['창체(진로활동), 정보, 미술, 국어'])
        set_lines(cell(tbl, 3, 1), ['• AI 에이전트와 진로 인터뷰하고 진로 로드맵 세우기',
                                    '• 나의 진로를 4컷 더빙툰으로 만들어 공유하기'])
        set_lines(cell(tbl, 4, 1), ['• 마주온 AI 에이전트, 클로바더빙(또는 직접 녹음)',
                                    '• 마주온 보드, 커리어넷'])
        strip_lseg(rect)
    elif '실생활에 도움을' in txt:
        set_lines(sub, ['내 꿈 더빙툰 만들기', '(마주온 AI 에이전트 활용)'])

# ---------------- 2. Ⅰ. 수업 개요 ----------------
ov = first_tbl(TOP[31])
set_lines(cell(ov, 0, 2), ['내 꿈 더빙툰 만들기 (마주온 AI 에이전트 활용)'])
set_lines(cell(ov, 1, 2), ['AI 에이전트, 생성형 AI(이미지·음성)'])
set_lines(cell(ov, 2, 2), [
    ' 생성형 AI는 질문에 답하는 도구를 넘어, 목표를 받아 여러 단계를 스스로 이어 가며 돕는 ‘AI 에이전트’로 발전하고 있다. 학생들은 AI 에이전트를 진로 탐색의 조력자로 활용하되, 그 답을 비판적으로 검증하고 최종 결정은 스스로 내리는 경험이 필요하다.',
    ' 본 수업에서는 충남 교육 플랫폼 마주온의 AI 에이전트와 대화하며 나의 흥미·강점·가치를 찾고, AI의 직업 추천을 공식 자료로 확인하여 진로 로드맵을 세운다(1차시 기초). 이어서 로드맵을 4컷 만화로 만들고 목소리를 입힌 ‘내 꿈 더빙툰’으로 표현한다(2차시 활용: 기본·응용·심화). 모든 학생이 작품을 완성하는 성공 경험을 통해 사고력과 문제처리능력을 함께 기르고자 한다.'])
set_lines(cell(ov, 3, 2), [
    '• AI 에이전트와 대화하여 나의 흥미·강점·가치를 찾고, AI의 추천을 검증하여 진로 로드맵을 세울 수 있다.',
    '• 진로 로드맵을 4컷 더빙툰으로 표현하고, AI 윤리를 지키며 공유할 수 있다.'])
check_proto = copy.deepcopy(cell(ov, 5, 4).findall(HP + 'p')[0])
empty_proto = copy.deepcopy(cell(ov, 5, 3).findall(HP + 'p')[0])
for c in range(2, 11):
    sub = cell(ov, 5, c)
    for p in sub.findall(HP + 'p'):
        sub.remove(p)
    np_ = copy.deepcopy(check_proto if c in (2, 6, 7, 8) else empty_proto)
    strip_lseg(np_)
    sub.append(np_)
set_lines(cell(ov, 6, 2), ['창체(진로활동), 정보, 미술, 국어'])
set_lines(cell(ov, 7, 2), ['[활동1] AI 에이전트와 진로 인터뷰하기 (1차시 기초)',
                           '[활동2] AI 팩트체크로 나의 진로 로드맵 세우기 (1차시 기초)',
                           '[활동3] 내 꿈 더빙툰 만들기: 기본·응용·심화 (2차시 활용)'])
set_lines(cell(ov, 8, 2), ['※ 2015 개정 교육과정 적용 학년(중3)은 학교 교육과정의 정보·국어·미술 관련 성취기준을 확인하여 기재한다.'])
set_lines(cell(ov, 9, 2), [
    '[9정04-04] 인공지능 시스템으로 해결 가능한 문제를 발견하고, 문제 해결에 적합한 인공지능 시스템을 적용한다.',
    '[9정04-05] 인공지능 학습에 필요한 데이터의 수집과 활용에서 나타날 수 있는 문제를 살펴보고, 법적, 사회적, 윤리적으로 타당한 해결 방안을 제시한다.'])
strip_lseg(TOP[31])

# ---------------- 3. Ⅱ. 교수·학습과정안 (1차시 / 2차시) ----------------
HEAD_P, PROC_P = TOP[32], TOP[33]
head2 = copy.deepcopy(HEAD_P); proc2 = copy.deepcopy(PROC_P)
renumber(head2); renumber(proc2)
# 2차시 머리표에는 섹션 제목 그림을 빼고 새 쪽에서 시작
for r in head2.findall(HP + 'run'):
    for c in list(r):
        if etree.QName(c).localname == 'container':
            r.remove(c)
head2.set('pageBreak', '1')
PROC_P.addnext(head2); head2.addnext(proc2)

def fill_head(p, subj, cha, topic, goals, stu, tea):
    t = first_tbl(p)
    set_lines(cell(t, 0, 2), [subj]); set_lines(cell(t, 0, 4), ['중2~3']); set_lines(cell(t, 0, 6), [cha])
    set_lines(cell(t, 1, 2), [topic]); set_lines(cell(t, 2, 2), goals)
    set_lines(cell(t, 3, 2), [stu]); set_lines(cell(t, 4, 2), [tea])
    strip_lseg(p)

fill_head(HEAD_P, '창체(진로), 정보, 국어', '1/2차시', 'AI 에이전트와 나의 진로 설계하기 (기초)',
          ['• AI 에이전트와 단계별로 대화하여 나의 흥미·강점·가치를 찾을 수 있다.',
           '• AI의 직업 추천을 공식 자료로 확인하고 나의 진로 로드맵을 세울 수 있다.'],
          '1인 1기기(크롬북·태블릿), 마주온 학생 계정, 필기도구',
          '활동지 01·02, 프롬프트 카드, 수업 PPT, 전자칠판')
fill_head(head2, '창체(진로), 정보, 미술, 국어', '2/2차시', '내 꿈 더빙툰 만들기 (활용: 기본·응용·심화)',
          ['• 나의 진로 로드맵을 기승전결이 있는 4컷 더빙툰으로 표현할 수 있다.',
           '• 생성형 AI 산출물의 저작권·개인정보 원칙을 지키며 작품을 공유할 수 있다.'],
          '1인 1기기, 이어폰·마이크, 1차시 활동지 02',
          '활동지 03, 예시 더빙툰, 수업 PPT, 칭찬 스티커')

# 과정안 문단 원형(prototype) 수집
T0 = first_tbl(PROC_P)
act = cell(T0, 2, 1).findall(HP + 'p')
PROTO = {}
for p in act:
    if 'H' not in PROTO and has_obj(p, 'pic', 'image3'):
        PROTO['H'] = copy.deepcopy(p)
    elif 'BOX' not in PROTO and has_obj(p, 'tbl'):
        PROTO['BOX'] = copy.deepcopy(p)
    elif 'B' not in PROTO and has_obj(p, 'pic', 'image4'):
        PROTO['B'] = copy.deepcopy(p)
    elif 'S' not in PROTO and ptxt(p).strip().startswith('-') and not has_obj(p, 'pic'):
        PROTO['S'] = copy.deepcopy(p)
side = cell(T0, 2, 2).findall(HP + 'p')
SIDE = {'▶': next(copy.deepcopy(p) for p in side if ptxt(p).strip().startswith('▶')),
        '★': next(copy.deepcopy(p) for p in side if ptxt(p).strip().startswith('★')),
        '': next(copy.deepcopy(p) for p in side if not ptxt(p).strip())}
stage_proto = copy.deepcopy(cell(T0, 1, 0).findall(HP + 'p'))
assert set(PROTO) == {'H', 'B', 'S', 'BOX'}, PROTO.keys()

def build_activity(sub, items):
    for p in sub.findall(HP + 'p'):
        sub.remove(p)
    for kind, val in items:
        p = copy.deepcopy(PROTO[kind])
        if kind == 'H':
            title, mins = val
            set_ptext(p, ' ' + title + ' ')
            for rect in p.iter(HP + 'rect'):
                for q in rect.find(HP + 'drawText/' + HP + 'subList').findall(HP + 'p'):
                    set_ptext(q, mins)
        elif kind == 'B':
            set_ptext(p, ' ' + val)
        elif kind == 'S':
            set_ptext(p, '  - ' + val)
        elif kind == 'BOX':
            tbl = p.find('.//' + HP + 'tbl')
            bsub = cell(tbl, 0, 0)
            bps = bsub.findall(HP + 'p')
            head_proto, body_proto = bps[0], bps[1] if len(bps) > 1 else bps[0]
            for q in bps:
                bsub.remove(q)
            for i, line in enumerate(val):
                q = copy.deepcopy(head_proto if (i == 0 and line.startswith('<')) else body_proto)
                set_ptext(q, line); bsub.append(q)
        strip_lseg(p); renumber(p)
        sub.append(p)

def build_side(sub, lines):
    for p in sub.findall(HP + 'p'):
        sub.remove(p)
    for line in lines:
        key = line[:1] if line[:1] in ('▶', '★') else ''
        p = copy.deepcopy(SIDE[key])
        if line:
            set_ptext(p, line)
        strip_lseg(p); renumber(p)
        sub.append(p)

def build_stage(sub, a, b):
    for p in sub.findall(HP + 'p'):
        sub.remove(p)
    for proto, txt in zip(stage_proto, (a, b)):
        p = copy.deepcopy(proto); set_ptext(p, txt); sub.append(p)

def fill_proc(p, rows):
    t = first_tbl(p)
    for (r, stage, act_items, side_lines) in rows:
        if stage:
            build_stage(cell(t, r, 0), *stage)
        build_activity(cell(t, r, 1), act_items)
        build_side(cell(t, r, 2), side_lines)
    strip_lseg(p)

fill_proc(PROC_P, [
    (1, ('도입', '(5’)'), [
        ('H', ('AI 에이전트 만나기', '5분')),
        ('B', '‘10년 뒤 나는 어디서 무엇을 하고 있을까?’ 3초 답하기 게임'),
        ('B', '같은 질문을 검색창과 마주온 AI 에이전트에 입력해 비교하기'),
        ('S', '검색은 링크 목록, AI 에이전트는 되묻고·정리하고·다음 단계를 제안'),
        ('B', '학습문제 파악하기'),
        ('BOX', ['- AI 에이전트와 대화하며 나의 흥미·강점·가치를 찾기',
                 '- AI의 직업 추천을 확인하여 나의 진로 로드맵 세우기']),
    ], ['▶수업 PPT, 마주온 화면', '', '★AI 에이전트를 ‘목표를 받아 여러 단계를 스스로 이어 가며 돕는 AI’로 간단히 정의한다.']),
    (2, ('전개', '(35’)'), [
        ('H', ('[활동 1] 좋은 질문 레시피 익히기', '8분')),
        ('B', '프롬프트 5단계 알아보기'),
        ('S', '① 역할 ② 내 상황 ③ 원하는 것 ④ 조건 ⑤ 되묻기 요청'),
        ('B', '나쁜 질문과 좋은 질문 비교하기'),
        ('BOX', ['<질문 비교 예시>',
                 ' - 나쁜 질문: “내 꿈 추천해 줘.”',
                 ' - 좋은 질문: “너는 진로 상담 선생님이야. 나는 중2이고 그림과 동물을 좋아해. 어울리는 직업 3개를 이유와 함께 알려 줘. 답하기 전에 나에게 질문을 2개 먼저 해 줘.”']),
        ('B', 'AI가 답을 만드는 원리 한 줄로 이해하기'),
        ('S', 'AI는 앞 문장을 보고 가장 그럴듯한 다음 말을 고른다 → 맥락을 줄수록 나에게 맞는 답'),
    ], ['▶프롬프트 카드', '▶수업 PPT', '', '★이름·학교·연락처 등 개인정보는 입력하지 않기로 약속한다.']),
    (3, None, [
        ('H', ('[활동 2] AI 에이전트와 진로 인터뷰하기', '15분')),
        ('B', '“나를 인터뷰해 줘. 질문은 한 번에 하나씩!” 요청하기'),
        ('B', '대화하며 흥미·강점·가치 키워드 기록하기'),
        ('B', '키워드를 바탕으로 어울리는 직업 3개와 이유 요청하기'),
        ('S', '추천이 뻔하면 “잘 알려지지 않은 직업 3개 더” 요청하기'),
        ('B', 'AI가 나에 대해 모르는 점 생각해 보기'),
    ], ['▶활동지 01', '▶마주온 AI 에이전트', '', '★‘좋아하는 게 없다’는 학생에게는 ‘최근 시간 가는 줄 몰랐던 순간’으로 질문을 바꾸어 준다.', '',
        '★추천에 성별 고정관념이 보이면 발견한 학생을 칭찬하고 함께 이야기 나눈다.']),
    (4, None, [
        ('H', ('[활동 3] AI 팩트체크와 나의 진로 로드맵', '12분')),
        ('B', '추천 직업 1개를 커리어넷 등 공식 진로 정보로 확인하기'),
        ('S', '하는 일·필요한 능력·되는 방법을 AI 설명과 비교하기'),
        ('B', '‘중학교–고등학교–20대’ 3단계 로드맵 요청하기'),
        ('B', 'AI의 제안을 내 상황에 맞게 고쳐 쓰기'),
        ('B', '나의 진로 한 문장 완성하기'),
    ], ['▶활동지 02', '▶커리어넷', '', '★AI 답을 그대로 옮겨 적지 않고, 실제로 할 수 있는 일로 고쳐 쓰게 한다.', '',
        '★완성한 로드맵은 2차시 더빙툰 대본의 바탕이 되므로 학생이 보관한다.']),
    (5, ('추가활동', '(과제)'), [
        ('H', ('[추가활동] 가족과 함께 로드맵 다듬기 (가정 연계)', '과제')),
        ('B', '가족에게 나의 진로 로드맵을 1분 동안 소개하기'),
        ('B', '가족이 해 준 조언 1가지를 로드맵에 덧붙이기'),
        ('BOX', ['<가족 인터뷰 질문 예시>',
                 ' - “제가 어릴 때 시간 가는 줄 모르고 했던 일은 뭐였어요?”',
                 ' - “제가 잘한다고 느꼈던 순간이 있었나요?”']),
    ], ['★AI가 모르는 ‘나’를 가족의 눈으로 보완하도록 안내한다.']),
    (6, ('정리', '(5’)'), [
        ('H', ('학습내용 정리하기', '5분')),
        ('B', '짝에게 로드맵을 1분 소개하고 ‘멋진 점’ 1가지 말해 주기'),
        ('B', 'AI가 도와준 것과 내가 결정한 것 구분해 말하기'),
        ('B', '차시 예고: 다음 시간에는 이 로드맵으로 ‘내 꿈 더빙툰’ 만들기'),
    ], ['★“AI는 지도를 그려 주고, 길은 내가 걷는다.”는 메시지로 마무리한다.']),
])

fill_proc(proc2, [
    (1, ('도입', '(5’)'), [
        ('H', ('예시 더빙툰 감상하기', '5분')),
        ('B', '예시 더빙툰 「하늘이의 꿈 찾기」를 보고 들으며 감상하기'),
        ('B', '각 컷의 역할(기·승·전·결) 찾기'),
        ('B', '학습문제 파악하기'),
        ('BOX', ['- 나의 진로 로드맵을 4컷 더빙툰으로 만들기',
                 '- AI 윤리를 지키며 작품을 공유하기']),
    ], ['▶예시 더빙툰(참고자료)', '', '★1컷과 4컷의 표정 변화, 3컷의 ‘확인’ 장면에 주목하게 한다.']),
    (2, ('전개', '(30’)'), [
        ('H', ('[활동 1] 기본: 콘티 짜고 4컷 이미지 만들기', '12분')),
        ('B', '1차시 로드맵을 보고 4컷 장면과 대사 정하기'),
        ('B', '캐릭터 고정 문장 만들기'),
        ('S', '예) 단발머리 중학생, 남색 교복, 둥근 얼굴, 귀여운 웹툰 그림체, 글자 없음'),
        ('B', '마주온 AI 에이전트에게 컷별 그림 요청하기'),
        ('S', '캐릭터 고정 문장 + 장면 설명 + “글자는 넣지 마”'),
        ('B', '말풍선은 직접 편집하여 넣기'),
    ], ['▶활동지 03', '▶마주온 AI 에이전트', '', '★실존 인물·유명 캐릭터 이름을 프롬프트에 넣지 않는다.', '',
        '★AI 그림 속 글자는 깨지기 쉬우므로 말풍선은 직접 넣는다.']),
    (3, None, [
        ('H', ('[활동 2] 응용: 목소리 입히기', '10분')),
        ('B', '컷별 대사·내레이션 대본 다듬기'),
        ('B', '목소리 입히기 방법 선택하기'),
        ('BOX', ['<목소리 입히기 방법>',
                 ' - 내 목소리: 기기의 녹음 기능으로 직접 녹음하기',
                 ' - AI 목소리: 클로바더빙에 대본을 입력하고 목소리 고르기']),
        ('B', '4컷 이미지에 음성을 붙여 미리 보기'),
    ], ['▶이어폰·마이크', '▶클로바더빙(마주온 연계)', '', '★클로바더빙 사용 가능 여부는 수업 전 교사 계정으로 확인하고, 어려우면 직접 녹음으로 진행한다.', '',
        '★실존 인물의 목소리를 흉내 내지 않는다.']),
    (4, None, [
        ('H', ('[활동 3] 심화: 더빙툰 완성하고 공유하기', '8분')),
        ('B', '장면 전환·배경음·효과음 더하기'),
        ('B', '30초 내외의 더빙툰 영상으로 내보내기'),
        ('B', 'AI 생성 표기 넣기'),
        ('S', '예) 그림: 마주온 AI 에이전트 생성 / 목소리: 클로바더빙'),
        ('B', '마주온 보드에 작품 올리기'),
    ], ['▶마주온 보드', '', '★기본 활동을 마친 학생부터 응용·심화로 넘어가며, 수준은 학생이 스스로 고른다.', '',
        '★친구 작품을 허락 없이 캡처하거나 외부에 올리지 않는다.']),
    (5, ('추가활동', '(선택)'), [
        ('H', ('[추가활동] 학교급 연계: 고등학교 과목 선택 로드맵', '선택')),
        ('B', 'AI 에이전트에게 내 진로와 관련된 고등학교 과목 묻기'),
        ('B', '고교학점제 과목 선택 안내 자료로 확인하기'),
        ('BOX', ['<학교급 연계 예시>',
                 ' - 초등: ‘내가 좋아하는 것’ 그림책 만들기',
                 ' - 중학교: 내 꿈 더빙툰 만들기(본 수업)',
                 ' - 고등학교: 진로 맞춤 과목 선택 로드맵 작성하기']),
    ], ['★중3 진로연계학기에 운영하면 고1 과목 선택 상담 자료로 이어서 활용할 수 있다.']),
    (6, ('정리', '(10’)'), [
        ('H', ('더빙툰 시사회와 성찰', '10분')),
        ('B', '마주온 보드에서 친구 작품을 감상하고 칭찬 댓글 남기기'),
        ('B', 'AI 윤리·저작권 체크리스트로 내 작품 점검하기'),
        ('B', '‘AI가 도와준 것 / 내가 직접 한 것’ 한 줄 성찰 쓰기'),
    ], ['★칭찬 스티커(이야기·그림·목소리) 3종으로 모든 학생이 성공 경험을 갖게 한다.']),
])

# ---------------- 4. 활동지 (01~03, 학생용 + 예시 답안) ----------------
STU, ANS = TOP[34], TOP[35]
sheets = [
    dict(no='01', title='AI와 진로 인터뷰해요.', head=' 나를 알아보는 AI 인터뷰',
         q1=' 1. AI 에이전트에게 나를 인터뷰해 달라고 하고, 찾은 키워드를 기록해 봅시다.',
         groups=[('흥미', ['예)시간 가는', '줄 모르는 일']), ('강점', ['예)잘한다는', '말을 들은 일']), ('가치', ['예)일할 때', '중요한 것'])],
         r1='AI의 질문', r2=['나의 답', '(키워드)'],
         ans=[('최근에 시간 가는 줄 모르고 했던 일이 있나요?', '강아지 그림 그리기, 동물 다큐 보기 → 그림, 동물'),
              ('친구들이 ‘너 이거 잘한다’고 말해 준 것은?', '친구 표정 변화를 잘 알아챈다 → 관찰력, 공감'),
              ('일할 때 가장 중요하게 생각하는 것은?', '남을 돕는 것, 좋아하는 일을 하는 것 → 도움, 즐거움')],
         q2=' 2. AI가 추천한 직업 3가지와 추천 이유를 적어 봅시다.',
         a2='① 동물 일러스트레이터(그림·동물 흥미) ② 수의사(동물을 돕는 가치) ③ 의료 일러스트레이터(관찰력)',
         q3=' 3. AI가 나에 대해 모르는 점은 무엇일까요? AI의 추천을 그대로 믿으면 안 되는 까닭은 무엇일까요?',
         a3='AI는 내 실제 경험과 환경을 다 알지 못하고, 그럴듯하지만 틀린 정보를 말할 수 있어 공식 자료로 확인해야 한다.'),
    dict(no='02', title='AI 팩트체크로 로드맵 세우기', head=' AI 팩트체크와 나의 진로 로드맵',
         q1=' 1. AI가 제안한 진로 로드맵을 내 상황에 맞게 고쳐 써 봅시다.',
         groups=[('중학교', ['예)지금', '할 일']), ('고등학교', ['예)과목·', '활동']), ('20대', ['예)미래의', '나'])],
         r1='AI의 제안', r2=['내가 고친', '계획'],
         ans=[('매일 동물 크로키 1장 그리기, 미술 동아리 가입', '주 3회 반려견 크로키, 미술 작품 포트폴리오 모으기'),
              ('미술·생명과학 과목 선택, 포트폴리오 준비', '미술 창작·생명과학 과목 선택, 그림 공모전 1회 도전'),
              ('디자인·일러스트 전공, 공모전 도전', '일러스트를 공부하고 동물 그림책 작가로 활동하기')],
         q2=' 2. 추천 직업 1개를 커리어넷에서 확인하고, AI 설명과 다른 점을 적어 봅시다.',
         a2='AI는 미술 전공이 꼭 필요하다고 했지만, 공식 자료를 보니 여러 경로가 있고 꾸준한 포트폴리오가 중요했다.',
         q3=' 3. 나의 진로 한 문장: “나는 ___을 좋아하고 ___을 잘하는, ___ 사람이 될 거야.”',
         a3='나는 동물과 그림을 좋아하고 관찰을 잘하는, 그림으로 동물을 알리는 사람이 될 거야.'),
    dict(no='03', title='내 꿈 더빙툰 콘티 짜기', head=' 내 꿈 더빙툰 콘티와 더빙 대본',
         q1=' 1. 컷별 장면(그림 요청)과 대사(더빙 대본)를 정해 봅시다.',
         groups=[('1컷(기)', ['고민하는', '처음의 나']), ('2·3컷(승·전)', ['AI와 대화,', '확인하기']), ('4컷(결)', ['꿈을 이룬', '미래의 나'])],
         r1='장면', r2=['대사·', '더빙 대본'],
         ans=[('책상에서 진로 조사서를 보며 고민하는 중학생', '(내레이션) 장래 희망 칸… 뭐라고 쓰지?'),
              ('태블릿 속 AI와 대화하고, 돋보기로 직업 정보를 확인하는 장면', '“나를 인터뷰해 줘!” / “진짜 있는 직업이네! 직접 확인해 봤어.”'),
              ('15년 후 작업실에서 강아지 그림을 그리는 어른이 된 나', '“AI는 지도를 그려 줬고, 길은 내가 걸어왔지!”')],
         q2=' 2. 캐릭터 고정 문장과 목소리를 정해 봅시다. (□ 내 목소리  □ AI 목소리)',
         a2='단발머리 중학생, 남색 교복, 둥근 얼굴, 귀여운 웹툰 그림체, 글자 없음 / 대사는 내 목소리, 내레이션은 AI 목소리',
         q3=' 3. 공유 전 점검: 개인정보를 넣지 않았나요? AI 생성 표기를 했나요? 유명 캐릭터·실존 인물을 흉내 내지 않았나요?',
         a3='☑ 개인정보 입력 안 함  ☑ ‘그림: 마주온 AI 에이전트 / 목소리: 클로바더빙’ 표기  ☑ 직접 만든 캐릭터 사용'),
]

def fill_sheet(p, s, answer):
    cont = p.find('.//' + HP + 'container')
    for rect in cont.findall(HP + 'rect'):
        sub = rect.find(HP + 'drawText/' + HP + 'subList')
        ps = sub.findall(HP + 'p')
        txt = ''.join(ptxt(q) for q in ps)
        if txt == '01':
            set_ptext(ps[0], s['no'])
        elif '챗봇과 함께' in txt:
            set_ptext(ps[0], s['title'] + (' (예시 답안)' if answer else ''))
        elif sub.find('.//' + HP + 'tbl') is not None:
            set_ptext(ps[1], s['head']); set_ptext(ps[2], s['q1'])
            set_ptext(ps[4], s['q2']); set_ptext(ps[6], s['q3'])
            tbl = first_tbl(ps[3])
            for g, (label, ex) in enumerate(s['groups']):
                b = 3 * g
                set_lines(cell(tbl, b, 0), [label])
                set_lines(cell(tbl, b, 1), [s['r1']])
                set_lines(cell(tbl, b + 1, 1), s['r2'])
                set_lines(cell(tbl, b + 2, 0), ex)
                if answer:
                    set_lines(cell(tbl, b, 2), [s['ans'][g][0]])
                    set_lines(cell(tbl, b + 1, 2), [s['ans'][g][1]])
            if answer:
                b2 = first_tbl(ps[5]); b3 = first_tbl(ps[7])
                set_lines(cell(b2, 0, 0), [s['a2']]); set_lines(cell(b3, 0, 0), [s['a3']])
        strip_lseg(rect)

STU0, ANS0 = copy.deepcopy(STU), copy.deepcopy(ANS)
anchor = ANS
for i, s in enumerate(sheets):
    if i == 0:
        stu, ans = STU, ANS
    else:
        stu, ans = copy.deepcopy(STU0), copy.deepcopy(ANS0)
        renumber(stu); renumber(ans)
        anchor.addnext(stu); stu.addnext(ans); anchor = ans
    fill_sheet(stu, s, False); fill_sheet(ans, s, True)

# ---------------- 5. Ⅲ. 평가 계획 ----------------
diag = first_tbl(TOP[37])
for r, (subj, ability) in enumerate([('진로', ['자기 이해', '능력']), ('정보', ['AI 도구', '활용 능력']), ('국어·미술', ['이야기', '표현 능력'])], 1):
    set_lines(cell(diag, r, 0), [subj]); set_lines(cell(diag, r, 1), ability)
crit = first_tbl(TOP[39])
for r, row in enumerate([
        ('진로', 'AI와의 대화로 흥미·강점·가치를 찾고 진로 로드맵을 세울 수 있다.', 'AI의 제안을 자신의 상황에 맞게 고쳐 실천 가능한 로드맵을 세우는가?', ['산출물', '평가']),
        ('정보', '생성형 AI를 목적에 맞게 활용하고 그 결과를 검증할 수 있다.', '프롬프트를 설계하고 AI 답변을 공식 자료와 비교하여 검증하는가?', ['관찰평가']),
        ('국어·미술', '진로 이야기를 기승전결이 있는 4컷 더빙툰으로 표현할 수 있다.', '장면·대사·목소리가 어우러져 진로 이야기가 잘 드러나는가?', ['산출물', '평가'])], 1):
    set_lines(cell(crit, r, 0), [row[0]]); set_lines(cell(crit, r, 1), [row[1]])
    set_lines(cell(crit, r, 2), [row[2]]); set_lines(cell(crit, r, 3), row[3])
rub = first_tbl(TOP[41])
rubric = [('진로', ['흥미·강점·가치를 구체적으로 찾고, 실천 가능한 단계별 진로 로드맵을 세운다.',
                   '흥미·강점·가치를 찾고 진로 로드맵을 세운다.',
                   '도움을 받아 진로 로드맵의 일부를 작성한다.']),
          ('정보', ['역할·조건을 갖춘 프롬프트로 AI를 활용하고, 답변을 공식 자료로 검증하여 차이를 설명한다.',
                   '프롬프트로 AI를 활용하고 답변의 일부를 검증한다.',
                   'AI를 활용하나 답변을 검증하는 과정이 부족하다.']),
          ('국어·미술', ['기승전결이 뚜렷하고 장면·대사·목소리가 어우러진 더빙툰을 완성하며 AI 윤리를 지킨다.',
                        '4컷 더빙툰을 완성하고 AI 윤리를 지킨다.',
                        '도움을 받아 4컷 더빙툰의 일부를 완성한다.'])]
txt_proto = copy.deepcopy(cell(rub, 1, 2).findall(HP + 'p')[0])
for g, (subj, lv) in enumerate(rubric):
    set_lines(cell(rub, 1 + 3 * g, 0), [subj])
    for k in range(3):
        set_lines(cell(rub, 1 + 3 * g + k, 2), [lv[k]], txt_proto)
for i in (37, 39, 41):
    strip_lseg(TOP[i])

# ---------------- 6. Ⅳ. 참고자료 ----------------
# 비트맵 크기 읽기
w_px, h_px = struct.unpack('>II', open(COMIC, 'rb').read(24)[16:24])

def ref_box(p, items):
    outer = first_tbl(p)
    inner = cell(outer, 0, 0).find('.//' + HP + 'tbl')
    sub = cell(inner, 0, 0)
    ps = sub.findall(HP + 'p')
    protoB = next(q for q in ps if has_obj(q, 'pic', 'image4'))
    protoS = next(q for q in ps if ptxt(q).strip().startswith('-') and not has_obj(q, 'pic'))
    protoI = next((q for q in ps if has_obj(q, 'pic', 'image8')), None)
    protoB, protoS = copy.deepcopy(protoB), copy.deepcopy(protoS)
    protoI = copy.deepcopy(protoI) if protoI is not None else None
    for q in ps:
        sub.remove(q)
    for kind, val in items:
        if kind == 'B':
            q = copy.deepcopy(protoB); set_ptext(q, ' ' + val)
        elif kind == 'S':
            q = copy.deepcopy(protoS); set_ptext(q, ' - ' + val)
        elif kind == 'IMG':
            q = copy.deepcopy(IMGP)
            for t in direct_ts(q):
                t.text = ''
        strip_lseg(q); renumber(q); sub.append(q)
    strip_lseg(p)
    return protoI

# 만화 그림 문단: image8 문단을 원형으로 크기만 조정
def find_img_para():
    outer = first_tbl(TOP[42]); inner = cell(outer, 0, 0).find('.//' + HP + 'tbl')
    for q in cell(inner, 0, 0).findall(HP + 'p'):
        if has_obj(q, 'pic', 'image8'):
            q = copy.deepcopy(q)
            for r in q.findall(HP + 'run'):
                for c in list(r):
                    ln = etree.QName(c).localname
                    if ln == 'pic' and c.find('.//' + HC + 'img').get('binaryItemIDRef') != 'image8':
                        r.remove(c)
            return q
IMGP = find_img_para()
pic = next(c for c in IMGP.iter(HP + 'pic'))
W = 30000; H = int(W * h_px / w_px)
dw, dh = w_px * 75, h_px * 75
for tag in ('orgSz', 'curSz', 'sz'):
    e = pic.find(HP + tag); e.set('width', str(W)); e.set('height', str(H))
rect = pic.find(HP + 'imgRect')
pts = {'pt0': (0, 0), 'pt1': (W, 0), 'pt2': (W, H), 'pt3': (0, H)}
for k, (x, y) in pts.items():
    e = rect.find(HC + k); e.set('x', str(x)); e.set('y', str(y))
clip = pic.find(HP + 'imgClip'); clip.set('left', '0'); clip.set('top', '0'); clip.set('right', str(dw)); clip.set('bottom', str(dh))
dim = pic.find(HP + 'imgDim'); dim.set('dimwidth', str(dw)); dim.set('dimheight', str(dh))
ri = pic.find(HP + 'renderingInfo')
for m in ri:
    for a in ('e1', 'e5'):
        m.set(a, '1')
    for a in ('e2', 'e3', 'e4', 'e6'):
        m.set(a, '0')
pic.find(HP + 'rotationInfo').set('centerX', str(W // 2)); pic.find(HP + 'rotationInfo').set('centerY', str(H // 2))
img = pic.find('.//' + HC + 'img'); img.set('effect', 'REAL_PIC')

ref_box(TOP[42], [
    ('B', '마주온 AI 에이전트 (진로 대화·이미지 만들기)'),
    ('S', '접속: 마주온(ai.cne.go.kr) 학생 계정으로 로그인한 뒤 AI 에이전트 메뉴를 이용한다.'),
    ('S', '메뉴 이름과 위치는 플랫폼 업데이트에 따라 달라질 수 있으므로 수업 전 교사 계정으로 확인한다.'),
    ('S', '첫 질문에 역할·상황·원하는 것·조건·되묻기 요청을 넣으면 학생 맞춤형 대화가 이어진다.'),
    ('S', '그림을 요청할 때 캐릭터 고정 문장을 모든 컷 앞에 붙이면 캐릭터가 덜 바뀐다.'),
    ('S', '이름·학교·연락처·얼굴 사진 등 개인정보는 입력하지 않는다.'),
    ('B', '예시 더빙툰 「하늘이의 꿈 찾기」 (대본: 활동지 03 예시 답안)'),
    ('IMG', None),
    ('S', '그림: 개발자 자체 제작(교육 목적 자유 이용)'),
])
ref_box(TOP[43], [
    ('B', '목소리 입히기 (클로바더빙 / 직접 녹음)'),
    ('S', '클로바더빙: 대본을 입력하고 AI 목소리를 골라 이미지·영상에 음성을 입히는 도구로, 마주온 연계 여부와 이용 조건을 수업 전에 확인한다.'),
    ('S', '클로바더빙을 쓸 수 없으면 기기의 녹음 기능으로 학생이 직접 녹음한다. 자기 목소리로 녹음하면 성취감이 크고 AI 표기 부담도 줄어든다.'),
    ('S', '실존 인물의 목소리를 흉내 내거나 친구 목소리를 허락 없이 쓰지 않는다.'),
    ('B', '진로 정보 확인 사이트'),
    ('S', '커리어넷(career.go.kr): 직업 정보, 학과 정보, 진로 심리검사'),
    ('S', 'AI가 알려 준 직업 정보는 반드시 공식 자료와 비교하여 확인하게 한다.'),
    ('B', 'AI 윤리·저작권 지도 포인트'),
    ('S', 'AI로 만든 그림·목소리에는 ‘AI 생성(도구명)’을 표기한다.'),
    ('S', '생성형 AI는 서비스마다 이용 연령·보호자 동의 기준이 다르므로 교육용 플랫폼(마주온) 안의 도구를 우선 사용한다.'),
    ('S', '학생 작품을 외부에 공개할 때는 학생·보호자 동의를 받고 이름 등 개인정보를 가린다.'),
])

# 출처 표기 (원 양식의 [기타] 안내 문단 → 실제 출처 목록)
src_lines = ['※ 출처: 충청남도교육청, 마주온, https://ai.cne.go.kr',
             '※ 출처: 교육부·한국직업능력연구원, 커리어넷, https://www.career.go.kr',
             '※ 예시 만화·캐릭터(하늘, 마주봇) 및 활동지 삽화: 개발자 자체 제작']
set_ptext(TOP[44], '[출처] 자료의 출처')
TOP[45].getparent().remove(TOP[45])
body = [TOP[i] for i in range(46, 56)]
for i, p in enumerate(body):
    if i < len(src_lines):
        set_ptext(p, src_lines[i])
    else:
        p.getparent().remove(p)

# ---------------- 7. 저장 ----------------
out_dir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), 'hwpx_build')
if os.path.isdir(out_dir):
    shutil.rmtree(out_dir)
shutil.copytree(SRC, out_dir)
tree.write(os.path.join(out_dir, 'Contents/section0.xml'), xml_declaration=True, encoding='UTF-8', standalone=True)

xml = open(os.path.join(out_dir, 'Contents/section0.xml'), encoding='utf-8').read()
used = set(re.findall(r'binaryItemIDRef="(image\d+)"', xml))
hpf_path = os.path.join(out_dir, 'Contents/content.hpf')
hpf = open(hpf_path, encoding='utf-8').read()
# image8 → 만화 PNG
os.remove(os.path.join(out_dir, 'BinData/image8.BMP'))
shutil.copy(COMIC, os.path.join(out_dir, 'BinData/image8.png'))
hpf = hpf.replace('href="BinData/image8.BMP" media-type="image/bmp"', 'href="BinData/image8.png" media-type="image/png"')
for m in re.findall(r'<opf:item id="(image\d+)" href="(BinData/[^"]+)"[^>]*/>', hpf):
    iid, href = m
    if iid not in used:
        hpf = re.sub(r'<opf:item id="%s" [^>]*/>' % iid, '', hpf)
        fp = os.path.join(out_dir, href)
        if os.path.exists(fp):
            os.remove(fp)
hpf = hpf.replace('<opf:title>수업안틀 — 피드백 반영</opf:title>', '<opf:title>내 꿈 더빙툰 만들기</opf:title>')
open(hpf_path, 'w', encoding='utf-8').write(hpf)
open(os.path.join(out_dir, 'Preview/PrvText.txt'), 'w', encoding='utf-8').write(
    '<01><내 꿈 더빙툰 만들기><(마주온 AI 에이전트 활용)>\r\n<대상><중학교 2~3학년>\r\n<유형><인공지능교육(중등)>\r\n'
    '<관련 교과><창체(진로활동), 정보, 미술, 국어>\r\n')
print('used images:', sorted(used, key=lambda x: int(x[5:])))

if os.path.exists(OUT):
    os.remove(OUT)
with zipfile.ZipFile(OUT, 'w') as z:
    z.write(os.path.join(out_dir, 'mimetype'), 'mimetype', compress_type=zipfile.ZIP_STORED)
    for base, _, files in os.walk(out_dir):
        for f in sorted(files):
            full = os.path.join(base, f); rel = os.path.relpath(full, out_dir)
            if rel == 'mimetype':
                continue
            z.write(full, rel, compress_type=zipfile.ZIP_DEFLATED)
print('written', OUT)
