# patch_crawling

게임 패치노트 메타데이터를 수집하고 REST API로 제공하는 백엔드 시스템입니다.

---

## 프로젝트 개요

다양한 게임의 공식 사이트에서 패치노트 메타데이터(제목, 날짜, URL)를 크롤링하여 DB에 저장하고, 프론트엔드(Next.js)에 REST API로 제공합니다. 신규 게임 추가 요청과 누락 패치노트 제보도 처리합니다.

---

## 아키텍처

```
┌─────────────────────────────────────────────────────────┐
│                      Frontend (Next.js)                  │
│  패치노트 목록 / 게임 필터 / 게임 추가 요청 / 패치노트 제보  │
└────────────────────────┬────────────────────────────────┘
                         │ REST API (HTTP)
┌────────────────────────▼────────────────────────────────┐
│                Spring Boot API Server (Java 21)          │
│                                                          │
│  Controller → Service → Repository                       │
│  - PatchNote    패치노트 목록 조회 (게임/카테고리/기간 필터) │
│  - Game         게임 목록 조회                            │
│  - GameRequest  게임 추가 요청 접수·상태 관리              │
│  - UrlReport    누락 패치노트 제보 접수·처리               │
└────────┬──────────────────────────────┬─────────────────┘
         │ JPA (Hibernate)              │ JPA
┌────────▼──────────┐         ┌────────▼──────────────────┐
│  MySQL (로컬 Dev) │         │  Supabase PostgreSQL (Prd) │
└───────────────────┘         └────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                Python 크롤러 (scripts/)                   │
│                                                          │
│  crawl.py (CLI)                                          │
│    └─ 게임별 크롤러 (crawlers/*.py)                        │
│         ├─ WEB 방식: HTML 파싱 / 비공개 API 호출           │
│         └─ Steam API 방식: Steam News API                 │
│                                                          │
│  process_game_requests.py  게임 추가 요청 수동 처리         │
│  process_url_reports.py    누락 패치노트 제보 수동 처리      │
└───────────────────────────┬─────────────────────────────┘
                            │ DB upsert + JSON 동기화
                  ┌─────────▼────────┐
                  │  patch/data/*.json│  (프론트 정적 파일)
                  └──────────────────┘
```

### 기술 스택

| 구분 | 기술 |
|------|------|
| API 서버 | Spring Boot 4.0, Java 21 |
| ORM | Spring Data JPA (Hibernate) |
| DTO 매핑 | MapStruct |
| API 문서 | SpringDoc OpenAPI (Swagger UI) |
| 크롤러 | Python 3.11+ |
| DB (로컬) | MySQL 8 (Docker) |
| DB (운영) | Supabase PostgreSQL |
| 배포 | Render (Docker) |
| CI | GitHub Actions (keep-alive ping) |

### 레이어 구조

```
controller/   HTTP 요청 수신 → Service 위임 → DTO 반환 (thin)
service/      비즈니스 로직 (조회·상태 전환·중복 체크)
repository/   Spring Data JPA 인터페이스
domain/       JPA 엔티티 (Game, PatchNote, GameRequest, UrlReport)
dto/          Request / Response record
mapper/       MapStruct 매퍼 (Entity ↔ DTO)
exception/    GlobalExceptionHandler (에러 응답 일원화)
config/       CorsConfig
```

---

## 주요 기능

### REST API 엔드포인트

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/api/patch-notes` | 패치노트 목록 (game·category·from·to·page·size 필터) |
| GET | `/api/games` | 게임 목록 (이름순) |
| POST | `/api/game-requests` | 게임 추가 요청 등록 |
| GET | `/api/game-requests` | 전체 게임 요청 목록 |
| GET | `/api/game-requests/pending` | PENDING 상태 요청 목록 |
| PATCH | `/api/game-requests/{id}/status` | 요청 상태 업데이트 |
| POST | `/api/url-reports` | 누락 패치노트 제보 등록 |
| GET | `/api/url-reports` | 전체 URL 제보 목록 |
| GET | `/api/url-reports/pending` | 미처리 URL 제보 목록 |
| PATCH | `/api/url-reports/{id}/processed` | 제보 처리 완료 마킹 |

### Python 크롤러

17개 게임 지원 — WEB 방식(HTML 파싱·비공개 API)과 Steam News API 방식으로 구분:

- **WEB**: 하스스톤, 오버워치, LOL, 발로란트, WoW, NIKKE, 붉은사막, 메이플 키우기, 로스트아크, 바람의나라, 던전앤파이터, 세븐나이츠 리버스, 리니지 클래식, 마비노기 모바일, 디아블로 II·IV, 아이온2
- **Steam**: 엘든링, Slay the Spire 2, 배틀그라운드, 드래곤퀘스트 VII 리이매진드, 바이오하자드 레퀴엠

---

## 진행 이력

| 단계 | 내용 |
|------|------|
| 초기 설계 | Spring Boot API + Python 크롤러 이중 구조 설계. 크롤링 결과를 JSON 파일로 저장하고, DB와 동기화하는 파이프라인 구성 |
| 크롤러 확장 | 게임별 크롤러를 단계적으로 추가. HTML 파싱·비공개 API·Steam API 등 방식을 크롤러별로 분리하고 `registry.py`로 디스패치 |
| 게임 추가 요청 | 프론트에서 게임 추가 요청을 DB에 저장하고, Claude CLI(`game-selector` 에이전트)가 크롤러 코드를 자동 생성하는 반자동 파이프라인 구축 |
| 누락 제보 처리 | 사용자가 누락된 패치노트 URL을 제보하면 DB에 저장하고, `process_url_reports.py`로 수동 처리 후 `crawl-miss-analyzer` 에이전트가 원인 분석 및 크롤러 자동 수정 |
| Redis 제거 | 초기에 Redis 기반 레이트 리밋을 도입했으나 운영 복잡도 대비 효용이 낮아 전면 제거 |
| 운영 환경 구성 | Supabase PostgreSQL 연결, Render Docker 배포, GitHub Actions keep-alive ping으로 슬립 방지 |
| 안정화 | `GenerationType.SEQUENCE`로 ID 전략 변경(Supabase Pooler 호환), `ddl-auto`를 `validate`로 전환, 서비스 레이어 유닛 테스트 및 JaCoCo 80% 커버리지 적용 |

---

## 로컬 실행

### 사전 요구사항

- Docker Desktop
- Java 21
- Python 3.11+

### 1. MySQL 실행

```bash
docker compose up -d
```

| 항목 | 값 |
|------|----|
| Host | `localhost` |
| Port | `3306` |
| Database | `patch` |
| User / Password | `patch` / `patch` |

```bash
docker exec -it patch-mysql mysql -u patch -ppatch patch
```

### 2. Spring Boot 실행

```bash
./gradlew bootRun
```

### 3. Python 크롤러 실행

```bash
./scripts/crawl.py                         # 전체 게임
./scripts/crawl.py lol valorant            # 특정 게임만
./scripts/crawl.py baram --since 2026-01-01
```

### 4. Docker 종료

```bash
docker compose down        # 데이터 유지
docker compose down -v     # 데이터 포함 삭제
```

---

## 배포

[docs/deploy.md](docs/deploy.md) 참고
