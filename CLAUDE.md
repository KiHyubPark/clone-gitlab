## 프로젝트 개요

게임 패치노트 메타데이터를 크롤링하여 프론트엔드 프로젝트에 저장하는 크롤러 시스템입니다.

## 프로젝트 경로

| 역할 | 경로 |
|------|------|
| 크롤러 (현재 프로젝트) | `/Users/parker/workspace/clone/gitlab` |
| 프론트엔드 (Next.js) | `/Users/parker/workspace/clone/patch` |
| 크롤링 데이터 저장 | `/Users/parker/workspace/clone/patch/data/` |

## 크롤링 워크플로우

```
사용자 요청 (게임명 또는 URL)
    ↓
[site-registry 확인] .claude/site-registry.md → WEB / API 판별
    ↓
  WEB 방식 → claude-docs-crawler에 위임
  API 방식 → docs-pipeline이 Steam News API 직접 호출
    ↓
[저장] /Users/parker/workspace/clone/patch/data/{game-slug}/{YYYY-MM-DD}/{slug}.md
       (이미 존재하는 파일은 스킵)
```

## 등록된 게임 사이트

### WEB 방식

| 게임 | 사이트 | 한국어 패치노트 URL |
|------|--------|-------------------|
| 하스스톤 | `hearthstone.blizzard.com` | `/ko-kr/news` |
| 오버워치 | `overwatch.blizzard.com` | `/ko-kr/news/patch-notes` |
| 리그 오브 레전드 | `leagueoflegends.com` | `/ko-kr/news/game-updates/` |
| 전략적 팀 전투 | `teamfighttactics.leagueoflegends.com` | `/ko-kr/news/game-updates/` |
| 발로란트 | `playvalorant.com` | `/ko-kr/news/game-updates/` |

### Steam API 방식

| 게임 | appid | game-slug |
|------|-------|----------|
| 엘든링 | 1245620 | `elden-ring` |
| Slay the Spire 2 | 2868840 | `slay-the-spire-2` |

## 새 게임 추가 방법

1. **게임 선정 및 등록**: `{게임명} 패치노트 추가해줘` → `game-selector` 에이전트가 사이트 확인 및 등록, 로고 자동 다운로드
2. **크롤링 실행**: `{게임명} 패치노트 크롤링해줘`
3. **프론트 등록**: `patch` 프로젝트 `src/lib/patch-notes.ts`의 `GAME_META`에 추가

## 저장 데이터 형식

게임별 단일 JSON 파일 (`data/{game-slug}.json`):

```json
[
  {
    "title": "패치노트 제목",
    "published_at": "YYYY-MM-DD",
    "source": "원본 페이지 URL",
    "slug": "kebab-case-slug"
  }
]
```

> 본문은 저장하지 않음 — 카드 클릭 시 `source` URL로 원본 페이지 이동

## Skills

| Skill | Purpose |
|-------|---------|
| `manage-skills` | 세션 변경사항을 분석하고, 검증 스킬을 생성/업데이트하며, CLAUDE.md를 관리합니다 |
| `verify-docs-pipeline` | docs-pipeline 에이전트 출력물의 품질을 검증합니다 |
| `docs-index` | 크롤링 결과물을 주제/날짜별로 정리한 index.html을 생성합니다 |
| `docs-diff` | 동일 주제의 크롤링 결과물을 날짜별로 비교하여 변경사항을 요약합니다 |
