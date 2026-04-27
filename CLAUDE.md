## 프로젝트 개요

게임 패치노트 메타데이터를 크롤링하여 프론트엔드 프로젝트에 저장하는 크롤러 시스템입니다.

## 프로젝트 경로

| 역할 | 경로 |
|------|------|
| 백엔드 크롤러 (현재 프로젝트) | `/Users/parker/workspace/clone/patch_crawling` |
| 프론트엔드 (Next.js) | `/Users/parker/workspace/clone/patch` |
| 크롤링 데이터 저장 | `/Users/parker/workspace/clone/patch/data/` |

### Git Push

```bash
# 백엔드 (크롤러)
cd /Users/parker/workspace/clone/patch_crawling && git push origin main

# 프론트엔드
cd /Users/parker/workspace/clone/patch && git push origin main
```

## 크롤링 워크플로우

### 정기 업데이트 — 스크립트 (Claude 토큰 0)

```bash
./scripts/crawl.py                              # 전체 게임 (shebang으로 venv 자동 사용)
./scripts/crawl.py lol valorant                # 특정 게임만
./scripts/crawl.py --since 2026-04-01          # 날짜 이후만
./scripts/crawl.py --data-dir /path/data       # 저장 경로 직접 지정
PATCH_DATA_DIR=/path/data ./scripts/crawl.py   # 환경변수로 지정
```

> `scripts/crawl.py` shebang이 `.venv/bin/python`을 직접 가리키므로 `source .venv/bin/activate` 없이 실행 가능.

```
scripts/crawl.py
  ├─ 기존 JSON에서 최신 published_at 자동 감지
  ├─ source URL 기준 중복 제거 (trailing slash 정규화 포함)
  ├─ slug 충돌 시 자동으로 -2, -3 ... 접미사 부여
  ├─ 날짜 오름차순 정렬 후 저장
  └─ 전체 기간 선택 시 6개월 단위 청크 소급 (최대 2년, 빈 청크 발생 시 조기 종료)

scripts/crawlers/
  ├─ steam.py              Steam News API — enddate 기반 배치 페이징, known slug 조기 종료
  ├─ blizzard.py           Blizzard 비공개 API — 하스스톤 전용
  ├─ riot.py               __NEXT_DATA__ (articleCardGrid blade) 파싱 — LOL, 발로란트
  ├─ overwatch.py          월별 HTML 앵커 추출 — 기존 데이터 최신 날짜 기준 해당 월부터만 요청
  ├─ wow.py                HTML <script id="model"> JSON 추출 (브레이스 카운터 방식)
  ├─ nikke.py              playerinfinite CMS API (POST, x-gameid=16)
  ├─ crimson_desert.py     Pearl Abyss 공지 API
  ├─ maple_world.py        Nexon Community REST API (board/6698/threads)
  ├─ lost_ark.py           HTML list__title / list__date 파싱, ?page=N 페이지네이션
  ├─ baram.py              바람의나라 크롤러
  ├─ dnf.py                던전앤파이터 크롤러
  ├─ seven_knights_reverse.py 세븐나이츠 리버스 크롤러
  ├─ lineage_classic.py    리니지 클래식 크롤러
  ├─ mabinogi_mobile.py    마비노기 모바일 크롤러
  ├─ diablo2.py            D2R — Blizzard News API (Primary: diablo2 섹션 + Fallback: diablo-ii-resurrected 태그)
  ├─ diablo4.py            디아블로 IV 크롤러
  ├─ aion2.py              아이온2 크롤러
  ├─ mongil_star_dive.py   몬길: STAR DIVE 크롤러 — Netmarble Forum REST API (monster2/stardive_ko, menuSeq=3)
  └─ registry.py           크롤러 디스패처 — crawler 이름 → 모듈 매핑, 새 게임 추가 시 여기만 수정

→ patch/data/{game-slug}.json
```

### 새 게임 추가 — 에이전트

