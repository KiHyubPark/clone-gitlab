# Everything Claude Code (ECC) 설치 가이드

[Everything Claude Code](https://github.com/affaan-m/everything-claude-code)는 Claude Code에 agents, skills, hooks, commands를 일괄 추가해주는 플러그인입니다.

## 설치 방법

### 1단계: 플러그인 설치 (Claude Code 터미널에서)

```
/plugin marketplace add affaan-m/everything-claude-code
/plugin install ecc@ecc
/reload-plugins
```

> agents, skills, hooks, commands가 자동으로 설치됩니다.

### 2단계: Rules 복사 (시스템 터미널에서)

```bash
# 적당한 위치에 클론
git clone https://github.com/affaan-m/everything-claude-code.git

# 글로벌로 rules 복사
cp -r everything-claude-code/rules/* ~/.claude/rules/

# 확인
ls ~/.claude/rules/
```

## 설치 후 상태

| 항목 | 위치 | 설치 방법 |
|------|------|-----------|
| agents | `~/.claude/plugins/cache/ecc/` | 플러그인 자동 |
| skills | `~/.claude/plugins/cache/ecc/` | 플러그인 자동 |
| hooks | `~/.claude/plugins/cache/ecc/hooks/hooks.json` | 플러그인 자동 |
| commands | `~/.claude/plugins/cache/ecc/` | 플러그인 자동 |
| rules | `~/.claude/rules/` | 수동 복사 필요 |

## 설치 확인

Claude Code 터미널에서 확인:

```
/reload-plugins
```

출력 예시:
```
Reloaded: 4 plugins · 82 skills · 96 agents · 32 hooks · 7 plugin MCP servers
```

agents · skills · hooks 숫자가 표시되면 정상 설치된 것입니다.

## 플러그인 관리

```
# 비활성화
/plugin uninstall ecc@ecc

# 재활성화
/plugin install ecc@ecc

# 적용
/reload-plugins
```
