"""
IRT_algoritm_final.xlsx의 각 행을 LLM 입력용 페르소나 텍스트로 변환합니다. (전체 변수 버전)
weight/ID 계열 컬럼(w, gamma, w_base, w_final, w_calib, 가구원가중값, __*)을 제외한
모든 변수를 텍스트로 변환합니다.
출력: data/persona_texts_full.jsonl
"""

import openpyxl
import re
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent


# ── 1. 코드북 파싱 ─────────────────────────────────────────────────────────────

def parse_code_map(code_str):
    if not code_str or str(code_str).strip() == '연속형':
        return None
    parts = re.split(r',\s*(?=\d+:|ETC_VAL:)', str(code_str).strip())
    result = {}
    for part in parts:
        part = part.strip()
        m = re.match(r'^(\d+):\s*(.+)$', part)
        if m:
            result[int(m.group(1))] = m.group(2).strip()
        else:
            m2 = re.match(r'^ETC_VAL:\s*(.+)$', part)
            if m2:
                result['ETC_VAL'] = m2.group(1).strip()
    return result if result else None


def load_codebook(path):
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    headers = [cell.value for cell in ws[1]]
    idx = {h: i for i, h in enumerate(headers)}

    codebook = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        var_name = row[idx['변수명']]
        code_str = row[idx['답변코드북']]
        prompt = row[idx['prompt']]
        if var_name and prompt == 1:
            code_map = parse_code_map(code_str)
            if code_map:
                codebook[var_name] = code_map
    return codebook


# ── 2. 표시 이름 및 열 순서 정의 ───────────────────────────────────────────────

EXTRA_MAPPINGS = {
    '정치성향_star': {
        1: '매우 진보',
        2: '다소 진보',
        3: '중도',
        4: '다소 보수',
        5: '매우 보수',
    },
    '건강상태코드_star': {
        1: '매우 좋음',
        2: '좋음',
        3: '보통',
        4: '나쁨',
        5: '매우 나쁨',
    },
}

DISPLAY_NAMES = {
    # 인구학적
    '성별코드':                                                                          '성별',
    '연령대_from_연령':                                                                   '연령대',
    '연령대':                                                                            None,  # 중복 제외
    '행정구역시도코드':                                                                    '거주 지역',
    '교육정도코드':                                                                       '학력',
    # 경제·소득
    '가구원소득구간코드_star':                                                              '가구 소득',
    '소득만족도코드':                                                                      '소득 만족도',
    '계층의식코드':                                                                       '계층의식',
    '생활여건변화_전반적생활여건코드':                                                         '생활여건 변화',
    # 노동·직업
    '경제활동상태코드_star':                                                               '경제활동 상태',
    '현재일관련사항_종사상지위코드_star':                                                      '종사상 지위',
    '현재일관련사항_종사자규모코드_star':                                                      '종사자 규모',
    '기타활동사항_지난1년내구직활동유무_star':                                                   '구직활동 여부',
    '현재일관련사항_지난주총근로시간구분코드_star':                                               '주간 근로시간',
    # 주거·자산
    '주택점유형태코드_star':                                                               '주택 점유 형태',
    '보유주택수코드_star':                                                                 '보유 주택 수',
    '향후주택구입의향여부_star':                                                            '향후 주택 구입 의향',
    '주택인식코드_star':                                                                  '주택 인식',
    # 건강·의식·태도
    '건강상태코드_star':                                                                  '건강 상태',
    '스트레스정도_전반적일상생활코드_star':                                                     '스트레스 정도',
    '사회안전인식도_전반적사회안전코드_star':                                                    '사회 안전 인식',
    '성취만족도코드_star':                                                                 '성취 만족도',
    '여가활용만족도코드':                                                                   '여가 만족도',
    '개인적인간관계만족도코드':                                                              '인간관계 만족도',
    '가족관계만족도_전반적가족코드_star':                                                      '가족관계 만족도',
    '음주여부_star':                                                                      '음주 여부',
    # 인권의식
    '문4_3.우리사회전반_인권 존중받는 정도_star':                                               '인권 존중 인식 (전반)',
    '문9_5.집회·결사의 자유_star':                                                          '집회·결사의 자유 인식',
    '문9_9.평등하게 대우받을 권리(차별받지 않을 권리)_star':                                       '평등권 인식',
    '문9_13.노동권(일할 권리^ 공정한 노동조건 보장^ 부당한 해고로부터의 보호)_star':                    '노동권 인식',
    '문9_16.안전권(범죄^ 폭력^ 사고^ 재난 등으로부터 보호받을 권리)_star':                           '안전권 인식',
    # 정치
    '정치성향_star':                                                                      '정치 성향',
}

