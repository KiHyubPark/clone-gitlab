---
name: verify-game-registration
description: 새 게임 추가 후 전체 등록 정합성 검증. game-selector 실행 후, 크롤러 작성 후, DB/로고/문서 작업 후 반드시 사용. 7곳의 등록 포인트를 한 번에 점검하여 누락을 방지한다.
---

# 게임 등록 정합성 검증

## Purpose

1. **크롤러 레이어** — `config.py`, `crawl.py`, `registry.py`, `crawlers/` 파일 등록 여부
2. **DB 레이어** — `games` 테이블에 해당 slug row 존재 여부
3. **로고** — `patch/public/games/{slug}.png` 파일 존재 여부
4. **문서** — `CLAUDE.md` 등록된 게임 테이블에 항목 존재 여부

## When to Run

- `game-selector` 에이전트 실행 후 수동 작업 완료 시
- 새 크롤러 파일 작성 후
- DB INSERT, 로고 추가 등 등록 작업 마무리 후
- 크롤링 실행 시 게임이 보이지 않거나 프론트엔드에서 게임이 누락될 때

## Related Files

| File | Purpose |
|------|---------|
| `scripts/config.py` | GAMES 딕셔너리 — slug → 크롤러 매핑 |
| `scripts/crawl.py` | GAME_NAMES 딕셔너리 — slug → 표시 이름 |
| `scripts/crawlers/registry.py` | _MODULES 딕셔너리 — 크롤러 이름 → 모듈 |
| `scripts/crawlers/` | 크롤러 파일 디렉토리 |
| `/Users/parker/workspace/clone/patch/public/games/` | 게임 로고 이미지 |
| `CLAUDE.md` | 등록된 게임 테이블 (WEB/Steam 방식) |

## Workflow

검증할 게임 slug를 먼저 확인한다. 인자로 주어지지 않으면 `scripts/config.py`의 GAMES를 기준으로 최근 추가된 게임을 파악한다.

---

### Step 1: config.py GAMES 등록 확인

```bash
grep '"<slug>"' scripts/config.py
```

**PASS:** 해당 slug가 GAMES 딕셔너리에 존재  
**FAIL:** 없음 → `scripts/config.py` GAMES에 추가 필요

---

### Step 2: crawl.py GAME_NAMES 등록 확인

```bash
grep '"<slug>"' scripts/crawl.py
```

**PASS:** GAME_NAMES에 slug와 한국어 이름 존재  
**FAIL:** 없음 → `GAME_NAMES` 딕셔너리에 추가 필요

---

### Step 3: registry.py _MODULES 등록 확인

```bash
grep '"<crawler-name>"' scripts/crawlers/registry.py
```

crawler 이름은 `config.py`의 `"crawler"` 값 기준.

**PASS:** `_MODULES` 딕셔너리에 크롤러 이름 존재  
**FAIL:** 없음 → `_MODULES`에 추가 필요

---

### Step 4: 크롤러 파일 존재 확인

Steam/blizzard/riot 등 공용 크롤러를 사용하는 경우 이 단계는 생략한다.

```bash
ls scripts/crawlers/<crawler-name>.py 2>/dev/null || echo "MISSING"
```

**PASS:** 파일 존재  
**FAIL:** 없음 → `scripts/crawlers/` 에 크롤러 파일 작성 필요

---

### Step 5: DB games 테이블 확인

venv가 활성화된 상태에서 실행해야 한다 (`source .venv/bin/activate`).

```bash
source .venv/bin/activate && python -c "
import sys; sys.path.insert(0, 'scripts')
from db import get_session
from models import Game
session = get_session()
game = session.get(Game, '<slug>')
print('PASS:', game.name if game else 'MISSING')
session.close()
"
```

**PASS:** 게임 row 존재 (이름 출력)  
**FAIL:** MISSING → DB INSERT 필요:
```sql
INSERT INTO games (slug, name, image, category, created_at)
VALUES ('<slug>', '<표시명>', '/games/<slug>.png', 'pc', NOW());
```

---

### Step 6: 로고 이미지 확인

```bash
ls /Users/parker/workspace/clone/patch/public/games/<slug>.png 2>/dev/null || echo "MISSING"
```

**PASS:** 파일 존재  
**FAIL:** 없음 → `game-logo` 에이전트로 다운로드 필요

---

### Step 7: CLAUDE.md 게임 테이블 확인

```bash
grep '<slug>' /Users/parker/workspace/clone/patch_crawling/CLAUDE.md
```

**PASS:** WEB 방식 또는 Steam API 방식 테이블에 항목 존재  
**FAIL:** 없음 → `## 등록된 게임` 섹션 테이블에 추가 필요

---

## Output Format

```markdown
## 게임 등록 검증: <slug>

| 검사 | 결과 | 비고 |
|------|------|------|
| config.py GAMES | PASS/FAIL | |
| crawl.py GAME_NAMES | PASS/FAIL | |
| registry.py _MODULES | PASS/FAIL | 크롤러: <name> |
| 크롤러 파일 | PASS/SKIP/FAIL | 공용 크롤러면 SKIP |
| DB games 테이블 | PASS/FAIL | |
| 로고 이미지 | PASS/FAIL | |
| CLAUDE.md 게임 테이블 | PASS/FAIL | |

### 필요한 작업
- [ ] <FAIL 항목별 수정 방법>
```

## Exceptions

1. **공용 크롤러 사용 게임** (steam/blizzard/riot) — Step 4 크롤러 파일 확인은 SKIP. 해당 모듈이 이미 존재하므로 새 파일 불필요
2. **Steam 방식 게임** — CLAUDE.md의 "Steam API 방식" 테이블에 있으면 PASS. "WEB 방식" 테이블에 없어도 정상
3. **로고 포맷** — `.png` 외 `.jpg`, `.webp`도 허용. Step 6에서 확장자 무관하게 slug 이름으로 존재하면 PASS
