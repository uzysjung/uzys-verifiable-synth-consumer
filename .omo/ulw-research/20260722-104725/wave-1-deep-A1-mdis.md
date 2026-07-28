# Wave 1 — A1 MDIS Korea Microdata (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_e721d4b0` / session `ses_07812e600ffeZ5DzsXRL0KUeDD`
- **Duration**: 12m 24s (longest in wave — deepest research)
- **User-side confirmation**: ✅ 사용자가 크롬에서 MDIS 로그인 후 다운로드 성공 확인 (2026-07-22)

## Service overview

- **Operator**: 국가데이터처 (MDS, formerly 통계청, rebranded 2024); day-to-day by (재)한국통계진흥원 (KSPI)
- **Domains**: `mdis.kostat.go.kr` (legacy, KR UI), `mdis.mods.go.kr` (new MDS domain), `mdis.kostat.go.kr/eng/` (EN, catalog/policy only — NO download)
- **Contact**: mdis.kspi@gmail.com; 02-3457-9771 (가구/농림어업), 9775 (인구/사망원인)

## Service tiers (4)

| Tier | Access | Cost | Approval | Data level |
|---|---|---|---|---|
| 공공용 Download | PC download | **Free** | Instant (login only) | Public-use, SDC-applied, no PII |
| 온라인분석 (OLA) | Browser analysis | Free | Instant | Same as 공공용 |
| 인가용 RAS | Remote SSH-like session | Paid | Manual review | More items, finer categories |
| 인가용 SDC/RDC | In-person at 14 centers | Paid | Manual + 보안서약서 | Maximum + linkage keys |

All 5 target surveys reachable via **free 공공용 Download**.

## Authentication — ONE-ID

- Registration: `https://kosis.kr/oneid/cmmn/login/MemberType.do?SYS_CD=M`
- Requires **휴대폰 인증** (Korean mobile in own name) OR **I-PIN** — both bound to Korean 주민등록번호-equivalent
- No pure email/password path

## ⚠️ FOREIGNER BLOCKER (critical)

Two KOSIS English Q&A answers (boardIdx 334962, 334907):
> "Statistics Korea provides microdata to foreigners only who reside in Korea and work for universities, research institutes or public agencies in Korea."

Implication: foreign researcher NOT physically in Korea + Korean-institution affiliation = **cannot register at all**. Korea-resident foreigners with valid Korean phone + I-PIN/외국인등록번호 + Korean affiliation may register.

## License terms (통계법 basis)

- Statutory: **통계법 시행령 제48조** + **국가통계 자료제공 및 이용에 관한 규정 제17조**
- **5 forbidden**: (1) 허위 작성; (2) 개별자료 누설; (3) 통계목적 외 사용; (4) 사용 후 미파기; (5) 무단 공유·복제/목적 외 재활용
- **Redistribution: NOT ALLOWED** — each output must cite DOI (`10.23333/PN.xxxxx` for 공공용; `10.23333/RN.xxxxx` for 인가용)
- **Download limit**: max 2 attempts; link expires 7 days after first download
- **Penalty for violation**: 통계법 Art 39 + 41(3) — up to **3 years imprisonment or ₩10M fine**

## File formats

- Output: text delimited (TAB/fixed-width) or CSV (commas inside data replaced with `^`)
- **Read-script generator**: SAS / SPSS / STATA / R auto-generated
- Equivalent to: data + DDI/DDI3 metadata + reader scripts
- 메타자료 (free, no login): 통계설명자료, 설계서/코드집 (.xlsx), 조사표 (.pdf)
- Large datasets (≥2M records): CSV suppressed, TXT + read script only

## Critical URLs