```
"{게임명} 패치노트 추가해줘"
    ↓
game-selector 에이전트
  ├─ .claude/pending-games.md 보류 이력 사전 확인
  ├─ 공식 사이트 확인 + robots.txt 검사
  ├─ .claude/site-registry.md 등록 (WEB / Steam API 구분)
  ├─ game-logo 에이전트 → 로고 다운로드
  └─ 등록 불가 시 .claude/pending-games.md에 사유/해제조건 기록

이후 수동 작업:
  1. scripts/core/config.py GAMES 딕셔너리에 추가
  2. scripts/crawlers/ 에 크롤러 추가 (필요 시)
  3. scripts/crawlers/registry.py _MODULES에 크롤러 추가
  4. CLAUDE.md 두 곳 업데이트:
     - scripts/crawlers/ 트리에 새 크롤러 항목 추가
     - 등록된 게임 테이블 (WEB 또는 Steam API 방식) 추가
  5. DB에 게임 INSERT (아래 프론트엔드 섹션 참고)
  6. /verify-game-registration 스킬로 등록 정합성 확인
  7. 초기 데이터 수집 — 1달치 스크립트 실행:
     cd /Users/parker/workspace/clone/patch_crawling
     ./scripts/crawl.py {game-slug} --since $(date -v-1m +%Y-%m-%d)

## 크롤러 작성 타이밍 규칙

크롤러 작성(위 수동 작업 1~5번) 전후에 반드시 Bash로 타이밍을 기록한다.

**시작 시**:
```bash
date +%s > /tmp/cw_start.txt
```

**완료 시** (config.py, crawl.py, registry.py, 크롤러 파일 모두 작성 후):
```bash
CW_START=$(cat /tmp/cw_start.txt)
CW_END=$(date +%s)
CW_ELAPSED=$((CW_END - CW_START))
CW_MIN=$((CW_ELAPSED / 60))
CW_SEC=$((CW_ELAPSED % 60))
sed -i '' "s/| 크롤러 작성 | - |/| 크롤러 작성 | ${CW_MIN}분 ${CW_SEC}초 |/" /Users/parker/workspace/clone/patch_crawling/.claude/game-addition-log.md
rm -f /tmp/cw_start.txt
```
```

### 탐색/임시 크롤링 — 에이전트

스크립트로 미지원 신규 게임 분석 또는 사이트 구조 파악 시:

```
docs-pipeline → claude-docs-crawler (WEB)
             → steam-api-crawler (Steam)
```

에이전트 모델: Haiku (토큰 절약)

## 스크립트 구조

```
scripts/
├── crawl.py              CLI 진입점 — 게임 선택, 중복 제거, 저장, 전체 기간 청크 크롤링
├── process_game_requests.py  게임 추가 요청 수동 처리 — PENDING 조회 → game-selector 에이전트 실행
├── process_url_reports.py    패치노트 제보 수동 처리 — PENDING URL 조회 → 크롤링 → JSON 저장
├── core/                 라이브러리 모듈 패키지
│   ├── config.py         게임별 크롤러 매핑 + DATA_DIR 경로
│   ├── db.py             SQLAlchemy 세션 팩토리
│   ├── models.py         ORM 엔티티 (Game, PatchNote)
│   ├── dto.py            PatchNoteEntry 데이터 클래스
│   ├── mapper.py         DTO ↔ Entity 변환
│   ├── repository.py     DB CRUD 연산
│   └── service.py        크롤링 데이터 정제 및 저장 비즈니스 로직
└── crawlers/
    ├── registry.py       크롤러 디스패처 — 새 게임 추가 시 여기에 _MODULES 등록
    └── {game}.py         게임별 크롤러 (새 게임 추가 시 파일 추가)
```

## 등록된 게임

### WEB 방식

