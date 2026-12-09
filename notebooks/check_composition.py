"""자료 구성과 강건성 점검 (심사 쟁점 1·2, 계획서 W1).

한자 표지로 한정한 자료가 언론사에 따라 얼마나 치우치는지, 수록 언론사의 구성이 시기에 따라 어떻게 달라졌는지,
그리고 그 변화를 통제해도 접미사의 핵심 결과(2010–2012년 [X-女] 급증, 2016년 급락, 2023년 [X-男] 우위)가 유지되는지를 확인한다.
접미사 수치는 본문의 분석 집합(수량 어기 제외, [+사람] 어기)을 기준으로 한다.

입력: full.csv, 판정 시트,
      data/bigkinds-articles-by-year-press.csv (연도×언론사 전체 기사 수; 2026-12-05 화면, parse_bigkinds_year_pages.py),
      data/title-hits-by-year-press.csv (연도×언론사 제목에 표지가 있는 기사 수; title_source.py),
      data/bigkinds-raw-hangul-hanja/<단어>/ (한글형 제목 검색 원본)
전체 기사 수의 기준: 빅카인즈 화면의 언론사별 건수는 '분석 제외'(중복·예외) 기사를 포함한다. 그래서 언론사별·패널의 1,000건당 비율은
분자(제목에 표지가 있는 기사)도 분석 제외를 포함해 계산한다(본문 〈표 2〉의 연도별 비율은 분자·분모 모두 분석 기사 기준).
출력(data/): composition-by-press.csv, composition-by-type.csv, composition-by-year.csv,
            robustness-panel.csv, robustness-within-press.csv, robustness-share-by-type.csv, robustness-dedup.csv,
            composition-hangul-by-press.csv
실행: python check_composition.py  (notebooks/ 에서)
"""
import glob, os, unicodedata, warnings
import pandas as pd

warnings.filterwarnings('ignore')
ROOT = '../data/'
PANEL_YEARS = range(2005, 2026)

full = pd.read_csv(ROOT + 'news-title-gender-tokens-all-sections-1990-2025-full.csv', index_col='token_id', dtype={'news_id': str})
df = full[full.gender.isin(['男', '女']) & ~full.wordplay & full.entail].copy()
ref = pd.read_excel(ROOT + 'annotation/referent-bases-1990-2025.xlsx', sheet_name='suffix')
js = dict(zip(ref.base.astype(str), ref.draft))
S = df[(df.morphology == 'suffix') & ~df.numeric].copy()
S = S[S.base1.astype(str).map(js).fillna('미주석') != '비사람']            # 접미사 분석 집합
NALL, KALL = '전체 기사(분석 제외 포함)', '검색 기사(분석 제외 포함)'
Ny = pd.read_csv(ROOT + 'bigkinds-articles-by-year-press.csv', encoding='utf-8-sig')          # year, 유형, 언론사, 전체 기사(분석 제외 포함)
Ky = pd.read_csv(ROOT + 'title-hits-by-year-press.csv', encoding='utf-8-sig')                 # year, 언론사, 분석 기사, 분석 제외
Ky[KALL] = Ky['분석 기사'] + Ky['분석 제외']
ptype = dict(zip(Ny['언론사'], Ny['유형']))
Nw = Ny.pivot(index='언론사', columns='year', values=NALL)
Kw = Ky.pivot(index='언론사', columns='year', values=KALL).reindex(index=Nw.index, columns=Nw.columns).fillna(0)
assert set(df.press) <= set(ptype), sorted(set(df.press) - set(ptype))
df['ptype'], S['ptype'] = df.press.map(ptype), S.press.map(ptype)
fs = lambda d: (d.gender == '女').mean() if len(d) else float('nan')

# ---------------------------------------------------------------- 1. 언론사별·유형별 빈도
art = full.drop_duplicates('news_id')                                    # 기사 단위(제목 DB 전체; 분석 기사)
by = Ny.drop_duplicates('언론사').set_index('언론사')[['유형']].copy()
by[NALL] = Nw.sum(axis=1)
by['검색 기사(1990–2025)'] = art.groupby('press').size()                # 제목 DB의 기사(분석 기사)
by[KALL] = Kw.sum(axis=1)
by['성별 지칭어 토큰'] = df.groupby('press').size()
by['접미사 분석 집합 토큰'] = S.groupby('press').size()
by['접미사 女'] = S[S.gender == '女'].groupby('press').size()
by = by.fillna(0).astype({c: int for c in by.columns if c != '유형'})
by['1,000건당'] = (1000 * by[KALL] / by[NALL]).round(2)
by = by.sort_values(['유형', '검색 기사(1990–2025)'], ascending=[True, False])
by.to_csv(ROOT + 'composition-by-press.csv', encoding='utf-8-sig')
tp = by.groupby('유형').agg(언론사=('유형', 'size'), **{c: (c, 'sum') for c in ['검색 기사(1990–2025)', KALL, NALL, '성별 지칭어 토큰', '접미사 분석 집합 토큰']})
tp['1,000건당'] = (1000 * tp[KALL] / tp[NALL]).round(2)
tp['검색 기사 비중'] = (tp['검색 기사(1990–2025)'] / tp['검색 기사(1990–2025)'].sum()).round(4)
tp = tp.sort_values('검색 기사(1990–2025)', ascending=False)
tp.to_csv(ROOT + 'composition-by-type.csv', encoding='utf-8-sig')
print('== 유형별'); print(tp.to_string())
print('전체 1,000건당(분석 제외 포함):', round(1000 * by[KALL].sum() / by[NALL].sum(), 2))
print('검색 기사 0건 언론사:', by[by['검색 기사(1990–2025)'] == 0].index.tolist())
top10 = by.sort_values('검색 기사(1990–2025)', ascending=False).head(10)
print('상위 10개사 비중:', round(top10['검색 기사(1990–2025)'].sum() / len(art), 4), '| 1위', top10.index[0], round(top10['검색 기사(1990–2025)'].iloc[0] / len(art), 4))
print(by[by['유형'] == '전국일간지'].sort_values('1,000건당')[['검색 기사(1990–2025)', KALL, NALL, '1,000건당', '접미사 분석 집합 토큰']].to_string())
print(by.loc[[q for q in ['프레시안', '미디어오늘', '한겨레21', '시사IN'] if q in by.index], ['검색 기사(1990–2025)', KALL, NALL, '1,000건당']].to_string())

