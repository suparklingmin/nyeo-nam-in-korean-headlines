"""제목에 나타난 한자 女의 세 유니코드 변이형(U+5973·U+F981·U+2F25)을 연도·어절 내 위치별로 센다.

KS X 1001(EUC-KR)은 한자를 독음 순으로 배열하면서 독음이 둘 이상인 한자를 독음마다 따로 부호화했다. 女는 '녀' 자리(0xD2B3)와
'여' 자리(0xE5FC)에 두 번 있고, 유니코드는 앞의 것을 통합 한자 U+5973에, 뒤의 것을 호환 한자 U+F981에 대응시켰다.
따라서 EUC-KR 기반 시스템에서 '여'를 한자로 변환하면 U+F981, '녀'를 변환하면 U+5973이 된다. 이 가설은 위치별 비율로 검증한다
(접두사·단일어는 '여'로 읽고 접미사는 '녀'로 읽음).

입력: 제목 DB의 원자료(title_source.py; 제목+본문 검색 결과에서 제목에 男·女가 있는 분석 기사의 원본 제목).
출력: data/nyeo-variant-counts.csv (연도 × 위치 × 변이형 건수), data/nyeo-variant-articles-by-year.csv (연도별 문자별 기사 수).
실행: python count_nyeo_variants.py  (notebooks/ 에서)
"""
import glob
import re
import warnings

import pandas as pd

import title_source

warnings.filterwarnings('ignore', category=UserWarning)
VARIANTS = {0x5973: 'U+5973', 0xF981: 'U+F981', 0x2F25: 'U+2F25'}
WORD = re.compile(r'[\w가-힣A-Za-z0-9]')

def position(title: str, i: int) -> str:
    prev = title[i - 1] if i > 0 else ' '
    nxt = title[i + 1] if i + 1 < len(title) else ' '
    p, n = bool(WORD.match(prev)), bool(WORD.match(nxt))
    return 'infix' if p and n else 'suffix' if p else 'prefix' if n else 'simplex'

NYE = re.compile('[' + ''.join(chr(c) for c in VARIANTS) + ']')      # 문자를 직접 쓰지 않고 코드포인트로 적는다
hits = title_source.load_title_hits()                               # 제목 DB의 원자료(제목에 男·女가 있는 기사)
hits = hits[hits['excluded'].isna()]                                # 분석 기사만
rows = []
for d, t in zip(hits['date'], hits['headline'].fillna('')):
    year = int(str(d)[:4])
    for m in NYE.finditer(t):
        rows.append((year, position(t, m.start()), VARIANTS[ord(m.group())]))

# 기사 단위: 연도별로 男(U+7537)·女(U+5973)·女(U+F981)를 제목에 포함한 기사 수(3.1.1절의 2022년 예시)
M, U, C, K = chr(0x7537), chr(0x5973), chr(0xF981), chr(0x2F25)
ha = pd.DataFrame({'year': hits['date'].astype(str).str[:4].astype(int), 't': hits['headline'].fillna('').astype(str)})
for name, ch in (('男 U+7537', M), ('女 U+5973', U), ('女 U+F981', C), ('女 U+2F25', K)): ha[name] = ha.t.str.contains(ch, regex=False)
ha['女(세 문자 합)'] = ha[['女 U+5973', '女 U+F981', '女 U+2F25']].any(axis=1)
by_year = ha.groupby('year').agg(기사=('t', 'size'), **{c: (c, 'sum') for c in ha.columns[2:]})
by_year.to_csv('../data/nyeo-variant-articles-by-year.csv', encoding='utf-8-sig')
print(by_year.loc[[2012, 2022, 2023]].to_string())

r = pd.DataFrame(rows, columns=['year', 'position', 'variant'])
counts = r.groupby(['year', 'position', 'variant']).size().rename('n').reset_index()
counts.to_csv('../data/nyeo-variant-counts.csv', index=False, encoding='utf-8-sig')

print('女 출현', len(r), r['variant'].value_counts().to_dict())
print((r['variant'].value_counts(normalize=True) * 100).round(1).to_dict())
print(pd.crosstab(r['position'], r['variant'], normalize='index').round(3))
dec = pd.cut(r['year'], [1989, 1999, 2009, 2019, 2025], labels=['1990s', '2000s', '2010s', '2020–25'])
print(pd.crosstab(dec, r['variant'], normalize='index').round(3))
