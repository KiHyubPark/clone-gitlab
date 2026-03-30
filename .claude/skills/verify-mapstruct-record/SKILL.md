---
name: verify-mapstruct-record
description: MapStruct Mapper와 Java Record 기반 데이터 변환 구현의 정합성을 검증합니다. MapStruct/Record 전환 후 사용.
disable-model-invocation: true
---

# MapStruct + Java Record 구현 검증

## 목적

MapStruct Mapper 및 Java Record DTO 전환이 올바르게 구현되었는지 검증합니다:

1. **의존성** — `build.gradle`에 MapStruct 의존성과 annotationProcessor 순서 확인
2. **Mapper 인터페이스** — `@Mapper(componentModel="spring")` 선언 및 Spring 빈 주입 구조
3. **Record DTO** — User/Queue 도메인의 DTO가 Java Record로 선언되었는지 확인
4. **수동 변환 제거** — 기존 수동 생성자/필드 매핑이 Mapper로 대체되었는지 확인
5. **퇴행 방지** — 기존 Queue Record DTO 3개가 유지되는지 확인

## 실행 시점

- MapStruct + Record 기반 데이터 변환 구현 완료 후
- Entity↔DTO 변환 코드 리팩토링 후
- Pull Request 전 구현 정합성 확인 시
- `verify-implementation` 스킬에서 통합 검증 시

## 관련 파일 (Related Files)

| File | Purpose |
|------|---------|
| `build.gradle` | MapStruct 의존성 및 annotationProcessor 순서 |
| `src/main/java/com/clone/gitlab/domain/User.java` | User 엔티티 (수동 생성자 제거, @Getter 추가 여부) |
| `src/main/java/com/clone/gitlab/domain/UserMapper.java` | User Mapper 인터페이스 (신규 생성 예정) |
| `src/main/java/com/clone/gitlab/domain/dto/UserInfo.java` | User DTO Record (신규 생성 예정) |
| `src/main/java/com/clone/gitlab/queue/mapper/QueueMapper.java` | Queue Mapper 인터페이스 (신규 생성 예정) |
| `src/main/java/com/clone/gitlab/queue/dto/QueueEntryInfo.java` | Queue DTO Record (유지 여부 확인) |
| `src/main/java/com/clone/gitlab/queue/dto/QueueJoinResponse.java` | Queue DTO Record (유지 여부 확인) |
| `src/main/java/com/clone/gitlab/queue/dto/QueueStatusResponse.java` | Queue DTO Record (유지 여부 확인) |
| `src/main/java/com/clone/gitlab/queue/domain/QueueEntry.java` | QueueEntry 도메인 (접근자 또는 Record 전환 여부) |
| `src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java` | OAuth2 사용자 서비스 (Mapper 주입, 수동 생성자 제거 여부) |
| `src/main/java/com/clone/gitlab/queue/service/RedisQueueService.java` | Redis 대기열 서비스 (Mapper 주입, 직접 Record 생성자 제거 여부) |

---

## 워크플로우

### Step 1: MapStruct 의존성 선언 여부

**파일:** `build.gradle`

**검사:** `mapstruct` 관련 의존성이 선언되어 있는지 확인합니다.

```bash
grep -n "mapstruct" build.gradle
```

**PASS 조건:** `org.mapstruct:mapstruct` implementation 및 `mapstruct-processor` annotationProcessor가 모두 존재
**FAIL 조건:** mapstruct 관련 라인이 없거나 하나라도 누락된 경우

---

### Step 2: Lombok → MapStruct annotationProcessor 순서

**파일:** `build.gradle`

**검사:** Lombok annotationProcessor가 MapStruct annotationProcessor보다 먼저 선언되어 있는지 확인합니다.

```bash
grep -n "annotationProcessor" build.gradle
```

**PASS 조건:** 출력에서 `lombok` 관련 annotationProcessor 라인 번호가 `mapstruct-processor` 라인 번호보다 작음
**FAIL 조건:** mapstruct-processor가 lombok보다 먼저 선언된 경우 (MapStruct가 Lombok이 생성한 getter를 인식하지 못함)

---

### Step 3: UserMapper 존재 및 @Mapper 선언

**파일:** `src/main/java/com/clone/gitlab/domain/UserMapper.java`

**검사 3a:** 파일이 존재하는지 확인합니다.

```bash
ls src/main/java/com/clone/gitlab/domain/UserMapper.java 2>/dev/null || echo "MISSING"
```