# ---------------------------------------------------------------- 2. 연도별 출현 언론사 수와 유형 구성
yr = pd.DataFrame({'출현 언론사 수': df.groupby('year').press.nunique(), '접미사 출현 언론사 수': S.groupby('year').press.nunique()})
mix = pd.crosstab(S.year, S.ptype, normalize='index').round(4).add_prefix('접미사 비중: ')
yr = yr.join(mix).fillna(0)
# 빅카인즈에 그해 기사가 수록된 언론사 수, 그 가운데 표지 제목이 한 건도 없는 언론사와 그 기사 비중(분석 제외 포함 기준)
zero = (Nw > 0) & (Kw == 0)
yr['기사가 수록된 언론사 수'] = (Nw > 0).sum(); yr['표지 제목 0건 언론사 수'] = zero.sum(); yr['표지 제목 0건 언론사의 기사 비중'] = (Nw.where(zero).sum() / Nw.sum()).round(4)
yr.to_csv(ROOT + 'composition-by-year.csv', encoding='utf-8-sig')
z90 = zero.loc[:, 1990:1997]; print('1990–1997년 표지 제목 0건 언론사(연수):', z90.sum(axis=1)[z90.sum(axis=1) > 0].sort_values(ascending=False).to_dict())
print('== 연도별'); print(yr.loc[[1990, 1995, 1997, 1998, 2000, 2005, 2009, 2010, 2012, 2016, 2020, 2023, 2025], ['출현 언론사 수', '기사가 수록된 언론사 수', '표지 제목 0건 언론사 수', '표지 제목 0건 언론사의 기사 비중', '접미사 비중: 경제일간지', '접미사 비중: 전국일간지', '접미사 비중: 지역일간지', '접미사 비중: 인터넷신문']].to_string())

# ---------------------------------------------------------------- 3. 유형별 女 비율(접미사 분석 집합)
top5 = S.press.value_counts().head(5)
rows = {}
for y in range(2007, 2026):
    d = S[S.year == y]; r = {'전체': fs(d), 'n': len(d)}
    for t in ['전국일간지', '경제일간지', '지역일간지', '인터넷신문']: r[t] = fs(d[d.ptype == t]); r['n ' + t] = int((d.ptype == t).sum())
    r['상위 5개사 제외'] = fs(d[~d.press.isin(top5.index)])
    rows[y] = r
sh = pd.DataFrame(rows).T.round(4)
sh.to_csv(ROOT + 'robustness-share-by-type.csv', encoding='utf-8-sig')
print('== 유형별 女 비율(%)', '| 상위 5개사:', top5.to_dict()); print((100 * sh.loc[[2010, 2012, 2014, 2015, 2016, 2017, 2022, 2023, 2024, 2025], ['전체', '전국일간지', '경제일간지', '지역일간지', '인터넷신문', '상위 5개사 제외']]).round(1).to_string())

# ---------------------------------------------------------------- 4. 고정 패널
pres = df.groupby(['press', 'year']).size().unstack(fill_value=0)
panel = pres.index[(pres[list(PANEL_YEARS)] > 0).all(axis=1)]
Sp = S[S.press.isin(panel)]
pan = pd.DataFrame({'전체 女': S[S.gender == '女'].groupby('year').size(), '전체 男': S[S.gender == '男'].groupby('year').size(),
                    '패널 女': Sp[Sp.gender == '女'].groupby('year').size(), '패널 男': Sp[Sp.gender == '男'].groupby('year').size()}).fillna(0).astype(int)
