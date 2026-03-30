---
name: Anthropic 공식 문서 구조 및 URL 패턴
description: docs.anthropic.com 크롤링을 통해 파악한 문서 구조, URL 패턴, 주요 기능 위치
type: reference
---

# Anthropic 공식 문서 구조 (2026-03-18 기준)

## 실제 접근 URL
- docs.anthropic.com -> 301 redirect -> platform.claude.com/docs/
- 실제 문서 URL 패턴: https://platform.claude.com/docs/en/...

## 주요 섹션 URL

### 시작하기
- 메인: /docs/en/docs/welcome
- 퀵스타트: /docs/en/get-started
- 모델 개요: /docs/en/about-claude/models/overview

### 기능 (Build with Claude)
- 기능 개요: /docs/en/build-with-claude/overview
- Extended Thinking: /docs/en/build-with-claude/extended-thinking
- Adaptive Thinking: /docs/en/build-with-claude/adaptive-thinking
- Files API: /docs/en/build-with-claude/files
- Prompt Caching: /docs/en/build-with-claude/prompt-caching
- Structured Outputs: /docs/en/build-with-claude/structured-outputs
- Citations: /docs/en/build-with-claude/citations
- Compaction: /docs/en/build-with-claude/compaction
- Context Windows: /docs/en/build-with-claude/context-windows

### 에이전트 & 도구
- Computer Use: /docs/en/agents-and-tools/tool-use/computer-use-tool
- Web Search: /docs/en/agents-and-tools/tool-use/web-search-tool
- Web Fetch: /docs/en/agents-and-tools/tool-use/web-fetch-tool
- Code Execution: /docs/en/agents-and-tools/tool-use/code-execution-tool
- Memory Tool: /docs/en/agents-and-tools/tool-use/memory-tool
- MCP Connector: /docs/en/agents-and-tools/mcp-connector
- Agent Skills: /docs/en/agents-and-tools/agent-skills/overview

## 최신 모델 (2026-03-18 기준)
- Claude Opus 4.6 (claude-opus-4-6): 가장 지능적, 코딩/에이전트 최적화, $5/$25 per MTok, 1M 컨텍스트, 128k 출력, 학습 컷오프 2025-08
- Claude Sonnet 4.6 (claude-sonnet-4-6): 속도와 지능의 균형, $3/$15 per MTok, 1M 컨텍스트, 64k 출력, 학습 컷오프 2026-01
- Claude Haiku 4.5 (claude-haiku-4-5-20251001): 가장 빠름, $1/$5 per MTok, 200k 컨텍스트, 64k 출력, 학습 컷오프 2025-07

## 레거시 모델 (여전히 사용 가능)
- Claude Sonnet 4.5 (claude-sonnet-4-5-20250929): $3/$15 per MTok
- Claude Opus 4.5 (claude-opus-4-5-20251101): $5/$25 per MTok
- Claude Opus 4.1 (claude-opus-4-1-20250805): $15/$75 per MTok
- Claude Sonnet 4 (claude-sonnet-4-20250514): $3/$15 per MTok
- Claude Opus 4 (claude-opus-4-20250514): $15/$75 per MTok
- Claude Haiku 3 (claude-3-haiku-20240307): deprecated, 2026-04-19 서비스 종료

## 주요 발견사항
- Extended Thinking: budget_tokens 파라미터로 추론 깊이 제어
- Computer Use: Beta 기능, 스크린샷 + 마우스/키보드 제어
- Files API: Beta 기능, 최대 500MB/파일, 100GB/조직 저장소
- Adaptive Thinking: Opus 4.6 권장 모드 (manual extended thinking deprecated)
- Prefill 제거: Claude 4.6에서 어시스턴트 메시지 prefill 사용 시 400 오류 발생
- 샘플링 파라미터: Claude 4+ 에서 temperature와 top_p 동시 사용 불가
- 크롤링 결과 저장 위치: .claude/docs-crawler/ (파일명 예: claude-models-overview-2026-03-18.md)

## 마이그레이션 가이드 URL
- /docs/en/about-claude/models/migration-guide
