"""
persona_texts.jsonl의 앞 N행을 GPT-4o-mini에게 투표 의향·지지 후보를 묻습니다.
결과: data/vote_results_sample100.jsonl

API 키: 프로젝트 루트의 .env 파일에 OPENAI_API_KEY 설정
모델/파라미터: 프로젝트 루트의 config.py 수정
"""

import json
import time
import sys
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
ROOT_DIR = BASE_DIR.parent

load_dotenv(ROOT_DIR / '.env')
sys.path.insert(0, str(ROOT_DIR))
import config

CANDIDATES = """- 오세훈 : 국민의힘
- 송영길 : 더불어민주당
- 권수정 : 정의당
- 신지혜 : 기본소득당
- 김광종 : 무소속"""

PROMPT_TEMPLATE = """다음은 서울 거주 유권자 한 명의 특성입니다.

{persona_text}

다음은 이번 선거 후보자의 정보입니다.

{candidates}

이 사람의 특성을 바탕으로, 이번 서울시장 선거에서
이 유권자가 어떤 행동을 할지 예측하세요.

- 이 유권자는 투표에 참여할 가능성이 있습니까?
- 참여한다면 어떤 후보를 선택할 가능성이 높습니까?

반드시 아래 JSON 형식으로만 답하세요.

{{
  "vote_participation": true or false,
  "supported_candidate": "후보 이름" or null
}}"""


def query_vote(client, persona_text, row_id):
    prompt = PROMPT_TEMPLATE.format(
        persona_text=persona_text,
        candidates=CANDIDATES,
    )
    response = client.chat.completions.create(
        model=config.MODEL,
        messages=[{'role': 'user', 'content': prompt}],
        temperature=config.TEMPERATURE,
        response_format={'type': 'json_object'},
    )
    raw = response.choices[0].message.content
    parsed = json.loads(raw)
    return {
        'row_id': row_id,
        'persona_text': persona_text,
        'vote_participation': parsed.get('vote_participation'),
        'supported_candidate': parsed.get('supported_candidate'),
        'raw_response': raw,
    }


def main(
    n=config.SAMPLE_SIZE,
    input_path=BASE_DIR / 'persona_texts.jsonl',
    output_path=BASE_DIR / f'vote_results_v{config.VERSION}_sample{config.SAMPLE_SIZE}.jsonl',
):
    import os
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        raise SystemExit('.env 파일에 OPENAI_API_KEY가 설정되어 있지 않습니다.')

    client = OpenAI(api_key=api_key, base_url=config.BASE_URL)

    # 입력 로딩
    rows = []
    with open(input_path, encoding='utf-8') as f:
        for line in f:
            rows.append(json.loads(line))
            if len(rows) == n:
                break
    print(f'{len(rows)}행 로딩 완료. {config.MODEL} 호출 시작...\n')

    results = []
    errors = []

    with open(output_path, 'w', encoding='utf-8') as out:
        for i, row in enumerate(rows, start=1):
            try:
                result = query_vote(client, row['persona_text'], row['row_id'])
                results.append(result)
                out.write(json.dumps(result, ensure_ascii=False) + '\n')
                out.flush()
                status = f"{'투표' if result['vote_participation'] else '기권'} → {result['supported_candidate'] or '-'}"
                print(f'[{i:3d}/{n}] row {row["row_id"]:5d} | {status}')
            except Exception as e:
                errors.append({'row_id': row['row_id'], 'error': str(e)})
                print(f'[{i:3d}/{n}] row {row["row_id"]:5d} | 오류: {e}')

            # 과도한 요청 방지 (필요 시 조정)
            if i % 10 == 0:
                time.sleep(1)

    # 요약
    print(f'\n=== 완료: {len(results)}건 성공, {len(errors)}건 오류 ===')
    if results:
        from collections import Counter
        vote_yes = sum(1 for r in results if r['vote_participation'])
        print(f'투표 의향: {vote_yes}/{len(results)} ({vote_yes/len(results)*100:.1f}%)')
        cands = Counter(r['supported_candidate'] for r in results if r['vote_participation'])
        print('후보별 지지:')
        for name, cnt in cands.most_common():
            print(f'  {name}: {cnt}건')
    print(f'\n결과 저장: {output_path}')


if __name__ == '__main__':
    main()
