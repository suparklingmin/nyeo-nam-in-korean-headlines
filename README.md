# nyeo-nam-in-korean-headlines

한국어 뉴스 기사 제목에 쓰인 한자 성별 표지 女·男의 용례 데이터셋(1990–2025년)과 분석 코드

> **English summary.** Data and code for Park (2026), "‘○○-nyeo’ — and ‘○○-nam’ — in the Data: The Changing Distribution of Hanja Gender Markers in Korean News Headlines, 1990–2025" (*Korean Journal of Linguistics*). The dataset covers every 1990–2025 headline on BigKinds that contains the hanja gender marker 女 (*-nyeo*, "woman") or 男 (*-nam*, "man"): 251,471 headlines from 100 news outlets, yielding 268,182 gender-referring tokens classified by gender, morphological type (simplex, prefix, suffix) and base. Annotation sheets, aggregate tables and analysis notebooks are included. The code is MIT-licensed and the author's annotations and tables are CC BY-NC 4.0; the headline text is not covered by either license (see `LICENSE-DATA.md`). The documentation below is in Korean.

## 개요

이 저장소는 다음 논문의 자료, 코드, 판정 시트를 공개한다.

> 박수민. (2026). 〈데이터로 본 ‘○○女’, 그리고 ‘○○男’: 1990–2025년 뉴스 기사 제목에 나타난 한자 성별 표지의 분포 변화〉. 《언어》 51(4), 000-000.

한국언론진흥재단의 뉴스 분석 서비스 빅카인즈(BigKinds)에서 제목에 男 또는 女가 쓰인 기사를 전수 수집하고, 제목에서 표지를 포함한 어절을 추출해 성별 지칭어 토큰으로 정제했다.

| 항목 | 값 |
|:--|:--|
| 기간 | 1990년 1월 1일 – 2025년 12월 31일(36년) |
| 언론사 | 빅카인즈 수록 104개(제목에 표지가 있는 기사는 100개 언론사) |
| 섹션 | 전체 |
| 제목에 男·女가 있는 기사 | 251,471건 |
| 추출된 후보 어절(데이터셋의 행) | 269,319개 |
| 성별 지칭어 토큰 | 268,182개(女 160,280 · 男 107,902) |

## 저장소 구성

```
data/
  news-title-gender-tokens-all-sections-1990-2025-full.csv   데이터셋
  *.csv                                                      집계표
  annotation/                                                판정 시트
  resources/                                                 정제에 쓰는 자원 목록
notebooks/                                                   전처리·분석 노트북과 스크립트
plots/                                                       그림
LICENSE                                                      코드의 이용 조건(MIT)
LICENSE-DATA.md                                              자료의 이용 조건(CC BY-NC 4.0)
```

## 데이터셋

`data/news-title-gender-tokens-all-sections-1990-2025-full.csv` (UTF-8, 269,319행 × 22열)

제목에서 추출한 후보 어절 하나가 한 행이다. 분석에서 제외한 어절(복합 성별값 451, 언어유희 618, 성별 함의 없음 68)도 행으로 남기고 열의 값으로 표시했다. 성별 지칭어 토큰 268,182개는 `gender`가 男 또는 女이고 `wordplay`가 `False`, `entail`이 `True`인 행이다.

### 열

예시는 제목 “미모女, 재력男은 애인 있을 확률 높다?”(머니투데이, 2010년 11월 22일)에서 추출한 ‘재력男은’의 값이다.

| 열 | 뜻 | 예 |
|:--|:--|:--|
| `token_id` | 토큰의 고유 식별자(T + 일곱 자리 숫자) | T0050691 |
| `match` | 제목에서 추출된, 성별 표지를 포함한 어절 | 재력男은 |
| `token` | 어절을 정제한 성별 지칭어 토큰 | 재력男 |
| `gender` | 성별 표지(男, 女; 한 어절에 표지가 여럿이면 男女 등) | 男 |
| `morphology` | 형태소 유형(`simplex`, `prefix`, `suffix`; 복합 성별값은 `other`, `reduplication`) | suffix |
| `numeric` | 어기에 숫자가 포함되는지(‘20대女’) | False |
| `wordplay` | 언어유희인지(‘男다른’; `True`면 분석 제외) | False |
| `entail` | 표지가 지시 대상의 성별을 함의하는지(‘女축구감독’은 `False`; `False`면 분석 제외) | True |
| `start`, `end` | `headline` 안에서 토큰이 시작하는 인덱스와 끝나는 다음 인덱스(0부터) | 5, 8 |
| `base1` | 접미사의 어기([X-女]의 X). 접두사에서는 어절 안에서 표지 앞에 놓인 요소(‘경리女직원’의 ‘경리’) | 재력 |
| `base2` | 접두사의 어기([女-X]의 X) | |
| `headline` | 빅카인즈가 제공한 제목 | 미모女, 재력男은 애인 있을 확률 높다? |
| `news_id` | 빅카인즈 뉴스 식별자 | 02100201.20101122150000470 |
| `year`, `month`, `day` | 발행 연·월·일 | 2010, 11, 22 |
| `press` | 언론사 | 머니투데이 |
| `section1`, `section2`, `section3` | 빅카인즈 통합 분류(최대 3개) | 사회>여성 |
| `domain` | 영역(사회, 스포츠, 방송_연예, 기타). 통합 분류가 여럿이면 이 순서로 하나만 부여한다 | 사회 |

