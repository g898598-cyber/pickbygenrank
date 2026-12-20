# PickByGenRank — AI 6인 합의 판독기

**초등 자녀를 둔 부모가 주말 외식·학원·장난감·여행·생활 서비스를 고르려는데 ChatGPT·네이버 AI·Claude 등 6개 AI의 추천이 서로 달라 결정을 못 내릴 때 여는 화면입니다.**

- **지금은**: 궁금한 것을 ChatGPT에 한 번 물어보고, 마음에 안 들면 네이버 AI에 또 묻고, 카페 후기까지 뒤져 보는데 — AI마다 1등이 다르니 결국 무엇을 믿어야 할지 알 수 없습니다. 같은 질문을 6개 AI에 각각 넣어 비교하기는 번거롭습니다.
- **이 서비스로**: GenRank.com이 6개 AI(ChatGPT·Claude·Gemini·구글 AI 개요·네이버 AI 브리핑·네이버 AI탭)에 매주 같은 질문을 던져 모은 결과를 **‘합의도’**로 판독합니다. 6곳이 한목소리로 미는 브랜드(사실상 만장일치)인지, AI마다 미는 브랜드가 갈리는지, 글로벌 AI와 한국 AI가 누구를 더 미는지, 이번 주 순위가 어떻게 바뀌었는지를 한 화면에서 보고 고릅니다.

| 모바일 홈 | 모바일 판독서 |
| --- | --- |
| ![홈 화면](screenshots/home-mobile.png) | ![카테고리 판독 화면](screenshots/category-mobile.png) |

**배포 주소**: https://g898598-cyber.github.io/pickbygenrank/
**저장소**: https://github.com/g898598-cyber/pickbygenrank

> GenRank.com 개발·영상 공모전 2027 **개발 트랙** 출품작 (참가 번호 0043) · 데이터 출처: **GenRank.com** · 측정 주 **2026-12-20** (일요일 시작)

---

## 쓰는 순서 (설명 없이 이대로 누르면 됩니다)

1. 첫 화면에서 **검색창**에 고민하는 것을 칩니다 — 예: `장난감`, `영어학원`, `유모차`, `레고`.
   검색어가 없으면 주제 탭(외식·교육·장난감·육아·여행·생활)이나 아래 카드 목록에서 고릅니다.
2. 카드에는 카테고리마다 **판정**(사실상 만장일치 / 대체로 합의 / 의견 분열), **합의 지수**(0~100), **1위 브랜드와 ▲▼**, **6개 AI가 각자 1순위로 꼽은 브랜드**가 보입니다.
3. 카드를 누르면 판독서가 열립니다.
   - **판정 카드** — “그래서?” 한 줄: 지금 무엇을 먼저 봐야 하는지.
   - **AI 6곳은 각자 누구를 1순위로 꼽았나** — ChatGPT는 무엇을, 네이버 AI는 무엇을 미는지.
   - **글로벌 AI vs 한국 AI** — 글로벌 4곳과 네이버 2곳이 상대적으로 더 미는 브랜드.
   - **합의 판독표** — 상위 15개 브랜드. 행을 누르면 AI별 언급 횟수·언급률과 최근 3주 순위 흐름이 열립니다.
   - **이번 주 순위 변동·질문·인용 출처**.
4. 「순위 변동」 필터, 「의견 갈린 순」 정렬로 **이번 주에 특히 조심해서 골라야 할 카테고리**부터 볼 수 있습니다.

로그인은 필요 없습니다. 모바일 화면에서 글자가 읽히고 누를 수 있게 설계했습니다.

---

## 무엇을 판독하나 (지표 정의)

