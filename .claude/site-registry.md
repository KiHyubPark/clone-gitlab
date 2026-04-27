# Site Registry

마지막 업데이트: 2026-04-27 (mongil-star-dive 추가)

## WEB 방식 — WebFetch HTML 크롤링

| URL | 상태 | 저장 폴더 | 로고 | robots.txt | 확인일 | 비고 |
|-----|------|----------|------|------------|--------|------|
| https://hearthstone.blizzard.com | ALLOWED | `hearthstone` | ✓ | 로그인/로그아웃/navbar/프로모 경로만 차단, 패치노트 경로 허용 | 2026-03-20 | 하스스톤 공식 사이트. 패치노트: /en-us/news/patch-notes |
| https://overwatch.blizzard.com | ALLOWED | `overwatch` | ✓ | 로그인/로그아웃/navbar/프로모 경로만 차단, 패치노트 경로 허용 | 2026-03-30 | 오버워치 공식 사이트. 패치노트: /ko-kr/news/patch-notes |
| https://www.leagueoflegends.com | ALLOWED | `lol` | ✓ | 전체 허용 (Allow: /) | 2026-03-30 | 리그 오브 레전드 공식 사이트. 패치노트: /ko-kr/news/game-updates/ |
| https://teamfighttactics.leagueoflegends.com | ALLOWED | `tft` | ✓ | 전체 허용 (Allow: /) | 2026-03-30 | 전략적 팀 전투 공식 사이트. 패치노트: /ko-kr/news/game-updates/ |
| https://playvalorant.com | ALLOWED | `valorant` | ✓ | 전체 허용 (Allow: /) | 2026-03-31 | 발로란트 공식 사이트. 패치노트: /ko-kr/news/game-updates/ |
| https://crimsondesert.pearlabyss.com | ALLOWED | `crimson-desert` | ✓ | /InGame/ 만 차단, 공지/패치노트 허용 | 2026-04-07 | 붉은사막 한국 공식 사이트. 패치노트: /ko-KR/News/Notice (boardNo 파라미터) |
| https://worldofwarcraft.blizzard.com | ALLOWED | `wow` | ✓ | 로그인 경로만 차단(/ko-kr/login 등), 패치노트 경로 허용 | 2026-04-07 | 월드 오브 워크래프트 공식 사이트. 패치노트: /ko-kr/news?type=patch-notes |
| https://nikke-kr.com | ALLOWED | `nikke` | ✓ | robots.txt 없음 (404 반환) — 명시적 차단 없음 | 2026-04-07 | 승리의 여신: NIKKE 한국 공식 사이트. 패치노트: /news.html (CMS API 동적 렌더링, col_name=공지사항) |
| https://lostark.game.onstove.com | ALLOWED | `lost-ark` | ✓ | 전체 허용 (Allow: /) | 2026-04-07 | 로스트아크 한국 공식 사이트. 패치노트: /News/Notice/List (공지사항 목록, "업데이트 내역 안내" 형태로 게시) |
| https://www.cookierun-kingdom.com | RESTRICTED | `cookie-run-kingdom` | - | robots.txt 없음 (404) | 2026-04-07 | 패치노트 페이지 없음 — 상세 사유: .claude/pending-games.md |
| https://forum.nexon.com | ALLOWED | `maple-world` | ✓ | profile/mod 등 내부 경로만 차단, 패치노트 경로 허용 | 2026-04-07 | 메이플 키우기 공식 커뮤니티. 패치노트: /maplestoryidle-kr/board_list?board=6698 (JS 동적 렌더링, Playwright 필요) |
| https://baram.nexon.com | ALLOWED | `baram` | ✓ | robots.txt 없음 (404 반환) — 명시적 차단 없음 | 2026-04-08 | 바람의나라 공식 사이트. 패치노트: /BaramPatch/List?cateSn=0 (.patch_history > .section 구조, 페이지네이션 /BaramPatch/List/{page}) |
| https://df.nexon.com | ALLOWED | `dnf` | ✓ | `/?GO=community*` 경로만 차단, 현재 패치노트 경로 허용 | 2026-04-08 | 던전앤파이터 공식 사이트. 패치노트: /community/news/update/list (board_list li.title[data-no] 구조, URL: /community/news/update/{no}) |
| https://forum.netmarble.com/sena_rebirth | ALLOWED | `7knights-reverse` | ✓ | robots.txt 없음 (404 반환) — 명시적 차단 없음 | 2026-04-08 | 세븐나이츠 리버스 공식 포럼. 패치노트: /sena_rebirth/list/10/{page} (업데이트 카테고리, URL: /sena_rebirth/view/10/{id}) |
| https://lineageclassic.plaync.com | ALLOWED | `lineage-classic` | ✓ | 전체 허용 (Allow: /) | 2026-04-08 | 리니지 클래식 공식 사이트. 패치노트: /ko-kr/board/update/list (업데이트 게시판, URL: /ko-kr/board/update/view?articleId={id}) |
| https://mabinogimobile.nexon.com | ALLOWED | `mabinogi-mobile` | ✓ | robots.txt 없음 (302 리다이렉트) — 명시적 차단 없음 | 2026-04-09 | 마비노기 모바일 공식 사이트. 패치노트: /News/Update (업데이트 목록, 페이지네이션 포함) |
| https://forum.netmarble.com/stoneage | ALLOWED | `stoneage-grow` | ✓ | robots.txt 없음 (404 반환) — 명시적 차단 없음 (세븐나이츠 리버스와 동일 도메인) | 2026-04-09 | 스톤에이지 키우기 공식 포럼. 패치노트: /stoneage/list/6 (공지사항, API: /api/game/stonkey/official/forum/stoneage/article/list?menuSeq=6) |
| https://diablo2.blizzard.com | ALLOWED | `d2r` | - | 로그인/navbar/프로모 경로만 차단, 패치노트 경로 허용 | 2026-04-09 | 디아블로 II: 레저렉션 공식 사이트. 패치노트: news.blizzard.com/ko-kr/api/news/diablo2?taggedWith=patch-notes (cxpProductId=blt54fbd3787a705054 필터링) |
| https://diablo4.blizzard.com | ALLOWED | `diablo4` | ✓ | 로그인/navbar/프로모 경로만 차단, 패치노트 경로 허용 | 2026-04-10 | 디아블로 IV 공식 사이트. 패치노트: news.blizzard.com/ko-kr/api/news/diablo4?taggedWith=patch-notes |
| https://aion2.plaync.com | ALLOWED | `aion2` | ✓ | 전체 허용 (Allow: /) | 2026-04-10 | 아이온2 공식 사이트. 패치노트: /ko-kr/board/update/list (JS 동적 렌더링, articleId 기반 URL: /ko-kr/board/update/view?articleId={id}) |
| https://maplestory.nexon.com | ALLOWED | `maplestory` | ✓ | /home, /guide, /n23ranking, /community, /media, /support, /mymaple, /common 차단 — 패치노트(/news/update) 허용 | 2026-04-13 | 메이플스토리 공식 사이트. 패치노트: /news/update (게시글 URL: /news/update/{id}, 페이지네이션: ?page={n}) |
| https://starcraft2.blizzard.com | ALLOWED | `starcraft2` | - | 로그인/로그아웃/navbar/프로모 경로만 차단, 패치노트 경로 허용 | 2026-04-21 | 스타크래프트 II 공식 사이트. 패치노트: news.blizzard.com/ko-kr/starcraft2 |
| https://forum.netmarble.com/stardive_ko | ALLOWED | `mongil-star-dive` | ✓ | robots.txt 없음 (404 반환) — 명시적 차단 없음 (넷마블 포럼 동일 도메인) | 2026-04-27 | 몬길: STAR DIVE 공식 포럼. 패치노트: /stardive_ko/list/3 (업데이트 게시판, API: /api/game/monster2/official/forum/stardive_ko/article/list?menuSeq=3) |

