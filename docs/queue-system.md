# 대기열(Queue) 시스템 구현 현황

## 개요

특정 서비스에 사용자가 몰릴 때 FIFO 순서로 하나씩 처리하는 대기열 시스템.
Spring Boot 4.0 + Java 25 기반이며, InMemory / Redis 두 가지 구현을 프로파일로 전환 가능.

---

## 아키텍처

```
[사용자]
  │
  ├─ POST /queue/{serviceKey}/join       → 대기열 등록 (토큰 발급)
  ├─ GET  /queue/{serviceKey}/stream/{token}  → SSE 실시간 순번 수신
  ├─ POST /queue/{serviceKey}/complete/{token} → 처리 완료 선언
  │
[QueueScheduler] ← @Scheduled(1초마다)
  └─ activateNext() → 처리 가능 슬롯이 비면 다음 대기자 ACTIVE 전환

[데모 페이지]
  └─ GET /queue/demo → 브라우저에서 실시간 시각화
```

---

## 파일 구조

```
src/main/java/com/clone/gitlab/queue/
├── config/
│   └── QueueConfig.java            @EnableScheduling + SSE용 ThreadPoolTaskScheduler 빈
├── controller/
│   ├── QueueController.java        REST API (join / status / complete / admin)
│   ├── QueueSseController.java     개인 SSE 스트리밍 (토큰별 순번)
│   └── QueueDemoController.java    데모 페이지 라우팅
├── domain/
│   ├── QueueEntry.java             대기열 항목 도메인 (token, userId, serviceKey, status)
│   └── QueueStatus.java            WAITING / ACTIVE / DONE
├── dto/
│   ├── QueueEntryInfo.java         전체 목록 조회용 DTO
│   ├── QueueJoinResponse.java      등록 응답 (token, position)
│   └── QueueStatusResponse.java    상태 응답 (token, position, status)
├── scheduler/
│   └── QueueScheduler.java         1초마다 activateNext 호출
└── service/
    ├── QueueService.java           공통 인터페이스
    ├── InMemoryQueueService.java   기본 구현 (@Profile("!redis"))
    └── RedisQueueService.java      Redis 구현 (@Profile("redis"))

src/main/resources/
├── application.properties          기본 설정 (InMemory, Redis auto-config 비활성)
├── application-redis.properties    Redis 프로파일 설정
└── templates/
    └── queue-demo.html             실시간 대기열 데모 페이지
```

---

## API 목록

| Method | Path | 인증 | 설명 |
|--------|------|------|------|
| `POST` | `/queue/{serviceKey}/join` | 불필요 | 대기열 등록 → token + position 반환 |
| `GET`  | `/queue/{serviceKey}/status/{token}` | 불필요 | 현재 순번 및 상태 조회 |
| `GET`  | `/queue/{serviceKey}/stream/{token}` | 불필요 | SSE 실시간 순번 (3초 간격) |
| `POST` | `/queue/{serviceKey}/complete/{token}` | 불필요 | 처리 완료 선언 |
| `GET`  | `/queue/{serviceKey}/admin/size` | 불필요 | 대기열 크기 조회 |
| `GET`  | `/queue/{serviceKey}/admin/entries` | 불필요 | 전체 항목 목록 (token + 상태) |
| `GET`  | `/queue/{serviceKey}/admin/stream` | 불필요 | SSE 전체 목록 실시간 스트리밍 (1초) |
| `POST` | `/queue/{serviceKey}/admin/complete-active` | 불필요 | 현재 처리 중인 항목 강제 완료 |
| `GET`  | `/queue/demo` | 불필요 | 데모 페이지 |

---

## 구현 방식 선택

### InMemory (기본)

```
# 별도 설정 없이 실행
./gradlew bootRun
```

- `ConcurrentLinkedDeque`로 FIFO 순서 보장
- 서버 재시작 시 데이터 유실
- 단일 인스턴스 환경에서 사용

### Redis

```
# Redis 서버 실행 후
./gradlew bootRun --args='--spring.profiles.active=redis'
```

- Sorted Set (score = 타임스탬프)으로 순서 보장
- 서버 재시작 후에도 데이터 유지
- 다중 인스턴스 환경 지원

---

## 설정값

| 키 | 기본값 | 설명 |
|----|--------|------|
| `queue.max-active` | `1` | 동시 처리 가능 인원 |
| `queue.active-ttl-seconds` | `300` | 처리 시간 제한 (초) — 초과 시 자동 완료 |
| `spring.data.redis.host` | `localhost` | Redis 호스트 (redis 프로파일) |
| `spring.data.redis.port` | `6379` | Redis 포트 (redis 프로파일) |

---

## 데모 페이지

`http://localhost:8080/queue/demo` 접속

| 버튼 | 동작 |
|------|------|
| **+ 추가** | 랜덤 userId로 `demo` 서비스 대기열에 등록 |
| **▶ 시작** | 2초마다 처리 중인 항목 완료 → 다음 대기자 자동 활성화 |
| **■ 정지** | 자동 처리 중단 |

- 대기 항목(파란색) / 처리 중 항목(초록색) 실시간 표시
- DOM diff 방식으로 렌더링 → 깜빡임 없음
- 하단 로그 패널에서 이벤트 이력 확인

---

## 상태 흐름

```
WAITING → (activateNext) → ACTIVE → (complete) → DONE
                                  ↑
                          TTL 만료 시 자동 전환
```