| 게임 | 사이트 | 크롤러 |
|------|--------|--------|
| 하스스톤 | `hearthstone.blizzard.com` | `blizzard.py` |
| 오버워치 | `overwatch.blizzard.com` | `overwatch.py` |
| 리그 오브 레전드 | `leagueoflegends.com` | `riot.py` |
| 발로란트 | `playvalorant.com` | `riot.py` |
| 붉은사막 | `crimsondesert.pearlabyss.com` | `crimson_desert.py` |
| 월드 오브 워크래프트 | `worldofwarcraft.blizzard.com` | `wow.py` |
| 승리의 여신: NIKKE | `nikke-kr.com` | `nikke.py` |
| 메이플 키우기 | `forum.nexon.com` | `maple_world.py` |
| 로스트아크 | `lostark.game.onstove.com` | `lost_ark.py` |
| 바람의나라 | `baram.nexon.com` | `baram.py` |
| 던전앤파이터 | `df.nexon.com` | `dnf.py` |
| 세븐나이츠 리버스 | `forum.netmarble.com/sena_rebirth` | `seven_knights_reverse.py` |
| 리니지 클래식 | `lineageclassic.plaync.com` | `lineage_classic.py` |
| 마비노기 모바일 | `mabinogimobile.nexon.com` | `mabinogi_mobile.py` |
| 디아블로 II: 레저렉션 | `news.blizzard.com` | `diablo2.py` |
| 디아블로 IV | `diablo4.blizzard.com` | `diablo4.py` |
| 아이온2 | `aion2.plaync.com` | `aion2.py` |
| 몬길: STAR DIVE | `forum.netmarble.com/stardive_ko` | `mongil_star_dive.py` |

### Steam API 방식

| 게임 | appid | game-slug |
|------|-------|-----------|
| 엘든링 | 1245620 | `elden-ring` |
| Slay the Spire 2 | 2868840 | `slay-the-spire-2` |
| 배틀그라운드 | 578080 | `pubg` |
| 드래곤퀘스트 VII 리이매진드 | 2499860 | `dragon-quest-7-reimagined` |
| 바이오하자드 레퀴엠 | 3764200 | `resident-evil-requiem` |

## 저장 데이터 형식

게임별 단일 JSON 파일 (`data/{game-slug}.json`):

```json
[
  {
    "title": "패치노트 제목",
    "published_at": "YYYY-MM-DD",
    "source": "원본 페이지 URL (trailing slash 없음)",
    "slug": "kebab-case-slug"
  }
]
```

- 본문 저장 안 함 — 카드 클릭 시 `source` URL로 원본 이동
- 중복 기준: `source` URL (날짜 동일해도 URL 다르면 별개 항목으로 저장)
- slug는 URL 경로 마지막 세그먼트 기준, 충돌 시 `-2`, `-3` 자동 부여

## Spring Boot API

Spring Boot 서버 (`patch_crawling`)가 REST API를 제공합니다.

| 엔드포인트 | 설명 |
|---|---|
| `GET /api/patch-notes` | 패치노트 목록 (game, category, from, to, page, size 파라미터) |
| `GET /api/games` | 게임 목록 (이름순) |
| `POST /api/game-requests` | 게임 추가 요청 등록 (DB 저장) |
| `GET /api/game-requests` | 전체 게임 요청 목록 |
| `GET /api/game-requests/pending` | PENDING 상태 요청 목록 |
| `PATCH /api/game-requests/{id}/status` | 요청 상태 업데이트 (스크립트 전용) |
| `POST /api/url-reports` | 패치노트 제보 등록 (누락 패치노트 URL 신고) |
| `GET /api/url-reports` | 전체 URL 제보 목록 |
| `GET /api/url-reports/pending` | 미처리 URL 제보 목록 |
| `PATCH /api/url-reports/{id}/processed` | 제보 처리 완료 마킹 (스크립트 전용) |

로컬 실행: `./gradlew bootRun` (포트 8080)

### 게임 추가 요청 처리 흐름

프론트에서 POST 요청 → Spring Boot DB 저장 (자동 처리 없음) → 수동 스크립트 실행

