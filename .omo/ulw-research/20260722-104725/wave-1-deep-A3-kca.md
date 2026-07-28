# Wave 1 — A3 한국소비자원 소비자정책지표 (deep)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_f0e6602a` / session `ses_07875ef51ffehzcsyHT1f5l7JE`
- **Duration**: 2m 4s
- **Status**: completed

## User assumption verified (with refinement)

- ✅ 소비생활지표 2025 sample = **10,000 adults aged 20+** — confirmed via 4 sources (연합뉴스 2026-05-29, 뉴시스 2025-12-19, 비즈월드 2026-04-02, 대한급식신문 2026-04-02).
- ⚠️ But 소비자역량지수 2022 (latest adult) = **4,000**, not 10,000. Teen = 4,976. The 10,000 figure is CLI-only.
- 소비자시장평가지표 2024 ≈ 40,000 (1,000 × 40 markets).

## Three indicators at a glance

| Indicator | Korean | English | Cadence | Sample | Portal |
|---|---|---|---|---|---|
| 소비생활지표 (CLI) | 한국의 소비생활지표 | Consumption Life Indicators in KOREA | Biennial (odd years: 2013, 2015, ..., 2025) | **10,000 (2025)** | menukey=6171 |
| 소비자시장평가지표 (KCMEI) | 한국의 소비자시장평가지표 | Korea Consumer Market Evaluation Index | Annual or near-annual | ~40,000 (1,000×40 markets, 2024) | menukey=6172 |
| 소비자역량지수 (CEI) | 한국의 소비자역량지수 | Consumer Empowerment Index in Korea | ~4-year (2010, 2014, 2018, 2022) | 4,000 adult + 4,976 teen (2022) | menukey=6173 |

## CLI sample trajectory

| Year | Sample | Indicators |
|---|---|---|
| 2015 | 2,575 | 110 |
| 2017 | 5,000 | 88 |
| 2019 | 8,000 | 89 |
| 2021 | 10,000 | 84 |
| 2023 | 10,000 | 65 |
| **2025** | **10,000** | similar + AI subscription, right-to-repair NEW |

## 2025 CLI variable domains

- 소비생활 중요도 (11 fields: 식품·외식, 의류, 주거, 의료, 교육, ICT, 자동차, 금융, 관혼상제, 생활위생, 문화여가)
- 소비생활 만족도 (100-pt)
- 소비자문제 경험 (50.4% in 2025)
- 거래 채널 (모바일 쇼핑 91.8%, 금융 플랫폼 45.3%, 라이브 커머스 9.4%)
- **NEW 2025**: 생성형 AI 서비스 구독 (24.3% of 1,111 subscribers pay)
- **NEW 2025**: 수리할 권리 인식
- 디지털 소비, 가계소비, 소비자권리·책임, 지속가능소비 (score 59.6)

## Sub-index construction

- **CLI**: 3 대항목 × 10 영역 × ~65 지표
- **KCMEI**: per-market × 4 dimensions (신뢰성, 가격공정성, 선택가능성, 소비자불만/피해) + 신호등 분석 (청/황/적)
- **CEI**: 3 대영역 (재무/거래/시민 역량) + 보조지표 디지털거래역량 (since 2022) — KAP model (지식·태도·실천), 100-pt scale

## Microdata access — APPLICATION REQUIRED

✅ **Individual-level raw data IS available** (confirmed via 4+ academic papers using 원자료). Multiple papers cite using "「2022 한국의 소비자역량지수」 통계 원자료, 4,000명".

| Step | Action |
|---|---|
| 1 | 데이터신청 portal: https://www.kca.go.kr/home/sub.do?menukey=6104 |
| 2 | Select dataset (CLI 2013–2025, KCMEI 2015–2024, CEI 2014/2018/2022) |
| 3 | Submit **활용계획서** (Utilization Plan) |
| 4 | KCA 내부 심사 — 학술 및 정책연구 목적 ONLY |
| 5 | Decision **within 10 business days**, via email |
| 6 | If approved: Excel or SPSS file |

**Contact**: 정책연구실 소비자시장연구팀 지표 담당자, **043-880-5685 / clik@kca.go.kr**

