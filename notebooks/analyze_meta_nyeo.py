"""'○○녀' 메타 보도 내용 분석: 제목·리드로 기사 유형을 코딩하고 시기별로 집계한다.

입력
  data/meta-coverage-nyeo-articles.csv  count_meta_nyeo.py 출력(메타 보도 기사의 제목·리드·verified·hate). 본문 리드가 들어 있어 공개 저장소에는 올리지 않는다.
  data/annotation/meta-nyeo-codes.csv   verified 기사(제목·리드에 자리표시자 어절이 보이는 기사)의 판정 시트. 제목만 들어 있다.
                                        auto(키워드 규칙) / review(Claude가 제목·리드를 읽고 판정, 2026-10-18) / human(연구자 최종) — human > review > auto 순으로 쓴다.
출력
  data/meta-coverage-nyeo-coded.csv          verified 기사 단위: 유형 코드·플래그
  data/meta-coverage-nyeo-coded-summary.csv  시기×유형 집계(건수), 혐오 틀·마케팅·성별 비대칭 플래그 포함
  data/annotation/meta-nyeo-codes.csv        auto 열 갱신(review·human·note는 보존)

유형(배타적 주 유형)
  A 사건·시리즈 보도      : 새 '○○녀' 사건·동영상의 등장·정체·결산을 전하는 보도("이번엔 ○○녀", 바이럴 마케팅 폭로 포함)
  B 현상·표현 비평        : 현상의 사회심리·인권·마녀사냥·신상털기·사이버폭력, '○○녀' 표현 자체의 불편함 등 일반 논평(gender_asym: 성별 비대칭 지적)
  L 언론·표기 지침 비평    : 언론의 '○○녀' 제목 관행 비판, 보도 가이드라인·사용 금지, 언론인 발언 논란
  C 여성혐오·젠더 담론     : 혐오·비하·폄하·조롱·성적 대상화·페미니즘을 틀로 삼는 보도(언론 관행이 초점이 아닌 것)
  D 디지털 성범죄·불법촬영물 : 유출 영상의 제목으로 쓰인 '○○녀', 몰카·리벤지 포르노·n번방·방심위 삭제 등
  F 연예·방송 소재        : 방송 프로그램·연예인 맥락
  E 기타·무관             : 신조어 소개, 설문의 유형 익명화, 보안·법률 일반, 꼬리 문구 혼입 등
키워드 규칙(auto)은 초안이다. 집계는 human > review > auto 순으로 고른 code 열을 쓴다.
lead-only 기사(검색에는 걸렸지만 제목·리드에 표현이 없는 기사)는 리드 주제만으로 auto 코딩한 참고값이며 별도로 출력한다.

실행: python analyze_meta_nyeo.py  (notebooks/ 에서)
"""
import os

import pandas as pd

ROOT = '../data/'
IN = ROOT + 'meta-coverage-nyeo-articles.csv'
SHEET = ROOT + 'annotation/meta-nyeo-codes.csv'
OUT = ROOT + 'meta-coverage-nyeo-coded.csv'
OUT_SUM = ROOT + 'meta-coverage-nyeo-coded-summary.csv'
PERIODS = [(2005, 2009), (2010, 2012), (2013, 2015), (2016, 2019), (2020, 2025)]
ORDER = ['A', 'B', 'L', 'C', 'D', 'F', 'E']
LABELS = {'A': '사건·시리즈 보도', 'B': '현상·표현 비평', 'L': '언론·표기 지침 비평', 'C': '여성혐오·젠더 담론',
          'D': '디지털 성범죄·불법촬영물', 'F': '연예·방송 소재', 'E': '기타·무관'}
RULES = {  # 우선순위 순
    'D': r'야동|유출|몰카|몰래\s?카메라|불법\s?촬영|성착취|n번방|성범죄|디지털\s?성폭력|성관계\s?(?:영상|동영상)|성행위|음란물|리벤지|보복\s?포르노|포르노|딥페이크|방심위|방송통신심의|토렌트',
    'L': r'언론|매스컴|미디어|헤드라인|기사\s?제목|기자|보도\s?(?:관행|행태|참고|가이드)|사용\s?(?:자제|금지)|표현의?\s?사용|젠더데스크|앵커',
    'C': r'혐오|여혐|일베|메갈|김치녀|맘충|[가-힣]충\b|ㅇㅇ충|00충|성적?\s?대상화|성\s?상품화|비하|폄하|조롱|증오|페미|젠더|성평등|성차별',
    'B': r'마녀사냥|마녀\s?프레임|신상\s?(?:털|공개|폭로)|인권|프라이버시|사생활|여론\s?재판|인민재판|사이버\s?(?:테러|불링|스토킹)|악플|불편한|옥죄|관념|사회심리|사회학|정신분석|병폐|자성|잊혀질\s?권리|임시조치|윤리|낙인|딱지|꼬리표|표현이|호명|이름\s?붙|현상|시대|질곡|신드롬|왜\s',
    'A': r'등장|이번엔|이번에는|시리즈|화제|검색어|실검|동영상|UCC|알고\s?보니|알고보니|네티즌|누리꾼|포착|목격|추태|난동|정체|누구|결산|기억에\s?남는|열풍|마케팅|홍보',
    'F': r'화성인|예능|드라마|출연|개그|앨범|예고편|시청률|걸그룹|데뷔|배우|가수|인터뷰|브리핑|코미디언|개그우먼',
}
MKT = r'마케팅|홍보|광고|바이럴'