```
POST /api/game-requests
    │
    ▼
GameRequestService.create()
    └─ DB에 PENDING 상태로 저장

수동 처리 시:
python scripts/process_game_requests.py
    ├─ GET /api/game-requests/pending 조회
    └─ 각 요청:
        ├─ PATCH 상태 → PROCESSING
        ├─ claude --agent game-selector 실행 (5분 타임아웃)
        │   성공 → PATCH 상태 → DONE + 초기 크롤링 (3~6개월)
        │   실패 → PATCH 상태 → FAILED + failReason 분류
        └─ 완료 후 새 PENDING 있으면 자동 재실행 (최대 1회)
```

**failReason 분류**: `LOGIN_REQUIRED` / `ROBOTS_BLOCKED` / `NO_PATCH_PAGE` / `UNKNOWN`

> **왜 Claude CLI를 다시 호출하는가**
>
> 게임 등록은 단순 스크립트로 대체할 수 없다.
> 각 게임의 패치노트 사이트는 HTML 구조 / API 방식 / 인증 방식이 전부 다르기 때문에,
> 크롤러 코드(`scripts/crawlers/새게임.py`)를 매번 분석해서 새로 작성해야 한다.
> 이 작업은 AI(game-selector 에이전트)만 수행할 수 있으며 미리 스크립트화가 불가능하다.
>
> - `process_game_requests.py` → **큐 관리자**: 어떤 게임을 등록할지 추적
> - `game-selector` 에이전트  → **실행자**: 사이트 분석 + 크롤러 코드 생성 + DB INSERT

### 패치노트 제보 처리 흐름

프론트 모달 "패치노트 제보" 탭 → Spring Boot DB 저장 → 수동 스크립트 실행

```
POST /api/url-reports
    │
    ▼
UrlReportService.create()
    ├─ 동일 game_slug + URL 중복 여부 확인 (409 Conflict 반환)
    └─ DB에 PENDING 상태로 저장

수동 처리 시:
python scripts/process_url_reports.py
    ├─ GET /api/url-reports/pending 조회
    ├─ game_slug별 그룹핑
    │
    ├─ [1단계] DB + JSON 저장
    │   ├─ DB에서 기존 source URL 목록 로드 (중복 체크)
    │   ├─ 미등록 URL만 필터링 → 페이지 메타데이터 파싱
    │   ├─ DB upsert_batch → export_json (JSON 동기화)
    │   └─ PATCH /api/url-reports/{id}/processed 마킹
    │
    └─ [2단계] crawl-miss-analyzer 에이전트 자동 실행
        └─ game_slug별 제보 URL 전달 → 원인 분석 + 크롤러 수정
```

`crawl-miss-analyzer` 에이전트는 `process_url_reports.py` 2단계에서 자동 호출되며, 단독으로도 사용할 수 있습니다:

```
"{game_slug} 크롤러가 이 URL을 왜 못 잡았는지 분석해줘: {url}"
    ↓
crawl-miss-analyzer 에이전트
  ├─ 해당 게임의 크롤러 코드 분석
  ├─ 목록 페이지 직접 확인 (최대 5페이지)
  ├─ 필터/정규식/페이지네이션 조건 추적
  └─ 원인 분류 + 수정 가능한 원인(URL_FILTER / KEYWORD_FILTER / REGEX_MISMATCH / PAGINATION_LIMIT)은 크롤러 직접 수정
```

**원인 유형**: `URL_FILTER` / `KEYWORD_FILTER` / `REGEX_MISMATCH` / `PAGINATION_LIMIT` / `DATE_CUTOFF` / `DIFFERENT_SECTION` / `SITE_STRUCTURE_CHANGED` / `ACCESS_RESTRICTED` / `ALREADY_CRAWLED`

## 프론트엔드 구조 (patch/)

