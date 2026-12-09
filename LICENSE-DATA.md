# 자료의 이용 조건 (Data license)

코드(`notebooks/`)의 이용 조건은 `LICENSE`(MIT)를 따른다. 이 문서는 코드가 아닌 자료의 이용 조건을 적는다.

## CC BY-NC 4.0으로 이용할 수 있는 부분

이 저장소의 자료 가운데 저자가 만든 부분은 [크리에이티브 커먼즈 저작자표시-비영리 4.0 국제 라이선스(CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/)로 이용할 수 있다.

- 데이터셋의 토큰 추출·분류 결과(`data/news-title-gender-tokens-all-sections-1990-2025-full.csv`에서 `headline` 열을 제외한 부분)
- 판정 시트(`data/annotation/`)의 판정과 범주
- 자원 목록(`data/resources/`)
- 집계표(`data/`의 나머지 CSV)
- 그림(`plots/`)
- 문서(`README.md`와 이 문서)

이 자료를 이용할 때는 `README.md`의 ‘인용’ 절에 적은 논문을 출처로 밝힌다.

## 라이선스의 대상이 아닌 부분: 기사 제목 원문

기사 제목 원문은 위 라이선스의 대상이 아니다. 데이터셋의 `headline` 열, 판정 시트의 `examples`·`title` 열, 노트북의 출력 등 저장소의 어느 파일에 실려 있든 같다.

기사 제목에 대한 권리는 해당 언론사에 있고, 출처는 한국언론진흥재단 빅카인즈(www.bigkinds.or.kr)다. 기사 제목을 이용하려면 빅카인즈 이용약관을 함께 확인하기 바란다.

---

## English

The code in `notebooks/` is released under the MIT License (see `LICENSE`). This document covers everything else.

### Licensed under CC BY-NC 4.0

The parts of the data created by the author are licensed under the [Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/):

- the token extraction and classification in the dataset (`data/news-title-gender-tokens-all-sections-1990-2025-full.csv`, except the `headline` column)
- the judgements and categories in the annotation sheets (`data/annotation/`)
- the resource lists (`data/resources/`)
- the aggregate tables (the other CSV files in `data/`)
- the figures (`plots/`)
- the documentation (`README.md` and this document)

When you use these materials, cite the paper given in the citation section of `README.md`.

### Not covered by the license: headline text

The text of the news headlines is not covered by the license above, wherever it appears in this repository: the `headline` column of the dataset, the `examples` and `title` columns of the annotation sheets, and notebook outputs.

Rights in the headlines remain with the respective news outlets. The headlines were obtained from BigKinds (www.bigkinds.or.kr), operated by the Korea Press Foundation. Check the BigKinds terms of use before reusing them.
