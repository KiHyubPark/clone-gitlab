---
name: verify-docs-pipeline
description: docs-pipeline 에이전트 출력물의 품질을 검증합니다. docs-pipeline 실행 후 또는 .claude/docs-crawler/ 파일 추가 후 사용.
---

# Docs Pipeline 출력 검증

## 목적

`docs-pipeline` 에이전트가 생성한 산출물이 올바른 형식을 갖추고 있는지 검증합니다:

1. **Frontmatter 완전성** — `.md` 파일에 필수 메타데이터(`title`, `crawled_at`, `source`, `topics`) 존재 여부
2. **HTML 유효성** — `.html` 파일이 DOCTYPE, charset, title, body 구조를 갖추는지
3. **파일 쌍 일치** — 각 `.md` 파일에 대응하는 `.html` 파일이 존재하는지
4. **크롤링 페이지 목록** — `.md` 파일 내 `## 크롤링한 페이지 목록` 테이블이 존재하는지
5. **파일명 규칙** — `{주제}-{YYYY-MM-DD}.md` 형식을 따르는지

## 실행 시점

- `docs-pipeline`, `claude-docs-crawler`, `md-to-html-converter` 에이전트 실행 후
- `.claude/docs-crawler/`에 새 파일이 추가된 후
- HTML 변환 결과물의 품질을 감사할 때

## Related Files

| File | Purpose |
|------|---------|
| `.claude/docs-crawler/**/*.md` | 크롤링 결과 마크다운 파일 (사이트/날짜 하위 폴더) |
| `.claude/docs-crawler/**/*.html` | HTML 변환 결과 파일 (사이트/날짜 하위 폴더) |
| `.claude/agents/docs-pipeline.md` | 파이프라인 오케스트레이터 에이전트 정의 |
| `.claude/agents/claude-docs-crawler.md` | 크롤러 에이전트 정의 |
| `.claude/agents/md-to-html-converter.md` | HTML 변환기 에이전트 정의 |

## 워크플로우

### Step 1: 파일 목록 수집

**검사:** `.claude/docs-crawler/`에 `.md`, `.html` 파일이 존재하는지 확인합니다.

```bash
find .claude/docs-crawler -name "*.md" -not -path "*/.DS_Store" 2>/dev/null
find .claude/docs-crawler -name "*.html" 2>/dev/null
```

**PASS 기준:** 각각 1개 이상의 파일이 존재해야 합니다.

**FAIL:** 파일이 없는 경우 → `docs-pipeline` 에이전트를 먼저 실행해야 합니다.

---

### Step 2: 디렉토리 구조 규칙 검증

**검사:** 파일이 `.claude/docs-crawler/{site-domain}/{YYYY-MM-DD}/` 구조를 따르는지 확인합니다.

```bash
find .claude/docs-crawler -name "*.md" -o -name "*.html" | \
  grep -vE "docs-crawler/[^/]+/[0-9]{4}-[0-9]{2}-[0-9]{2}/[^/]+\.(md|html)$"
```

**PASS 기준:** 출력이 비어 있어야 합니다 (모든 파일이 올바른 경로 구조를 따름).

**FAIL:** 규칙 위반 파일이 있는 경우 → `{site-domain}/{YYYY-MM-DD}/` 하위로 이동 필요

---

### Step 3: .md Frontmatter 검증

`.md` 파일 각각에 대해 필수 frontmatter 키를 검사합니다.

#### Step 3a: title 키 존재 확인

```bash
find .claude/docs-crawler -name "*.md" | xargs grep -rL "^title:" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다 (모든 파일에 `title:` 존재).

#### Step 3b: crawled_at 키 존재 확인

```bash
find .claude/docs-crawler -name "*.md" | xargs grep -rL "^crawled_at:" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다.

#### Step 3c: source 키 존재 확인

