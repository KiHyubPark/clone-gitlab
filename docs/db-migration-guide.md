# JSON → MySQL DB 마이그레이션 가이드

## 진행 상태

| 단계 | 상태 | 설명 |
|------|------|------|
| DB 연결 설정 | 완료 | `scripts/db.py` + `.env` + `requirements.txt` |
| SQLAlchemy 모델 | 완료 | `scripts/models.py` — `games`, `patch_notes` 테이블 |
| DTO | 완료 | `scripts/dto.py` — `PatchNoteEntry` dataclass |
| Mapper | 완료 | `scripts/mapper.py` — DTO ↔ Entity 변환 |
| Repository | 완료 | `scripts/repository.py` — DB CRUD |
| Service | 완료 | `scripts/service.py` — 중복 제거 + slug 처리 |
| crawl.py 리팩터링 | 완료 | service/repository 호출로 전환 |
| 마이그레이션 스크립트 | 완료 | `scripts/migrate_json_to_db.py` |
| 의존성 설치 | 완료 | `.venv` + `pip install -r requirements.txt` |
| Spring Boot API | 완료 | `GET /api/patch-notes`, `GET /api/games` |
| 프론트엔드 API 전환 | 완료 | Next.js → Spring Boot API 호출 |
| 초기 데이터 적재 | 완료 | 1,230개 항목 DB 적재 완료 |

## 아키텍처

```
크롤러 (Python)
  └── 데이터 수집 → MySQL 저장 + JSON 내보내기 (백업용)

Spring Boot API
  └── GET /api/patch-notes  — 필터 + 페이지네이션
  └── GET /api/games        — 게임 목록

Next.js 프론트엔드
  └── Spring Boot API 호출 → 렌더링
```

## 신규/변경 파일

```
patch_crawling/
├── .env                      DB 접속 정보 (charset=utf8mb4 필수)
├── requirements.txt          Python 의존성
├── docs/
│   └── db-migration-guide.md 이 문서
├── scripts/
│   ├── db.py                 SQLAlchemy engine/session
│   ├── models.py             Game, PatchNote 모델
│   ├── dto.py                PatchNoteEntry dataclass
│   ├── mapper.py             DTO ↔ Entity 변환
│   ├── repository.py         DB CRUD (INSERT IGNORE)
│   ├── service.py            비즈니스 로직 (중복 제거, slug 처리)
│   ├── migrate_json_to_db.py 초기 적재 스크립트
│   └── crawl.py              저장 로직을 service/repository로 위임
└── src/main/java/.../
    ├── domain/Game.java
    ├── domain/PatchNote.java
    ├── repository/GameRepository.java
    ├── repository/PatchNoteRepository.java
    ├── service/PatchNoteService.java
    ├── controller/PatchNoteController.java
    ├── dto/PatchNoteResponse.java
    ├── dto/PageResponse.java
    └── config/CorsConfig.java
```

## DB 테이블

### games

| 컬럼 | 타입 | 설명 |
|------|------|------|
| slug | VARCHAR(100) PK | 게임 식별자 |
| name | VARCHAR(200) | 표시 이름 |
| image | VARCHAR(300) | 로고 경로 |
| category | ENUM('pc','mobile') | 카테고리 |
| created_at | TIMESTAMP | 생성일 |

### patch_notes

| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | BIGINT PK | 자동 증가 |
| game_slug | VARCHAR(100) FK | games.slug 참조 |
| title | VARCHAR(500) | 패치노트 제목 |
| published_at | DATE | 게시일 |
| source | VARCHAR(1000) | 원본 URL |
| slug | VARCHAR(300) | URL slug |
| created_at | TIMESTAMP | 생성일 |

**인덱스:**
- `uq_game_source (game_slug, source)` — UNIQUE, 중복 방지
- `idx_game_date (game_slug, published_at)` — 게임 + 기간 필터
- `idx_date (published_at)` — 전체 게임 최신순 조회

## API

### GET /api/patch-notes

| 파라미터 | 타입 | 설명 |
|----------|------|------|
| game | string | 게임 slug (예: `lol`) |
| category | string | `pc` 또는 `mobile` |
| from | date | 시작일 (YYYY-MM-DD) |
| to | date | 종료일 (YYYY-MM-DD) |
| page | int | 페이지 번호 (기본값 0) |
| size | int | 페이지 크기 (기본값 30) |

응답:
```json
{
  "content": [...],
  "page": 0,
  "size": 30,
  "totalElements": 1230,
  "totalPages": 41,
  "hasNext": true
}
```

### GET /api/games

전체 게임 목록 반환 (이름순 정렬).

## 로컬 실행

```bash
# Python 크롤러
source .venv/bin/activate
python scripts/crawl.py

# Spring Boot API
./gradlew bootRun
```

## 주의사항

- **DB 연결 charset**: `.env`의 `DATABASE_URL`에 `charset=utf8mb4` 필수 (한글 깨짐 방지)
- **JSON 내보내기 유지**: 크롤링 시 DB 저장 + JSON 파일 생성 병행 (백업용)
- **games 테이블 신규 게임 추가**: `migrate_json_to_db.py`의 `GAME_META`에 추가 후 재실행
