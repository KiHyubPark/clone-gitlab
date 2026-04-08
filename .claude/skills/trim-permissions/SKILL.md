---
name: trim-permissions
description: settings.local.json의 allow 배열을 정리하여 불필요한 권한 항목을 제거한다. 에이전트 실행 후 권한 목록이 늘어났을 때, 또는 선택지가 너무 많이 뜰 때 사용. 중복 항목, __NEW_LINE__ 아티팩트, 하드코딩 일회성 명령어를 자동 탐지하고 제거한다.
---

# 권한 목록 정리

## Purpose

1. **중복 제거** — 와일드카드 규칙이 이미 커버하는 특정 항목 삭제
2. **아티팩트 제거** — `__NEW_LINE_*` 패턴 등 자동 생성된 쓰레기 항목 삭제
3. **일회성 명령어 제거** — 특정 경로가 하드코딩된 한 번만 쓰인 명령어 삭제

## When to Run

- 에이전트(game-selector, docs-pipeline 등)를 여러 번 실행한 후
- 권한 선택지가 많이 뜨기 시작할 때
- settings.local.json의 allow 배열이 50개를 넘어갈 때

## Workflow

### Step 1: 현재 상태 파악

```bash
cat .claude/settings.local.json | python3 -c "
import json,sys
d=json.load(sys.stdin)
allows=d.get('permissions',{}).get('allow',[])
print(f'총 {len(allows)}개 항목')
"
```

### Step 2: 와일드카드 규칙 목록 추출

allow 배열에서 `:*)` 또는 도메인 `*` 형태의 와일드카드 규칙을 모두 찾는다.

```bash
python3 -c "
import json
d=json.load(open('.claude/settings.local.json'))
allows=d.get('permissions',{}).get('allow',[])
wildcards=[a for a in allows if ':*)' in a or 'domain:*)' in a or a.endswith(':*)')]
for w in sorted(wildcards): print(w)
"
```

### Step 3: 제거 대상 식별

다음 규칙으로 제거 대상을 선별한다:

**규칙 A — 와일드카드 중복:**
- `WebFetch(domain:*)` 존재 → 모든 `WebFetch(domain:특정사이트)` 삭제
- `Bash(git:*)` 존재 → `Bash(git add:*)`, `Bash(git commit:*)`, `Bash(git push:*)`, `Bash(git restore:*)`, `Bash(git rm:*)`, `Bash(git -C ...:*)` 등 삭제
- `Bash(ls:*)` 존재 → `Bash(ls /특정/경로)` 삭제
- `Bash(grep:*)` 존재 → 특정 grep 명령어 삭제
- `Bash(sips:*)` 존재 → `Bash(sips -s format png /특정/경로...)` 삭제
- `Bash(python:*)` 존재 → `Bash(python 특정스크립트)` 삭제 (python3:* 는 별도 유지)

**규칙 B — `__NEW_LINE__` 아티팩트:**
- `__NEW_LINE_` 를 포함하는 모든 항목 삭제

**규칙 C — 하드코딩 일회성 명령어:**
- `/Users/parker/...` 같은 절대 경로가 포함된 `Bash(mv ...)`, `Bash(mkdir -p ...)`, `Bash(rmdir ...)`, `Bash(identify ...)`, `Bash(chmod ...)` 삭제
- 날짜가 포함된 경로 (`2026-03-17` 등) 하드코딩 항목 삭제

### Step 4: 정리 실행

제거 대상 목록을 확인한 뒤, 다음 스크립트로 적용:

```bash
python3 -c "
import json, re

with open('.claude/settings.local.json') as f:
    d = json.load(f)

allows = d.get('permissions', {}).get('allow', [])

# 와일드카드 prefix 추출 (예: 'WebFetch(domain:' , 'Bash(git:')
def get_wildcard_prefixes(allows):
    prefixes = set()
    for a in allows:
        if a.endswith(':*)'):
            prefix = a[:-2]  # 'Bash(git:*)'  → 'Bash(git:'
            prefixes.add(prefix)
    return prefixes

wildcards = get_wildcard_prefixes(allows)
has_webfetch_all = 'WebFetch(domain:*)' in allows

def should_remove(entry):
    # __NEW_LINE__ 아티팩트
    if '__NEW_LINE_' in entry:
        return True
    # WebFetch 특정 도메인 (이미 domain:* 커버)
    if has_webfetch_all and re.match(r'WebFetch\(domain:[^*]', entry):
        return True
    # 와일드카드로 커버되는 Bash 항목
    for prefix in wildcards:
        if entry.startswith(prefix) and entry != prefix + ':*)':
            return True
    # 하드코딩 절대경로 일회성 명령어
    if re.match(r'Bash\((mv|mkdir|rmdir|identify|chmod)\s+/Users/', entry):
        return True
    if re.match(r'Bash\((mv|rmdir)\s+\.claude/docs-crawler/', entry):
        return True
    return False

removed = [a for a in allows if should_remove(a)]
kept = [a for a in allows if not should_remove(a)]

print(f'제거: {len(removed)}개, 유지: {len(kept)}개')
for r in removed:
    print(f'  - {r}')

d['permissions']['allow'] = kept
with open('.claude/settings.local.json', 'w') as f:
    json.dump(d, f, indent=2, ensure_ascii=False)
print('완료')
"
```

### Step 5: 결과 확인

```bash
python3 -c "
import json
d=json.load(open('.claude/settings.local.json'))
allows=d.get('permissions',{}).get('allow',[])
print(f'정리 후 총 {len(allows)}개 항목')
for a in allows: print(f'  {a}')
"
```

결과가 올바르면 완료. 잘못 제거된 항목이 있으면 직접 다시 추가한다.

## Output Format

```
정리 전: N개 → 정리 후: M개 (X개 제거)

제거된 항목:
- [중복] WebFetch(domain:hearthstone.blizzard.com)  ← WebFetch(domain:*) 커버
- [아티팩트] Bash(__NEW_LINE_abc__ echo:*)
- [일회성] Bash(mv /Users/.../specific-file)
```

## Exceptions

1. **`Bash(python3:*)`** — `Bash(python:*)` 와 별개. `python3` 명령어는 `python`으로 커버되지 않으므로 유지
2. **`Bash(./gradlew bootRun)`** — 와일드카드 없이 단독 항목으로 유지 (`:*` 형태가 아니어도 정상)
3. **`Read(//Users/.../**)`** — 경로가 포함되어 있어도 Read 권한은 디렉토리 전체를 커버하는 것이므로 유지
4. **의심스러운 항목은 제거하지 말 것** — 확신이 없으면 유지하고 사용자에게 확인
