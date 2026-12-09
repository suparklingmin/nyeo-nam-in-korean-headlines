"""제목+본문 검색 결과 집계: 한자 성별 표지가 본문에서는 어디에 나오는가 (심사 쟁점 8, 계획서 W7).

입력
  data/bigkinds-raw-head-body-morph-bigram-all-sections/      제목+본문 검색 1차분(男, 女 U+5973)
  data/bigkinds-raw-head-body-f981-morph-bigram-all-sections/ 추가분(女 U+F981·U+2F25 포함)
  data/news-title-gender-tokens-all-sections-1990-2025-full.csv  제목 DB(제목에 男·女가 있는 분석 기사)
출력
  data/article-counts-all-sections-body.csv   파일별 기사 수(내려받은 수, 분석 제외 표시 수)
  data/body-search-summary.csv                구분별 기사 수(본문 〈표〉의 근거)
  data/body-search-by-year.csv                연도별 기사 수
  data/body-search-blocks.csv                 기사 목록이 본문에 섞여 수집된 것으로 보는 언론사×월 칸
  data/annotation/body-lead-sample.csv        리드 속 표지의 규칙 분류 검수용 표본(리드 문맥 포함: 비공개 저장소 전용). rule = 규칙 분류,
                                              claude = Claude 판정, human = 사용자 확인. 표본이 같으면 다시 실행해도 판정을 지우지 않는다.

방법
  1. 두 내려받기를 뉴스 식별자로 합치고 '분석제외 여부'가 표시된 기사(중복·예외)를 뺀다.
  2. 제목에 표지가 있는 기사(제목 DB에 있거나 제목에 男·女가 있음)와 본문에만 있는 기사로 나눈다.
  3. 빅카인즈가 주는 본문은 첫 200자(리드)뿐이다. 본문에만 있는 기사를 리드에 표지가 보이는 것과 안 보이는 것으로 나눈다.
  4. 리드에 안 보이는 기사: 언론사×월 칸에서 BLOCK_MIN건 이상이면 '기사 목록 수집 구간'으로 본다. 스포츠서울·파이낸셜뉴스는
     원자료의 키워드 열에서 표지가 '인기기사'·'핫뉴스' 뒤의 다른 기사 제목에 들어 있음을 확인했다(2013-05 파일).
  5. 리드에 보이는 표지는 출현마다 규칙으로 분류한다(classify 참조). 기사 단위로는 본문 문장 > 괄호 > 표제부 > 한자어 > 기타 > 목록
     순서로 가장 앞선 유형 하나를 준다(본문 문장 쪽으로 가장 유리하게 센다).

실행: python count_body_search.py  (notebooks/ 에서; 76개 xlsx를 읽으므로 1분쯤 걸린다)
"""
import collections, glob, os, random, re, warnings
from multiprocessing import Pool

import openpyxl
import pandas as pd

warnings.filterwarnings('ignore')
ROOT = '../data/'
FOLDERS = ['bigkinds-raw-head-body-morph-bigram-all-sections', 'bigkinds-raw-head-body-f981-morph-bigram-all-sections']
FULL = ROOT + 'news-title-gender-tokens-all-sections-1990-2025-full.csv'
COLS = ['뉴스 식별자', '일자', '언론사', '제목', '본문', '분석제외 여부']
BLOCK_MIN = 200          # 언론사×월 칸에서 '리드에 표지가 안 보이는 본문에만 기사'가 이 수 이상이면 기사 목록 수집 구간으로 본다
N_SAMPLE = 300
F981, KX = chr(0xF981), chr(0x2F25)
MARK = re.compile(f'[男女{F981}{KX}]')

def load(path):
    wb = openpyxl.load_workbook(path, read_only=True); ws = wb.active; ws.reset_dimensions()
    it = ws.iter_rows(values_only=True); hdr = list(next(it)); idx = [hdr.index(c) for c in COLS]
    rows = [[r[i] for i in idx] for r in it if r and r[0]]
    wb.close()
    d = pd.DataFrame(rows, columns=['news_id', 'date', 'press', 'title', 'lead', 'excluded'])
    d['folder'], d['file'] = os.path.basename(os.path.dirname(path)), os.path.basename(path)
    return d

# ---------------------------------------------------------------- 리드 속 표지의 규칙 분류
LIST = re.compile(r'인기 ?기사|인기 ?뉴스|핫 ?뉴스|많이 본|관련 ?기사|주요 ?기사|주요 ?뉴스|화제의 뉴스|핫클릭|HOT ?뉴스|오늘의 핫|베스트 ?클릭|실시간 인기|이 시각')
SENT = re.compile(r'(?:다|요|죠|까|음|함|임)\s?[\.!?]["”’\'」』\)]*(?:\s|$)')        # 문장 종결
BULLET = re.compile(r'[●◇▶■▲◆☞△▷▼□○◎★※▣◈]|\s-\s|^-\s?')                         # 소제목·목록 기호
ORDER = ['6 본문 문장', '4 괄호 속 성별 표기', '2 표제부(부제·소제목)', '3 한자어·한자 설명', '5 기타(외국어 기사)', '1 기사 목록']