## API 방식 — Steam News API

Steam 웹페이지는 JS 동적 렌더링으로 WebFetch 불가. `docs-pipeline` 에이전트가 직접 처리.
API 엔드포인트: `https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid={appid}&tags=patchnotes`

| 게임 | 상태 | appid | 저장 도메인 | 로고 | 확인일 | 비고 |
|------|------|-------|------------|------|--------|------|
| 엘든링 | ALLOWED | 1245620 | elden-ring | ✓ | 2026-03-31 | API 키 불필요. patchnotes 태그 필터 사용 |
| Slay the Spire 2 | ALLOWED | 2868840 | slay-the-spire-2 | ✓ | 2026-03-31 | API 키 불필요. patchnotes 태그 필터 사용. Early Access 출시(2026-03-05) |
| 배틀그라운드 (PUBG) | ALLOWED | 578080 | `pubg` | ✓ | 2026-04-02 | API 키 불필요. patchnotes 태그 필터 사용 |
| 드래곤퀘스트 VII 리이매진드 | ALLOWED | 2499860 | `dragon-quest-7-reimagined` | ✓ | 2026-04-10 | API 키 불필요. patchnotes 태그 필터 사용. Square Enix / HEXADRIVE. 2026-02-05 출시 |
| 바이오하자드 레퀴엠 (Resident Evil Requiem) | ALLOWED | 3764200 | `resident-evil-requiem` | ✓ | 2026-04-10 | API 키 불필요. patchnotes 태그 필터 사용. Capcom. 2026-02-26 출시 |