pan['전체 女 비율'] = (pan['전체 女'] / (pan['전체 女'] + pan['전체 男'])).round(4); pan['패널 女 비율'] = (pan['패널 女'] / (pan['패널 女'] + pan['패널 男'])).round(4)
pan['패널 비중'] = ((pan['패널 女'] + pan['패널 男']) / (pan['전체 女'] + pan['전체 男'])).round(4)
# 기사 1,000건당 비율(제목에 표지가 있는 기사 / 전체 기사; 둘 다 분석 제외 포함): 전체와 패널
pan['전체 1,000건당'] = (1000 * Kw.sum() / Nw.sum()).round(4); pan['패널 1,000건당'] = (1000 * Kw.loc[panel].sum() / Nw.loc[panel].sum()).round(4)
pan['패널 기사 비중'] = (Nw.loc[panel].sum() / Nw.sum()).round(4)
pan.to_csv(ROOT + 'robustness-panel.csv', encoding='utf-8-sig')
print(f'== 고정 패널: {PANEL_YEARS[0]}–{PANEL_YEARS[-1]}년 매년 토큰이 있는 언론사 {len(panel)}개'); print(' '.join(panel))
print(pd.Series(panel.map(ptype)).value_counts().to_dict())
print(pan.loc[2009:].to_string())

# ---------------------------------------------------------------- 5. 언론사 내부 비교
Sf = S[S.gender == '女']
py = Sf.groupby(['press', 'year']).size().unstack(fill_value=0).reindex(columns=range(1990, 2026), fill_value=0)
sel = py.index[py[list(range(2010, 2016))].sum(axis=1) >= 100]
w = pd.DataFrame({'2007–2009 연평균': py.loc[sel, [2007, 2008, 2009]].mean(axis=1).round(1), '2010–2012 연평균': py.loc[sel, [2010, 2011, 2012]].mean(axis=1).round(1),
                  '2015': py.loc[sel, 2015], '2016': py.loc[sel, 2016], '2010–2015 합계': py.loc[sel, list(range(2010, 2016))].sum(axis=1)})
w['급증'] = w['2010–2012 연평균'] > w['2007–2009 연평균']; w['2016 감소'] = w['2016'] < w['2015']
w = w.sort_values('2010–2015 합계', ascending=False); w.to_csv(ROOT + 'robustness-within-press.csv', encoding='utf-8-sig')
print(f'== 언론사 내부: [X-女] 2010–2015년 100토큰 이상 {len(sel)}개사 | 2010–2012 증가 {int(w["급증"].sum())}개사 | 2016 감소 {int(w["2016 감소"].sum())}개사')
print('2016에 줄지 않은 언론사:', w[~w['2016 감소']][['2015', '2016']].to_dict('index'))
print(w.head(8).to_string())

# ---------------------------------------------------------------- 6. 같은 제목의 기사
a = art.copy(); a['dup_n'] = a.groupby('headline').headline.transform('size')
dup = a[a.dup_n > 1]
print('== 제목 문자열이 2회 이상인 기사:', len(dup), f'({len(dup) / len(a):.1%}) | 서로 다른 제목', dup.headline.nunique())
keep_within = ~a.duplicated(['press', 'headline']); keep_all = ~a.duplicated('headline')
rows = []
for name, keep in (('원자료', pd.Series(True, index=a.index)), ('같은 언론사 안의 같은 제목 제거', keep_within), ('같은 제목 모두 제거', keep_all)):
    ids = set(a.news_id[keep]); d = S[S.news_id.isin(ids)]
    rows.append({'처리': name, '기사': len(ids), '접미사 토큰': len(d), **{f'女 비율 {y}': round(fs(d[d.year == y]), 6) for y in (2012, 2016, 2023)}, '2015': int((d.year == 2015).sum()), '2016': int((d.year == 2016).sum())})
dd = pd.DataFrame(rows); dd.to_csv(ROOT + 'robustness-dedup.csv', index=False, encoding='utf-8-sig'); print(dd.to_string(index=False))

# ---------------------------------------------------------------- 7. 한글형의 언론사별 제목 건수
words = ['동거녀', '동거남', '내연녀', '내연남', '만취녀', '돌싱녀']
hroot = ROOT + 'bigkinds-raw-hangul-hanja/'
folders = {unicodedata.normalize('NFC', f): f for f in os.listdir(hroot)}
rows = {}
for wd in words:
    files = glob.glob(hroot + folders[wd] + '/*.xlsx') if wd in folders else []
    if not files: continue
    d = pd.concat([pd.read_excel(f, dtype=str) for f in files], ignore_index=True).drop_duplicates('뉴스 식별자')
    d = d[d['제목'].fillna('').str.contains(wd, regex=False)]
    rows[wd] = d.groupby('언론사').size()
hg = pd.DataFrame(rows).fillna(0).astype(int)
hg['합계'] = hg.sum(axis=1); hg[NALL] = by[NALL]; hg['10만 건당'] = (1e5 * hg['합계'] / hg[NALL]).round(1)      # 분자는 분석 기사, 분모는 분석 제외 포함
hg.to_csv(ROOT + 'composition-hangul-by-press.csv', encoding='utf-8-sig')
nat = by[by['유형'] == '전국일간지'].index
print('== 한글형 제목 건수(전국일간지)'); print(hg.reindex(nat).sort_values('10만 건당').to_string())
