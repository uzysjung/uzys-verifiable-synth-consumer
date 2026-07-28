# Wave 1 — A4 NIA 디지털정보격차 실태조사 (deep)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_ccade274` / session `ses_07875ef3fffeGXw7qbc0OIHuvh`
- **Duration**: 3m 17s
- **Status**: completed

## Identity

| Field | Value |
|---|---|
| Korean name | 디지털정보격차 실태조사 |
| English | *The Report on the Digital Divide* (NIA catalog); also "Digital Information Gap Survey" |
| Operator | 한국지능정보사회진흥원 (NIA), 디지털접근성팀 |
| Ministry | 과학기술정보통신부 (MSIT), 디지털포용정책팀 (044-202-6151/6154) |
| Legal basis | 지능정보화기본법 제66조 (지표조사), 제67조 (연차보고) |
| 국가승인통계 | 제120017호 (since 2016; previously 12017 since 2006) |
| Cadence | **Annual** |
| Latest survey | **2025** |
| Latest publication | **2026-03-26** (MSIT 보도자료) / **2026-03-27** (NIA board post, 이민기) |
| Headline 2025 | 취약계층 디지털정보화 수준 = 77.9% of 일반국민 (5-year rise); 접근 96.6 / 역량 65.9 / 활용 80.5 |

## Sample & design

- **Total: 15,000 individuals**, nationwide 17 시도

| Group | n | Notes |
|---|---|---|
| 일반국민 | 7,000 | includes 2,300 장노년층 since 2019 |
| 장애인 | 2,200 | by disability type |
| 저소득층 | 2,200 | |
| 농어민 | 2,200 | |
| 북한이탈주민 | 700 | since 2012 |
| 결혼이민자 | 700 | since 2012 |

- Stratified two-stage; **sample fully re-designed in 2018** — pre-2018 series NOT comparable.
- Mode: **TAPI** (Tablet PC Aided Personal Interview) since 2021, 1:1 대면 면접 household visit.

## Index construction — 3 dimensions, 25 items

Composite = Access **(0.2)** + Competency **(0.4)** + Utilization **(0.4)** (relative scale, 일반국민 = 100).

| Dimension (weight) | Sub-components | Items |
|---|---|---|
| 접근 (0.2) | 인터넷 상시 접속(0.5) + 기기 보유(0.5) | ~4 items |
| 역량 (0.4) | PC 이용능력(0.5) + 모바일 이용능력(0.5) | 7+7 = **14 items** |
| 활용 (0.4) | 인터넷 이용(0.4) + 서비스 다양성(0.4) + 심화 활용(0.2) | ~7 items |

Composite computed only for 4 vulnerable classes; NK defectors + marriage immigrants reported separately in Ch. III.

## Digital competency items — QUOTED (anchor for Digital Behavior Layer)

### PC 이용 능력 (7 items)
1. 소프트웨어 설치 및 삭제
2. 인터넷 사용
3. 브라우저 환경설정
4. 외장기기 이용
5. 파일 전송
6. 악성코드 치료
7. 문서 작성

### 모바일기기 이용 능력 (7 items)
1. 환경설정
2. 무선 네트워크 설정
3. 컴퓨터로 파일 전송
4. 타인에게 파일 전송
5. 필요한 앱 이용
6. 악성코드 검사
7. 문서 작성

> NIA empirical note: across all vulnerable classes, '악성코드 검사/치료' = hardest, '환경설정' = easiest.

### 활용수준 — 인터넷 서비스 다양성 (yes/no last 1mo/yr)
- 인스턴트 메신저 (~98.5%)
- 동영상 서비스 앱/사이트 OTT (~96.1%)
- 인터넷 쇼핑 (~73.7%)
- 이메일 (~60%)
- **간편결제 서비스** (~56.1%)
- 생활 서비스 앱, SNS

## Privacy / new-service items

- **Privacy**: captured indirectly via '악성코드' task items (PC malware treatment + mobile malware scanning). NO standalone PIPA-sensitivity Likert in core 25 items.
- **신규 서비스 수용성**: captured in 부록1 "AI 서비스 관련" (2024 p.295); 2025 adds AI service capability section (고령층 29.1% vs 일반국민 55.3%).
- **Important distinction**: KISA (한국인터넷진흥원) runs separate security/privacy surveys — do NOT conflate.

## Microdata access — TWO PATHS

### Path A — 공공데이터포털 (direct, free, public)
- URL: https://www.data.go.kr/data/15038422/fileData.do
- Filename: `한국지능정보사회진흥원_디지털정보격차실태조사 통계자료_20251231.xlsx`
- Format: XLSX, **codebook inside the file**
- License: **공공저작물 제2유형** (attribution + **commercial use prohibited**)
- 28,805 cumulative downloads
- Columns: 모바일기기 보유율, 디지털기기 이용능력, PC 이용능력, 디지털역량 지수, 디지털기기 이용현황, **디지털기기 이용 효능감 (self-efficacy, NEW since 2024)**, 정보화교육 수요

