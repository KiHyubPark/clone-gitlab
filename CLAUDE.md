## Skills

커스텀 검증 및 유지보수 스킬은 `.claude/skills/`에 정의되어 있습니다.

| Skill | Purpose |
|-------|---------|
| `verify-implementation` | 프로젝트의 모든 verify 스킬을 순차 실행하여 통합 검증 보고서를 생성합니다 |
| `manage-skills` | 세션 변경사항을 분석하고, 검증 스킬을 생성/업데이트하며, CLAUDE.md를 관리합니다 |
| `verify-oauth2-login` | Google OAuth2 로그인 구현의 정합성을 검증합니다 |
| `verify-mapstruct-record` | MapStruct Mapper와 Java Record 기반 데이터 처리 구현을 검증합니다 |
| `verify-docs-pipeline` | docs-pipeline 에이전트 출력물의 품질을 검증합니다 |
| `docs-index` | 크롤링 결과물을 주제/날짜별로 정리한 index.html을 생성합니다 |
| `docs-diff` | 동일 주제의 크롤링 결과물을 날짜별로 비교하여 변경사항을 요약합니다 |