| 지표 | 뜻 | 계산 |
| --- | --- | --- |
| **합의 지수** (0~100) | 6개 AI가 사실상 같은 선택을 하는가 | 6개 AI가 각자 뽑은 상위 3위(6×3=18칸) 중 GenRank 주간 1~3위 브랜드가 차지한 칸 수 ÷ 18 × 100. 75 이상 → 사실상 만장일치, 50~74 → 대체로 합의, 50 미만 → 의견 분열 |
| **AI별 1순위** | 각 AI가 가장 많이 미는 브랜드 | 최근 4주 창(`matrix`)에서 그 AI가 받은 답 중 가장 많이 언급된 브랜드 |
| **브랜드별 합의 배지** | 이 브랜드가 몇 곳의 AI 상위 3위에 들었나 | 6/6 만장일치 · 5/6 강한 합의 · 3~4/6 엇갈림 · 2 이하 소수 추천 |
| **글로벌 AI vs 한국 AI 격차** | 어느 진영이 이 브랜드를 더 자주 꺼내나 | (글로벌 4곳 평균 점유율) − (한국 2곳 평균 점유율). 점유율 = 그 AI가 상위 15개 브랜드를 언급한 횟수 중 이 브랜드의 몫. ±5%p 이상이면 ‘쏠림’ |
| **순위 변화 ▲▼** | 지난 측정 주 대비 | GenRank `/rankings`의 `previous_rank` − 현재 `rank` |
| **순위 흐름** | 최근 주차 추이 | `/history` 주간 순위. 방법론 주 버전이 바뀌면 점을 잇지 않음 |
| **표본 적음** | 1순위가 흔들릴 수 있는 곳 | 최근 4주 동안 AI 한 곳당 받은 답이 12개 미만 (예: 한식·양식·일식·중식당은 9개) |

**읽을 때 주의**: AI 추천 순위는 판매량이나 품질 순위가 아닙니다. AI별 언급률·점유율은 최근 4주 창·상위 15개 브랜드 기준입니다. 네이버 AI가 상위 15개 브랜드를 한 번도 언급하지 않은 경우도 그대로 ‘언급 없음’으로 표시합니다. 더 자세한 한계는 배포 사이트의 **읽는 법** 페이지(`docs/about.html`)에 있습니다.

---

## GenRank.com 데이터를 어떻게 쓰나

화면의 모든 순위·숫자는 GenRank.com API v2 (한국어 지수, `language=ko`, 방법론 v7.2) 응답을 저장한 `docs/data/*.json`에서 나옵니다. **방문자의 브라우저는 API를 호출하지 않고, API 키도 없습니다.**

| 화면 | API (v2) | 쓰는 갈래 |
| --- | --- | --- |
| 측정 주·실행 상태 | `GET /runs?language=ko` | 측정 주 표기 |
| AI 서비스 6곳과 가중치 | `GET /models?language=ko` | AI별 1순위, 가중치 |
| 카테고리 목록 | `GET /categories?language=ko` | 카테고리 이름·브랜드 수 |
| 1위·▲▼·지난주 순위 | `GET /categories/{key}/rankings?language=ko` | 순위 변화 |
| AI별 언급 횟수·답변 수 | `GET /categories/{key}/matrix?language=ko` | AI 서비스별 차이, 합의 지수, 글로벌 vs 한국 격차 |
| 주차별 순위 | `GET /categories/{key}/history?language=ko` | 순위 변화, 순위 흐름 |
| 질문 | `GET /categories/{key}/questions?language=ko` | “AI에게 이런 질문을 물었어요” |
| 인용 출처 | `GET /categories/{key}/citations?language=ko` | “AI가 답을 찾을 때 인용한 곳” |

**다섯 갈래를 엮어** GenRank.com 원본에 없는 판단을 만듭니다: ① 합의 지수(만장일치 vs 의견 분열) ② 글로벌 AI vs 한국 AI 격차 ③ 주차별 순위 급변 ④ AI별 1순위 ⑤ 인용 출처. 데이터를 빼면 이 화면의 문장(“어느 AI에 물어도 같은 선택”, “네이버 AI만 더 미는 브랜드”)은 성립하지 않습니다.

### 캐싱과 API 한도

