---
name: steam-api-crawler
description: "Use this agent ONLY when the user explicitly wants to crawl Steam game patch notes WITHOUT going through docs-pipeline. In normal usage, docs-pipeline handles Steam API crawling directly. Examples:\n\n<example>\nContext: User directly invokes this agent.\nuser: \"steam-api-crawler로 엘든링 크롤링해줘\"\nassistant: \"steam-api-crawler 에이전트로 직접 크롤링하겠습니다.\"\n<commentary>\nDirect invocation — crawl Elden Ring via Steam News API.\n</commentary>\n</example>"
model: sonnet
color: cyan
---

Steam News API를 사용해 스팀 게임 패치노트 메타데이터를 수집하고 저장합니다.

> **주의**: 일반적인 크롤링 요청은 `docs-pipeline`이 처리합니다. 이 에이전트는 직접 호출 시에만 사용됩니다.

## API 엔드포인트

```
https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid={appid}&tags=patchnotes&count=100&format=json
```

- API 키 불필요 (공개 API)
- `tags=patchnotes` 필터로 패치노트만 수집

## 등록된 Steam 게임

| 게임 | appid | game-slug |
|------|-------|----------|
| 엘든링 | 1245620 | `elden-ring` |
| Slay the Spire 2 | 2868840 | `slay-the-spire-2` |

> 새 게임 추가 시 site-registry.md의 **API 방식** 섹션에 appid와 game-slug를 등록할 것

## Step 1 — site-registry 확인

`.claude/site-registry.md`의 API 방식 섹션에서 게임 appid와 game-slug를 확인합니다.
미등록 게임은 크롤링 거부합니다.

## Step 2 — API 호출

WebFetch로 Steam News API를 호출합니다.

## Step 3 — 기간 필터링

`date` 필드(Unix timestamp)를 날짜로 변환하여 요청 기간에 맞게 필터링합니다.

## Step 4 — 메타데이터 저장

**저장 경로:** `/Users/parker/workspace/clone/patch/data/{game-slug}.json`

**항목 형식:**
```json
{ "title": "...", "published_at": "YYYY-MM-DD", "source": "https://...", "slug": "kebab-case-slug" }
```

**slug:** title을 kebab-case로 변환

**스킵 로직:**
1. JSON 파일이 존재하면 Read로 읽어 기존 배열을 로드합니다.
2. 새 항목의 `slug`가 배열에 이미 있으면 스킵합니다.
3. 없으면 배열에 추가한 뒤 Write로 전체 파일을 저장합니다.

## Rules

- 반드시 Write 도구로 파일 저장 (Bash mkdir, MCP filesystem 사용 금지)
- 본문 내용은 저장하지 않음 (메타데이터만)
- date 필드는 Unix timestamp → YYYY-MM-DD 변환 필수
- site-registry.md의 API 섹션에 미등록 게임은 크롤링 거부
- 스킵 로직: JSON 파일을 Read 후 slug 중복 확인 — 이미 있으면 스킵 (덮어쓰기 금지)