# 한자 판별: 통합 한자(U+4E00–9FFF)·확장 A(U+3400–4DBF)·호환 한자(U+F900–FAFF). 문자를 직접 쓰면 편집 과정에서 호환 한자가
# 통합 한자로 바뀌어 범위가 한글까지 넓어지므로(2026-12-05에 U+F900이 U+8C48로 바뀐 오류 수정) 코드포인트로 적는다.
def cjk(ch): return ('\u4e00' <= ch <= '\u9fff') or ('\u3400' <= ch <= '\u4dbf') or ('\uf900' <= ch <= '\ufaff')
def hangul_ratio(s):
    letters = [ch for ch in s if ch.isalpha()]
    return sum('가' <= ch <= '힣' for ch in letters) / max(len(letters), 1)
def right_context(L, p):
    a = p
    while a > 0 and not L[a - 1].isspace(): a -= 1
    return L[a:p + 16]

def classify(L, repeated):
    """리드 L 안의 男·女 출현마다 (유형, 위치)를 돌려준다. repeated: 여러 기사에 같은 문구로 반복되는 오른쪽 문맥의 집합."""
    out = []; foreign = hangul_ratio(L) < 0.3
    for m in re.finditer('[男女]', L):
        p = m.start(); pre, post = L[:p], L[p + 1:]
        last_sent = max((x.end() for x in SENT.finditer(pre)), default=-1); last_bul = max((x.end() for x in BULLET.finditer(pre)), default=-1)
        if LIST.search(pre) or right_context(L, p) in repeated: k = '1 기사 목록'          # 인기 기사 목록·반복 광고 문구에 든 다른 기사의 제목
        elif foreign: k = '5 기타(외국어 기사)'
        elif (p > 0 and cjk(L[p - 1])) or (p + 1 < len(L) and cjk(L[p + 1])): k = '3 한자어·한자 설명'      # 長男, 女性, 인명
        elif re.search(r'[‘「\'"“]$', pre) and re.match(r'[’」\'"”]', post): k = '3 한자어·한자 설명'       # ‘女’, 「女」: 글자 설명
        elif re.search(r'(계집|사내|여자|남자)\s?[여녀남]\s?\($', pre) or re.match(r'\((계집|사내)', post): k = '3 한자어·한자 설명'
        elif re.search(r'\([^()]{0,25}$', pre) and re.match(r'[^()]{0,25}\)', post): k = '4 괄호 속 성별 표기'   # 김모(女·23)씨, 청소녀(女)(한자 병기도 여기에 든다)
        elif last_sent < 0 or last_bul > last_sent: k = '2 표제부(부제·소제목)'             # 첫 문장이 끝나기 전이거나 소제목 기호 뒤
        else: k = '6 본문 문장'
        out.append((k, p))
    return out

