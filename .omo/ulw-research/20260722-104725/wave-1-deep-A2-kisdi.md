# Wave 1 — A2 KISDI 한국미디어패널 (deep)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_bee4202c` / session `ses_07876a69fffe0IfZimrDz0xqrh`
- **Duration**: 3m 8s
- **Status**: completed (cancelled post-completion by orchestrator sweep — content already delivered)
- **Model**: not surfaced in metadata; output quality indistinguishable from a strong research model

## Critical correction to project premise

Project brief assumed KMP has 4 components: 가구/가구원/개인/어린이. **INCORRECT for KISDI 한국미디어패널**. Actual structure:
- 가구 (Household)
- 개인 (Individual, 만 6세 이상 — children included here, no separate panel)
- 다이어리 세로통합 (Diary long)
- 다이어리 가로통합 (Diary wide)
- 통합 (Integrated)

No 어린이 sub-panel. If project needs a dedicated child instrument → look at PSKC (한국아동패널) or KCPS, not KMP.

## Key facts (verified)

| Field | Value |
|---|---|
| Survey | 한국미디어패널조사 (Korea Media Panel Survey, KMP/KMPS) |
| Operator | KISDI (정보통신정책연구원) |
| Legal basis | 통계청 국가승인통계 제405001호 |
| Latest year | 2025 (16차년도, 3,956 가구 / 8,411 개인) |
| Latest publication | 2025-12-31 상세 보고서 |
| Cadence | Annual since 2010 |
| Target pop | 만 6세 이상 가구원, 전국 17 시도 |
| Design | 층화 2단 PPS 계통추출, 56 strata (28×2), 조사구=PSU, 가구=SSU, ~10 HH/tract |
| Mode | 가구방문 면접 + 3-day media diary |
| Weights | **3 types provided**: 횡단면(cross-sectional), 종단(longitudinal), 통합패널(7차년도=2016 기준, since 4차년도) |
| Weight construction | 설계가중치 + 무응답조정(logistic) + 사후층화(Raking Ratio vs 행안부 추계인구/가구) + 극단가중치 trimming |
| File formats | SPSS .sav, Stata .dta (Stata 13 — must `unicode translate` for Stata 14+), CSV |
| License | **공공누리 제2유형** (commercial OK, adaptation OK, attribution required, no sublicensing) |
| Access | **IMMEDIATE** after email + use-purpose consent popup — NO manual review |
| Years downloadable | 2010–2025 (all 16 waves) |

## Sample-size trend (selected years)

| Year | 가구 | 개인 |
|---|---|---|
| 2010 (1차) | 3,085 | 6,750 |
| 2019 (10차, refresh) | 4,583 | 10,864 |
| 2024 (15차) | 4,006 | 8,693 |
| 2025 (16차) | 3,956 | 8,411 |

## Variable coverage for Digital Behavior Layer

| Axis | Available? | File / group |
|---|---|---|
| Internet use frequency | ✅ | 개인 → 미디어이용 + diary time-use |
| Device ownership | ✅ | 가구 + 개인 "휴대폰 및 스마트기기 보유 및 이용" |
| OTT / media use | ✅ (strong since 2020) | 개인 → OTT 경험/1·2·3순위/이용시간/콘텐츠유형/이용경로 |
| Online purchase/payment | ✅ | 개인 → 전자상거래 및 온라인거래 (TVOD/SVOD/AVOD) |
| Subscription services | ✅ | 개인 → 정기구독; per-service SVOD (Netflix/YouTube Premium/Tving/Wavve/Disney+) |
| Digital literacy | ✅ | 개인 → 비판적 미디어 이해능력; 자아존중감/인지욕구 |
| Platform trust | ⚠️ Partial | No standalone scale; closest = 4차산업혁명 인식(2018), 디지털 전환 인식(2023) |
| New-tech adoption | ✅ Excellent | 소비자혁신성(2019)/기술 수용도(2024) + Generative AI(2024+) + 메타버스 |
| Privacy attitudes | ⚠️ Partial | Via 미디어 이용 제한 현황 (설정/차단) |