### 읽기

```python
import pandas as pd

df = pd.read_csv(
    "data/news-title-gender-tokens-all-sections-1990-2025-full.csv",
    dtype={"news_id": str},  # 문자열로 읽지 않으면 식별자가 숫자로 바뀐다
)

# 성별 지칭어 토큰 268,182개
tokens = df[df["gender"].isin(["男", "女"]) & ~df["wordplay"] & df["entail"]]
```

위와 같이 필터링한 토큰의 분포는 다음과 같다.

| 형태소 유형 | 男 | 女 | 합계 |
|:--|--:|--:|--:|
| 단일어 [男]·[女] | 41,187 | 42,180 | 83,367 |
| 접두사 [男-X]·[女-X] | 18,364 | 75,924 | 94,288 |
| 접미사 [X-男]·[X-女] | 48,351 | 42,176 | 90,527 |
| 합계 | 107,902 | 160,280 | 268,182 |

### 논문의 분석 집합

논문 4절의 분석은 위의 토큰을 다음과 같이 좁힌 집합을 쓴다.

- 단일어: 83,367토큰 전체.
- 접두사: 스포츠 섹션의 토큰(`section1`–`section3` 가운데 하나라도 ‘스포츠’로 시작)과 비사람 어기를 제외한 49,134토큰.
- 접미사: 수량 어기(`numeric`이 `True`)와 비사람 어기를 제외한 34,884토큰.

어기가 사람을 가리키는지는 `data/annotation/referent-bases-1990-2025.xlsx`의 타입 수준 판정을 따른다. 접두사는 `base2`, 접미사는 `base1`을 시트의 `base`와 대조하고, 비사람으로 판정된 어기만 제외한다(시트에 없는 어기는 포함한다).

### 유의 사항

- **女의 유니코드 문자.** 유니코드에는 女에 해당하는 문자가 셋 있다. 통합 한자 U+5973, 호환 한자 U+F981, 강희 부수 U+2F25다. 빅카인즈 제목의 女는 72.5%가 U+F981이므로, 통합 한자만으로 검색하면 용례의 약 4분의 3을 놓친다. 이 데이터셋에서는 세 문자를 모두 U+5973으로 통일했다. 통일하기 전의 분포는 `data/nyeo-variant-counts.csv`에 있다.
- **중복.** 제목 문자열이 다른 기사와 같은 기사 13,036건(5.2%)을 제거하지 않았다.
- **인명·기관명.** 어기가 인명이나 기관명인 토큰(‘대구제일女정보高’)은 데이터셋에 남아 있고, 판정 시트에서 비사람으로 처리한다.

## 수집과 정제

검색 조건은 다음과 같다(2026년 12월 5일 검색 및 다운로드).

- 검색 기간: 1990년 1월 1일 – 2025년 12월 31일
- 언론사·섹션(통합 분류): 전체
- 검색 대상: 제목과 본문
- 검색 방식: 형태소/바이그램
- 검색식: 男(U+7537), 女(U+5973), U+F981, U+2F25를 OR로 연결

검색 결과 887,852건에서 빅카인즈가 중복이나 분석 제외로 표시한 기사를 뺀 분석 기사가 847,595건이고, 그 가운데 제목에 男·女가 있는 251,471건이 자료다. 제목에서 정규표현식 `\w*[男女]\w*`로 후보 어절 269,319개를 추출한 뒤 조사와 접미 요소를 제거하고, 복합 성별값·언어유희·성별 함의가 없는 어절을 표시하고, 표지가 어절 가운데 놓인 어절을 접두사나 접미사로 재분류했다. 단계별 건수는 `data/cleaning-flow-counts-1990-2025.csv`에, 정제에 쓴 목록(조사, 접미 요소, 직업명, 종목명, 언어유희 등)은 `data/resources/`에 있다. 자세한 절차는 논문 3.1절을 참조한다.

## 판정 시트

`data/annotation/`의 시트는 모두 토큰이 아니라 타입(또는 기사) 단위의 판정이다.