- 지금 커밋된 60개 카테고리는 **부모·소비자가 자주 고르는 곳**을 6개 주제(외식 7 · 교육 10 · 장난감 4 · 육아 8 · 여행 10 · 생활 21)에서 골랐습니다 (GenRank 한국 지수 전체 622개 중).
- `scripts/build_data.py`는 60개 카테고리마다 5개 엔드포인트를 호출해 **약 303회**의 API 호출로 한 주 데이터를 만듭니다(등록 계정 한도: 분당 30회·하루 1,000회·한 달 10,000회).
- 응답은 `.cache/api/`에 URL 기준으로 저장하고, 다음 갱신 때 `If-None-Match`(ETag)로 재검증합니다. 응답 헤더의 `X-Ratelimit-Remaining`·`X-Ratelimit-Reset`을 보고 한도에 가까우면 리셋까지 쉽니다. 429는 `Retry-After`만큼 기다렸다 다시 시도합니다.
- 평소 방문자는 정적 JSON만 읽으므로 API 한도를 쓰지 않습니다.

### 화면의 출처 표기

- 모든 페이지 상단 띠와 하단에 **「측정 주 2026년 12월 20일(일) 시작」**과 **「출처: GenRank.com」**이 있습니다.
- 카테고리 판독서마다 GenRank.com 원본 카테고리 페이지와 브랜드 페이지로 가는 링크가 있습니다.

---

## 직접 실행하기

필요한 것: Python 3.10 이상 (외부 패키지 없음). Node.js는 필요 없습니다.

```bash
git clone https://github.com/g898598-cyber/pickbygenrank.git
cd pickbygenrank

# 1) 저장소에 들어 있는 이번 주 데이터로 화면 열기 (API 키 필요 없음)
python3 -m http.server 8642 --directory docs
# 브라우저에서 http://localhost:8642/ 열기

# 2) 시험 실행 (지표 계산 단위 시험 + 저장된 데이터 정합성 검사 + 키 노출 검사)
python3 -m unittest discover -s tests

# 3) GenRank.com API에서 새 측정 주 데이터 받기 (키 필요)
export GENRANK_API_KEY='grk_...'       # https://www.genrank.com/api-key 에서 발급
python3 scripts/build_data.py          # 60개 카테고리 · 약 303회 호출 · 한도에 맞춰 약 10~12분
python3 -m unittest discover -s tests
```

- `python3 scripts/build_data.py --fetch-only --max-fetch 110` 처럼 실행당 호출 수를 나눠 캐시만 채운 뒤, 마지막에 예산 없이 다시 실행하면 이어서 받습니다.
- `python3 scripts/build_data.py --offline` 은 이미 받아 둔 `.cache/api/`만으로 `docs/data/`를 다시 만듭니다.
- `config/categories.json`의 `categories` 목록으로 판독할 카테고리를 바꿀 수 있습니다.

### 자동 갱신 (GitHub Actions)

`.github/workflows/refresh-data.yml`이 매주 월요일 07:00(KST)에 `scripts/build_data.py --refresh`를 돌려 새 측정 주 데이터를 받고, 바뀐 `docs/data/`를 커밋합니다.

- 자동 갱신에는 저장소 비밀값 **`GENRANK_API_KEY`** (GitHub → Settings → Secrets and variables → Actions → *New repository secret*)가 필요합니다. 비밀값이 아직 없으면 워크플로는 실패하지 않고 “건너뜀” 안내만 남기고 정상 종료합니다.
- 수동 실행: Actions 탭 → **GenRank 데이터 주간 갱신** → *Run workflow*. 비밀값을 넣은 뒤 이 버튼으로 바로 시험 실행할 수 있습니다.
- 비밀값 없이도 사이트는 저장소에 커밋된 이번 주 스냅샷으로 동작하며, `python3 scripts/build_data.py`로 언제든 다시 만들 수 있습니다.

### 보안

- API 키는 환경변수 `GENRANK_API_KEY`(로컬)와 GitHub Actions 비밀값(배포)으로만 들어가며, 코드·커밋·화면·`docs/data` 어디에도 없습니다. `tests/test_data.py`가 `docs/`와 스크립트에서 키 형태(`grk_…`)를 검사합니다.
- 브라우저는 같은 출처의 정적 JSON(`docs/data/…`)만 읽습니다. 외부 추적 스크립트·광고·쿠키는 없습니다.
- `docs/`의 화면은 순수 HTML·CSS·JavaScript로, 사용자가 입력한 검색어는 DOM에 넣을 때 이스케이프합니다.