- Korean UI: https://mdis.kostat.go.kr
- MDS new domain: https://mdis.mods.go.kr
- English catalog: https://mdis.kostat.go.kr/eng/
- Download page (login): https://mdis.kostat.go.kr/dwnlSvc/ofrSurvSearch.do?curMenuNo=UI_POR_P9240
- Catalog by topic (no login): https://mdis.kostat.go.kr/ofrData/selectClsOfrData.do?curMenuNo=UI_POR_P9210
- Catalog by agency: https://mdis.kostat.go.kr/ofrData/selectOrgOfrData.do?curMenuNo=UI_POR_P9220
- Publication schedule: https://mdis.kostat.go.kr/schedul/ofrScheduleMainList.do?curMenuNo=UI_POR_P9011
- 이용약관: https://mdis.kostat.go.kr/pageLink.do?link=content/SISMN060600&curMenuNo=UI_POR_P9040
- 이용자 준수사항 + DOI 인용: https://mdis.kostat.go.kr/doi/doiInfo.do?curMenuNo=UI_POR_P9003
- 다운로드정책: https://mdis.kostat.go.kr/pageLink.do?link=content/SISMN060700&curMenuNo=UI_POR_P9046
- SAS analysis scripts (free, for 8 surveys): https://mdis.kostat.go.kr/pageLink.do?link=content/SISMN091006_1&curMenuNo=UI_POR_P9070

## 5 Surveys — Summary table

| Survey | Latest MDIS year | Cadence | Sample size | Files |
|---|---|---|---|---|
| 인구주택총조사 | 2024 (전수), 2015 (표본), 2024 (패널) | 전수 annual, 표본 quinquennial | 표본 ~5M HH (20% EAs); 전수 ~20M HH (full pop) | 1%/2% 표본 (가구주택/인구); 전수 (가구/인구/주택); 패널 2017-2024 |
| 가계동향조사 (HIES) | 2024 (연간+분기) | 분기 + 연간 | 900 조사구 × 8 가구 = 7,200 목표 가구/월 | 가구 파일; 개인 부분 파일 (2인+ 가구) |
| 가계금융복지조사 (SHFLC) | 2024 (제13회); 2025 예정 | Annual | 2만여 표본가구 (~20,000) | 가구 + 가구원 + 연계 소득/자산/부채 item files |
| 사회조사 | 2025 | Annual (5 rotating modules) | ~5,000-6,000 HH / ~13,000 individuals | 가구 + 가구원 |
| 생활시간조사 (KTUS) | 2024 (제6회) | Quinquennial | 12,750 HH / ~25,000 individuals aged 10+ | 가구 + 가구원 (행동 분류표 + 10-min time-slot) |

## Survey 1 — 인구주택총조사

- **Combined Census since 2015**: 전수 = administrative register (등록센서스, annual); 표본 = 20% sample of EAs ~5M HH every 5 yr
- 2025 fieldwork Nov 1 → MDIS upload **Nov 2026**
- 2024 패널 → MDIS Feb 2026
- Files per year: 1%/2% 표본 (가구주택, 인구); 전수 (가구, 인구, 주택); 패널 2017-2024
- Catalog: https://mdis.mods.go.kr/infoData/detailData.do?statsConfmNo=101001
- Weights: 설계 가중값 (1/p); 2% sample weight ~50/HH; full census weight 1
- Strata: 시도 × 동/읍면 × 주택유형 (일반/아파트/대형아파트); cluster = 조사구

## Survey 2 — 가계동향조사 (Household Trends, HIES)

- **Naming**: still labeled 가계동향조사 on MDIS; publicly 통계청 uses 가계수지조사 (HIES)
- 6 series on MDIS reflecting 2017 split (1인가구 vs 2인 이상) and classification changes
- **Design**: 층화 2단 집락추출; 27 설계층 (특광역시 + 도-동부/읍면부); rotation 6-6-6
- 2024 = panel 7; 2025 = panel 8
- Sampling frame: 2021 인구총조사 (등록센서스 기반)
- **Effective sample**: ~9,000-12,000 HH/month; annual rotating pool ~28,000-35,000 HH
- Weights: 설계 + 무응답 (logistic) + 사후층화 (HH size × HH head age)

## Survey 3 — 가계금융복지조사 (SHFLC, SuWeolGye)

- Joint: 통계청 + 한국은행 + 금융감독원; 지정통계 #930001 (mandatory response)
- 2024 wave: fieldwork 2024-03-31 to 2024-04-16
- Reference: 자산·부채 2024-03-31 기준; 소득·지출 2023 full year
- **Design (2023 표본개편)**: 층화 2단; 설계층 reduced 68→60 (시도 × 동/읍면 × 주택유형: 보통/일반아파트/대형아파트); 5-fold rotating panel
- ~4,572 new HH/year; steady state ~19,000 HH
- Weights: 설계 + 이동가구 비조정 + 무응답 + 가구원수×가구주연령 비조정 + 사후층화 + Outlier 조정 + 연동그룹별 합보정 + 통합가중값
- Reference: https://www.narastat.kr/ies/iep/sub.do?prdctnId=1200040

