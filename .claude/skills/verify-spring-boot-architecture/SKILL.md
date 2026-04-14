---
name: verify-spring-boot-architecture
description: Spring Boot 아키텍처 규칙 검증 — Thin Controller / Pure Service / DTO record / MapStruct 매핑 / JPA Specification JOIN 패턴 준수 여부를 확인. 새 컨트롤러·서비스·DTO·매퍼 추가 후 실행.
---

## Purpose

다음 5가지 아키텍처 규칙을 검증합니다:

1. **Thin Controller** — 컨트롤러에 비즈니스 로직 없음, 서비스 호출만 수행
2. **Pure Service** — 서비스에 DTO import 없음, 엔티티와 매퍼만 사용
3. **DTO as record** — 모든 DTO가 `record`로 선언됨 (class 아님)
4. **MapStruct 매퍼** — 엔티티↔DTO 변환은 MapStruct `@Mapper`를 통해서만 수행 (정적 `from()` 금지)
5. **JPA Specification JOIN 일관성** — `Specification` 안에서 `root.join()` 명시적 JOIN과 `root.get()` 암시적 JOIN 혼용 금지

## When to Run

- 새 Controller / Service / DTO / Mapper 파일 추가 후
- 기존 레이어 파일 수정 후
- PR 제출 전 최종 점검 시
- 아키텍처 위반 의심이 있을 때

## Related Files

| File | Purpose |
|------|---------|
| `src/main/java/com/clone/patch_crawling/controller/PatchNoteController.java` | 패치노트 컨트롤러 |
| `src/main/java/com/clone/patch_crawling/controller/GameRequestController.java` | 게임 요청 컨트롤러 |
| `src/main/java/com/clone/patch_crawling/controller/UrlReportController.java` | 패치노트 제보 컨트롤러 |
| `src/main/java/com/clone/patch_crawling/service/PatchNoteService.java` | 패치노트 서비스 |
| `src/main/java/com/clone/patch_crawling/service/GameRequestService.java` | 게임 요청 서비스 |
| `src/main/java/com/clone/patch_crawling/service/UrlReportService.java` | 패치노트 제보 서비스 |
| `src/main/java/com/clone/patch_crawling/exception/TooManyRequestsException.java` | 요청 한도 초과 예외 |
| `src/main/java/com/clone/patch_crawling/exception/GlobalExceptionHandler.java` | 전역 예외 핸들러 (409 Conflict 포함) |
| `src/main/java/com/clone/patch_crawling/repository/PendingGameRequestRepository.java` | 게임 요청 JPA 리포지토리 |
| `src/main/java/com/clone/patch_crawling/repository/UrlReportRepository.java` | 패치노트 제보 JPA 리포지토리 |
| `src/main/java/com/clone/patch_crawling/dto/PatchNoteResponse.java` | 패치노트 응답 DTO |
| `src/main/java/com/clone/patch_crawling/dto/GameRequestResponse.java` | 게임 요청 응답 DTO |
| `src/main/java/com/clone/patch_crawling/dto/GameRequestCreateDto.java` | 게임 요청 생성 DTO |
| `src/main/java/com/clone/patch_crawling/dto/GameRequestStatusUpdateDto.java` | 게임 요청 상태 업데이트 DTO |
| `src/main/java/com/clone/patch_crawling/dto/PageResponse.java` | 페이지 응답 DTO |
| `src/main/java/com/clone/patch_crawling/dto/UrlReportCreateDto.java` | 패치노트 제보 생성 DTO |
| `src/main/java/com/clone/patch_crawling/dto/UrlReportResponse.java` | 패치노트 제보 응답 DTO |
| `src/main/java/com/clone/patch_crawling/mapper/PatchNoteMapper.java` | 패치노트 MapStruct 매퍼 |
| `src/main/java/com/clone/patch_crawling/mapper/GameRequestMapper.java` | 게임 요청 MapStruct 매퍼 |
| `build.gradle` | annotationProcessor 순서 확인 |
| `scripts/process_game_requests.py` | 게임 요청 큐 관리자 — failReason 분류 로직 |
| `src/main/resources/application.yml` | 레이트 리밋 설정 (`max-per-hour`, `max-per-ip-per-hour`) |

## Workflow

### Step 1: Thin Controller 검증

**파일:** `src/main/java/com/clone/patch_crawling/controller/*.java`

**검사:** 컨트롤러가 비즈니스 로직 없이 서비스만 호출하는지 확인.

```bash
# 컨트롤러에 if/for/while 등 비즈니스 로직이 있는지 확인
grep -n "if (" src/main/java/com/clone/patch_crawling/controller/*.java
grep -n "for (" src/main/java/com/clone/patch_crawling/controller/*.java
grep -n "\.stream()" src/main/java/com/clone/patch_crawling/controller/*.java
```

