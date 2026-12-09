"""'○○녀' 메타 보도 집계기: 빅카인즈 내보내기에서 자리표시자 표현을 어절 단위로 판정해 연도별로 센다.

빅카인즈 내보내기의 '본문'은 첫 200자(리드)뿐이다. 따라서
  (1) 제목·리드에 자리표시자 어절이 보이면 '확인'(verified). 보이지 않는 기사는 본문 깊숙이 있거나 기사 꼬리의 '관련 기사'
      반복(보일러플레이트)일 수 있는데, 둘을 리드만으로는 가를 수 없다. 보일러플레이트는 같은 언론사·연도에 몰리므로
      미확인 기사가 언론사×연도별로 CLUSTER_MIN(20)건 이상 몰린 집단을 보일러플레이트로 보고 그 미확인 기사만 뺀다.
      제목·리드에 글자 연쇄는 보이지만 어절이 아닌 기사('2000녀도'처럼 '년'의 오타)는 어절이 아니라는 증거이므로 뺀다(n_contra).
      제목·리드에 보이는 자리표시자 문장이 5건 이상 기사에 똑같이 반복되면 리드에 끼어든 꼬리 문구로 보고 뺀다.
      메타 보도(n_meta) = 확인 기사(반복 문장 제외) + 미확인 기사(보일러플레이트 집단 제외).
      2004년 이전 적중은 거의 전부 '2000녀'류 오타와 익명 처리라 분석은 2005년부터 본다.
  (2) 혐오 틀은 리드만으로 판정할 수 없으므로, 혐오 검색(기본 검색식 AND (혐오 OR 여혐); 바이그램이라 "혐오"가 "여성혐오"를 포함) 결과를 따로 내보내
      뉴스 식별자로 합친다. 제목·리드에 '혐오'·'여혐'이 보이는 경우도 포함한다.

입력
  data/bigkinds-raw-meta-nyeo/base/*.xlsx : (○○녀 OR OO녀 OR 00녀 OR XX녀 OR ○○女 OR OO女 OR 00女 OR XX女 + 女 변이형)
  data/bigkinds-raw-meta-nyeo/hate/*.xlsx : 위 검색식 AND (혐오 OR 여혐)
  둘 다 바이그램·제목+본문·1990–2025·분석 기사. 기간을 나눠 받아도 된다. '분석제외 여부' 표시 행(중복·예외)은 뺀다.
규칙
  자리표시자 어절: (○○|OO|oo|00|XX|xx|ㅇㅇ|△△|□□)+(녀|女) — 앞은 어절 시작, 뒤는 어절 끝 또는 조사 연쇄 뒤 어절 끝.
                  조사 연쇄에는 인용형 (이)라는·라며·라니·라면·란을 더한다. 따옴표 표기('○○녀'라는)는 따옴표에서 어절이 끝나 그대로 센다.
출력
  data/meta-coverage-nyeo-by-year-auto.csv : year, n_meta(메타 보도), n_meta_hate(그중 혐오 틀), n_verified(제목/리드 어절),
                                             n_title(제목), n_contra(보이지만 어절 아님, 제외), n_unverified(제목/리드에 없음), n_boilerplate(그중 집단으로 뺀 수),
                                             n_hate_search(혐오 검색 결과 전체, 참고)
  data/meta-coverage-nyeo-unverified-clusters.csv : 언론사×연도별 n_unverified 20건 이상 — 보일러플레이트 의심 집단
  data/meta-coverage-nyeo-articles.csv : 메타 보도 기사 단위 표(제목·리드·verified·hate) — 내용 분석용

실행: python count_meta_nyeo.py [base 폴더] [hate 폴더] [출력 CSV]  (notebooks/ 에서; 생략 시 기본 경로)
"""
import glob
import os
import re
import sys
import unicodedata

import pandas as pd