## Survey 4 — 사회조사

- Annual since 2006; latest 2025 on MDIS
- Target: persons 13+ in ROK general HH (가구원 전원 응답 원칙)
- 5 rotating thematic modules: 가족/교육/노동/건강/복지/문화여가/사회참여
- Sample: ~5,000-6,000 HH / ~13,000 individuals (couldn't freshly verify exact 2024 n; verify from 통계설명자료 PDF post-login)
- Note: 179 local 사회조사 variants on MDIS are NOT national — don't conflate

## Survey 5 — 생활시간조사 (KTUS)

- 5-year cycle: 1999, 2004, 2009, 2014, 2019, **2024**
- 2024 results published 2025-07-28 (press); MDIS microdata upload ~2026-10
- 2-day time diary with 10-min interval coding
- Strata: 시도 × 동/읍면; PSU = 조사구
- Sample: 12,750 HH / ~25,000 individuals aged 10+
- Weights: 설계 + 무응답 + 사후층화 (시도 × 성 × 연령); diary-day weights

## Blockers / risks

1. **Foreign-researcher registration** is the primary blocker (unless team has Korea-resident + Korean-affiliation member)
2. **No redistribution ever** — incompatible with shared notebook/training pipeline; each researcher downloads own copy
3. **Statistical-purpose only** — broad wording; each download must declare purpose up front ("인공 데이터 생성 모델 훈련을 위한 분포 추정")
4. **SDC applied before release** — 공공용 tier suffices for synthetic-consumer marginals; finer linkage needs RAS/SDC (paid + 보안서약서)
5. **2024 KTUS microdata not yet on MDIS** as of 2026-07-22 (upload ~2026-10)

## EXPAND markers

- **LEAD: KOSIS Q&A boardIdx 334962 / 334907 — exact visa/affiliation types** — WHY: vague phrase "universities, research institutes or public agencies"; corporate lab not clearly covered — ANGLE: search KOSIS Q&A for `외국인 마이크로데이터` cases with foreign corporate researchers via Korean subsidiary.
- **LEAD: 정부24 민원 "통계 마이크로데이터 제공" (12400000002) — 30일 처리 기한** — WHY: formal SLA for paid RAS/SDC — ANGLE: fetch https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12400000002 for 제출 서류 / 수수료 산정 기준표.
- **LEAD: 통계데이터센터 (SDC) 14 locations including 국립암센터, 서울대센터, 서강대센터, KDI, NRC** — WHY: in-person tier for linkage data — ANGLE: fetch each SDC page for hours, eligibility for non-Koreans.
- **LEAD: MDIS 노후 서버 교체 2025** — WHY: server refresh may break automation — ANGLE: monitor MDIS 공지사항 for 2025 Q3/Q4 서버 교체 or 데이터 표준 announcements.

DEAD END: librarian subagent (model misconfig) — all survey detail collected directly via webfetch.
DEAD END: kostat.go.kr press-release pages (JS-rendered / anti-scrape) — couldn't freshly verify exact 2024 사회조사 sample; flagged.
DEAD END: google_search requires Antigravity auth.
DEAD END: mdis.mods.go.kr/eng/ path doesn't exist — only Korean UI; foreign researchers get English catalog only from kostat subdomain.

## Claims supported

- CLAIM-A1-1: MDIS access works in practice (user-confirmed via Chrome login) — supports intent I4.1
- CLAIM-A1-2: All 5 target surveys available on MDIS 공공용 tier (free download) — strongly supports I4.1
- CLAIM-A1-3: Foreign-researcher registration is BLOCKED unless Korea-resident + Korean affiliation — partial blocker for I4.1; user's login confirms Korean residency path works
- CLAIM-A1-4: License forbids redistribution (통계법 Art 39, 41(3)) — strongly affects I5.1 governance; raw MDIS data must NOT enter git