**PASS:** if/for/stream 등이 없거나, 단순 파라미터 null 체크 수준만 존재
**FAIL:** 컨트롤러 안에 데이터 가공, 조건 분기, 반복 로직이 있는 경우

**검사:** 컨트롤러가 Service를 주입받는지 확인.

```bash
grep -n "Service" src/main/java/com/clone/patch_crawling/controller/*.java
```

**PASS:** `Service` 타입 필드가 있고 `@RequiredArgsConstructor` 또는 생성자 주입 사용
**FAIL:** Repository나 Mapper를 컨트롤러가 직접 주입받는 경우

### Step 2: Pure Service 검증

**파일:** `src/main/java/com/clone/patch_crawling/service/*.java`

**검사:** 서비스가 DTO를 직접 import하지 않는지 확인.

```bash
grep -n "import.*\.dto\." src/main/java/com/clone/patch_crawling/service/*.java
```

**PASS:** dto 패키지 import가 없거나, `GameRequestResponse` 등 응답 DTO import만 허용 (매퍼를 통해 변환하는 경우)
**FAIL:** 서비스 내에서 DTO를 직접 `new SomeDto(...)` 로 생성하는 코드가 있는 경우

**검사:** 서비스가 매퍼를 통해 변환하는지 확인.

```bash
grep -n "Mapper" src/main/java/com/clone/patch_crawling/service/*.java
```

**PASS:** `Mapper` 타입이 주입되어 사용됨
**FAIL:** 매퍼 없이 DTO를 직접 생성하는 경우

### Step 3: DTO record 선언 검증

**파일:** `src/main/java/com/clone/patch_crawling/dto/*.java`

**검사:** 모든 DTO가 `record`로 선언되어 있는지 확인.

```bash
grep -rn "^public record\|^public class" src/main/java/com/clone/patch_crawling/dto/
```

**PASS:** 모든 DTO 파일이 `public record`로 선언됨
**FAIL:** `public class`로 선언된 DTO가 있는 경우

**검사:** DTO에 static `from()` 메서드가 없는지 확인.

```bash
grep -rn "public static.*from(" src/main/java/com/clone/patch_crawling/dto/
```

**PASS:** `from()` 메서드가 없음
**FAIL:** `public static SomeDto from(Entity e)` 같은 정적 팩토리 메서드가 있는 경우

### Step 4: MapStruct 매퍼 검증

**파일:** `src/main/java/com/clone/patch_crawling/mapper/*.java`

**검사:** 매퍼가 `@Mapper(componentModel = "spring")` 어노테이션을 사용하는지 확인.

```bash
grep -rn "@Mapper" src/main/java/com/clone/patch_crawling/mapper/
```

**PASS:** `@Mapper(componentModel = "spring")` 선언이 있음
**FAIL:** `@Mapper` 없이 일반 클래스로 작성된 매퍼가 있는 경우

**검사:** `build.gradle`에서 Lombok이 MapStruct보다 먼저 annotationProcessor에 등록되었는지 확인.

```bash
grep -n "annotationProcessor" build.gradle
```

**PASS:** `lombok` annotationProcessor가 `mapstruct-processor` 보다 위에 위치
**FAIL:** `mapstruct-processor`가 먼저 나오는 경우 (MapStruct가 Lombok이 생성한 getter를 못 읽음)

### Step 5: JPA Specification JOIN 일관성 검증

**파일:** `src/main/java/com/clone/patch_crawling/service/*.java`

**검사:** `Specification` 람다 안에서 `root.join()` 명시적 JOIN이 사용되는지 확인.

```bash
grep -rn "root\.join(" src/main/java/com/clone/patch_crawling/service/
```

**PASS:** `root.join()` 호출이 없음 — 모든 연관 엔티티 접근이 `root.get()`으로 통일됨
**FAIL:** `root.join("game")` 등 명시적 JOIN이 있는 경우

**이유:** 동일 쿼리에서 `root.join("game")`과 `root.get("game")`을 혼용하면 Hibernate가 같은 테이블을 두 번 JOIN하여 카르테시안 곱 또는 중복 결과를 생성할 수 있음.

**올바른 패턴:**

```java
// GOOD — root.get()으로 통일 (암시적 JOIN, 중복 없음)
private Specification<PatchNote> byCategory(String category) {
    return (root, query, cb) ->
            category == null ? null : cb.equal(root.get("game").get("category"), category);
}

// BAD — root.join()은 명시적 INNER JOIN을 생성, byGameSlug의 root.get()과 혼용 시 JOIN 중복
private Specification<PatchNote> byCategory(String category) {
    return (root, query, cb) -> {
        if (category == null) return null;
        Join<PatchNote, Game> game = root.join("game");
        return cb.equal(game.get("category"), category);
    };
}
```

