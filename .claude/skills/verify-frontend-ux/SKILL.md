---
name: verify-frontend-ux
description: 프론트엔드 UX 관례 검증 — 드롭다운 외부 클릭 패턴 / React list key / ESC 계층 동작 / 모달 닫기 UX. 컴포넌트 추가·수정 후 실행.
---

## Purpose

다음 4가지 프론트엔드 UX 관례를 검증합니다:

1. **드롭다운 외부 클릭 감지** — `onBlur` + `setTimeout` 패턴 대신 ref 기반 `mousedown` outside 감지를 사용하는지 확인
2. **React list key** — 반복 렌더링에서 배열 index(`key={i}`)가 아닌 고유 식별자(`key={url || ...}`)를 사용하는지 확인
3. **ESC 계층 동작** — 모달 내 드롭다운이 열려 있을 때 ESC 키를 누르면 드롭다운을 먼저 닫고, 그다음 ESC에서 모달을 닫는지 확인
4. **모달 닫기 트리거** — 배경(backdrop) 클릭으로 모달이 닫히지 않도록 되어 있는지 확인

## When to Run

- `/Users/parker/workspace/clone//Users/parker/workspace/clone/patch/src/components/blocks/` 컴포넌트에 드롭다운/모달 추가 또는 수정 후
- 새 컴포넌트에서 `onBlur`, `setTimeout`, `key=`, ESC 처리, backdrop 클릭 로직 작성 후
- PR 제출 전 최종 점검 시

## Related Files

| File | Purpose |
|------|---------|
| `/Users/parker/workspace/clone//Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx` | 기간 드롭다운·게임 검색 드롭다운·필터 UI |
| `/Users/parker/workspace/clone//Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-columns.tsx` | 무한 스크롤 카드 컬럼 |
| `/Users/parker/workspace/clone//Users/parker/workspace/clone/patch/src/components/blocks/game-request-modal.tsx` | 게임 추가·패치노트 제보 탭 모달 |

---

## Workflow

### Step 1: 드롭다운 외부 클릭 감지 패턴 검증

**검사 대상:** `/Users/parker/workspace/clone/patch/src/components/blocks/` 하위 모든 `.tsx`

**안티패턴 탐지 — `onBlur` + `setTimeout`:**

```bash
grep -rn "onBlur.*setTimeout\|setTimeout.*set.*Open\|setTimeout.*set.*Dropdown" \
  /Users/parker/workspace/clone/patch/src/components/blocks/
```

**PASS:** 결과 없음 — `onBlur/setTimeout` 패턴이 없음

**FAIL:** `onBlur={() => setTimeout(() => setXxxOpen(false), 150)}` 형태가 남아 있는 경우

**올바른 패턴 확인 — ref 기반 mousedown outside 감지:**

```bash
grep -n "mousedown\|contains(e.target" /Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx
```

**PASS:** `document.addEventListener("mousedown", ...)` + `ref.current.contains(e.target as Node)` 패턴 존재

**FAIL:** 드롭다운이 있는 컴포넌트에 mousedown outside 감지 없이 `onBlur`만 사용하는 경우

**올바른 패턴:**

```tsx
const dropdownRef = useRef<HTMLDivElement>(null);

useEffect(() => {
  function handleMouseDown(e: MouseEvent) {
    if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
      setDropdownOpen(false);
    }
  }
  document.addEventListener("mousedown", handleMouseDown);
  return () => document.removeEventListener("mousedown", handleMouseDown);
}, []);

// JSX
<div ref={dropdownRef}>
  <button onClick={() => setDropdownOpen((o) => !o)}>...</button>
  {dropdownOpen && <ul>...</ul>}
</div>
```

**왜 ref 기반인가:**
- `onBlur`는 포커스 이동 시 발생 — 드롭다운 항목을 `mousedown`으로 클릭하면 `onBlur`가 먼저 실행되어 항목 클릭이 무효화될 수 있음
- `setTimeout(150ms)`는 타이밍 의존 해결책 — 느린 환경에서 경쟁 조건 발생 가능
- ref + `mousedown` outside는 타이밍에 독립적이고 예측 가능

---

### Step 2: React list key 검증

**검사 대상:** `/Users/parker/workspace/clone/patch/src/components/blocks/` 하위 모든 `.tsx`

**안티패턴 탐지 — index key:**

```bash
grep -n "key={i}\|key={idx}\|key={index}" /Users/parker/workspace/clone/patch/src/components/blocks/
```

**PASS:** 결과 없음 — index를 key로 사용하는 곳이 없음

**FAIL:** `key={i}`, `key={idx}`, `key={index}` 패턴이 반복 렌더링에서 사용되는 경우

**올바른 패턴 확인:**

```bash
grep -n "key={url\|key={\`\${" /Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-columns.tsx
```

**PASS:** `key={url || \`${game}-${date}-${title}\`}` 형태의 고유 식별자 사용

**올바른 패턴:**

```tsx
// GOOD — 데이터 고유 식별자 기반
{patchNotes.map(({ title, date, game, gameImage, url }) => (
  <a key={url || `${game}-${date}-${title}`} ...>
    ...
  </a>
))}

// BAD — 배열 index
{patchNotes.map(({ title, date, game, gameImage, url }, i) => (
  <a key={i} ...>
    ...
  </a>
))}
```