### Path B — MDIS 국가통계 마이크로데이터 (statistical-grade, by subgroup)
- URL: https://mdis.kostat.go.kr/ (or https://mdis.mods.go.kr/)
- Years: 2016–2024 annual, continuing
- Structure: 7 separate files per year per stratum (일반국민, 장애인, 고령층, 저소득, 농어민, 북한이탈주민, 결혼이민자)
- Tiers:
  - **공공용**: free download via MDIS external network (anonymity-enhanced)
  - **인가용**: 원격접근서비스 (RAS) — research plan + 서약서 + approval + fee (**개인 80만원 / 기관 160만원**); NO raw data export; only aggregated analysis after separate 반출승인

**Bottom line**: ✅ individual-level microdata IS publicly downloadable (Path A) with attribution + non-commercial license. Use Path B for research-grade multi-year panel analysis.

## Academic use (confirms access)

- 정인관 (2022, KCI ART002708791) — 6 years 2014–2019 microdata, decomposition (HSCV)
- 김설인·구혜경 (2021) — 2018 microdata n=1,779 youth
- 우수한·권순동·장정주 (2024, 한국디지털산업학회지) — 19 years 2004–2022, PLS-SEM + Gini
- 다문화 이주민 (KCI ART003034382) — 2019 data
- 정다희 (2024) — OTT 구독 디지털정보격차; finds '무선 네트워크 설정가능 정도' key predictor

## Critical URLs

- Survey landing (all years): https://www.nia.or.kr/site/nia_kor/ex/bbs/List.do?cbIdx=81623
- 2024 report PDF (verified direct): https://www.nia.or.kr/common/board/Download.do?bcIdx=27832&cbIdx=81623&fileNo=1
- bcIdx pattern: 2022→25353, 2023→26517, 2024→27832, 2025→top of board (retrieve interactively)
- 2025 보도자료 mirror: https://eiec.kdi.re.kr/policy/materialView.do?num=278528 (2026-03-26)
- FAIR AI 2025 catalog: https://m.fairai.or.kr/research/reports/423
- e-나라지표 idx_cd=1367: https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1367
- MSIT 공표주기 (연 1회, 공개 3월): https://www.msit.go.kr/publicinfo/detailList.do?mId=63&mPid=62
- KOSIS orgId=127, DT_12017N008 (종합): https://kosis.kr/statHtml/statHtml.do?orgId=127&tblId=DT_12017N008

## Caveats

- ❌ Do NOT confuse with KISA 보안/개인정보 surveys (separate)
- ❌ Do NOT confuse with MSIT 사이버폭력/스마트폰과의존/웹접근성 (bundled in same March press release, separate surveys)
- ❌ Do NOT confuse with NIA 지능정보사회 이용자 패널조사 (different sample, 황용석 2022 34-item Likert)
- ❌ Do NOT confuse with NIA 성인디지털문해능력조사 (2024 first wave, 39 scenario-based performance items, NOT self-report)
- ⚠️ Pre-2018 not comparable due to sample re-design
- ⚠️ 25-item core battery stable but specific sub-items refreshed over years (cloud/OTT/AI enter via 부록 before migrating to core)
- ⚠️ 2025 bcIdx not crawlable from listing text; open landing page to retrieve

## EXPAND markers (verbatim)

- **LEAD: 2025 report AI service 역량 sub-section (고령층 29.1% vs 일반 55.3%)** — WHY: first concrete behavioral proxy for new-service acceptance in this survey family, directly relevant to Digital Behavior Layer — ANGLE: fetch 2025 PDF, extract 부록1 (AI 서비스), document exact item wording.
- **LEAD: data.go.kr XLSX adds 디지털기기 이용 효능감 (self-efficacy) + 정보화교육 수요** — WHY: NEW since 2024, NOT in older MDIS files; only source for confidence/attitude signal alongside yes/no skill items — ANGLE: download `...통계자료_20251231.xlsx`, inspect codebook sheet for variable names.
- **LEAD: KISDI 지능정보사회 이용자 패널조사 reuses 황용석 2022 34-item Likert scale (기본기술/생활활용/권리보호/비판적이해/생산·공유/사회참여/보안) + 24 new-service usage items (AR/VR, 로봇, IoT, 메타버스, AI 상담/원격진료/비서)** — WHY: most granular publicly-documented Korean digital-behavior item battery — ANGLE: search KISDI 보고서/패널조사 access, pull full 34+24 item list from `https://www.kisdi.re.kr/report/fileView.do?arrMasterId=4334696&id=1164716`.

DEAD END: extracting 2025 PDF bcIdx from web search — only 2024 bcIdx (27832) in crawlable text; 2025 entry requires interactive click on landing page (cbIdx=81623, topmost post).
DEAD END: eiec.kdi.re.kr 2025 보도자료 mirror returns binary HWPX stream unreadable to fetch tool; body recovered from clien.net and 데일리팝 reproductions.

## Claims supported

- CLAIM-A4-1: NIA microdata IS publicly downloadable via data.go.kr (XLSX, 공공저작물 제2유형, non-commercial) — supports intent I4.4 (NIA accessibility), but commercial restriction affects license layer.
- CLAIM-A4-2: NIA provides 14 specific competency items (7 PC + 7 mobile) suitable as Digital Behavior Layer anchor — supports intent I4.4 strongly.
- CLAIM-A4-3: NIA access dimension captures device/internet penetration; competency captures self-reported skill; utilization captures breadth — supports joint-distribution validation target I2.3.
- CLAIM-A4-4: NIA 2025+ adds AI service 역량 sub-section (first new-service-acceptance proxy) — supports Digital Behavior Layer extension for tech adoption.