---

## 프로젝트 구조

```text
pickbygenrank/
├─ docs/                        ← GitHub Pages가 배포하는 정적 사이트
│  ├─ index.html                홈: 검색·주제 탭·필터·정렬·카테고리 카드
│  ├─ category.html             카테고리 판독서 (?key=…)
│  ├─ about.html                읽는 법 · 지표 정의 · API · 한계
│  ├─ assets/style.css          모바일 우선 스타일
│  ├─ assets/common.js          공통 포맷·스파크라인·출처 띠
│  ├─ assets/home.js            홈 검색·탭·필터·정렬
│  ├─ assets/category.js        판독서 렌더링
│  └─ data/                     빌드 결과 (브라우저가 읽는 JSON)
│     ├─ meta.json / index.json
│     └─ categories/{key}.json  카테고리 60개
├─ config/categories.json       판독할 카테고리와 주제 (큐레이션 목록)
├─ scripts/
│  ├─ genrank_api.py            API v2 클라이언트: 디스크 캐시·ETag·한도 대기·재시도
│  ├─ metrics.py                합의 지수·배지·격차·순위 변동 계산 (순수 함수)
│  └─ build_data.py             받아서 → 계산 → docs/data 쓰기
├─ tests/
│  ├─ test_metrics.py           지표 계산 단위 시험
│  └─ test_data.py              데이터 정합성·키 노출·출처 검사
├─ .github/workflows/refresh-data.yml   주간 데이터 갱신
├─ screenshots/                 README용 화면 캡처
└─ README.md
```

### 기술 품질을 위해 한 일

- **역할 분리**: 네트워크(`genrank_api.py`) / 계산(`metrics.py`, 네트워크·파일 접근 없음) / 조립(`build_data.py`) / 화면(정적 HTML·JS).
- **오류 처리**: 홈·판독서 모두 로딩 스켈레톤 → 실패 시 “불러오지 못했어요 + 다시 시도”, 없는 카테고리는 안내 + 홈 링크, 검색 결과 0건 안내, 상위 15개 밖이거나 언급이 없는 AI는 ‘언급 없음’으로 표시.
- **접근성**: 44px 이상 터치 영역, 키보드 포커스 링, `aria-expanded`/`aria-live`, 색만으로 구분하지 않고 이름·숫자를 함께 표시, `prefers-reduced-motion`.
- **정확성**: 지난주 비교는 같은 방법론 주 안에서만, 방법론 주 버전이 바뀌면 흐름 그래프를 끊고, 표본이 적은 카테고리에는 경고 배지.
- **테스트**: 지표 경계값(75/50, ±5%p, 표본 12)과 실제 빌드 데이터 60개 전수와 비밀값 없이 실행될 때의 동작까지 22개 시험으로 검증.

---

## 출처 및 사용 도구

- **데이터 출처**: [GenRank.com](https://www.genrank.com/ko-kr) API v2 (`/runs`, `/models`, `/categories`, `/categories/{key}/rankings·matrix·history·questions·citations`). 화면과 저장소의 모든 순위·수치는 GenRank.com 응답을 가공한 것이며, GenRank.com의 공식 화면이 아닙니다.
- **GenRank.com 측 자료**: [대회 안내](https://www.genrank.com/ko-kr/contest), [API 문서](https://www.genrank.com/api/v2/docs.md).
- **서체**: [Pretendard](https://github.com/orioncactus/pretendard) (SIL Open Font License 1.1) — jsDelivr CDN으로 불러오며, 막히면 기기의 고딕체로 표시됩니다.
- **도구**: Python 3.12 표준 라이브러리(빌드·시험), 순수 HTML/CSS/JavaScript(화면, 프레임워크 없음), GitHub Pages(배포), GitHub Actions(주간 갱신), AI 코딩 도구(초안 작성과 검수에 사용; 데이터 호출·계산 로직과 수치는 시험으로 검증).
- 외부 이미지·템플릿·추적 스크립트를 쓰지 않았습니다.

## 라이선스

MIT License — [`LICENSE`](LICENSE) 참고. 데이터 자체의 권리는 GenRank.com에 있습니다.
