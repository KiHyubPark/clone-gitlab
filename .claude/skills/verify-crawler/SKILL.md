---
name: verify-crawler
description: 크롤러 등록 정합성 및 구현 규칙 검증. 새 게임 추가, 크롤러 수정, config.py 변경 후 사용.
---

# 크롤러 정합성 검증

## Purpose

1. **GAMES 스키마 검증** — `config.py` GAMES의 모든 항목이 필수 필드(`crawler`, `name`, `image`, `category`)를 갖추고 있는지; Steam 게임은 `appid` 필드 추가 확인
2. **크롤러 분기 누락** — GAMES에 등록된 크롤러가 `crawlers/registry.py` `_MODULES`에 모두 존재하는지
3. **fetch 인터페이스 준수** — 각 크롤러 모듈이 `fetch(since=...)` 시그니처를 구현하는지
4. **출력 스키마 준수** — fetch 반환값이 `title`, `published_at`, `source`, `slug` 4개 키를 포함하는지
5. **since 조기 종료** — 목록이 최신순인 크롤러에서 `since` 조건 시 `break`/`return` 구현 여부
6. **since 비교 연산자** — since 비교가 `<`(미만)인지 확인 (`<=` 사용 시 경계 날짜 항목 누락)

## When to Run

- `scripts/core/config.py` GAMES 딕셔너리에 게임 추가/삭제 후
- `scripts/crawlers/` 에 새 크롤러 파일 추가 후
- `scripts/crawlers/registry.py` `_MODULES` 수정 후
- 크롤링 결과에서 예상치 못한 게임 누락/오류 발생 시

## Related Files

| File | Purpose |
|------|---------|
| `scripts/core/config.py` | GAMES 딕셔너리 — 게임 slug → 크롤러 매핑 |
| `scripts/crawlers/registry.py` | 크롤러 디스패처 — `_MODULES` 딕셔너리 + fetch() |
| `scripts/crawlers/` | 게임별 크롤러 모듈 디렉토리 (registry.py + 게임별 *.py) |

## Workflow

### Step 1: GAMES 스키마 검증

**파일:** `scripts/core/config.py`

**검사:** GAMES 딕셔너리의 모든 항목이 필수 필드(`crawler`, `name`, `image`, `category`)를 갖추고 있는지 확인. Steam 게임(`crawler == "steam"`)은 추가로 `appid` 필드가 있어야 한다.

```bash
python3 -c "
import sys; sys.path.insert(0, 'scripts')
from core.config import GAMES
required = {'crawler', 'name', 'image', 'category'}
errors = []
for slug, meta in GAMES.items():
    missing = required - meta.keys()
    if missing:
        errors.append(f'{slug}: 필수 필드 누락 {missing}')
    if meta.get('crawler') == 'steam' and 'appid' not in meta:
        errors.append(f'{slug}: Steam 게임에 appid 필드 없음')
if errors:
    for e in errors: print('FAIL:', e)
else:
    print('PASS: 모든 항목 스키마 정상')
"
```

**PASS:** 출력이 `PASS: 모든 항목 스키마 정상`  
**FAIL:** `FAIL:` 접두사와 함께 문제 항목 출력됨 → 해당 slug의 누락 필드 추가 필요

---

### Step 2: 크롤러 _MODULES 누락 확인

**파일:** `scripts/core/config.py`, `scripts/crawlers/registry.py`

**검사:** GAMES에 등록된 고유 crawler 값이 registry.py의 `_MODULES` 딕셔너리에 모두 존재하는지.

```bash
grep -oE '"crawler": "[^"]+' scripts/core/config.py | grep -oE '[^"]+$' | sort -u
```

```bash
grep -oE '"[a-z0-9_]+":' scripts/crawlers/registry.py | grep -oE '"[^"]+"' | tr -d '"' | sort -u
```

두 목록 비교: config.py의 모든 crawler 이름이 registry.py `_MODULES`에 있는지 확인.

