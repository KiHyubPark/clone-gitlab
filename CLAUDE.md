## 프로젝트 개요

게임 패치노트 메타데이터를 크롤링하여 프론트엔드 프로젝트에 저장하는 크롤러 시스템입니다.

## 프로젝트 경로

| 역할 | 경로 |
|------|------|
| 백엔드 크롤러 (현재 프로젝트) | `/Users/parker/workspace/clone/gitlab` |
| 프론트엔드 (Next.js) | `/Users/parker/workspace/clone/patch` |
| 크롤링 데이터 저장 | `/Users/parker/workspace/clone/patch/data/` |

### Git Push

```bash
# 백엔드 (크롤러)
cd /Users/parker/workspace/clone/gitlab && git push origin main

# 프론트엔드
cd /Users/parker/workspace/clone/patch && git push origin main
```

## 크롤링 워크플로우

### 정기 업데이트 — 스크립트 (Claude 토큰 0)

```bash
python scripts/crawl.py                         # 전체 게임
python scripts/crawl.py lol valorant           # 특정 게임만
python scripts/crawl.py --since 2026-04-01     # 날짜 이후만
python scripts/crawl.py --data-dir /path/data  # 저장 경로 직접 지정
PATCH_DATA_DIR=/path/data python scripts/crawl.py  # 환경변수로 지정
```

```
scripts/crawl.py
  ├─ 기존 JSON에서 최신 published_at 자동 감지
  ├─ source URL 기준 중복 제거 (trailing slash 정규화 포함)
  ├─ slug 충돌 시 자동으로 -2, -3 ... 접미사 부여
  └─ 날짜 오름차순 정렬 후 저장

scripts/crawlers/
  ├─ steam.py     Steam News API — enddate 기반 배치 페이징, known slug 조기 종료
  ├─ blizzard.py  Blizzard 비공개 API — 하스스톤 전용
  ├─ riot.py      __NEXT_DATA__ (articleCardGrid blade) 파싱 — LOL, TFT, 발로란트
  └─ overwatch.py 월별 HTML 앵커 추출 — 기존 데이터 최신 날짜 기준 해당 월부터만 요청

→ patch/data/{game-slug}.json
```

### 새 게임 추가 — 에이전트

```
"{게임명} 패치노트 추가해줘"
    ↓
game-selector 에이전트
  ├─ 공식 사이트 확인 + robots.txt 검사
  ├─ .claude/site-registry.md 등록 (WEB / Steam API 구분)
  └─ game-logo 에이전트 → 로고 다운로드

이후 수동 작업:
  1. scripts/config.py GAMES 딕셔너리에 추가
  2. scripts/crawl.py GAME_NAMES 딕셔너리에 추가
  3. scripts/crawlers/ 에 크롤러 추가 (필요 시)
  4. patch/src/lib/patch-notes.ts GAME_META에 추가
  5. CLAUDE.md 등록된 게임 테이블 업데이트
  6. 초기 데이터 수집 — 1달치 스크립트 실행:
     cd /Users/parker/workspace/clone/gitlab
     python scripts/crawl.py {game-slug} --since $(date -v-1m +%Y-%m-%d)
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
├── crawl.py          CLI 진입점 — 게임 선택, 중복 제거, 저장
├── config.py         게임별 크롤러 매핑 + DATA_DIR 경로
└── crawlers/
    ├── steam.py      Steam News API
    ├── blizzard.py   Blizzard API (하스스톤)
    ├── riot.py       Riot Next.js 사이트 (LOL, TFT, 발로란트)
    └── overwatch.py  오버워치 월별 페이지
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

### Steam API 방식

| 게임 | appid | game-slug |
|------|-------|-----------|
| 엘든링 | 1245620 | `elden-ring` |
| Slay the Spire 2 | 2868840 | `slay-the-spire-2` |
| 배틀그라운드 | 578080 | `pubg` |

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

## 프론트엔드 구조 (patch/)

```
patch/src/
├── app/
│   ├── layout.tsx          루트 레이아웃
│   ├── page.tsx            메인 페이지 — getPatchNotes() 호출 후 PatchNotesView 렌더링
│   └── globals.css
├── components/
│   └── blocks/
│       ├── patch-notes-view.tsx   게임 사이드바 + 날짜 필터 + 컬럼 배치
│       └── patch-notes-columns.tsx 무한 스크롤 카드 컬럼 (motion)
└── lib/
    └── patch-notes.ts      data/*.json 로드 → PatchNote[] 변환
```

### 주요 동작

| 항목 | 내용 |
|------|------|
| 데이터 로딩 | `getPatchNotes()` — 서버 사이드, `data/*.json` 직접 읽음 |
| 게임 필터 | 사이드바 버튼 — 전체 또는 특정 게임 선택 |
| 날짜 필터 | from/to `<input type="date">` — 기본값 오늘 기준 3개월 전 ~ 오늘 |
| 카드 표시 | 3컬럼 무한 스크롤 (motion) — 클릭 시 `source` URL로 이동 |

### 새 게임 추가 시 프론트 작업

`patch/src/lib/patch-notes.ts` `GAME_META`에 slug → name/image 추가:

```ts
"game-slug": { name: "게임 표시명", image: "/games/game-slug.png" },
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
