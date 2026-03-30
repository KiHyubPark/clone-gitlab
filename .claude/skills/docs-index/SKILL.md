---
name: docs-index
description: .claude/docs-crawler/ 디렉토리에 누적된 크롤링 결과물을 주제/날짜별로 정리한 index.html을 생성합니다. 크롤링 파일이 쌓였을 때 사용.
argument-hint: "[선택사항: 출력 경로 (기본값: .claude/docs-crawler/index.html)]"
---

# Docs Index 생성

## 목적

`.claude/docs-crawler/` 디렉토리에 누적된 `.html` 파일들을 탐색하여
주제별·날짜별로 정리된 목차 페이지(`index.html`)를 생성합니다.

## 실행 시점

- `docs-pipeline` 실행 후 결과 파일이 2개 이상 쌓였을 때
- 크롤링 결과물을 브라우저에서 편하게 탐색하고 싶을 때
- 기존 `index.html`을 새 파일로 갱신하고 싶을 때

## Related Files

| File | Purpose |
|------|---------|
| `.claude/docs-crawler/*.html` | 인덱싱 대상 HTML 파일들 |
| `.claude/docs-crawler/*.md` | 메타데이터(frontmatter) 추출 원본 |
| `.claude/docs-crawler/index.html` | 이 스킬이 생성/갱신하는 목차 파일 |

## 워크플로우

### Step 1: 파일 목록 수집

`.claude/docs-crawler/`의 모든 `.html` 파일을 수집합니다. `index.html`은 제외합니다.

```bash
ls .claude/docs-crawler/*.html 2>/dev/null | grep -v "index.html"
```

파일이 없는 경우 → 사용자에게 알리고 종료합니다.

---

### Step 2: 파일 메타데이터 파싱

각 `.html` 파일에 대해 다음을 추출합니다:

- **주제(topic)**: 파일명에서 날짜 부분을 제거 (`{주제}-{YYYY-MM-DD}.html` → `{주제}`)
- **날짜(date)**: 파일명 끝의 `YYYY-MM-DD` 패턴
- **제목(title)**: 대응하는 `.md` 파일의 frontmatter `title:` 값 (없으면 주제명 사용)

---

### Step 3: 그룹핑

주제별로 파일을 그룹화하고, 각 그룹 내에서 날짜 내림차순으로 정렬합니다.

---

### Step 4: index.html 생성

아래 구조로 `.claude/docs-crawler/index.html`을 생성합니다:

```html
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Docs Crawler Index</title>
  <style>
    body { font-family: sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; line-height: 1.6; color: #333; }
    h1 { border-bottom: 2px solid #eee; padding-bottom: 8px; }
    h2 { color: #555; margin-top: 2em; }
    ul { padding-left: 1.5em; }
    li { margin: 4px 0; }
    a { color: #0066cc; text-decoration: none; }
    a:hover { text-decoration: underline; }
    .date { color: #888; font-size: 0.85em; margin-left: 8px; }
    .meta { font-size: 0.85em; color: #aaa; }
  </style>
</head>
<body>
  <h1>Docs Crawler Index</h1>
  <p class="meta">생성일: {생성일시} | 총 {N}개 파일</p>

  <!-- 주제별 섹션 반복 -->
  <h2>{주제명}</h2>
  <ul>
    <li>
      <a href="{파일명}.html">{제목}</a>
      <span class="date">{날짜}</span>
    </li>
    <!-- 같은 주제 내 날짜 내림차순 -->
  </ul>
</body>
</html>
```

---

### Step 5: 완료 보고

```markdown
## Docs Index 생성 완료

- 출력 파일: `.claude/docs-crawler/index.html`
- 인덱싱된 파일 수: N개
- 주제 수: M개
  - {주제1}: N개 (최신: YYYY-MM-DD)
  - {주제2}: N개 (최신: YYYY-MM-DD)

브라우저에서 열기: `.claude/docs-crawler/index.html`
```

## 예외사항

다음은 **문제가 아닙니다**:

1. **`.md`가 없는 `.html`** — frontmatter 대신 파일명으로 주제/날짜를 추출합니다.
2. **날짜 패턴이 없는 파일** — 주제를 "기타(others)" 그룹에 분류합니다.
3. **기존 `index.html` 덮어쓰기** — 매 실행마다 전체 재생성이 정상 동작입니다.
4. **파일이 1개뿐인 경우** — 인덱스를 생성하되, 단일 항목임을 안내합니다.