Codebook PDFs are behind a JS-driven consent popup; specific `q*-_*` variable names not publicly crawlable without registering. Variable GROUP labels above are the maximum verifiable without registration.

## Critical URLs

- Raw-data catalog: https://stat.kisdi.re.kr/kor/contents/ContentsList.html?sub_div=D&subject=MICRO10
- **항목별 다운로드**: https://stat.kisdi.re.kr/kor/dataset/rdssListPage.html?menuId=2010135&rootId=2010002
- 설문지 tab: https://stat.kisdi.re.kr/kor/contents/ContentsList.html?sub_div=S&subject=SURV
- 코드북/유저가이드: https://stat.kisdi.re.kr/kor/contents/ContentsList.html?sub_div=U&subject=USER
- English overview: https://stat.kisdi.re.kr/kor/contents/ContentsList.html?sub_div=E&subject=
- KOSIS table (orgId=405): https://stat.kisdi.re.kr/statHtml/statHtml.do?orgId=405&tblId=DT_405001_H031
- 2025 상세 보고서 (582pp): https://www.kisdi.re.kr/report/view.do?arrMasterId=3934581&artId=1936596

## Academic use (confirms access path works)

- Lee, Changjun (OSF, https://osf.io/6hkrx) — English-language replication using KMPS 2012–2016, N=5,622, with R code. *"The original KMPS data are publicly available via the KISDI data portal."*
- 이동희 — KCI ART003307710 (hidden Markov on KMP cloud items 2012–2023)
- 고흥석 — KISS, KMP 2013+2017 APC analysis (http://kiss.kstudy.com/thesis/thesis-view.asp?key=3659783)
- KIBME OTT paper (https://www.kibme.org/resources/journal/20211025142317768.pdf) — KMP 2020 N=9,193

## Caveats

- Codebook variable names NOT publicly crawlable (JS-gated); only variable groups visible
- 통합패널 weight documentation weak per KOSTAT 품질진단
- No children sub-panel
- Stata 14+ users must run `unicode encoding set korean` + `unicode translate *.dta, invalid`
- Rotating modules: consumer innovativeness only 2019/2024; 디지털 전환 only 2023; GenAI only 2024+

## EXPAND markers (verbatim from worker)

- **LEAD: KISDI STAT Report series (masterId=4333447)** — WHY: monthly data-driven analyses using KMP microdata; reading 5–10 would reveal actual variable names — ANGLE: fetch `https://www.kisdi.re.kr/report/list.do?masterId=4333447`, grep for `q[0-9]`, `DT_405001_`, `WT_G`.
- **LEAD: 12th/13th KISDI 패널학술대회 proceedings (Sept 2024/2025)** — WHY: ~15-22 papers/year each using KMP microdata with explicit variable constructions in §3 — ANGLE: download proceedings from https://stat.kisdi.re.kr/kor/board/Symposium.html, grep for variable-name tokens.
- **LEAD: KCI full-text search for variable-name strings** — WHY: 이동희/고흥석/전수영 papers published variable tables — ANGLE: KCI search `"미디어패널" variable` and extract exact `q*-_*` strings.

DEAD END: codebook URL pattern guessing — POST-only endpoint, requires session cookie from consent popup.
DEAD END: 빠띠 third-party card (campaigns.do/datasets/89) — metadata wrapper only, no microdata mirror.
DEAD END: separate 어린이 panel under KISDI — confirmed does not exist.

## Claims supported (for claim-graph.md)

- CLAIM-A2-1: KMP microdata is freely downloadable with email-only registration (no manual review), 공공누리 2유형 license — supports intent I4.2 (KISDI accessibility).
- CLAIM-A2-2: KMP provides 3 weight types (cross-sectional, longitudinal, integrated panel) suitable for raking/post-stratification validation — supports intent I2.1 (marginals reproduction).
- CLAIM-A2-3: KMP variable coverage matches 8/9 project Digital Behavior Layer axes (privacy & platform trust partial) — supports intent I4.2 partially; needs cross-check with NIA for digital competency anchor.