| 파일 | 대상 | 판정 |
|:--|:--|:--|
| `referent-bases-1990-2025.xlsx` | 접두사 어기 1,735타입, 접미사 어기 1,694타입 | 사람 / 비사람 |
| `prefix-base-categories.csv` | 접두사 분석 집합의 고빈도 어기 300타입(토큰의 80%) | 의미 범주 13개(a–m) |
| `suffix-base-categories.csv` | 접미사 분석 집합의 고빈도 어기 300타입(토큰의 69%) | 의미 범주 16개(A–Q), 대분류 3개 |
| `meta-nyeo-codes.csv` | ‘○○녀’ 메타 보도 285건(2005–2025년) | 기사 유형 7개 |

각 시트에는 초안 열과 최종 열이 나란히 있고, 최종 열이 비어 있으면 초안이 최종 판정이다.

- `referent-bases-1990-2025.xlsx`: `README` 시트에 열 설명이 있고 `prefix`·`suffix` 시트에 판정이 있다. 사람은 어기가 사람(개인)을 가리키는 경우이고, 비사람은 장소·시설, 사물·신체, 추상·속성, 종목·대회, 사건, 조직이다. 팀·그룹 같은 집단과 시신·변사체는 비사람으로, ‘女2명’ 같은 수량·인원 표현은 사람으로 두었다. 판정은 `human` 열이 우선하고, 비어 있으면 `draft` 열을 따른다.
- `prefix-base-categories.csv`, `suffix-base-categories.csv`: 같은 어기는 男·女를 합쳐 한 행이다. 범주는 `category_draft` 열에 코드와 이름으로 적혀 있고(‘F 범죄·가해 행위’), `category` 열에 값이 있으면 그 값이 우선한다. 접미사의 대분류는 인적 속성(A·B·C·D·M·P), 외모·성격(J·K), 사건·행위(E·F·G·H·I·L·Q)이고, N(기타·비유·관형어)은 대분류에 속하지 않는다. `polarity_ref` 열은 목록을 만들 때의 참고값으로, 분석에 쓰지 않았다.
- `meta-nyeo-codes.csv`: 기사 유형은 A 사건·시리즈 보도, B 현상·표현 비평, L 언론·표기 지침 비평, C 여성혐오·젠더 담론, D 디지털 성범죄·불법촬영물, F 연예·방송 소재, E 기타다. 판정은 `human`, `review`, `auto` 순으로 비어 있지 않은 값을 쓴다.

범주의 정의와 예는 논문 3.3절과 부록 B에 있다.

## 집계표

`data/`의 나머지 CSV는 논문의 표와 그림에 쓴 집계다.

| 파일 | 내용 | 논문 |
|:--|:--|:--|
| `article-counts-all-sections.csv`, `article-counts-all-sections-body.csv` | 내려받은 검색 결과 파일별 기사 수 | 3.1.1절 |
| `title-source-summary.csv`, `cleaning-flow-counts-1990-2025.csv` | 검색 결과에서 토큰까지의 단계별 건수 | 3.1절 |
| `nyeo-variant-counts.csv`, `nyeo-variant-articles-by-year.csv` | 女의 유니코드 문자별 건수 | 3.1.1절 |
| `bigkinds-articles-by-year*.csv`, `title-hits-by-year-press.csv` | 빅카인즈 전체 기사 수와 제목에 표지가 있는 기사 수(연도, 언론사, 통합 분류별) | 3.1.2절 |
| `articles-per-1000-by-year.csv` | 기사 1,000건당 비율 | 4.2.1절 |
| `composition-*.csv`, `robustness-*.csv` | 언론사 구성과 강건성 점검 | 3.1.2절, 4.2.2절, 부록 C |
| `hangul-hanja-*.csv` | 한글형·한자형 39쌍의 제목 출현 기사 수 | 3.2.1절, 부록 A |
| `body-search-*.csv` | 제목+본문 검색 결과의 집계 | 3.2.2절 |
| `stats-chi2-1990-2025.csv`, `stats-period-1990-2025.csv` | 통계 검정 결과 | 4.1절, 4.2절 |
| `base-categories-*.csv`, `base-marked-prefix-*.csv`, `base-groups-suffix-*.csv` | 어기 의미 범주별 분포 | 4.3절, 부록 B |
| `type-concentration-suffix-1990-2025.csv`, `surge-contributors-suffix-2010-2012.csv` | 접미사의 타입 집중도와 급증에 기여한 타입 | 5.1절, 5.2절 |
| `meta-coverage-nyeo-*.csv` | ‘○○녀’ 메타 보도의 연도별 건수와 유형 | 3.3.4절, 5.1.2절 |
| `article-number-by-company.csv` | 언론사 유형 구분표. 건수 열은 1990–2024년 기준의 이전 집계로, 분석에 쓰지 않았다 | |

