---
name: verify-oauth2-login
description: Google OAuth2 로그인 구현의 정합성을 검증합니다. OAuth2 관련 클래스 추가/수정 후 사용.
---

# Google OAuth2 로그인 검증

## 목적

Google OAuth2 소셜 로그인 구현이 올바르게 구성되어 있는지 검증합니다:

1. **의존성 구성** — build.gradle에 필수 Spring Security / OAuth2 / JPA 의존성 존재 여부
2. **Security 설정** — SecurityConfig가 CustomOAuth2UserService와 OAuth2LoginSuccessHandler를 올바르게 연결하는지
3. **사용자 처리 로직** — CustomOAuth2UserService가 신규 사용자를 DB에 저장하는지
4. **User 도메인** — User 엔티티가 필수 필드(email, name, providerId, createdAt)를 보유하는지
5. **API 엔드포인트** — `/me` 엔드포인트가 인증된 사용자 정보를 반환하는지
6. **환경 설정** — application.properties에 OAuth2 및 H2 설정이 존재하는지

## 실행 시점

- Google OAuth2 관련 클래스를 추가하거나 수정한 후
- Spring Security 설정을 변경한 후
- User 엔티티 또는 UserRepository를 수정한 후
- application.properties에 OAuth2 설정을 추가한 후

## Related Files

| File | Purpose |
|------|---------|
| `build.gradle` | Spring Security, OAuth2, JPA, H2 의존성 선언 |
| `src/main/resources/application.properties` | OAuth2 클라이언트 ID/Secret, H2 DB 설정 |
| `src/main/java/com/clone/gitlab/config/SecurityConfig.java` | Spring Security 필터 체인 및 OAuth2 로그인 설정 |
| `src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java` | OAuth2 사용자 정보 로드 및 DB 저장 |
| `src/main/java/com/clone/gitlab/oauth/OAuth2LoginSuccessHandler.java` | 로그인 성공 후 리다이렉트 처리 |
| `src/main/java/com/clone/gitlab/controller/AuthController.java` | `/me` 엔드포인트 |
| `src/main/java/com/clone/gitlab/domain/User.java` | User JPA 엔티티 |
| `src/main/java/com/clone/gitlab/domain/UserRepository.java` | User JPA 레포지토리 |

## 워크플로우

### Step 1: 의존성 검증

**파일:** `build.gradle`

**검사:** 필수 의존성 4개가 모두 선언되어 있는지 확인합니다.

```bash
grep -n "spring-boot-starter-security\|spring-boot-starter-oauth2-client\|spring-boot-starter-data-jpa\|h2database" build.gradle
```

**PASS 기준:** 아래 4개 항목이 모두 검출되어야 합니다.
- `spring-boot-starter-security`
- `spring-boot-starter-oauth2-client`
- `spring-boot-starter-data-jpa`
- `h2database`

**FAIL:** 하나라도 누락된 경우 → `build.gradle`에 해당 의존성 추가 필요

---

### Step 2: application.properties 설정 검증

**파일:** `src/main/resources/application.properties`

**검사:** OAuth2 및 H2 설정 키가 존재하는지 확인합니다.

```bash
grep -n "oauth2\|h2\|datasource\|jpa" src/main/resources/application.properties
```

**PASS 기준:** 아래 항목이 모두 검출되어야 합니다.
- `spring.security.oauth2.client.registration.google.client-id`
- `spring.security.oauth2.client.registration.google.client-secret`
- `spring.security.oauth2.client.registration.google.scope`
- `spring.datasource.url`
- `spring.jpa.hibernate.ddl-auto`

**FAIL:** 누락된 설정 키가 있는 경우 → `application.properties`에 해당 키 추가 필요

---

### Step 3: SecurityConfig 검증

**파일:** `src/main/java/com/clone/gitlab/config/SecurityConfig.java`

#### Step 3a: CustomOAuth2UserService 연결 확인

```bash
grep -n "customOAuth2UserService\|userService" src/main/java/com/clone/gitlab/config/SecurityConfig.java
```

**PASS 기준:** `userService(customOAuth2UserService)` 패턴이 존재해야 합니다.

#### Step 3b: OAuth2LoginSuccessHandler 연결 확인

```bash
grep -n "oAuth2LoginSuccessHandler\|successHandler" src/main/java/com/clone/gitlab/config/SecurityConfig.java
```

**PASS 기준:** `successHandler(oAuth2LoginSuccessHandler)` 패턴이 존재해야 합니다.

#### Step 3c: oauth2Login 활성화 확인

```bash
grep -n "oauth2Login" src/main/java/com/clone/gitlab/config/SecurityConfig.java
```

**PASS 기준:** `.oauth2Login(` 호출이 존재해야 합니다.

**FAIL:** 위 패턴 중 하나라도 없으면 → SecurityConfig에서 oauth2Login 설정 재확인 필요

---

### Step 4: CustomOAuth2UserService 검증

**파일:** `src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java`

#### Step 4a: DefaultOAuth2UserService 상속 확인

```bash
grep -n "extends DefaultOAuth2UserService" src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java
```

**PASS 기준:** `extends DefaultOAuth2UserService` 가 존재해야 합니다.

#### Step 4b: 신규 사용자 저장 로직 확인

```bash
grep -n "orElseGet\|save\|findByEmail" src/main/java/com/clone/gitlab/oauth/CustomOAuth2UserService.java
```

**PASS 기준:** `findByEmail`, `orElseGet`, `userRepository.save` 패턴이 모두 존재해야 합니다.