```
patch/src/
├── app/
│   ├── layout.tsx          루트 레이아웃
│   ├── page.tsx            메인 페이지
│   └── globals.css
├── components/
│   └── blocks/
│       ├── patch-notes-view.tsx    게임 사이드바 + 날짜 필터 + 컬럼 배치 (API 호출)
│       ├── patch-notes-columns.tsx 무한 스크롤 카드 컬럼 (motion)
│       └── game-request-modal.tsx  게임 추가/패치노트 제보 탭 모달
└── lib/
    └── patch-notes.ts      fetchPatchNotes() / fetchGames() / submitGameRequest() / submitUrlReport()
```

### 주요 동작

| 항목 | 내용 |
|------|------|
| 데이터 로딩 | Spring Boot API 호출 — 필터 변경 시 재조회 |
| 카테고리 필터 | 전체 / PC / 모바일 버튼 |
| 게임 필터 | 사이드바 버튼 — 전체 또는 특정 게임 선택 |
| 날짜 필터 | 기간 드롭다운(전체/1개월/3개월/6개월/1년) + from/to date picker — 기본값 3개월 |
| 카드 표시 | 3컬럼 무한 스크롤 (motion) — 클릭 시 `source` URL로 이동 |
| 정지 모드 | ⏸ 정지 버튼 — 스크롤 멈추고 전체 목록 탐색 가능 |

### 게임 요청 모달 (game-request-modal.tsx)

두 개의 탭으로 구성된 단일 모달:

| 탭 | 입력 | API |
|---|---|---|
| 추가 요청 | gameName(필수), siteUrl(선택), memo(선택) | `POST /api/game-requests` |
| 패치노트 제보 | 게임 검색 드롭다운(필수) + URL(필수) | `POST /api/url-reports` |

- 각 탭의 phase 상태 독립 관리 (`form → confirm → pending → success/error`)
- confirm/success 단계에서 탭 UI 숨김
- 탭 전환 시 드롭다운 닫힘

### 새 게임 추가 시 프론트 작업

DB에 직접 INSERT:

```sql
INSERT INTO games (slug, name, image, category, created_at)
VALUES ('game-slug', '게임 표시명', '/games/game-slug.png', 'pc', NOW());
```

로고 이미지는 `patch/public/games/{game-slug}.png`에 위치해야 함.

## 알려진 제한사항

| 항목 | 내용 |
|------|------|
| 하스스톤 slug 충돌 | 동일 버전이 전장편/이벤트편으로 분리 게시될 경우 slug가 같아 두 번째 항목 스킵 |
| LOL/TFT 필터 | `/news/game-updates/` 경로 전체 수집 — 챔피언 공개 등 패치노트 외 항목 포함 가능 |

## Skills

| Skill | Purpose |
|-------|---------|
| `manage-skills` | 세션 변경사항을 분석하고, 검증 스킬을 생성/업데이트하며, CLAUDE.md를 관리합니다 |
| `verify-crawler` | 크롤러 등록 정합성 및 구현 규칙 검증 (새 게임 추가/크롤러 수정 후) |
| `verify-game-registration` | 새 게임 추가 후 전체 등록 정합성 검증 — 크롤러·DB·로고·문서 7곳 한 번에 점검 |
| `trim-permissions` | settings.local.json 권한 정리 — 중복·아티팩트·일회성 명령어 제거 |
| `verify-spring-boot-architecture` | Spring Boot 아키텍처 규칙 검증 — Thin Controller / Pure Service / DTO record / MapStruct 패턴 준수 여부 확인 |
| `verify-frontend-api` | 프론트엔드 API 호출 패턴 검증 — AbortController Race Condition 방지 / 에러 상태 UI 반영 / ApiError 타입 일관성 확인 |
| `verify-frontend-ux` | 프론트엔드 UX 관례 검증 — 드롭다운 외부 클릭(ref+mousedown) / React list key / ESC 계층 동작 / 모달 backdrop 클릭 닫기 금지 / 방향키 탐색(onKeyDown+highlightedIndex) / 한국어 IME isComposing 가드 |