**License**: mandatory attribution "한국소비자원의 ○○데이터를 활용하였음"; **NO redistribution** (each researcher must apply individually); 학술/정책 research only.

## 2025 publication timeline

- 2025-12-19: initial press release
- 2026-03-30: data application opening announced
- **2026-04-01 13:00 KST**: microdata application opens
- 2026-04-22: full report (1,108 pp, 김승화·고은희·강하영) published
- 2026-05-28: 소책자 released

## Positioning vs OECD/INFE

| Dimension | OECD/INFE (BOK+FSS Korea) | KCA CEI |
|---|---|---|
| Sample | 2,400 | 4,000 + 4,976 teen |
| Cadence | every 2-3 yr (2024 latest) | every ~4 yr (2022 latest) |
| Coverage | Financial only (knowledge/behavior/attitude 7:9:4) | Financial + Transaction + Citizenship |
| Korea 2024 score | 65.7 / 100 (OECD avg 62.7) | 66.2 (adult 2022, different anchoring) |
| International | ✅ 39-country benchmark | ❌ Korea-only |
| Microdata | restricted (apply BOK) | ✅ via KCA portal |

KCA uniquely offers: per-market diagnosis (KCMEI, no OECD equivalent); citizenship + transaction capability; nationally representative 10,000 sample (4× larger than BOK); teen parallel; longitudinal CLI since 2013.

## Critical URLs

- CLI portal: https://www.kca.go.kr/home/sub.do?menukey=6171
- KCMEI portal: https://www.kca.go.kr/home/sub.do?menukey=6172
- CEI portal: https://www.kca.go.kr/home/sub.do?menukey=6173
- **데이터신청**: https://www.kca.go.kr/home/sub.do?menukey=6104
- 정책연구보고서: https://www.kca.go.kr/home/sub.do?menukey=6101
- 공공데이터 목록: https://www.kca.go.kr/kca/sub.do?menukey=5303
- 2025 data opening notice: https://www.kca.go.kr/home/sub.do?menukey=4003&mode=view&no=1004443598
- consumer.go.kr mirror: https://www.consumer.go.kr/user/bbs/consumer/1/800/bbsDataView/5126.do

KCA attachments are `.hwp`/`.hwpx`/`.pdf`; some download URLs are session-bound — always cite menukey landing page.

## EXPAND markers (verbatim)

- **LEAD: CEI 2026 (next quadrennial wave)** — WHY: 2022 + 4yr cadence implies 2026 field wave; questionnaire draft may already exist — ANGLE: search `site:kca.go.kr "2026 소비자역량지수" OR "제5차 소비자역량지수"`, monitor 공지사항 Q3-Q4 2026.
- **LEAD: KCMEI market-level microdata (1,000×40=40,000)** — WHY: largest and most underutilized; per-market switching behavior could anchor consumer-trust panel — ANGLE: apply via 데이터신청 for 2024 KCMEI SPSS; check multi-year panel structure 2015/2017/2019/2020/2021/2024.
- **LEAD: 소비자문제연구 vol.57 no.2 (2026-08)** — WHY: KCA-commissioned papers using 2025 CLI microdata will reveal variable schema/codebook structure before external access — ANGLE: monitor JAMS, kci.go.kr "소비자문제연구 제57권 제2호", DBpia/RISS for "소비생활지표 2025" starting July 2026.

DEAD END: direct webfetch of kca.go.kr menukey pages — "Transport error" (React/Vue SPA, JS-rendered); all content via Exa search highlights.
DEAD END: explicit numerical weight table for CEI 3 large-domain aggregation not on public portal — inside report PDFs only (오수진·이보한 2023).

## Claims supported

- CLAIM-A3-1: CLI 2025 individual-level microdata IS available via application (10 BD review, Excel/SPSS) — supports intent I4.3 (KCA accessibility).
- CLAIM-A3-2: CLI 2025 sample = 10,000 adults aged 20+ (multi-source verified) — refines user assumption; sample is CLI-only, not CEI.
- CLAIM-A3-3: KCA license forbids redistribution — affects governance (intent I5.1) — repo must NOT commit raw KCA data, only metadata/checksum.
