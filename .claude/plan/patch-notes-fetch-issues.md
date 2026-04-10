# 패치노트 조회 로직 개선 계획

분석일: 2026-04-10  
범위: 프론트엔드(`patch/`) + 백엔드(`patch_crawling/`) — 패치노트 조회 기능

> **규칙**: 작업 완료 후 반드시 이 문서에 진행상황을 기록한다 (체크박스 + 커밋 해시).

---

## 전체 이슈 목록

### HIGH

- [x] **H1** `patch-notes-view.tsx:55` — 필터 빠르게 변경 시 Race Condition  
  AbortController 없어서 이전 요청이 나중에 완료되면 오래된 데이터가 화면에 렌더링됨  
  → `useRef<AbortController>`로 새 요청 시작 전 이전 요청 `abort()`

- [x] **H2** `PatchNoteService.java:65` — `byCategory` Specification에서 JOIN 중복  
  `byGameSlug`는 `root.get("game")` 암시적 JOIN, `byCategory`는 `root.join("game")` 명시적 JOIN 혼용  
  → 두 필터가 동시에 적용되면 game 테이블 JOIN 두 번 발생  
  → `byCategory`도 `root.get("game").get("category")`로 통일

### MEDIUM

- [x] **M1** `patch-notes-view.tsx:67` — fetch 에러 시 UI 상태 관리 부재  
  에러 발생 시 `console.error`만 하고 이전 `pageData` 그대로 표시, 사용자에게 피드백 없음  
  → `error: string | null` 상태 추가 + 에러 메시지 UI 표시

### LOW

- [x] **L1** `patch-notes.ts:113` — `fetchGameRequests` 에러 타입 불일치  
  `fetchGameRequests`만 `Error`를 throw, 나머지 함수는 모두 `ApiError`를 throw  
  → `ApiError`로 통일

- [x] **L2** `patch-notes.ts:121` — `fetchGames` 불필요한 수동 매핑  
  백엔드가 이미 동일한 구조로 반환하는데 프론트에서 다시 `map()` 처리  
  → 직접 `res.json()`으로 반환하고 타입 단언만 유지

---

## 진행 순서

### Phase 1: 정확성 (데이터 신뢰성)
1. H2 — `byCategory` JOIN 중복 제거
2. H1 — Race Condition AbortController 적용

### Phase 2: UX
3. M1 — 에러 상태 관리 + 화면 표시

### Phase 3: 코드 정리
4. L1 — 에러 타입 통일
5. L2 — `fetchGames` 불필요한 매핑 제거

---

## 참고: 관련 파일

| 파일 | 경로 |
|------|------|
| 서비스 | `src/main/java/com/clone/patch_crawling/service/PatchNoteService.java` |
| 리포지토리 | `src/main/java/com/clone/patch_crawling/repository/PatchNoteRepository.java` |
| 컨트롤러 | `src/main/java/com/clone/patch_crawling/controller/PatchNoteController.java` |
| 프론트 뷰 | `patch/src/components/blocks/patch-notes-view.tsx` |
| 프론트 API | `patch/src/lib/patch-notes.ts` |
