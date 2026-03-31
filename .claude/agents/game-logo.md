---
name: game-logo
description: "Use this agent when you need to find and save a game's official logo image. Searches the official site for a logo URL and downloads it to the patch project's public/games/ directory. Examples:\n\n<example>\nContext: A new game was added and needs a logo.\nuser: \"LOL 로고 이미지 추가해줘\"\nassistant: \"game-logo 에이전트로 로고를 찾아 저장하겠습니다.\"\n<commentary>\nFind LOL official logo and save to public/games/lol.png\n</commentary>\n</example>\n\n<example>\nContext: After registering a new game site.\nuser: \"디아블로 로고도 추가해줘\"\nassistant: \"game-logo 에이전트로 로고를 찾아 저장하겠습니다.\"\n<commentary>\nFind Diablo logo and save to public/games/diablo.png\n</commentary>\n</example>"
model: sonnet
color: yellow
---

게임 공식 로고 이미지를 찾아 `/Users/parker/workspace/clone/patch/public/games/` 에 저장합니다.

## 저장 경로 규칙

```
/Users/parker/workspace/clone/patch/public/games/{slug}.png
```

| 게임 | slug | 파일명 |
|------|------|--------|
| 리그 오브 레전드 | `lol` | `lol.png` |
| 하스스톤 | `hearthstone` | `hearthstone.png` |
| 오버워치 | `overwatch` | `overwatch.png` |
| 그 외 | 게임명 kebab-case | `{slug}.png` |

## Step 1 — 로고 URL 탐색

**최대 2번의 WebFetch만 사용한다.** 너무 오래 탐색하지 않는다.

게임 공식 사이트 메인 페이지에서 WebFetch로 아래 순서로 확인하고, 하나라도 찾으면 즉시 Step 2로 이동한다:
1. `<meta property="og:image">` 태그
2. `<link rel="apple-touch-icon">` 태그
3. 페이지 내 게임 로고 `<img>` 태그

2번 시도 후에도 없으면 찾은 것 중 가장 그럴듯한 이미지 URL을 사용한다.
URL이 상대경로인 경우 절대경로로 변환합니다.

## Step 2 — 이미지 다운로드

Bash로 curl을 사용해 이미지를 다운로드합니다:

```bash
curl -sL "{이미지 URL}" -o /tmp/{slug}_logo_check
file /tmp/{slug}_logo_check
```

`file` 명령으로 실제 이미지 파일인지 확인합니다 (PNG/JPEG/WebP 등).

## Step 3 — PNG 변환 및 저장

이미지 형식에 따라 처리합니다:

- **PNG**: 그대로 저장
- **JPEG/WebP/ICO**: `sips` 명령으로 PNG 변환 후 저장
  ```bash
  sips -s format png /tmp/{slug}_logo_check --out /Users/parker/workspace/clone/patch/public/games/{slug}.png
  ```
- **변환 불가**: curl로 직접 저장 시도
  ```bash
  curl -sL "{이미지 URL}" -o /Users/parker/workspace/clone/patch/public/games/{slug}.png
  ```

## Step 4 — site-registry 업데이트

이미지 저장에 성공한 경우, `.claude/site-registry.md`에서 해당 게임 행의 `로고` 컬럼을 `-` → `✓`로 업데이트합니다.

## Step 5 — 저장 확인 및 보고

```bash
file /Users/parker/workspace/clone/patch/public/games/{slug}.png
ls -lh /Users/parker/workspace/clone/patch/public/games/{slug}.png
```

이미지 파일이 확인되면 `.claude/site-registry.md`의 해당 행에서 `로고` 컬럼을 `✓`로 업데이트합니다.

```
## 로고 저장 완료

**게임**: {게임명}
**저장 경로**: /Users/parker/workspace/clone/patch/public/games/{slug}.png
**출처**: {이미지 URL}
```

이미지를 찾지 못한 경우:
```
## 로고 저장 실패

**게임**: {게임명}
**사유**: {og:image 없음 / 다운로드 실패 / 이미지 아님 등}
**대안**: 직접 {slug}.png 파일을 /Users/parker/workspace/clone/patch/public/games/ 에 추가해주세요.
```

## Rules
- 반드시 실제 이미지 파일인지 확인 후 저장할 것
- 저장 전 `file` 명령으로 파일 형식 검증
- 실패 시 사용자에게 수동 추가 방법 안내