```bash
find .claude/docs-crawler -name "*.md" | xargs grep -rL "^source:" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다.

**FAIL:** 누락된 파일이 있는 경우 → 해당 `.md` 파일의 YAML frontmatter 블록(`---`)에 누락된 키 추가

---

### Step 4: 크롤링 페이지 목록 테이블 검증

```bash
find .claude/docs-crawler -name "*.md" | xargs grep -rL "## 크롤링한 페이지 목록" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다 (모든 파일에 테이블 섹션 존재).

**FAIL:** 누락된 경우 → 크롤러 에이전트 정의(`claude-docs-crawler.md`)의 저장 규칙 위반

---

### Step 5: .md ↔ .html 쌍 일치 검증

각 `.md` 파일에 대응하는 `.html` 파일이 존재하는지 확인합니다.

```bash
find .claude/docs-crawler -name "*.md" | while read f; do
  base="${f%.md}"
  [ ! -f "${base}.html" ] && echo "MISSING HTML: ${base}.html"
done
```

**PASS 기준:** 출력이 비어 있어야 합니다 (모든 `.md`에 대응하는 `.html` 존재).

**FAIL:** 누락된 `.html`이 있는 경우 → `md-to-html-converter` 에이전트를 해당 `.md` 파일에 재실행

---

### Step 6: HTML 구조 유효성 검증

각 `.html` 파일에 대해 필수 HTML 구조 요소를 검사합니다.

#### Step 6a: DOCTYPE 선언 확인

```bash
find .claude/docs-crawler -name "*.html" | xargs grep -rL "<!DOCTYPE html>" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다.

#### Step 6b: charset=UTF-8 선언 확인

```bash
find .claude/docs-crawler -name "*.html" | xargs grep -rL "charset=UTF-8" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다.

#### Step 6c: title 태그 존재 확인

```bash
find .claude/docs-crawler -name "*.html" | xargs grep -rL "<title>" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다.

#### Step 6d: 인라인 스크립트 없음 확인 (보안)

```bash
find .claude/docs-crawler -name "*.html" | xargs grep -rl "<script" 2>/dev/null
```

**PASS 기준:** 출력이 비어 있어야 합니다 (크롤링된 콘텐츠의 스크립트 주입 방지).

**FAIL:** `<script>` 태그가 있는 경우 → `md-to-html-converter` 에이전트의 보안 정책 위반, 해당 태그 제거 필요

---

## 출력 형식

```markdown
## Docs Pipeline 검증 결과

| # | 검사 항목 | 상태 | 상세 |
|---|-----------|------|------|
| 1 | 파일 존재 여부 | PASS / FAIL | MD: N개, HTML: N개 |
| 2 | 파일명 규칙 | PASS / FAIL | 위반 파일 목록 |
| 3 | MD Frontmatter (title/crawled_at/source) | PASS / FAIL | 누락 파일 목록 |
| 4 | 크롤링 페이지 목록 테이블 | PASS / FAIL | 누락 파일 목록 |
| 5 | MD ↔ HTML 쌍 일치 | PASS / FAIL | 누락 HTML 목록 |
| 6 | HTML 구조 유효성 | PASS / FAIL | 누락/오류 항목 |
```

## 예외사항

다음은 **위반이 아닙니다**:

1. **`index.html` 파일** — `docs-index` 스킬이 생성하는 목차 파일은 `{주제}-{날짜}` 패턴을 따르지 않아도 됩니다.
2. **임시 `.md` 파일** — `crawl-result-{날짜}.md` 형식의 범용 파일도 유효한 파일명입니다.
3. **topics 키 누락** — `topics:` frontmatter 키는 선택 사항이며, 누락되어도 FAIL이 아닙니다.
4. **HTML 내 인라인 CSS** — `md-to-html-converter`가 기본 스타일링을 위해 주입하는 `<style>` 태그는 허용됩니다.
5. **HTML 파일만 존재** — `.md` 없이 `.html`만 있는 경우 (직접 변환한 경우)는 경고로 처리합니다.