## 코드

`notebooks/`에 있다. Python 3.12에서 pandas, numpy, scipy, statsmodels, matplotlib, seaborn, openpyxl, tqdm을 쓴다.

| 파일 | 하는 일 |
|:--|:--|
| `2-explore-and-visualize.ipynb` | 데이터셋과 판정 시트를 읽어 분석 집합을 만들고, 논문의 표·그림·통계 검정을 산출한다 |
| `1-preprocess-and-postprocess.ipynb` | 검색 결과의 제목에서 후보 어절을 추출하고 정제해 데이터셋을 만든다 |
| `title_source.py` | 빅카인즈 내보내기에서 제목에 표지가 있는 기사를 추출한다 |
| `make_referent_sheet.py`, `make_prefix_category_sheet.py`, `make_base_category_sheet.py` | 판정 시트를 생성한다 |
| `count_nyeo_variants.py`, `count_hangul_hanja.py`, `count_body_search.py` | 女 변이형, 한글형·한자형, 제목+본문 검색을 집계한다 |
| `count_meta_nyeo.py`, `analyze_meta_nyeo.py` | ‘○○녀’ 메타 보도를 집계하고 유형별로 정리한다 |
| `check_composition.py` | 언론사 구성과 강건성을 점검한다 |
| `parse_bigkinds_year_pages.py` | 빅카인즈 검색 화면에서 연도별 전체 기사 수를 읽는다 |
| `make_stdict_lemmas.py` | 《표준국어대사전》 내려받기 파일에서 표제어 표를 만든다 |

`2-explore-and-visualize.ipynb`가 읽는 자료는 다음 두 가지를 제외하고 모두 이 저장소에 있다.

- `fonts/SourceHanSansK-Regular.otf`: 그림에 쓰는 글꼴(Source Han Sans, 본고딕)이다. 내려받아 이 경로에 둔다.
- `data/nikl/stdict_lemmas_20261012.csv`: 3절에서 읽는 《표준국어대사전》 표제어 표다. 국립국어원의 사전 내려받기 파일에서 `make_stdict_lemmas.py`로 만든다.

빅카인즈 내보내기 원본(xlsx)과 검색 화면 저장본, 그리고 이들에서 만든 기사 단위 중간 파일에는 기사 본문의 첫 200자가 들어 있어 공개하지 않았다. 원본을 입력으로 받는 노트북과 스크립트를 실행하려면 위의 검색 조건으로 빅카인즈에서 직접 내려받아야 한다. 이때 U+F981은 복사해 붙이는 과정에서 U+5973으로 바뀌기 쉬우므로 코드 포인트로 직접 입력한다. 이렇게 받은 원본과 중간 파일은 `.gitignore`에 적어 두어 커밋되지 않는다.

## 자료의 한계

- 한자 표지 男·女만 수집했다. 한글 표기(‘○○녀’·‘○○남’)는 39쌍의 기사 수 집계(`hangul-hanja-*.csv`)로만 다룬다.
- 제목만 대상으로 한다. 본문의 표지는 집계(`body-search-*.csv`)로만 다룬다.
- 연합뉴스는 빅카인즈의 제공 대상이 아니어서 자료에 없다. 한글 전용을 원칙으로 하는 한겨레는 36년 동안 23건뿐이다.
- 수록 언론사의 구성이 시기에 따라 달라진다. 제목에 표지가 나타난 언론사는 1990년 9개에서 2025년 81개로 늘었다.
- 1990년대에는 기사가 수록되어 있으면서 한자 표지 제목이 한 건도 검색되지 않는 언론사가 있어, 이 시기의 수치는 실제보다 낮게 집계되었을 수 있다.

## 인용

이 자료를 쓸 때는 위의 논문을 인용한다.

> Park, Sumin. (2026). ‘○○-nyeo’ — and ‘○○-nam’ — in the Data: The Changing Distribution of Hanja Gender Markers in Korean News Headlines, 1990–2025. *Korean Journal of Linguistics* 51(4), 000-000.

## 이용 조건

| 대상 | 이용 조건 |
|:--|:--|
| 코드(`notebooks/`) | MIT License(`LICENSE`) |
| 저자가 만든 자료(토큰 분류, 판정 시트, 자원 목록, 집계표, 그림, 문서) | CC BY-NC 4.0(`LICENSE-DATA.md`) |
| 기사 제목 원문(`headline` 열, 판정 시트의 `examples`·`title` 열 등) | 위 라이선스의 대상이 아님 |

기사 제목에 대한 권리는 해당 언론사에 있고, 출처는 한국언론진흥재단 빅카인즈(www.bigkinds.or.kr)다. 자세한 범위는 `LICENSE-DATA.md`에 적었다.
