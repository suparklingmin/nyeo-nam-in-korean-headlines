"""한글/한자 비교: 빅카인즈 검색 결과에서 어절 단위로 세는 집계기.

입력
  한글형: data/bigkinds-raw-hangul-hanja/<단어>/*.xlsx
          빅카인즈에서 <단어>를 바이그램·제목·1990–2025·분석 기사로 검색해 내보낸 파일(여러 개여도 됨, 기간을 나눠 받아도 됨).
          폴더 이름이 검색 단어다(예: data/bigkinds-raw-hangul-hanja/30대남/NewsResult_19900101-20251231.xlsx).
  제목+본문: data/bigkinds-raw-hangul-hanja-body/<단어>/*.xlsx (한글형·한자형 모두 가능; '○○녀 비판 사례'처럼 본문 담론 규모도 볼 단어)
          같은 단어를 바이그램·제목+본문으로 검색해 내보낸 파일. 제목 판정은 이 파일의 제목 열로 그대로 할 수 있으므로
          (제목 검색 결과 ⊂ 제목+본문 검색 결과), 제목 전용 내보내기가 없으면 이 파일로 n_whole·n_substring을 세고,
          검색에 걸린 기사 수 전체를 n_body(본문 포함 담론 규모; 본문은 첫 200자만 제공되어 어절 판정 불가)로 기록한다.
  한자형: data/news-title-gender-tokens-all-sections-1990-2025-full.csv (제목에 男·女가 든 기사 전체 = DB)
  단어 목록: data/hangul-hanja-by-year.csv 의 (category, pair, script, word)

규칙 (한글·한자 동일)
  n_whole     : 단어가 한 어절을 이룸 — 앞은 어절 시작(제목 시작·공백·문장부호), 뒤는 어절 끝이거나 조사 연쇄 뒤 어절 끝.
                '30대남자', '30대남성', '초등여교사'는 세지 않고 '30대남', '30대남이', '30대남에게'는 센다.
  n_substring : 글자 연쇄 포함(바이그램 검색 건수와 같은 뜻, 참고용)
  단위는 기사(뉴스 식별자 중복 제거), 연도는 '일자' 앞 4자리. '분석제외 여부'가 표시된 기사(중복·예외)는 뺀다. 결과 0건인 빈 파일은 건너뛴다.

출력: data/hangul-hanja-by-year-auto.csv (category, pair, script, word, year, n_whole, n_substring, n_body, source)
      n_body는 제목+본문 내보내기가 있는 단어만 채워지고 나머지는 빈칸.

실행: python count_hangul_hanja.py  (notebooks/ 에서)
"""
import glob
import os
import re
import unicodedata

import pandas as pd

ROOT = '../data/'
RAW_DIR = ROOT + 'bigkinds-raw-hangul-hanja/'          # 제목 검색 내보내기
BODY_DIR = ROOT + 'bigkinds-raw-hangul-hanja-body/'    # 제목+본문 검색 내보내기
FULL = ROOT + 'news-title-gender-tokens-all-sections-1990-2025-full.csv'
WORDS = ROOT + 'hangul-hanja-by-year.csv'
OUT = ROOT + 'hangul-hanja-by-year-auto.csv'
YEARS = range(1990, 2026)

NYE = unicodedata.lookup('CJK UNIFIED IDEOGRAPH-5973')
NYE1 = unicodedata.lookup('CJK COMPATIBILITY IDEOGRAPH-F981')
NYE2 = unicodedata.lookup('KANGXI RADICAL WOMAN')

# 조사 연쇄: 전처리 노트북과 같은 목록
with open(ROOT + 'resources/aux_josa.txt') as f:
    aux_list = f.read().split()
with open(ROOT + 'resources/case_josa.txt') as f:
    case_list = f.read().split()
case0_list = ['가', '이', '를', '을', '의', '아', '야', '나', '도']
affix_list = ['끼리', '만큼', '들']
aux_list = [j for j in aux_list if j not in case0_list]
case_list = [j for j in case_list if j not in case0_list]
alt = lambda lst: '|'.join(map(re.escape, lst))
JOSA_TAIL = fr'(?:{alt(affix_list)})*(?:{alt(case_list)})?(?:{alt(aux_list)})*(?:{alt(case0_list)})?'

LETTER = r'[가-힣ㄱ-ㅎㅏ-ㅣ一-鿿A-Za-z0-9]'   # 어절을 이루는 글자(한글·한자·영문·숫자)

def whole_word_regex(word: str) -> re.Pattern:
    w = re.escape(word)
    return re.compile(fr'(?<!{LETTER}){w}{JOSA_TAIL}(?!{LETTER})')

