# patch_crawling

게임 패치노트 메타데이터 크롤러 + Spring Boot API 서버

## 환경 요구사항

- Docker Desktop
- Java 25
- Python 3.11+

---

## MySQL 실행 (Docker)

### 처음 시작

```bash
docker compose up -d
```

컨테이너가 뜨는 데 10~20초 정도 걸립니다.

### 상태 확인

```bash
docker compose ps
```

`STATUS`가 `healthy`면 준비 완료입니다.

### 중지 / 재시작

```bash
docker compose down        # 중지 (데이터 유지)
docker compose down -v     # 중지 + 데이터 삭제
docker compose restart     # 재시작
```

### 접속 정보

| 항목 | 값 |
|------|----|
| Host | `localhost` |
| Port | `3306` |
| Database | `patch` |
| User | `patch` |
| Password | `patch` |
| Root Password | `root` |

### MySQL 직접 접속

```bash
docker exec -it patch-mysql mysql -u patch -ppatch patch
```

---

## Spring Boot 실행

MySQL이 `healthy` 상태인 걸 확인한 후 실행합니다.

```bash
./gradlew bootRun
```

---

## Python 크롤러 실행

```bash
python scripts/crawl.py                         # 전체 게임
python scripts/crawl.py lol valorant           # 특정 게임만
python scripts/crawl.py baram --since 2026-01-01
```