ROOT = '../data/'
BASE_DIR = sys.argv[1] if len(sys.argv) > 1 else ROOT + 'bigkinds-raw-meta-nyeo/base/'
HATE_DIR = sys.argv[2] if len(sys.argv) > 2 else ROOT + 'bigkinds-raw-meta-nyeo/hate/'
OUT = sys.argv[3] if len(sys.argv) > 3 else ROOT + 'meta-coverage-nyeo-by-year-auto.csv'
OUT_CL = OUT.replace('.csv', '-unverified-clusters.csv') if len(sys.argv) > 3 else ROOT + 'meta-coverage-nyeo-unverified-clusters.csv'
YEARS = range(1990, 2026)
CLUSTER_MIN = 20
SENT_MIN = 5

NYE = unicodedata.lookup('CJK UNIFIED IDEOGRAPH-5973')
NYE1 = unicodedata.lookup('CJK COMPATIBILITY IDEOGRAPH-F981')
NYE2 = unicodedata.lookup('KANGXI RADICAL WOMAN')

with open(ROOT + 'resources/aux_josa.txt') as f:
    aux_list = f.read().split()
with open(ROOT + 'resources/case_josa.txt') as f:
    case_list = f.read().split()
case0_list = ['가', '이', '를', '을', '의', '아', '야', '나', '도']
affix_list = ['끼리', '만큼', '들']
aux_list = [j for j in aux_list if j not in case0_list]
case_list = [j for j in case_list if j not in case0_list]
alt = lambda lst: '|'.join(map(re.escape, lst))
QUOTATIVE = r'(?:이?라는|이?라며|이?라니|이?라면|이?란)'
JOSA_TAIL = fr'(?:{alt(affix_list)})*(?:{alt(case_list)})?(?:{alt(aux_list)})*(?:{alt(case0_list)})?(?:{QUOTATIVE})?'
LETTER = r'[가-힣ㄱ-ㅎㅏ-ㅣ一-鿿A-Za-z0-9]'
PLACEHOLDER = r'(?:○○|OO|oo|00|XX|xx|ㅇㅇ|△△|□□)'
WHOLE = re.compile(fr'(?<!{LETTER}){PLACEHOLDER}[녀女]{JOSA_TAIL}(?!{LETTER})')
HATE = re.compile(r'혐오|여혐')

def normalize(s) -> str:
    return str(s).replace(NYE1, NYE).replace(NYE2, NYE) if pd.notna(s) else ''

def load(folder: str) -> tuple[pd.DataFrame, int]:
    files = sorted(f for f in glob.glob(os.path.join(folder, '*.xlsx')) if not os.path.basename(f).startswith('~$'))
    parts, n_excluded = [], 0
    for f in files:
        a = pd.read_excel(f, dtype=str, engine='openpyxl')
        if a.empty or '제목' not in a.columns:
            continue
        if '분석제외 여부' in a.columns:
            flagged = a['분석제외 여부'].notna()
            n_excluded += int(flagged.sum())
            a = a[~flagged]
        parts.append(pd.DataFrame({'news_id': a['뉴스 식별자'], 'year': a['일자'].str[:4].astype(int), 'press': a['언론사'],
                                   'title': a['제목'].map(normalize), 'lead': a['본문'].map(normalize) if '본문' in a.columns else ''}))
    if not parts:
        return pd.DataFrame(columns=['news_id', 'year', 'press', 'title', 'lead']), n_excluded
    return pd.concat(parts, ignore_index=True).drop_duplicates('news_id'), n_excluded

base, ex_b = load(BASE_DIR)
hate, ex_h = load(HATE_DIR)
if base.empty:
    raise SystemExit(f'{BASE_DIR} 에 내보내기 파일이 없다.')
print(f'기본 검색 기사 {len(base)} (분석 제외 제거 {ex_b}) | 혐오 검색 기사 {len(hate)} (분석 제외 제거 {ex_h})')
hate_ids = set(hate['news_id'])
missing_in_base = hate_ids - set(base['news_id'])
if missing_in_base:
    print(f'주의: 혐오 검색 결과 중 기본 검색에 없는 기사 {len(missing_in_base)}건 (검색 조건이 다른지 확인)')