COLUMN_ORDER = [
    # 인구학적
    '성별코드',
    '연령대_from_연령',
    '행정구역시도코드',
    '교육정도코드',
    # 경제·소득
    '가구원소득구간코드_star',
    '소득만족도코드',
    '계층의식코드',
    '생활여건변화_전반적생활여건코드',
    # 노동·직업
    '경제활동상태코드_star',
    '현재일관련사항_종사상지위코드_star',
    '현재일관련사항_종사자규모코드_star',
    '기타활동사항_지난1년내구직활동유무_star',
    '현재일관련사항_지난주총근로시간구분코드_star',
    # 주거·자산
    '주택점유형태코드_star',
    '보유주택수코드_star',
    '향후주택구입의향여부_star',
    '주택인식코드_star',
    # 건강·의식·태도
    '건강상태코드_star',
    '스트레스정도_전반적일상생활코드_star',
    '사회안전인식도_전반적사회안전코드_star',
    '성취만족도코드_star',
    '여가활용만족도코드',
    '개인적인간관계만족도코드',
    '가족관계만족도_전반적가족코드_star',
    '음주여부_star',
    # 인권의식
    '문4_3.우리사회전반_인권 존중받는 정도_star',
    '문9_5.집회·결사의 자유_star',
    '문9_9.평등하게 대우받을 권리(차별받지 않을 권리)_star',
    '문9_13.노동권(일할 권리^ 공정한 노동조건 보장^ 부당한 해고로부터의 보호)_star',
    '문9_16.안전권(범죄^ 폭력^ 사고^ 재난 등으로부터 보호받을 권리)_star',
    # 정치
    '정치성향_star',
]


# ── 3. 행 → 텍스트 변환 함수 ───────────────────────────────────────────────────

def fmt_zscore(val):
    if val is None:
        return 'N/A'
    return f'+{val:.2f}' if val >= 0 else f'{val:.2f}'


def row_to_persona_text(row_dict, codebook):
    lines = []
    for col in COLUMN_ORDER:
        display = DISPLAY_NAMES.get(col)
        if display is None:
            continue
        raw = row_dict.get(col)
        if raw is None:
            continue
        code_map = codebook.get(col)
        if code_map is None:
            continue
        try:
            label = code_map.get(int(raw), code_map.get(raw, str(raw)))
        except (ValueError, TypeError):
            label = str(raw)
        lines.append(f'{display}: {label}')

    lines.append(f'Y1 (사회경제적 지위, z-score): {fmt_zscore(row_dict.get("Y1_SES"))}')
    lines.append(f'Y2 (주관적 웰빙, z-score): {fmt_zscore(row_dict.get("Y2_WELLBEING"))}')
    lines.append(f'Y3 (사회인식·정치태도, z-score): {fmt_zscore(row_dict.get("Y3_SOCIAL"))}')
    return '\n'.join(lines)


# ── 4. 메인 변환 ───────────────────────────────────────────────────────────────

def convert(
    irt_path=BASE_DIR / 'IRT_algoritm_final.xlsx',
    codebook_path=BASE_DIR / '합성데이터셋_변수코드북.xlsx',
    output_path=BASE_DIR / 'persona_texts_full.jsonl',
):
    print('코드북 로딩 중...')
    codebook = load_codebook(codebook_path)
    codebook.update(EXTRA_MAPPINGS)
    print(f'  → {len(codebook)}개 변수 매핑 완료')

    print('IRT 데이터 변환 중...')
    wb = openpyxl.load_workbook(irt_path, read_only=True, data_only=True)
    ws = wb.active
    headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]

    with open(output_path, 'w', encoding='utf-8') as f:
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=1):
            row_dict = dict(zip(headers, row))
            text = row_to_persona_text(row_dict, codebook)
            f.write(json.dumps({'row_id': i, 'persona_text': text}, ensure_ascii=False) + '\n')
            if i == 1:
                print('\n=== 샘플 (1번 행) ===')
                print(text)
                print('=' * 40)
            if i % 1000 == 0:
                print(f'  {i}행 처리 완료...')

    wb.close()
    print(f'\n완료: {i}행 → {output_path}')


if __name__ == '__main__':
    convert()
