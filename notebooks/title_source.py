"""제목 DB의 원자료 읽기: 제목+본문 검색 결과에서 제목에 男·女가 있는 기사를 뽑는다 (2026-12-05, 계획서 D7).

배경
  2026-10월까지의 제목 DB는 빅카인즈에서 검색 대상을 '제목'으로 두고 형태소 검색으로 받은 것이다
  (data/bigkinds-raw-all-sections/, 248,238건). 형태소 검색은 '女風'·'男心'처럼 한자어 속에 든 표지와 일부 제목을 놓친다.
  2026-12-05에 검색 대상을 '제목+본문', 검색 방식을 '형태소/바이그램'으로 두고 다시 받았으므로(두 벌: U+5973만 든 1차분과
  U+F981·U+2F25를 더한 추가분), 여기서 제목에 표지가 있는 기사를 뽑아 제목 DB의 원자료로 쓴다.

입력
  data/bigkinds-raw-head-body-morph-bigram-all-sections/NewsResult_*.xlsx
  data/bigkinds-raw-head-body-f981-morph-bigram-all-sections/NewsResult_*.xlsx
출력
  data/news-title-hits-head-body-1990-2025.csv   제목에 표지가 있는 기사(분석 제외 표시 포함; 뉴스 식별자 중복 제거). 캐시(gitignore).
  data/article-counts-all-sections.csv           파일별 건수(행·분석 제외·제목에 표지가 있는 행)
  data/title-source-summary.csv                  합집합·분석 기사·제목에 표지가 있는 기사 수(정제 흐름표의 첫 단계)
  data/title-hits-by-year-press.csv              연도×언론사별 제목에 표지가 있는 기사 수(분석 기사 / 분석 제외)

쓰임
  import title_source; hits = title_source.load_title_hits()      # 전처리 노트북
  python title_source.py                                          # 캐시와 건수표를 다시 만든다(notebooks/ 에서)

주의: 표지 문자는 코드포인트로 적는다. 소스에 호환 한자(U+F981)를 문자로 쓰면 편집 과정에서 통합 한자(U+5973)로 바뀔 수 있다.
"""
import glob, os, re
from multiprocessing import Pool

import openpyxl
import pandas as pd

ROOT = '../data/'
FOLDERS = ['bigkinds-raw-head-body-morph-bigram-all-sections', 'bigkinds-raw-head-body-f981-morph-bigram-all-sections']
CACHE = 'news-title-hits-head-body-1990-2025.csv'
COLS = ['뉴스 식별자', '일자', '언론사', '제목', '통합 분류1', '통합 분류2', '통합 분류3', '분석제외 여부']
NAMES = ['news_id', 'date', 'press', 'headline', 'section1', 'section2', 'section3', 'excluded']
MARK = re.compile('[' + chr(0x7537) + chr(0x5973) + chr(0xF981) + chr(0x2F25) + ']')        # 男, 女(통합), 女(호환), 女(강희 부수)

def files(root=ROOT):
    return [f for d in FOLDERS for f in sorted(glob.glob(root + d + '/NewsResult_*.xlsx'))]

def _load(path):
    """파일 하나: (제목에 표지가 있는 행, 모든 행의 [뉴스 식별자, 분석 제외 여부])."""
    wb = openpyxl.load_workbook(path, read_only=True); ws = wb.active; ws.reset_dimensions()
    it = ws.iter_rows(values_only=True); hdr = list(next(it)); idx = [hdr.index(c) for c in COLS]
    hits, ids = [], []
    for r in it:
        if not (r and r[0]): continue
        ids.append((str(r[idx[0]]), r[idx[7]] is not None))
        t = r[idx[3]]
        if t is not None and MARK.search(str(t)): hits.append([r[i] for i in idx])
    wb.close()
    d = pd.DataFrame(hits, columns=NAMES)
    d['folder'], d['file'] = os.path.basename(os.path.dirname(path)), os.path.basename(path)
    return d, ids

def build(root=ROOT, processes=8):
    """원자료를 읽어 캐시와 건수표를 만들고, 제목에 표지가 있는 기사(분석 제외 포함)를 돌려준다."""
    fs = files(root)
    assert fs, '제목+본문 검색 원자료가 없다: ' + root
    with Pool(processes) as pool:
        parts = pool.map(_load, fs)
    counts = pd.DataFrame([{'folder': os.path.basename(os.path.dirname(f)), 'file': os.path.basename(f), 'articles': len(ids),
                            'excluded': sum(e for _, e in ids), 'title_hits': len(d), 'title_hits_excluded': int(d.excluded.notna().sum())}
                           for f, (d, ids) in zip(fs, parts)])
    counts.to_csv(root + 'article-counts-all-sections.csv', index=False)
    allids = pd.DataFrame([x for _, ids in parts for x in ids], columns=['news_id', 'excluded']).drop_duplicates('news_id')
    hits = pd.concat([d for d, _ in parts], ignore_index=True)
    hits['news_id'], hits['date'] = hits.news_id.astype(str), hits.date.astype(str)
    hits = hits.drop_duplicates('news_id').sort_values(['date', 'news_id']).reset_index(drop=True)
    summary = pd.DataFrame([('검색 결과(두 내려받기의 합집합)', len(allids)), ('분석 기사(분석 제외 표시를 뺀 것)', int((~allids.excluded).sum())),
                            ('제목에 표지가 있는 기사(분석 제외 포함)', len(hits)), ('제목에 표지가 있는 분석 기사', int(hits.excluded.isna().sum()))], columns=['구분', '건수'])
    summary.to_csv(root + 'title-source-summary.csv', index=False, encoding='utf-8-sig')
    by = hits.assign(year=hits.date.str[:4].astype(int), use=hits.excluded.isna()).groupby(['year', 'press']).agg(**{'분석 기사': ('use', 'sum'), '분석 제외': ('use', lambda s: int((~s).sum()))}).reset_index()
    by.rename(columns={'press': '언론사'}).to_csv(root + 'title-hits-by-year-press.csv', index=False, encoding='utf-8-sig')
    hits.to_csv(root + CACHE, index=False)
    return hits

def load_title_hits(root=ROOT, rebuild=False):
    """제목에 표지가 있는 기사(분석 제외 표시 포함). 캐시가 원자료보다 새것이면 캐시를 읽는다."""
    cache, fs = root + CACHE, files(root)
    if not rebuild and os.path.exists(cache) and (not fs or os.path.getmtime(cache) >= max(os.path.getmtime(f) for f in fs)):
        return pd.read_csv(cache, dtype=str, keep_default_na=False, na_values=['']).pipe(lambda d: d.assign(excluded=d.excluded.where(d.excluded.notna(), None)))
    return build(root)

if __name__ == '__main__':
    h = build()
    print(pd.read_csv(ROOT + 'title-source-summary.csv', encoding='utf-8-sig').to_string(index=False))
    print('분석 제외 표시:', h.excluded.value_counts(dropna=False).to_dict())
