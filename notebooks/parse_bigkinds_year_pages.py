"""빅카인즈 연도별 전체 기사 수: 검색어 없이 연도별로 검색한 화면(웹페이지 저장본)에서 건수를 읽는다 (계획서 W1·D5).

입력
  data/bigkinds-search-by-year/{1990..2025}.html   검색어 없이 1월 1일–12월 31일로 검색한 결과 화면을 '웹페이지, 완전'으로 저장한 것
                                                   (2026-12-05 저장; 화면에 기사 리드가 들어 있으므로 비공개 저장소 전용)
출력
  data/bigkinds-articles-by-year.csv            연도별 전체 기사(분석 제외 포함)·분석 기사·분석 제외·기사가 있는 언론사 수
  data/bigkinds-articles-by-year-press.csv      연도×언론사 전체 기사 수(분석 제외 포함; 0건도 적는다)
  data/bigkinds-articles-by-year-category.csv   연도×통합 분류 기사 수(한 기사가 여러 분류에 들 수 있어 합이 전체보다 크다)

읽는 곳: 화면 왼쪽 필터 패널의 언론사별 건수(.provider-cnt), 통합 분류별 건수(.category-cnt), 검색 결과 수(.total-news-cnt),
분석 기사(.tm-use-cnt)·분석 제외(.not-tm-use-cnt) 건수, 검색 조건(#search-form-data).
언론사별 건수는 분석 제외(중복·예외) 기사를 포함한 수다. 분석 기사만의 언론사별 건수는 화면에 없다.

실행: python parse_bigkinds_year_pages.py  (notebooks/ 에서)
"""
import glob, html, json, os, re

import pandas as pd

ROOT = '../data/'
SRC = ROOT + 'bigkinds-search-by-year/'

def num(s): return int(s.replace(',', ''))

def parse(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    form = json.loads(html.unescape(re.search(r'id="search-form-data"[^>]*value="([^"]*)"', t).group(1)))
    prov = {html.unescape(n).strip(): num(v) for n, c, v in
            re.findall(r'<a class="tit">([^<]+?)\s*<small class="provider-cnt" data-code="(\d+)">\(([\d,]+)\)</small>', t)}
    cat = {html.unescape(n).strip(): num(v) for n, v in
           re.findall(r'<a class="tit">([^<]+?)<small class="category-cnt"[^>]*>\(([\d,]+)\)</small>', t)}
    total = num(re.search(r'class="total-news-cnt">([\d,]+)<', t).group(1))
    use = num(re.search(r'class="tm-use-cnt">\(([\d,]+)\)', t).group(1)); non = num(re.search(r'class="not-tm-use-cnt">\(([\d,]+)\)', t).group(1))
    return form, prov, cat, total, use, non

if __name__ == '__main__':
    kinds = pd.read_csv(ROOT + 'article-number-by-company.csv').set_index('언론사')['유형']      # 언론사 유형(빅카인즈의 구분)
    years, press, cats = [], [], []
    for path in sorted(glob.glob(SRC + '[12][0-9][0-9][0-9].html')):
        y = int(os.path.basename(path)[:4])
        form, prov, cat, total, use, non = parse(path)
        # 검색 조건 확인: 그해 1월 1일–12월 31일, 검색어 없음, 언론사·분류 제한 없음
        assert form.get('startDate') == f'{y}-01-01' and form.get('endDate') == f'{y}-12-31', (y, form.get('startDate'), form.get('endDate'))
        assert not form.get('searchKey') and not form.get('providerCodes') and not form.get('categoryCodes'), (y, form)
        assert sum(prov.values()) == total == use + non, (y, sum(prov.values()), total, use, non)
        assert set(prov) == set(kinds.index), (y, set(prov) ^ set(kinds.index))
        years.append({'year': y, '전체 기사(분석 제외 포함)': total, '분석 기사': use, '분석 제외': non, '기사가 있는 언론사': sum(v > 0 for v in prov.values())})
        press += [{'year': y, '유형': kinds[p], '언론사': p, '전체 기사(분석 제외 포함)': v} for p, v in prov.items()]
        cats += [{'year': y, '통합 분류': c, '기사 수': v} for c, v in cat.items()]
    years, press, cats = pd.DataFrame(years), pd.DataFrame(press), pd.DataFrame(cats)
    assert len(years) == 36 and years.year.tolist() == list(range(1990, 2026))
    years.to_csv(ROOT + 'bigkinds-articles-by-year.csv', index=False, encoding='utf-8-sig')
    press.sort_values(['year', '유형', '언론사']).to_csv(ROOT + 'bigkinds-articles-by-year-press.csv', index=False, encoding='utf-8-sig')
    cats.to_csv(ROOT + 'bigkinds-articles-by-year-category.csv', index=False, encoding='utf-8-sig')
    print(years.to_string(index=False))
    print('합계', years.iloc[:, 1:4].sum().to_dict())
    print(cats.pivot(index='year', columns='통합 분류', values='기사 수').iloc[[0, 10, 20, 30, 35]].to_string())