**예외:** `LEFT JOIN`이 명시적으로 필요한 경우(예: outer join으로 null 허용 연관관계 처리) `root.join("field", JoinType.LEFT)` 사용은 허용. 단, 같은 경로에 `root.get()`과 혼용하지 말 것.

### Step 6: 엔티티 직접 노출 방지 검증

**검사:** 컨트롤러가 엔티티를 직접 반환하지 않는지 확인.

```bash
grep -rn "import.*\.domain\." src/main/java/com/clone/patch_crawling/controller/
```

**PASS:** 컨트롤러가 domain 패키지를 import하지 않음
**FAIL:** 컨트롤러가 Entity 클래스를 직접 반환하거나 파라미터로 받는 경우

### Step 7: failReason enum 일치 검증

**파일:** `scripts/process_game_requests.py`, `src/main/java/com/clone/patch_crawling/`

**검사:** Python 스크립트의 failReason 분류 값이 Java enum과 일치하는지 확인.

```bash
# Python 스크립트의 failReason 값 목록
grep -n "failReason\|fail_reason\|LOGIN_REQUIRED\|ROBOTS_BLOCKED\|NO_PATCH_PAGE\|UNKNOWN" scripts/process_game_requests.py
```

```bash
# Java enum 값 목록
grep -rn "LOGIN_REQUIRED\|ROBOTS_BLOCKED\|NO_PATCH_PAGE\|UNKNOWN" src/main/java/
```

**PASS:** Python에서 사용하는 failReason 문자열 값이 Java enum 상수 이름과 정확히 일치  
**FAIL:** 한쪽에만 존재하거나 대소문자/철자 불일치

---

### Step 8: application.yml 레이트 리밋 설정 검증

**파일:** `src/main/resources/application.yml`

**검사:** 레이트 리밋 설정이 존재하고 합리적인 값인지 확인.

```bash
grep -n "max-per-hour\|max-per-ip-per-hour\|rate-limit" src/main/resources/application.yml
```

**PASS:** `max-per-hour`와 `max-per-ip-per-hour` 설정이 모두 존재  
**FAIL:** 설정 누락 또는 한쪽만 존재 (IP 제한 없이 전체 제한만 있으면 단일 IP 남용 가능)

---

## Output Format

| 검사 항목 | 대상 파일 | 상태 | 비고 |
|-----------|-----------|------|------|
| Thin Controller — 비즈니스 로직 없음 | controller/*.java | PASS / FAIL | |
| Thin Controller — Service만 주입 | controller/*.java | PASS / FAIL | |
| Pure Service — DTO 직접 생성 없음 | service/*.java | PASS / FAIL | |
| Pure Service — Mapper 사용 | service/*.java | PASS / FAIL | |
| DTO record 선언 | dto/*.java | PASS / FAIL | |
| DTO static from() 없음 | dto/*.java | PASS / FAIL | |
| MapStruct @Mapper 선언 | mapper/*.java | PASS / FAIL | |
| Lombok → MapStruct 순서 | build.gradle | PASS / FAIL | |
| JPA Specification root.join() 없음 | service/*.java | PASS / FAIL | |
| 엔티티 직접 노출 없음 | controller/*.java | PASS / FAIL | |
| failReason enum 일치 | process_game_requests.py ↔ Java enum | PASS / FAIL | |
| application.yml 레이트 리밋 설정 (`max-per-hour`, `max-per-ip-per-hour`) | application.yml | PASS / FAIL | |
| 중복 제보 방지 (UrlReport unique constraint + 서비스 레벨 체크) | UrlReport.java, UrlReportRepository.java, UrlReportService.java | PASS / FAIL | |

## Exceptions

다음은 **위반이 아닙니다**:

1. **컨트롤러의 `@PathVariable` / `@RequestBody` 파라미터 선언** — 비즈니스 로직이 아닌 HTTP 매핑 어노테이션
2. **서비스의 DTO import (응답 타입만)** — `GameRequestResponse`처럼 반환 타입으로만 사용하고 실제 생성은 매퍼가 담당하는 경우
3. **`PageResponse` 같은 페이지 래퍼 DTO** — record가 아닌 class여도 무방 (페이징 라이브러리 통합 목적)
4. **테스트 코드의 DTO 직접 생성** — `src/test/` 하위 파일은 검증 제외
5. **`@Mapping(expression = "java(...)")` 사용** — MapStruct가 자동 매핑할 수 없는 복합 필드(예: slug 조합)에 한해 허용
6. **`UrlReportService`의 내부 `toResponse()` 메서드** — 소규모 CRUD 서비스(필드 3~4개)는 MapStruct 없이 private 변환 메서드를 직접 작성해도 허용. MapStruct를 도입할 만큼 변환 로직이 복잡하지 않은 경우에 해당