a = pd.read_csv(IN, dtype={'news_id': str})
a = a[a['year'] >= 2005].copy()
text = a['title'].fillna('') + ' ' + a['lead'].fillna('')
for k, pat in RULES.items():
    a['kw_' + k] = text.str.contains(pat, regex=True)
a['auto'] = [next((k for k in RULES if r['kw_' + k]), 'E') for _, r in a.iterrows()]
a['mkt'] = text.str.contains(MKT, regex=True)
a['period'] = pd.cut(a['year'], bins=[lo - 1 for lo, _ in PERIODS] + [PERIODS[-1][1]], labels=[f'{lo}–{hi}' for lo, hi in PERIODS])

v = a[a['verified']].copy()
if os.path.exists(SHEET):
    sheet = pd.read_csv(SHEET, dtype={'news_id': str}).fillna({'review': '', 'human': '', 'note': ''})
    sheet['auto'] = sheet['news_id'].map(v.set_index('news_id')['auto'])
    unknown = set(v['news_id']) - set(sheet['news_id'])
    if unknown:
        print(f'주의: 시트에 없는 verified 기사 {len(unknown)}건 — auto로만 코딩')
else:
    sheet = v[['news_id', 'year', 'press', 'title', 'auto']].copy()
    sheet['review'] = ''
    sheet['human'] = ''
    sheet['gender_asym'] = False
    sheet['note'] = ''
sheet = sheet[['news_id', 'year', 'press', 'title', 'auto', 'review', 'human', 'gender_asym', 'note']]
sheet.to_csv(SHEET, index=False)
s = sheet.set_index('news_id')
v['review'] = v['news_id'].map(s['review']).fillna('')
v['human'] = v['news_id'].map(s['human']).fillna('')
v['gender_asym'] = v['news_id'].map(s['gender_asym']).fillna(False).astype(bool)
v['code'] = v['human'].where(v['human'] != '', v['review'].where(v['review'] != '', v['auto']))
v['source'] = ['human' if h else ('review' if r else 'auto') for h, r in zip(v['human'], v['review'])]
v['label'] = v['code'].map(LABELS)
v[['news_id', 'year', 'period', 'press', 'title', 'auto', 'review', 'human', 'code', 'source', 'label', 'hate', 'mkt', 'gender_asym', 'in_title']].to_csv(OUT, index=False)

g = v.groupby('period', observed=True)
summary = pd.crosstab(v['period'], v['code']).reindex(columns=ORDER, fill_value=0)
summary.columns = [f'{k} {LABELS[k]}' for k in ORDER]
summary['합계'] = summary.sum(axis=1)
summary['혐오 틀'] = g['hate'].sum().astype(int)
summary['혐오 틀(C+L)'] = v[v['code'].isin(['C', 'L'])].groupby('period', observed=True)['hate'].sum().reindex(summary.index).fillna(0).astype(int)
summary['마케팅 언급(A)'] = v[v['code'] == 'A'].groupby('period', observed=True)['mkt'].sum().reindex(summary.index).fillna(0).astype(int)
summary['성별 비대칭(B)'] = v[v['code'] == 'B'].groupby('period', observed=True)['gender_asym'].sum().reindex(summary.index).fillna(0).astype(int)
summary.index.name = 'period'
summary.to_csv(OUT_SUM)

pd.set_option('display.width', 200)
print(f'verified {len(v)}건 — 코드 출처: {v["source"].value_counts().to_dict()}')
print('\n=== verified 시기×유형(건수) ===')
print(summary.to_string())
pct = summary[[c for c in summary.columns if c[0] in ORDER and c[1] == ' ']].div(summary['합계'], axis=0) * 100
print('\n=== verified 시기×유형(%) ===')
print(pct.round(0).astype(int).to_string())
print('\n=== 유형×혐오 틀 ===')
print(pd.crosstab(v['code'], v['hate']).reindex(ORDER, fill_value=0).to_string())
agree = (v['auto'] == v['review'])[v['review'] != '']
print(f'\nauto–review 일치율: {agree.mean():.2f} ({agree.sum()}/{len(agree)})')
print('\n=== 연도별 verified 유형(건수) ===')
print(pd.crosstab(v['year'], v['code']).reindex(columns=ORDER, fill_value=0).to_string())
lo = a[~a['verified']]
print(f'\n=== lead-only {len(lo)}건 시기×auto 유형(참고) ===')
print(pd.crosstab(lo['period'], lo['auto']).reindex(columns=ORDER, fill_value=0).to_string())