**왜 index가 나쁜가:**
- 목록 순서가 바뀌거나 항목이 삽입·삭제될 때 React가 DOM을 잘못 재사용
- 애니메이션·상태가 있는 컴포넌트에서 엉뚱한 상태가 유지됨
- 무한 스크롤처럼 항목이 동적으로 추가되는 경우 특히 위험

---

### Step 3: ESC 계층 동작 검증

**검사 대상:** 모달 컴포넌트 (`game-request-modal.tsx` 및 향후 추가될 모달)

**검사 — ESC 핸들러 존재:**

```bash
grep -n "Escape\|keydown" /Users/parker/workspace/clone/patch/src/components/blocks/game-request-modal.tsx
```

**PASS:** `"Escape"` 키 처리 코드가 있음

**FAIL:** 모달에 ESC 핸들러가 없는 경우

**검사 — 드롭다운 우선순위 처리:**

```bash
grep -n -A 6 '"Escape"' /Users/parker/workspace/clone/patch/src/components/blocks/game-request-modal.tsx
```

**PASS:** 아래 구조처럼 드롭다운 열림 상태를 먼저 확인 후 모달 닫기

```tsx
// GOOD — 계층적 ESC: 드롭다운 → 모달
if (e.key === "Escape") {
  if (dropdownOpen) {
    setDropdownOpen(false);   // 1차: 드롭다운만 닫기
  } else {
    onClose();                // 2차: 모달 닫기
  }
}

// BAD — ESC가 항상 모달을 닫아버림 (드롭다운 선택 중 실수로 모달 종료)
if (e.key === "Escape") {
  onClose();
}
```

**FAIL:** ESC 키가 드롭다운 상태와 무관하게 항상 `onClose()`를 호출하는 경우

---

### Step 4: 모달 backdrop 클릭 동작 검증

**검사 대상:** 모달 컴포넌트 (`game-request-modal.tsx` 및 향후 추가될 모달)

**안티패턴 탐지 — backdrop onClick으로 모달 닫기:**

```bash
grep -n "backdropRef\|handleBackdropClick\|backdrop.*onClick\|onClick.*onClose" \
  /Users/parker/workspace/clone/patch/src/components/blocks/game-request-modal.tsx
```

**PASS:** 결과 없음 — backdrop 클릭으로 닫는 코드가 없음

**FAIL:** backdrop div에 `onClick={() => onClose()}` 또는 유사한 핸들러가 있는 경우

**이유:** 폼 입력 중 실수로 배경을 클릭해 작성 내용이 날아가는 UX 문제 방지. 모달은 명시적 닫기 버튼 또는 ESC로만 종료해야 함.

**올바른 패턴:**

```tsx
// GOOD — backdrop에 onClick 없음
<div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
  <div className="...modal content...">
    ...
    <button onClick={onClose}>닫기</button>
  </div>
</div>

// BAD — backdrop 클릭으로 모달 닫힘
<div
  className="fixed inset-0 z-50 ..."
  onClick={onClose}  // ← 실수 클릭으로 내용 소실
>
  ...
</div>
```

---

## Output Format

| 검사 항목 | 대상 파일 | 상태 | 비고 |
|-----------|-----------|------|------|
| 드롭다운 — onBlur/setTimeout 없음 | blocks/*.tsx | PASS / FAIL | |
| 드롭다운 — ref + mousedown outside 감지 | patch-notes-view.tsx | PASS / FAIL | |
| List key — index 사용 없음 | blocks/*.tsx | PASS / FAIL | |
| List key — 고유 식별자 사용 | patch-notes-columns.tsx | PASS / FAIL | |
| ESC — 모달에 keydown 핸들러 있음 | game-request-modal.tsx | PASS / FAIL | |
| ESC — 드롭다운 우선 닫기 구조 | game-request-modal.tsx | PASS / FAIL | |
| backdrop 클릭 닫기 없음 | game-request-modal.tsx | PASS / FAIL | |

---

## Exceptions

다음은 **위반이 아닙니다**:

1. **정적 목록의 index key** — 렌더링 이후 절대 순서가 변하지 않고, 항목에 고유 ID가 없는 경우 (예: 하드코딩된 탭 배열) index key 허용. 단, 동적으로 변하는 목록에는 허용 안 됨.
2. **드롭다운 없는 모달의 ESC** — 내부에 드롭다운이 없는 단순 확인 모달은 ESC 계층 처리 없이 바로 `onClose()` 호출 가능.
3. **`onBlur`의 포커스 ring 처리 목적 사용** — 열기/닫기와 무관하게 포커스 스타일만 다루는 `onBlur` 핸들러는 허용.
4. **시스템 모달 (브라우저 confirm/alert)** — 네이티브 다이얼로그는 이 검증 대상 아님.
5. **검색 입력 내부의 `onBlur` 커서 처리** — 드롭다운 열기/닫기가 아닌 입력 커서 초기화 등의 용도라면 허용.