if __name__ == '__main__':
    files = [f for d in FOLDERS for f in sorted(glob.glob(ROOT + d + '/NewsResult_*.xlsx'))]
    with Pool(8) as pool:
        parts = pool.map(load, files)
    raw = pd.concat(parts, ignore_index=True)
    counts = raw.groupby(['folder', 'file']).agg(articles=('news_id', 'size'), unique_news_id=('news_id', 'nunique'), excluded=('excluded', lambda s: int(s.notna().sum()))).reset_index()
    counts.to_csv(ROOT + 'article-counts-all-sections-body.csv', index=False)

    u = raw.drop_duplicates('news_id'); n_union = len(u)
    u = u[u.excluded.isna()].copy().reset_index(drop=True)
    db = set(pd.read_csv(FULL, usecols=['news_id'], dtype={'news_id': str}).news_id)
    u['year'], u['ym'] = u.date.astype(str).str[:4].astype(int), u.date.astype(str).str[:6]
    u['in_db'] = u.news_id.isin(db)
    u['t_has'] = u.title.fillna('').astype(str).map(lambda s: bool(MARK.search(s)))
    u['l_has'] = u.lead.fillna('').astype(str).map(lambda s: bool(MARK.search(s)))
    u['in_title'] = u.in_db | u.t_has
    body = u[~u.in_title].copy()

    # 4. 리드에 안 보이는 기사: 기사 목록 수집 구간
    hid = body[~body.l_has]
    cell = hid.groupby(['press', 'ym']).size().rename('n').reset_index()
    blocks = cell[cell.n >= BLOCK_MIN]
    bkeys = set(zip(blocks.press, blocks.ym))
    hid_block = pd.Series([(p, m) in bkeys for p, m in zip(hid.press, hid.ym)], index=hid.index)
    bsum = blocks.groupby('press').agg(first=('ym', 'min'), last=('ym', 'max'), months=('ym', 'size'), articles=('n', 'sum')).sort_values('articles', ascending=False).reset_index()
    bsum.to_csv(ROOT + 'body-search-blocks.csv', index=False, encoding='utf-8-sig')

    # 5. 리드에 보이는 표지의 분류
    vis = body[body.l_has].copy()
    vis['L'] = vis.lead.map(lambda s: re.sub(r'\s+', ' ', str(s).replace(F981, '女').replace(KX, '女')))
    rc = collections.Counter(right_context(L, m.start()) for L in vis.L for m in re.finditer('[男女]', L))
    repeated = {c for c, n in rc.items() if n >= 5}
    vis['occ'] = vis.L.map(lambda L: classify(L, repeated))
    vis['kind'] = vis.occ.map(lambda o: ORDER[min(ORDER.index(k) for k, _ in o)])
    occ = collections.Counter(k for o in vis.occ for k, _ in o)

    # 요약
    rows = [('검색 결과(두 내려받기의 합집합)', n_union), ('분석 기사(분석 제외 표시를 뺀 것)', len(u)),
            ('제목에 표지가 있는 기사', int(u.in_title.sum())), ('  그중 제목 DB에 있는 기사', int(u.in_db.sum())),
            ('본문에만 표지가 있는 기사', len(body)),
            ('  리드(첫 200자)에 표지가 보이지 않는 기사', len(hid)),
            (f'    기사 목록 수집 구간(언론사×월 {BLOCK_MIN}건 이상, {blocks.press.nunique()}개사 {len(blocks)}개 칸)', int(hid_block.sum())),
            ('    그 밖', int((~hid_block).sum())),
            ('  리드에 표지가 보이는 기사', len(vis))]
    kinds = vis.kind.value_counts()
    for k in sorted(ORDER): rows.append((f'    {k}', int(kinds.get(k, 0))))
    rows.append(('리드 속 표지 출현 수', sum(occ.values())))
    for k in sorted(ORDER): rows.append((f'    {k}', int(occ.get(k, 0))))
    rows.append(('제목 DB의 기사 가운데 검색 결과에 없는 기사', len(db - set(raw.news_id))))
    summary = pd.DataFrame(rows, columns=['구분', '건수'])
    summary.to_csv(ROOT + 'body-search-summary.csv', index=False, encoding='utf-8-sig')
    print(summary.to_string(index=False)); print(); print(bsum.to_string(index=False))

    # 연도별
    by = pd.DataFrame({'제목에 표지': u[u.in_title].groupby('year').size(), '본문에만': body.groupby('year').size(),
                       '리드 밖: 기사 목록 수집 구간': hid[hid_block].groupby('year').size(), '리드 밖: 그 밖': hid[~hid_block].groupby('year').size()})
    by = by.join(pd.crosstab(vis.year, vis.kind).add_prefix('리드: ')).fillna(0).astype(int)
    by.to_csv(ROOT + 'body-search-by-year.csv', encoding='utf-8-sig')

    # 검수용 표본: 유형별 층화(본문 문장·표제부·괄호는 넉넉히), 문맥은 표지 앞 60자·뒤 35자
    random.seed(20261205)
    pool_ = [(r.news_id, r.year, r.press, k, p, r.L) for r in vis.itertuples() for k, p in r.occ]
    quota = {'6 본문 문장': 100, '2 표제부(부제·소제목)': 80, '4 괄호 속 성별 표기': 30, '3 한자어·한자 설명': 40, '1 기사 목록': 40, '5 기타(외국어 기사)': 10}
    sample = []
    for k, q in quota.items():
        cand = [x for x in pool_ if x[3] == k]
        for nid, y, pr, kk, p, L in random.sample(cand, min(q, len(cand))):
            sample.append({'news_id': nid, 'year': y, 'press': pr, 'rule': kk, 'context': f'{L[max(0, p - 60):p]}【{L[p]}】{L[p + 1:p + 36]}', 'human': '', 'note': ''})
    sample = pd.DataFrame(sample); sample.insert(5, 'claude', '')
    sample_path = ROOT + 'annotation/body-lead-sample.csv'
    if os.path.exists(sample_path):          # 같은 표본(뉴스 식별자·문맥)에 적어 둔 판정(claude·human·note)은 다시 실행해도 지우지 않는다
        prev = pd.read_csv(sample_path, encoding='utf-8-sig', dtype=str, keep_default_na=False).drop_duplicates(['news_id', 'context']).set_index(['news_id', 'context'])
        key = list(zip(sample.news_id.astype(str), sample.context))
        for c in ('claude', 'human', 'note'):
            if c in prev.columns: sample[c] = [prev[c].get(k, '') for k in key]
    sample.to_csv(sample_path, index=False, encoding='utf-8-sig')
    kept = int((sample.claude != '').sum())
    print('검수용 표본', len(sample), '건 →', sample_path, f'(기존 판정 유지 {kept}건)')
