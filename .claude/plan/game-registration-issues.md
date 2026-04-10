# 게임 등록 프로세스 개선 계획

분석일: 2026-04-10  
범위: 프론트엔드(`patch/`) + 백엔드(`patch_crawling/`) — 게임 추가 요청 기능

> **규칙**: 작업 완료 후 반드시 이 문서에 진행상황을 기록한다 (체크박스 + 커밋 해시).

---

## 전체 이슈 목록

### CRITICAL

- [x] **C1** `GameRequestScriptRunner.java` — 스크립트 실행 예외 시 PROCESSING 요청 영구 stuck → `processingRecovery` 콜백 추가, `recoverProcessingRequests()` 구현 _(db4f233)_
- [x] **C2** `process_game_requests.py` — API 호출 실패 시 DONE 마킹 누락 → `api_patch_with_retry()` 3회 재시도 추가 _(db4f233)_
- [ ] **C3** `application.properties:5` — DB 패스워드 `patch` 평문 하드코딩 _(보류)_
- [ ] **C4** `src/main/resources/.env:1` — Google OAuth `client_secret` 평문 저장 _(보류)_

### HIGH

- [x] **H1** `GameRequestService.java:36` — 레이트 리밋 체크 → save() 사이 race condition → `Isolation.SERIALIZABLE` 적용 _(904fafd)_
- [ ] **H2** `GameRequestService.java:69` — `PATCH /api/game-requests/{id}/status` 인증 없음 _(인증 관련 보류)_
- [x] **H3** `GameRequestScriptRunner.java` — 재실행 중 새 요청 누락 → `while` 루프(최대 5회) 교체 _(904fafd)_
- [x] **H4** `GameRequestService.java:37` — 레이트 리밋이 전역 카운트만 → IP별 레이트 리밋 추가 (`max-per-ip-per-hour: 10`) _(904fafd)_
- [ ] **H5** `process_game_requests.py:85` — 내부 API 호출 시 인증 토큰 없음 _(인증 관련 보류)_
- [ ] **H6** 전체 — 실패 시 재시도 메커니즘 없음 _(재시도 메커니즘 보류)_
- [x] **H7** 전체 — 모니터링 없음 → `@Scheduled(10분)` + `findByStatusAndUpdatedAtBefore` 30분 초과 자동 복구 _(904fafd)_
- [ ] **H8** `GameRequestService.java:30` — PostConstruct 콜백 주입, 순환 의존 회피 방식이 테스트 어렵게 함

### MEDIUM

- [x] **M1** `game-request-modal.tsx` — 요청 후 상태 폴링 없음 → 5초 간격 폴링, 10분 타임아웃 구현
- [x] **M2** `game-request-modal.tsx:19` — 에러 메시지 일반적, 429 수동 재시도 필요 → ApiError 클래스 + Retry-After 표시
- [x] **M3** `GameRequestCreateDto.java` — `@NotBlank`/`@Size` 검증 어노테이션 없음 → jakarta.validation 어노테이션 추가
- [x] **M4** `game-request-modal.tsx:72` — URL 검증 브라우저 `type="url"`만 의존 → `/^https?:\/\/.+/` 패턴 검증 추가
- [x] **M5** 전체 — `GlobalExceptionHandler` 없음 → `@RestControllerAdvice` 생성
- [x] **M6** `TooManyRequestsException.java` — HTTP 429 응답에 `Retry-After` 헤더 없음 → GlobalExceptionHandler에서 `Retry-After: 3600` 헤더 추가
- [x] **M7** `application.properties` — `spring.jpa.show-sql=true` (프로덕션 성능 저하) → `false`로 변경
- [x] **M8** `application.properties:11` — `ddl-auto=update` (프로덕션에서 위험) → `validate`로 변경
- [x] **M9** `application.properties` — 로깅 레벨 명시 없음 → `root=WARN`, `com.clone.patch_crawling=INFO` 추가
- [x] **M10** `process_game_requests.py:79` — `api_get()` JSONDecodeError/HTTP 상태 미처리 → HTTPError/URLError/JSONDecodeError 처리 추가
- [x] **M11** `process_game_requests.py:141` — 에이전트 타임아웃 5분 하드코딩 → `AGENT_TIMEOUT_SECONDS` 환경변수로 설정 가능
- [x] **M12** `process_game_requests.py:261` — errorMsg 2000자 truncate, 프론트에 표시 안 됨 → M1 폴링으로 FAILED 상태 및 errorMsg 프론트에 표시됨

### LOW

- [x] **L1** `game-request-modal.tsx` — 성공 후 자동 닫기 없음, 로딩 중 입력 필드 disable 안 됨 → 3초 자동 닫기 + 로딩 중 inputs/버튼 disabled
- [ ] **L2** 전체 — 단위/통합 테스트 없음

---

## 진행 순서

### Phase 1: 긴급 (서비스 안정성)
1. C1 — 스크립트 오류 시 FAILED 마킹
2. C2 — API 호출 실패 시 상태 복구 로직
3. C3, C4 — 자격증명 환경변수 분리

### Phase 2: 보안
4. H2 — updateStatus 내부 API 보호
5. H5 — 스크립트 API 호출 인증
6. M3, M4 — 입력 검증 강화

### Phase 3: 안정성
7. H1 — 레이트 리밋 race condition 수정
8. H3 — 재실행 로직 개선
9. H6 — 재시도 메커니즘 (tenacity)
10. M10 — Python API 에러 처리

### Phase 4: UX
11. M1 — 상태 폴링 UI
12. M2 — 에러 메시지 개선 + Retry-After
13. M5, M6 — GlobalExceptionHandler
14. L1 — 모달 UX 개선

### Phase 5: 운영
15. H7 — 모니터링/알림
16. M7, M8, M9 — 설정 정리
17. M11, M12 — 타임아웃 설정화, 에러 메시지 표시
18. L2 — 테스트 작성

---

## 참고: 관련 파일

| 파일 | 경로 |
|------|------|
| 스크립트 러너 | `src/main/java/com/clone/patch_crawling/service/GameRequestScriptRunner.java` |
| 서비스 | `src/main/java/com/clone/patch_crawling/service/GameRequestService.java` |
| 컨트롤러 | `src/main/java/com/clone/patch_crawling/controller/GameRequestController.java` |
| DTO | `src/main/java/com/clone/patch_crawling/dto/GameRequestCreateDto.java` |
| 예외 | `src/main/java/com/clone/patch_crawling/exception/TooManyRequestsException.java` |
| 설정 | `src/main/resources/application.properties` |
| Python 스크립트 | `scripts/process_game_requests.py` |
| 프론트 모달 | `patch/src/components/blocks/game-request-modal.tsx` |
| 프론트 API | `patch/src/lib/patch-notes.ts` |
