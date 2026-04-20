---
name: verify-frontend-api
description: 프론트엔드 API 호출 패턴 검증 — AbortController Race Condition 방지 / 에러 상태 UI 반영 / ApiError 타입 일관성 준수 여부를 확인. fetch 함수 추가·수정 또는 React 컴포넌트에서 비동기 호출 변경 후 실행.
---

## Purpose

다음 3가지 프론트엔드 API 패턴을 검증합니다:

1. **AbortController Race Condition 방지** — `useCallback` 안에서 `fetch`를 직접 호출하거나 API 함수를 호출할 때 AbortController 없이 사용하는 경우 감지
2. **에러 상태 UI 반영** — `catch` 블록에서 `console.error`만 하고 `setError` / `setFetchError` 등 UI 상태 업데이트가 없는 경우 감지
3. **ApiError 타입 일관성** — `lib/patch-notes.ts`의 fetch 함수가 `throw new Error(` 를 사용하는 경우 감지 (프로젝트 표준은 `ApiError`)

## When to Run

- `/Users/parker/workspace/clone/patch/src/lib/patch-notes.ts`에 새 fetch 함수 추가 또는 기존 함수 수정 후
- `/Users/parker/workspace/clone/patch/src/components/blocks/` 컴포넌트에서 API 호출 로직 추가·변경 후
- React hook에서 비동기 fetch를 새로 도입할 때
- PR 제출 전 최종 점검 시

## Related Files

| File | Purpose |
|------|---------|
| `/Users/parker/workspace/clone/patch/src/lib/patch-notes.ts` | API 호출 함수 모음 — ApiError 타입 사용 |
| `/Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx` | 패치노트 뷰 컴포넌트 — AbortController 및 에러 상태 관리 |
| `/Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-columns.tsx` | 무한 스크롤 컬럼 컴포넌트 |

## Workflow

### Step 1: AbortController Race Condition 방지 검증

**파일:** `/Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx` (및 향후 추가될 컴포넌트)

**검사:** `useCallback` 안에서 `await fetch(` 또는 `await fetch` 류 API 호출이 있는지 확인.

```bash
grep -n "useCallback" /Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx
```

**검사:** `abortControllerRef` (또는 유사한 ref)가 선언되어 있는지 확인.

```bash
grep -n "AbortController\|abortController" /Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx
```

**PASS:** `useCallback` 내부에 `AbortController`가 선언되고, 새 요청 시작 전 이전 컨트롤러의 `.abort()`가 호출됨. `signal.aborted` 체크로 응답 처리 건너뜀.

**FAIL:** `useCallback` 안에서 API 호출을 하는데 `AbortController` ref가 없는 경우.

**올바른 패턴:**

```typescript
const abortControllerRef = useRef<AbortController | null>(null);

const loadData = useCallback(async () => {
  abortControllerRef.current?.abort();
  const controller = new AbortController();
  abortControllerRef.current = controller;

  try {
    const data = await fetchSomething();
    if (!controller.signal.aborted) {
      setData(data);
    }
  } catch (e) {
    if (!controller.signal.aborted) {
      setError("오류 메시지");
    }
  } finally {
    if (!controller.signal.aborted) {
      setLoading(false);
    }
  }
}, [deps]);
```

### Step 2: 에러 상태 UI 반영 검증

**파일:** `/Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx` (및 향후 추가될 컴포넌트)

**검사:** `catch` 블록에서 `setError` / `setFetchError` 등 UI 상태 업데이트가 있는지 확인.

```bash
grep -n -A 5 "catch" /Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx
```

**PASS:** catch 블록에서 `setFetchError(...)` 또는 유사한 에러 상태 setter 호출이 있음. JSX에서 에러 상태를 렌더링함.

**FAIL:** catch 블록이 `console.error(e)`만 있고 UI 상태 업데이트가 없는 경우.

**검사:** JSX에서 에러 상태가 렌더링되는지 확인.

```bash
grep -n "fetchError\|errorMessage\|error &&" /Users/parker/workspace/clone/patch/src/components/blocks/patch-notes-view.tsx
```

**PASS:** `{fetchError && <p>...</p>}` 또는 유사한 에러 UI 렌더링이 있음
**FAIL:** 에러 상태 변수가 JSX에서 전혀 사용되지 않는 경우

### Step 3: ApiError 타입 일관성 검증

**파일:** `/Users/parker/workspace/clone/patch/src/lib/patch-notes.ts`

**검사:** `throw new Error(` 사용을 감지.

```bash
grep -n "throw new Error(" /Users/parker/workspace/clone/patch/src/lib/patch-notes.ts
```

**PASS:** `throw new Error(` 가 없음 — 모든 throw가 `throw new ApiError(` 를 사용

**FAIL:** `throw new Error(` 가 있는 경우 — `ApiError`로 교체 필요

**올바른 패턴:**

```typescript
// GOOD — ApiError (status 필드 포함, instanceof 체크 가능)
if (!res.ok) throw new ApiError(`API 오류: ${res.status}`, res.status);

// BAD — 일반 Error (status 정보 없음, 일관성 깨짐)
if (!res.ok) throw new Error(`API 오류: ${res.status}`);
```

**검사:** `ApiError` 클래스 정의가 있는지 확인.

```bash
grep -n "export class ApiError" /Users/parker/workspace/clone/patch/src/lib/patch-notes.ts
```

**PASS:** `export class ApiError extends Error { ... }` 정의가 있음
**FAIL:** `ApiError` 정의 없이 `ApiError` 사용하는 경우

## Output Format

| 검사 항목 | 대상 파일 | 상태 | 비고 |
|-----------|-----------|------|------|
| AbortController ref 선언 | patch-notes-view.tsx | PASS / FAIL | |
| 새 요청 시 이전 요청 abort() | patch-notes-view.tsx | PASS / FAIL | |
| signal.aborted 체크 | patch-notes-view.tsx | PASS / FAIL | |
| catch에서 에러 상태 업데이트 | patch-notes-view.tsx | PASS / FAIL | |
| JSX에서 에러 상태 렌더링 | patch-notes-view.tsx | PASS / FAIL | |
| throw new Error 없음 | patch-notes.ts | PASS / FAIL | |
| ApiError 클래스 정의 있음 | patch-notes.ts | PASS / FAIL | |

## Exceptions

다음은 **위반이 아닙니다**:

1. **`useEffect` 정리 함수에서의 abort()** — `useEffect`의 cleanup에서 `controller.abort()` 호출은 AbortController 패턴의 올바른 대안. `useCallback` 패턴 대신 사용해도 무방.
2. **서버 컴포넌트의 fetch** — Next.js 서버 컴포넌트(`.tsx`에서 `async function Page()` 형태)는 React 훅을 사용하지 않으므로 AbortController 적용 대상 아님.
3. **단발성 이벤트 핸들러** — 필터 변경처럼 연속 호출될 수 있는 것과 달리, 클릭 한 번만 발생하는 단순 POST 액션(게임 추가 요청 등)은 Race Condition 위험이 낮으므로 AbortController 생략 허용.
4. **테스트 코드의 Error throw** — `src/test/` 또는 `__tests__/` 하위 파일에서 `throw new Error()` 사용은 검증 제외.
5. **AbortController fetch signal 전달** — `fetchPatchNotes({ signal: controller.signal })` 형태로 signal을 내부 함수에 전달하는 구조도 허용. 검사는 AbortController의 존재 여부만 확인.
