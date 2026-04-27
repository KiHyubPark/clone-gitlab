# 등록 보류 게임 목록

game-selector 에이전트가 조사했으나 크롤링이 불가하여 등록을 보류한 게임 목록입니다.
동일 게임 재조사 시 이 문서를 먼저 확인하여 불필요한 중복 조사를 방지합니다.

## 보류 게임

### 몬스터 길들이기

| 항목 | 내용 |
|------|------|
| game-slug | `monster-taming` |
| 카테고리 | mobile |
| 개발사 | Netmarble Monster (前 Seed9 Games) |
| 공식 사이트 | https://cafe.naver.com/monstertaming |
| 조사일 | 2026-04-27 |
| 보류 사유 | **공식 웹사이트 부재 + 현역 서비스 미확인** |

**상세 사유:**
- 2013년 출시된 모바일 게임 (10년 이상 경과)
- 공식 웹사이트 없음 — Netmarble 모바일 포털(netmarble.net/mobile)에서 게임 목록에 미포함
- 공식 카페(cafe.naver.com/monstertaming)만 존재하며 로그인 필요
- Netmarble에서 현재 능동적으로 업데이트/지원하는 게임으로 보이지 않음
- 공식 패치노트 목록 페이지 없음

**해제 조건:**
- 공식 웹사이트(netmarble.net 도메인)에 독립적인 게임 페이지 및 패치노트 목록이 생기면 등록 가능
- 또는 Steam/앱스토어 공식 뉴스 피드 발견 시

---

### 쿠키런 킹덤 (Cookie Run: Kingdom)

| 항목 | 내용 |
|------|------|
| game-slug | `cookie-run-kingdom` |
| 카테고리 | mobile |
| 개발사 | Devsisters |
| 공식 사이트 | https://www.cookierun-kingdom.com/ko/ |
| 조사일 | 2026-04-07 |
| 보류 사유 | **패치노트 전용 웹 페이지 없음** |

**상세 사유:**
- 공식 웹사이트에 패치노트 목록 페이지가 존재하지 않음
- 패치노트 실제 게시처: 네이버 공식 카페 (`cafe.naver.com/crkingdom`) — 로그인 필요, 크롤링 불가
- Zendesk 고객센터 (`cs-cookierunkingdom.devsisters.com/hc/ko`) — article 접근 403

**해제 조건:**
- 공식 사이트에 패치노트 목록 페이지가 생기면 등록 가능
- 또는 로그인 없이 접근 가능한 공식 패치노트 API/RSS 발견 시

---

## 보류 게임 추가 양식

새 게임이 보류될 경우 아래 양식을 복사하여 위 목록에 추가합니다.

```markdown
### {게임명} ({영문명})

| 항목 | 내용 |
|------|------|
| game-slug | `{game-slug}` |
| 카테고리 | pc / mobile |
| 개발사 | {개발사} |
| 공식 사이트 | {URL} |
| 조사일 | {YYYY-MM-DD} |
| 보류 사유 | **{한 줄 요약}** |

**상세 사유:**
- {조사 과정에서 확인한 사실}
- {크롤링 불가 원인}

**해제 조건:**
- {이런 상황이 되면 다시 시도 가능}
```