RAW = re.compile(fr'{PLACEHOLDER}[녀女]')
text = base['title'] + ' ' + base['lead']
base['in_title'] = base['title'].map(lambda t: bool(WHOLE.search(t)))
base['in_lead'] = base['lead'].map(lambda t: bool(WHOLE.search(t)))
base['hit'] = base['in_title'] | base['in_lead']                      # 제목·리드에 자리표시자 어절이 보임
base['contra'] = ~base['hit'] & text.map(lambda t: bool(RAW.search(t)))  # 글자 연쇄는 보이지만 어절이 아님('2000녀도' 같은 오타) → 제외
base['unverified'] = ~base['hit'] & ~base['contra']                   # 제목·리드에 전혀 없음(본문 200자 밖)
base['hate'] = base['news_id'].isin(hate_ids) | text.map(lambda t: bool(HATE.search(t)))

clusters = base[base['unverified']].groupby(['press', 'year']).size().rename('n_unverified').reset_index()
clusters = clusters[clusters['n_unverified'] >= CLUSTER_MIN].sort_values('n_unverified', ascending=False)
clusters.to_csv(OUT_CL, index=False)
cluster_keys = set(zip(clusters['press'], clusters['year']))
base['boiler'] = base['unverified'] & pd.Series([(p, y) in cluster_keys for p, y in zip(base['press'], base['year'])], index=base.index)

# 제목·리드에 보이는 자리표시자 문장이 SENT_MIN건 이상의 기사에 똑같이 반복되면 그것도 '관련 기사' 꼬리(리드에 끼어든 것)로 보고 뺀다
SENT_SPLIT = re.compile(r'[\n\r]+|(?<=[.!?。])\s+|·|●|▶|■|…')
def placeholder_sentence(title, lead):
    for text in (title, lead):
        if WHOLE.search(text):
            for part in SENT_SPLIT.split(text):
                if WHOLE.search(part):
                    return re.sub(r'\s+', ' ', part).strip()
    return ''
base['sent'] = [placeholder_sentence(t, l) if h else '' for t, l, h in zip(base['title'], base['lead'], base['hit'])]
sent_counts = base.loc[base['sent'] != '', 'sent'].value_counts()
repeated = set(sent_counts[sent_counts >= SENT_MIN].index)
base['boiler_lead'] = base['sent'].isin(repeated)
base['meta'] = (base['hit'] & ~base['boiler_lead']) | (base['unverified'] & ~base['boiler'])

g = base.groupby('year')
out = pd.DataFrame({
    'n_meta': g['meta'].sum(),
    'n_meta_hate': base[base['meta']].groupby('year')['hate'].sum(),
    'n_verified': g['hit'].sum(),
    'n_title': g['in_title'].sum(),
    'n_contra': g['contra'].sum(),
    'n_unverified': g['unverified'].sum(),
    'n_boilerplate': (g['boiler'].sum() + g['boiler_lead'].sum()),
    'n_hate_search': hate.groupby('year').size() if not hate.empty else pd.Series(dtype=int),
}).reindex(YEARS, fill_value=0).fillna(0).astype(int)
out.index.name = 'year'
out.to_csv(OUT)

# 기사 단위 표(내용 분석용): 메타 보도로 판정된 기사만, 제목·리드 포함(본문 리드가 들어 있으므로 공개 저장소에는 올리지 않는다)
OUT_ART = OUT.replace('-by-year-auto.csv', '-articles.csv') if OUT.endswith('-by-year-auto.csv') else OUT.replace('.csv', '-articles.csv')
base[base['meta']].sort_values(['year', 'news_id'])[['news_id', 'year', 'press', 'title', 'lead', 'hit', 'in_title', 'hate']].rename(
    columns={'hit': 'verified'}).to_csv(OUT_ART, index=False)

print(out.loc[2004:].to_string())
if repeated:
    print('\n리드에 반복된 자리표시자 문장(≥%d건):' % SENT_MIN)
    print(sent_counts[sent_counts >= SENT_MIN].to_string())
print('\n제목·리드에서 보이지 않는 기사의 언론사×연도 집단(≥%d건):' % CLUSTER_MIN)
print(clusters.to_string(index=False) if len(clusters) else '없음')