**PASS:** config.py의 모든 crawler 값이 registry.py `_MODULES`에 존재  
**FAIL:** config.py에 있으나 registry.py `_MODULES`에 없는 crawler가 존재

---

### Step 3: fetch 인터페이스 확인

**파일:** `scripts/crawlers/*.py`

**검사:** 각 크롤러 파일이 `def fetch(` 함수를 구현하는지.

```bash
grep -l "def fetch(" scripts/crawlers/*.py
```

```bash
grep -rn "def fetch(" scripts/crawlers/
```

**PASS:** 모든 크롤러 파일에 `def fetch(` 존재  
**FAIL:** fetch 함수 없는 크롤러 파일 존재

---

### Step 4: 출력 스키마 확인

**파일:** `scripts/crawlers/*.py`

**검사:** 각 크롤러의 fetch 반환값 딕셔너리에 4개 필수 키 포함 여부.

```bash
grep -n '"title"\|"published_at"\|"source"\|"slug"' scripts/crawlers/*.py
```

각 크롤러 파일에서 4개 키가 모두 나타나는지 확인.

**PASS:** 모든 크롤러에서 4개 키 모두 등장  
**FAIL:** 일부 키가 누락된 크롤러 존재

---

### Step 5: since 조기 종료 확인

**파일:** `scripts/crawlers/*.py` (목록이 최신순인 크롤러)

**검사:** `since` 파라미터를 받는 크롤러에서 해당 날짜 조건 시 `break`로 조기 종료하는지.

```bash
grep -rn "since" scripts/crawlers/*.py 2>/dev/null | grep -v "registry.py"
```

**PASS:** since 조건 블록 내에 `break` 또는 `return` 존재  
**FAIL:** since를 파라미터로 받으나 내부에서 사용하지 않음

### Step 6: since 비교 연산자 확인

**파일:** `scripts/crawlers/*.py`

**검사:** since 조건 비교에 `<=` 대신 `<`를 사용하는지 확인. `<=` 사용 시 경계 날짜 당일 항목이 누락될 수 있음.

```bash
grep -n "since and date_str <=" scripts/crawlers/*.py
```

**PASS:** 출력 없음 (모든 크롤러가 `<` 사용)  
**FAIL:** `<=`를 사용하는 크롤러 파일이 출력됨 → `<`로 수정

---

## Output Format

```markdown
| 검사 | 결과 | 비고 |
|------|------|------|
| GAMES 스키마 검증 | PASS/FAIL | 필수 필드 누락 slug 목록 |
| registry.py _MODULES 누락 | PASS/FAIL | 누락된 crawler 이름 |
| fetch 인터페이스 | PASS/FAIL | 미구현 파일명 |
| 출력 스키마 | PASS/FAIL | 누락 키/파일 |
| since 조기 종료 | PASS/FAIL | 미구현 크롤러명 |
| since 비교 연산자 | PASS/FAIL | `<=` 사용 크롤러 목록 |
```

## Exceptions

1. **steam/riot/blizzard 특수 분기** — `registry.py`의 `fetch()`에서 별도 처리. since 파라미터를 받지 않아도 정상 (steam은 known_slugs로 중복 제거, blizzard는 항상 전체 조회)
2. **GAMES 스키마 불완전 항목 허용** — 개발 중인 게임이나 임시로 추가된 항목은 일부 필드가 누락될 수 있음. 해당 slug에 대해 크롤링이 실행되지 않는다면 스키마 미충족 상태로 두어도 무방하나, 운영 환경에서는 반드시 모든 필드를 채워야 함
3. **blizzard 크롤러** — since 파라미터 없음. API가 항상 최신 목록 반환하므로 since 조기 종료 불필요
4. **registry.py 자체** — `_MODULES` 딕셔너리 내 키는 크롤러 이름이며 Step 2 검사 대상. `from crawlers import` 줄의 모듈명과 일치 여부도 확인
