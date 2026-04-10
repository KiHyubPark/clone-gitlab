# 게임 추가 소요 시간 로그

game-selector 에이전트 실행 시 자동으로 기록됩니다.
크롤러 작성 / 초기 데이터 수집 시간은 완료 후 직접 기입합니다.

---

## 마비노기 모바일 (2026-04-09)

| 단계 | 소요 시간 |
|------|-----------|
| game-selector (사이트 탐색 + 등록) | 2분 28초 |
| 크롤러 작성 | 0분 47초 |

비고: -

## 스톤에이지 키우기 (2026-04-09)

| 단계 | 소요 시간 |
|------|-----------|
| game-selector (사이트 탐색 + 등록) | 3분 30초 |
| 크롤러 작성 | 31분 41초 |

비고: 넷마블 Forum REST API (menuSeq=6, game=stonkey). 세븐나이츠 리버스와 동일 도메인/패턴.

## 디아블로 II: 레저렉션 (2026-04-09)

| 단계 | 소요 시간 |
|------|-----------|
| game-selector (사이트 탐색 + 등록) | 0분 43초 |
| 크롤러 작성 | 31분 41초 |

비고: news.blizzard.com SPA 방식. API: /ko-kr/api/news/diablo2?taggedWith=patch-notes, cxpProductId=blt54fbd3787a705054 필터링 필요

## 디아블로 IV (2026-04-10)

| 단계 | 소요 시간 |
|------|-----------|
| game-selector (사이트 탐색 + 등록) | 3분 3초 |
| 크롤러 작성 | 2분 26초 |

비고: news.blizzard.com API 방식 (D2R과 동일 패턴), taggedWith=patch-notes 필터

## 디아블로 IV (2026-04-10)

| 단계 | 소요 시간 |
|------|-----------|
| game-selector (사이트 탐색 + 등록) | 이전 세션 완료 |
| 크롤러 작성 | 2분 26초 |

비고: site-registry 등록은 이전 세션(2026-04-10)에 완료됨. news.blizzard.com/ko-kr/api/news/diablo4 API 사용, D4 cxpProductId 2종 필터링.

## 아이온2 (2026-04-10)

| 단계 | 소요 시간 |
|------|-----------|
| game-selector (사이트 탐색 + 등록) | 1분 5초 |
| 크롤러 작성 | 2분 16초 |

비고: -

## 아이온2 (2026-04-10)

| 단계 | 소요 시간 |
|------|-----------|
| game-selector (사이트 탐색 + 등록) | 이미 등록됨 (site-registry 확인) |
| 크롤러 작성 | 2분 16초 |

비고: site-registry에 이미 등록되어 있었음. api-community.plaync.com/aion2 API 사용. UTC→KST 변환 적용.
