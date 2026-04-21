# 배포 가이드 — Supabase + Render + Vercel

## 서비스 구성

| 역할 | 서비스 | URL |
|------|--------|-----|
| DB | Supabase (PostgreSQL) | Supabase 대시보드에서 확인 |
| 백엔드 (Spring Boot) | Render | https://patch-crawling.onrender.com |
| 프론트엔드 (Next.js) | Vercel | Vercel 대시보드에서 확인 |

**배포 순서**: Supabase → Render → Vercel
(뒤 서비스가 앞 서비스의 URL·정보를 필요로 함)

---

## 아키텍처

```
사용자 브라우저
      │
      ▼
┌─────────────────────┐
│  Vercel (Next.js)   │  ← main 브랜치 push 시 자동 배포
│  프론트엔드            │    슬립 없음, 항상 켜져 있음
└─────────────────────┘
      │ HTTP API 호출
      │ NEXT_PUBLIC_API_URL
      ▼
┌─────────────────────┐
│  Render (Spring     │  ← main 브랜치 push 시 자동 배포
│  Boot)              │    무료 플랜: 15분 비활성 시 슬립
│  백엔드 REST API     │    (첫 요청 30~60초 지연)
└─────────────────────┘
      │ JDBC
      ▼
┌─────────────────────┐
│  Supabase           │  ← 항상 켜져 있음
│  (PostgreSQL)       │
└─────────────────────┘

로컬 크롤러 (Python)
      │ SQLAlchemy
      └──────────────────▶ Supabase (직접 연결 가능)
```

### 데이터 흐름

1. **크롤링**: 로컬 Python 스크립트 → Supabase DB에 패치노트 저장
2. **API**: 브라우저 → Vercel(Next.js) → Render(Spring Boot) → Supabase 조회 → JSON 응답
3. **자동 배포**: GitHub main 브랜치 push → Render/Vercel 각각 자동 재배포

### 자동 배포 동작

| 서비스 | 트리거 | 소요 시간 |
|--------|--------|---------|
| Render | `patch_crawling` main push | 약 3~5분 |
| Vercel | `patch` main push | 약 1~2분 |

---

## STEP 1 — Supabase DB 설정

### 1-1. [웹] 프로젝트 생성