**FAIL:** save 로직이 없는 경우 → 신규 사용자가 DB에 저장되지 않음

---

### Step 5: OAuth2LoginSuccessHandler 검증

**파일:** `src/main/java/com/clone/gitlab/oauth/OAuth2LoginSuccessHandler.java`

#### Step 5a: SimpleUrlAuthenticationSuccessHandler 상속 확인

```bash
grep -n "extends SimpleUrlAuthenticationSuccessHandler" src/main/java/com/clone/gitlab/oauth/OAuth2LoginSuccessHandler.java
```

**PASS 기준:** `extends SimpleUrlAuthenticationSuccessHandler` 가 존재해야 합니다.

#### Step 5b: /me 리다이렉트 확인

```bash
grep -n '"/me"' src/main/java/com/clone/gitlab/oauth/OAuth2LoginSuccessHandler.java
```

**PASS 기준:** `"/me"` 리다이렉트 경로가 존재해야 합니다.

**FAIL:** 다른 경로로 리다이렉트하는 경우 → AuthController의 `@GetMapping` 경로와 일치시켜야 함

---

### Step 6: User 엔티티 검증

**파일:** `src/main/java/com/clone/gitlab/domain/User.java`

#### Step 6a: JPA 어노테이션 확인

```bash
grep -n "@Entity\|@Table\|@Id\|@GeneratedValue" src/main/java/com/clone/gitlab/domain/User.java
```

**PASS 기준:** `@Entity`, `@Table`, `@Id`, `@GeneratedValue` 가 모두 존재해야 합니다.

#### Step 6b: 필수 필드 확인

```bash
grep -n "email\|name\|providerId\|createdAt" src/main/java/com/clone/gitlab/domain/User.java
```

**PASS 기준:** `email`, `name`, `providerId`, `createdAt` 필드가 모두 존재해야 합니다.

#### Step 6c: email unique 제약 확인

```bash
grep -n "unique = true" src/main/java/com/clone/gitlab/domain/User.java
```

**PASS 기준:** email 필드에 `unique = true` 가 적용되어 있어야 합니다.

**FAIL:** unique 제약이 없는 경우 → 동일 이메일로 중복 회원 생성 가능

---

### Step 7: UserRepository 검증

**파일:** `src/main/java/com/clone/gitlab/domain/UserRepository.java`

```bash
grep -n "findByEmail\|JpaRepository" src/main/java/com/clone/gitlab/domain/UserRepository.java
```

**PASS 기준:** `JpaRepository` 상속과 `findByEmail(String email)` 메서드가 존재해야 합니다.

**FAIL:** findByEmail이 없는 경우 → CustomOAuth2UserService에서 이메일 조회 불가

---

### Step 8: AuthController 엔드포인트 검증

**파일:** `src/main/java/com/clone/gitlab/controller/AuthController.java`

#### Step 8a: /me 엔드포인트 존재 확인

```bash
grep -n '@GetMapping.*"/me"\|@AuthenticationPrincipal' src/main/java/com/clone/gitlab/controller/AuthController.java
```

**PASS 기준:** `@GetMapping("/me")` 와 `@AuthenticationPrincipal OAuth2User` 가 모두 존재해야 합니다.

#### Step 8b: 반환 필드 확인

```bash
grep -n '"email"\|"name"' src/main/java/com/clone/gitlab/controller/AuthController.java
```

**PASS 기준:** `"email"` 과 `"name"` 이 응답에 포함되어야 합니다.

**FAIL:** `@AuthenticationPrincipal` 없이 직접 SecurityContext를 사용하는 경우 → 어노테이션 방식으로 변경 권장

---

## 출력 형식

```markdown
## Google OAuth2 로그인 검증 결과

| # | 검사 항목 | 상태 | 상세 |
|---|-----------|------|------|
| 1 | 의존성 (build.gradle) | PASS / FAIL | 누락 의존성 목록 |
| 2 | application.properties 설정 | PASS / FAIL | 누락 설정 키 목록 |
| 3 | SecurityConfig OAuth2 연결 | PASS / FAIL | 누락 패턴 |
| 4 | CustomOAuth2UserService 사용자 저장 | PASS / FAIL | 상세 |
| 5 | OAuth2LoginSuccessHandler 리다이렉트 | PASS / FAIL | 리다이렉트 경로 |
| 6 | User 엔티티 필드 및 제약 | PASS / FAIL | 누락 필드/어노테이션 |
| 7 | UserRepository findByEmail | PASS / FAIL | 상세 |
| 8 | AuthController /me 엔드포인트 | PASS / FAIL | 상세 |
```

## 예외사항

다음은 **위반이 아닙니다**:

1. **GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET 값 미설정** — `${GOOGLE_CLIENT_ID}` 형태의 환경변수 참조는 정상. 실제 값은 `.env` 파일 또는 환경변수로 주입.
2. **H2 콘솔 permitAll** — 개발용 H2 콘솔 접근 허용은 의도된 설정이며, 프로덕션 환경에서는 별도 프로파일로 분리 예정.
3. **ddl-auto=create-drop** — H2 인메모리 DB 사용 시 정상. 프로덕션에서는 `validate` 또는 `none` 사용 권장.
4. **OAuth2User를 직접 반환하지 않음** — AuthController에서 `OAuth2User` 전체 대신 필요한 필드만 Map으로 반환하는 것은 보안상 올바른 패턴.
5. **UserRepository에 save 미선언** — `JpaRepository`가 `save`를 기본 제공하므로 별도 선언 불필요.
