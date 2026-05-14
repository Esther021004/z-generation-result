# LLM 투표 시뮬레이션 — 서울시장 선거

IRT(문항반응이론)로 생성한 합성 유권자 페르소나를 GPT-4o-mini에게 제시하여 투표 의향 및 지지 후보를 예측하는 시뮬레이션 파이프라인입니다.

## 파이프라인 개요

```
IRT_algoritm_final.xlsx
        │
        ▼
data/persona_converter.py   ← 합성데이터셋_변수코드북.xlsx
        │
        ▼
data/persona_texts.jsonl
        │
        ▼
data/llm_vote_query.py   ← config.py, .env
        │
        ▼
data/vote_results_v{VERSION}_sample{N}.jsonl
        │
        ▼
vote_simulation_report.html
```

## 설치

```bash
pip install openai python-dotenv openpyxl
```

API 키 설정:
```bash
cp .env.example .env
# .env 파일에 OpenRouter API 키 입력
```

## 실행

### 1단계: 페르소나 텍스트 생성

```bash
python data/persona_converter.py
```

출력: `data/persona_texts.jsonl`

### 2단계: LLM 투표 시뮬레이션

`config.py`에서 버전·샘플 수 설정 후:

```bash
python data/llm_vote_query.py
```

출력: `data/vote_results_v{VERSION}_sample{SAMPLE_SIZE}.jsonl`

## config.py 설정

| 항목 | 기본값 | 설명 |
|------|--------|------|
| `MODEL` | `openai/gpt-4o-mini` | OpenRouter 모델 ID |
| `TEMPERATURE` | `0.7` | 생성 온도 |
| `SAMPLE_SIZE` | `100` | 시뮬레이션할 유권자 수 |
| `VERSION` | `5` | 출력 파일 버전 번호 |

## 프롬프트 버전 히스토리

| 버전 | 투표율 | 기권율 | 핵심 변경 |
|------|--------|--------|-----------|
| v0 | 100% | 0% | JSON 예시에 `true` 고정 |
| v1 | 100% | 0% | `true or false` 명시 |
| v2 | 100% | 0% | `false or true` 순서 변경 |
| v3 | 100% | 0% | "현실적으로 판단" 문구 추가 |
| **v4** | **85.5%** | **14.5%** | **기권 사유 4가지 명시** |
| v5 | 100% | 0% | 3인칭 예측 프레임 |

## 데이터 파일

| 파일 | 설명 |
|------|------|
| `data/IRT_algoritm_final.xlsx` | IRT 잠재 점수(Y1·Y2·Y3) 포함 합성 유권자 데이터 |
| `data/합성데이터셋_변수코드북.xlsx` | 변수 코드 → 레이블 매핑 코드북 |
| `data/persona_texts.jsonl` | 생성된 페르소나 텍스트 (10,000행) |
| `data/vote_results_v*_sample100.jsonl` | 각 버전 100샘플 결과 |

## 분석 보고서

`vote_simulation_report.html`을 브라우저에서 열면 v0·v4 비교 분석 (n=10,000) 및 변수별 차트를 확인할 수 있습니다.

## IRT 잠재 변수

| 변수 | 의미 |
|------|------|
| Y1 | 사회경제적 지위 (z-score) |
| Y2 | 주관적 웰빙·삶의 만족도 (z-score) |
| Y3 | 사회인식·정치태도 (z-score) |

## 후보 정보 (서울시장)

- 오세훈 — 국민의힘
- 송영길 — 더불어민주당
- 권수정 — 정의당
- 신지혜 — 기본소득당
- 김광종 — 무소속