def normalize(title: str) -> str:
    return str(title).replace(NYE1, NYE).replace(NYE2, NYE)

def count_by_year(frame: pd.DataFrame, word: str) -> tuple[pd.Series, pd.Series]:
    """frame: columns year, news_id, title. 기사 단위 연도별 (n_whole, n_substring)."""
    t = frame['title']
    sub = frame[t.str.contains(word, regex=False)]
    whole = sub[sub['title'].str.contains(whole_word_regex(word))]
    return (whole.groupby('year')['news_id'].nunique().reindex(YEARS, fill_value=0),
            sub.groupby('year')['news_id'].nunique().reindex(YEARS, fill_value=0))

def load_downloads(word: str, root: str = RAW_DIR) -> pd.DataFrame | None:
    files = sorted(glob.glob(os.path.join(root, word, '*.xlsx')))
    files = [f for f in files if not os.path.basename(f).startswith('~$')]
    if not files:
        return None
    parts, n_excluded = [], 0
    for f in files:
        a = pd.read_excel(f, dtype=str, engine='openpyxl')
        if a.empty or '제목' not in a.columns:          # 검색 결과 0건이면 빈 파일로 내보내짐
            continue
        if '분석제외 여부' in a.columns:                 # 빅카인즈 '분석 제외'(중복·예외) 기사는 뺀다
            flagged = a['분석제외 여부'].notna()
            n_excluded += int(flagged.sum())
            a = a[~flagged]
        parts.append(pd.DataFrame({'news_id': a['뉴스 식별자'], 'year': a['일자'].str[:4].astype(int), 'title': a['제목'].map(normalize)}))
    if not parts:
        return pd.DataFrame(columns=['news_id', 'year', 'title'])
    df = pd.concat(parts, ignore_index=True).drop_duplicates('news_id')
    excluded_counts[word if root == RAW_DIR else word + '(본문)'] = n_excluded
    return df

words = pd.read_csv(WORDS, dtype=str)[['category', 'pair', 'script', 'word']].drop_duplicates()
db = pd.read_csv(FULL, usecols=['news_id', 'year', 'headline'], dtype={'news_id': str})
db = pd.DataFrame({'news_id': db['news_id'], 'year': db['year'].astype(int), 'title': db['headline'].map(normalize)}).drop_duplicates('news_id')

rows, missing, excluded_counts, body_checks = [], [], {}, []
for _, r in words.iterrows():
    word = r['word']
    body = load_downloads(word, BODY_DIR)                      # 제목+본문 내보내기(있으면)
    n_body = body.groupby('year')['news_id'].nunique().reindex(YEARS, fill_value=0) if body is not None else None
    if r['script'] == '한자':
        frame, source = db, 'DB(제목 男·女 전체)'
    else:
        frame = load_downloads(word)
        source = '빅카인즈 내보내기(바이그램·제목)'
        if frame is None and body is not None:                # 제목 전용 내보내기가 없으면 제목+본문 내보내기의 제목 열로 판정
            frame, source = body, '빅카인즈 내보내기(바이그램·제목+본문)의 제목'
        if frame is None:
            missing.append(word)
            continue
    whole, sub = count_by_year(frame, word)
    if body is not None and frame is not body:                 # 제목+본문 결과 ⊃ 제목 결과인지 점검(제목 판정 건수가 같아야 함)
        whole_b, sub_b = count_by_year(body, word)
        body_checks.append((word, int(whole.sum()), int(whole_b.sum()), int(sub.sum()), int(sub_b.sum())))
    for y in YEARS:
        rows.append({'category': r['category'], 'pair': r['pair'], 'script': r['script'], 'word': word, 'year': y,
                     'n_whole': int(whole[y]), 'n_substring': int(sub[y]),
                     'n_body': int(n_body[y]) if n_body is not None else pd.NA, 'source': source})

out = pd.DataFrame(rows)
out['n_body'] = out['n_body'].astype('Int64')
out.to_csv(OUT, index=False)
summary = out.groupby(['category', 'script', 'word'], sort=False)[['n_whole', 'n_substring', 'n_body']].sum(min_count=1)
print(summary.to_string())
print('\n분석 제외(중복·예외)로 뺀 기사 수:', excluded_counts)
print('내보내기 파일이 없는 한글형 단어:', missing)
if body_checks:
    print('\n제목 전용 vs 제목+본문 내보내기의 제목 판정 (단어, 어절 제목/어절 본문파일, 연쇄 제목/연쇄 본문파일):')
    for c in body_checks:
        print('  ', c, '' if c[1] == c[2] and c[3] == c[4] else '← 불일치')