1. [supabase.com](https://supabase.com) 로그인 → **New project**
2. Organization 선택 → 이름 입력 (예: `patch-db`)
3. **Database Password** 입력 후 안전하게 보관
4. Region: `Northeast Asia (Seoul)` 선택
5. **Create new project** 클릭 → 프로비저닝 대기 (약 1~2분)

### 1-2. [웹] 연결 정보 수집

대시보드 상단 **Connect** 버튼 클릭 → **App Frameworks** 탭 이동

**연결 방식 선택 기준**

| 방식 | 포트 | 사용 시점 |
|------|------|-----------|
| Direct Connection | 5432 | IPv6 지원 환경 |
| Session Mode (Pooler) | 5432 | IPv4 환경 (Render 등) |
| Transaction Mode (Pooler) | 6543 | 서버리스 — JPA 비권장 |

> Render는 IPv4 환경이므로 **Session Mode (Pooler)** 권장

Session Mode JDBC URL 형식:
```
jdbc:postgresql://aws-0-<region>.pooler.supabase.com:5432/postgres
```

추가로 필요한 값:
- **User**: `postgres.xxxxxxxxx` (Pooler 사용 시 프로젝트 ref 포함)
- **Password**: 1-1에서 입력한 DB 비밀번호

> **메모해둘 값 3가지**
> ```
> DATABASE_URL=jdbc:postgresql://aws-0-<region>.pooler.supabase.com:5432/postgres
> DATABASE_USERNAME=postgres.xxxxxxxxx
> DATABASE_PASSWORD=<위에서 설정한 비밀번호>
> ```

### 1-3. [웹] 테이블 자동 생성 확인

첫 배포 시 Hibernate `ddl-auto: update` 설정이 테이블을 자동으로 생성합니다.  
별도 DDL 실행 **불필요**. 백엔드 첫 기동 후 Supabase **Table Editor**에서 생성 여부 확인.

---

## STEP 2 — 백엔드 (Spring Boot) Render 배포

### 2-1. [소스] application-prd.yml 보완

`src/main/resources/application-prd.yml`에 아래 두 항목을 추가합니다  
(datasource / dialect 설정은 이미 있음):

```yaml
spring:
  jpa:
    hibernate:
      ddl-auto: update        # 초기 배포 후 validate로 변경 권장

server:
  port: ${PORT:8080}          # Render가 PORT 환경변수를 주입함
```

추가 후 최종 파일:

```yaml
spring:
  datasource:
    url: ${DATABASE_URL}
    username: ${DATABASE_USERNAME}
    password: ${DATABASE_PASSWORD}
    driver-class-name: org.postgresql.Driver
  jpa:
    hibernate:
      ddl-auto: update
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect

server:
  port: ${PORT:8080}
```

### 2-2. [소스] 변경사항 커밋 & 푸시

```bash
cd /Users/parker/workspace/clone/patch_crawling
git add build.gradle src/main/resources/application-prd.yml
git commit -m "chore: Render 배포를 위한 prd 설정 추가"
git push origin main
```

### 2-3. [웹] Render 서비스 생성

1. [render.com](https://render.com) 로그인 → **New → Web Service**
2. **GitHub 연결** → `patch_crawling` 리포지토리 선택
3. 설정:

| 항목 | 값 |
|------|----|
| Name | `patch-crawling-api` |
| Region | Singapore (Seoul 없음, 가장 가까운 아시아) |
| Branch | `main` |
| Runtime | **Java** |
| Build Command | `./gradlew bootJar -x test` |
| Start Command | `java -jar build/libs/patch_crawling-0.0.1-SNAPSHOT.jar` |
| Instance Type | Free |

4. **Advanced** 펼치기 → **Add Environment Variable**:

| Key | Value |
|-----|-------|
| `DATABASE_URL` | STEP 1-2에서 복사한 JDBC URL |
| `DATABASE_USERNAME` | `postgres.xxxxxxxxx` (STEP 1-2의 Pooler User) |
| `DATABASE_PASSWORD` | Supabase DB 비밀번호 |
| `SPRING_PROFILES_ACTIVE` | `prd` |

5. **Create Web Service** 클릭

### 2-4. [웹] 배포 확인

- Render 대시보드 → 로그 탭에서 `Started PatchCrawlingApplication` 확인
- `https://patch-crawling.onrender.com/api/games` 브라우저 접속 → JSON 응답 확인

> **메모해둘 값**
> ```
> RENDER_URL=https://patch-crawling.onrender.com
> ```

---

## STEP 3 — 프론트엔드 (Next.js) Vercel 배포

### 3-1. [소스] 환경변수 파일 확인

`patch/src/lib/patch-notes.ts`에 이미 아래 코드가 있어 별도 소스 수정 불필요:

```ts
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8080";
```

### 3-2. [소스] 변경사항 없으면 푸시 생략

이미 최신 코드가 푸시되어 있으면 이 단계는 건너뜁니다.

### 3-3. [웹] Vercel 프로젝트 생성

1. [vercel.com](https://vercel.com) 로그인 → **Add New → Project**
2. **Import Git Repository** → `patch` 리포지토리 선택
3. Framework: **Next.js** (자동 감지)
4. Root Directory: `/` (기본값 유지)
5. **Environment Variables** 섹션에서 추가:

| Key | Value |
|-----|-------|
| `NEXT_PUBLIC_API_URL` | `https://patch-crawling.onrender.com` |

6. **Deploy** 클릭

### 3-4. [웹] 배포 확인

- Vercel 대시보드에서 도메인 확인 (예: `patch-xxxxxx.vercel.app`)
- 해당 URL 접속 → 게임 목록 및 패치노트 정상 표시 확인

---

## STEP 4 — 배포 후 체크리스트

### [웹] Render 확인

- [ ] 로그에 DB 연결 오류 없음
- [ ] `/api/games` 응답 정상
- [ ] `/api/patch-notes` 응답 정상

### [웹] Supabase 확인

- [ ] Table Editor에서 `games`, `patch_notes`, `game_requests`, `url_reports` 테이블 생성됨

### [웹] Vercel 확인

- [ ] 패치노트 목록 카드 정상 표시
- [ ] 게임 사이드바 정상 표시
- [ ] 게임 추가 요청 모달 정상 작동

### [소스] application-prd.yml ddl-auto 변경 (초기 배포 완료 후)

테이블 생성이 확인되면 안전을 위해 변경:

```yaml
# application-prd.yml
spring:
  jpa:
    hibernate:
      ddl-auto: validate    # update → validate 로 변경
```

변경 후 커밋 → Render 자동 재배포됨.

---

## 참고: 환경변수 요약

| 위치 | Key | 출처 |
|------|-----|------|
| Render | `DATABASE_URL` | Supabase JDBC URI |
| Render | `DATABASE_USERNAME` | `postgres.xxxxxxxxx` (Supabase Pooler User) |
| Render | `DATABASE_PASSWORD` | Supabase DB 비밀번호 |
| Render | `SPRING_PROFILES_ACTIVE` | `prd` |
| Vercel | `NEXT_PUBLIC_API_URL` | `https://patch-crawling.onrender.com` |

## 참고: 로컬 크롤러 → Supabase 직접 연결

`scripts/core/db.py`의 DB URL을 Supabase로 바꾸면 로컬에서 크롤링한 데이터를 직접 프로덕션 DB에 넣을 수 있습니다. `.env` 파일로 분리하여 사용 권장.