**검사 3b:** `@Mapper(componentModel = "spring")` 또는 `@Mapper(componentModel="spring")` 선언이 있는지 확인합니다.

```bash
grep -n "@Mapper" src/main/java/com/clone/gitlab/domain/UserMapper.java
```

**PASS 조건:** 파일이 존재하고 `componentModel.*spring` 패턴이 포함됨
**FAIL 조건:** 파일이 없거나 `@Mapper` 어노테이션에 `componentModel="spring"`이 없는 경우

---

### Step 4: QueueMapper 존재 및 @Mapper 선언

**파일:** `src/main/java/com/clone/gitlab/queue/mapper/QueueMapper.java`

**검사 4a:** 파일이 존재하는지 확인합니다.

```bash
ls src/main/java/com/clone/gitlab/queue/mapper/QueueMapper.java 2>/dev/null || echo "MISSING"
```

**검사 4b:** `@Mapper(componentModel = "spring")` 선언이 있는지 확인합니다.

```bash
grep -n "@Mapper" src/main/java/com/clone/gitlab/queue/mapper/QueueMapper.java
```

**PASS 조건:** 파일이 존재하고 `componentModel.*spring` 패턴이 포함됨
**FAIL 조건:** 파일이 없거나 `@Mapper` 어노테이션에 `componentModel="spring"`이 없는 경우

---

### Step 5: UserInfo DTO Record 정의

**파일:** `src/main/java/com/clone/gitlab/domain/dto/UserInfo.java`

**검사 5a:** 파일이 존재하는지 확인합니다.

```bash
ls src/main/java/com/clone/gitlab/domain/dto/UserInfo.java 2>/dev/null || echo "MISSING"
```

**검사 5b:** Java Record로 선언되었는지 확인합니다.

```bash
grep -n "^public record " src/main/java/com/clone/gitlab/domain/dto/UserInfo.java
```

**PASS 조건:** 파일이 존재하고 `public record UserInfo(` 패턴이 포함됨
**FAIL 조건:** 파일이 없거나 `class`로 선언된 경우

---

### Step 6: Queue DTO Record 3개 유지 (퇴행 방지)

**파일:** `src/main/java/com/clone/gitlab/queue/dto/` 내 3개 파일

**검사:** 각 Queue DTO 파일이 여전히 Java Record로 선언되어 있는지 확인합니다.

```bash
grep -n "^public record " \
  src/main/java/com/clone/gitlab/queue/dto/QueueEntryInfo.java \
  src/main/java/com/clone/gitlab/queue/dto/QueueJoinResponse.java \
  src/main/java/com/clone/gitlab/queue/dto/QueueStatusResponse.java
```

**PASS 조건:** 3개 파일 모두에서 `public record` 선언이 검출됨
**FAIL 조건:** 하나라도 `class`로 변경되었거나 파일이 삭제된 경우

---

### Step 7: User 엔티티 수동 OAuth2User 생성자 제거

**파일:** `src/main/java/com/clone/gitlab/domain/User.java`

**검사:** `OAuth2User`를 직접 받는 수동 생성자가 제거되었는지 확인합니다.

```bash
grep -n "OAuth2User" src/main/java/com/clone/gitlab/domain/User.java
```

**PASS 조건:** 출력이 없거나 import 문만 존재 (생성자 파라미터로 사용되지 않음)
**FAIL 조건:** `public User(OAuth2User` 또는 `User(.*OAuth2User` 패턴이 생성자에 존재하는 경우

---

### Step 8: User 엔티티 MapStruct 접근자(@Getter) 존재

**파일:** `src/main/java/com/clone/gitlab/domain/User.java`

**검사:** `@Getter` 또는 `@Data` 어노테이션이 존재하는지 확인합니다 (MapStruct가 getter를 통해 필드를 읽기 위해 필요).

```bash
grep -n "@Getter\|@Data" src/main/java/com/clone/gitlab/domain/User.java
```

**PASS 조건:** `@Getter` 또는 `@Data` 어노테이션이 클래스 레벨에 존재
**FAIL 조건:** getter 관련 어노테이션이 없는 경우 (MapStruct가 필드에 접근 불가)

---

### Step 9: QueueEntry 접근자 또는 Record 전환

**파일:** `src/main/java/com/clone/gitlab/queue/domain/QueueEntry.java`

**검사:** `@Getter`, `@Data`, 또는 `record` 선언 중 하나가 존재하는지 확인합니다.

```bash
grep -n "@Getter\|@Data\|^public record " src/main/java/com/clone/gitlab/queue/domain/QueueEntry.java
```

