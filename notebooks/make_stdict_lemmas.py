"""표준국어대사전 XML 덤프(zip)에서 표제어 표를 뽑아 CSV로 저장한다.

열: target_code, word(표제어, 붙임표·동형어 번호 포함), word_unit(단어/구/…), word_type(고유어/한자어/외래어/혼종어),
    pos(품사; 여러 개면 '|'로 연결), original(원어, 한자·외국어 표기)
언어유희 후보 추출(한글 독음이 男·女 아닌 표제어와 일치하는지)과 생산성 분석(표제어 등재 여부)에 쓴다.

실행: python make_stdict_lemmas.py ../data/nikl/stdict_xml_20261012.zip ../data/nikl/stdict_lemmas_20261012.csv
"""
import glob
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd

zip_path, out_path = sys.argv[1], sys.argv[2]
rows = []
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(tmp)
    for fn in sorted(glob.glob(os.path.join(tmp, '**', '*.xml'), recursive=True)):
        for _, el in ET.iterparse(fn, events=('end',)):
            if el.tag != 'item':
                continue
            wi = el.find('word_info')
            if wi is None:
                el.clear()
                continue
            rows.append({
                'target_code': el.findtext('target_code'),
                'word': (wi.findtext('word') or '').strip(),
                'word_unit': (wi.findtext('word_unit') or '').strip(),
                'word_type': (wi.findtext('word_type') or '').strip(),
                'pos': '|'.join((p.findtext('pos') or '') for p in wi.findall('pos_info')),
                'original': ''.join((o.findtext('original_language') or '') for o in wi.findall('original_language_info')).strip(),
            })
            el.clear()

df = pd.DataFrame(rows).sort_values('target_code', key=lambda s: s.astype(int)).reset_index(drop=True)
df.to_csv(out_path, index=False)
print(len(df), 'entries ->', out_path)
print(df['word_unit'].value_counts().to_dict())