**PASS 조건:** `@Getter`, `@Data`, 또는 `public record` 중 하나가 존재
**FAIL 조건:** 위 패턴이 모두 없어서 MapStruct/코드에서 필드 접근 불가

---

### Step 10: CustomOAuth2UserService Mapper 주입 및 수동 생성자 제거

**파일:** `src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java`

**검사 10a:** Mapper가 주입되어 있는지 확인합니다.

```bash
grep -n "UserMapper\|@Autowired\|@RequiredArgsConstructor" src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java
```

**검사 10b:** `User.builder()` 또는 `new User(` 직접 호출이 없는지 확인합니다.

```bash
grep -n "new User(\|User\.builder()" src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java
```

**PASS 조건:** 10a에서 Mapper 참조가 있고, 10b에서 직접 User 생성자 호출이 없음
**FAIL 조건:** Mapper 주입 없이 직접 `new User(` 또는 `User.builder()` 를 통해 객체를 생성하는 경우

---

### Step 11: RedisQueueService Mapper 주입 및 직접 Record 생성자 제거

**파일:** `src/main/java/com/clone/gitlab/queue/service/RedisQueueService.java`

**검사 11a:** QueueMapper가 주입되어 있는지 확인합니다.

```bash
grep -n "QueueMapper" src/main/java/com/clone/gitlab/queue/service/RedisQueueService.java
```

**검사 11b:** `new QueueEntryInfo(` 또는 `new QueueStatusResponse(` 직접 생성자 호출이 없는지 확인합니다.

```bash
grep -n "new QueueEntryInfo(\|new QueueStatusResponse(" src/main/java/com/clone/gitlab/queue/service/RedisQueueService.java
```

**PASS 조건:** 11a에서 `QueueMapper` 참조가 있고, 11b에서 직접 Record 생성자 호출이 없음
**FAIL 조건:** Mapper 없이 직접 `new QueueEntryInfo(` 또는 `new QueueStatusResponse(` 를 호출하는 경우

---

## Output Format

각 Step 결과를 다음 형식으로 표시합니다:

```markdown
## verify-mapstruct-record 검증 결과

| Step | 검사 항목 | 상태 | 비고 |
|------|----------|------|------|
| 1 | MapStruct 의존성 선언 | PASS / FAIL | |
| 2 | Lombok→MapStruct annotationProcessor 순서 | PASS / FAIL | |
| 3 | UserMapper @Mapper(componentModel="spring") | PASS / FAIL | |
| 4 | QueueMapper @Mapper(componentModel="spring") | PASS / FAIL | |
| 5 | UserInfo DTO Record 정의 | PASS / FAIL | |
| 6 | Queue DTO Record 3개 유지 | PASS / FAIL | |
| 7 | User 엔티티 수동 OAuth2User 생성자 제거 | PASS / FAIL | |
| 8 | User 엔티티 @Getter 존재 | PASS / FAIL | |
| 9 | QueueEntry 접근자 또는 Record 전환 | PASS / FAIL | |
| 10 | CustomOAuth2UserService Mapper 주입 | PASS / FAIL | |
| 11 | RedisQueueService Mapper 주입 | PASS / FAIL | |

**결과: N/11 PASS**
```

---

## 예외사항 (Exceptions)

다음은 **FAIL로 처리하지 않습니다**:

1. **QueueJoinResponse 직접 생성** — `new QueueJoinResponse(uuid, position)` 패턴은 source 도메인 객체 없이 UUID+position을 조합하는 것이므로 Mapper 불필요. Step 11 검사 대상에서 제외.

2. **QueueEntry의 `volatile` 필드 유지** — `volatile QueueStatus status`는 스레드 안전성을 위한 것으로 Java Record의 불변성과 충돌함. `QueueEntry`가 Lombok `@Data` 클래스로 남아 있어도 Step 9는 PASS.

3. **UserMapper의 `default` 메서드** — `OAuth2User`는 MapStruct 자동 매핑 대상이 아니므로 Mapper 인터페이스 내 `default` 메서드로 구현해도 허용. Step 3 검사는 `@Mapper` 선언 여부만 확인.

4. **`@NoArgsConstructor` 유지** — JPA 엔티티는 기본 생성자가 필수. `User.java`에 `@NoArgsConstructor`가 있어도 Step 7 검사에 영향 없음.

5. **`@Builder` 유지** — `User.java`에 `@Builder`가 남아 있어도 `OAuth2User`를 직접 받는 생성자가 없다면 Step 7은 PASS.
