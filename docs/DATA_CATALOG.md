# DATA_CATALOG — Korean Official Microdata Sources

**Per A10 governance Rule 2**: every dataset must have an entry here with source URL, access tier, license, redistribution flag, checksum path, and statutory basis.

**Per A10 governance Rule 1**: raw microdata MUST NOT enter git. Only download scripts (in `scripts/ingestion/`) + SHA-256 checksums (in `scripts/checksum/`) + this catalog metadata are committed.

---

## Catalog summary

| # | Source | Latest year | Sample | Access | Redistribution |
|---|---|---|---|---|---|
| 1 | MDIS 인구주택총조사 | 2024 (전수), 2015 (표본), 2024 (패널) | 전수 ~20M HH / 표본 ~5M HH | 공공용 free (login) | ❌ Forbidden |
| 2 | MDIS 가계동향조사 (HIES) | 2024 | 7,200 HH/월 | 공공용 free | ❌ Forbidden |
| 3 | MDIS 가계금융복지조사 (SHFLC) | 2024 | 2만여 HH | 공공용 free | ❌ Forbidden |
| 4 | MDIS 사회조사 | 2025 | ~5,000-6,000 HH | 공공용 free | ❌ Forbidden |
| 5 | MDIS 생활시간조사 (KTUS) | 2024 | 12,750 HH / ~25,000 ind | 공공용 free | ❌ Forbidden |
| 6 | KISDI 한국미디어패널 | 2025 | 3,956 HH / 8,411 ind | Email + purpose, immediate | ❌ Forbidden |
| 7 | KCA 소비생활지표 (CLI) | 2025 | 10,000 adults | 10-day application | ❌ Forbidden |
| 8 | KCA 소비자시장평가지표 (KCMEI) | 2024 | ~40,000 (40 markets × 1,000) | 10-day application | ❌ Forbidden |
| 9 | KCA 소비자역량지수 (CEI) | 2022 | 4,000 adults + 4,976 teen | 10-day application | ❌ Forbidden |
| 10 | NIA 디지털정보격차 실태조사 | 2025 | 15,000 ind (7 groups) | data.go.kr XLSX free | ❌ Commercial forbidden |

**Common rule**: NONE of the 10 datasets may be redistributed. Each researcher must register individually and download their own copy. Synthetic outputs derived from these are PIPA-scope by default (PIPC Dec 2024).

---

## Entry 1: MDIS 인구주택총조사

- **기관**: 국가데이터처 (MDS), 운영 한국통계진흥원 (KSPI)
- **조사명**: 인구주택총조사 (Population and Housing Census)
- **조사연도**: 2024 (전수, annual register-based), 2015 (표본, quinquennial)
- **모집단**: 대한민국 영토 내 모든 내·외국인 및 주택 (예외: 3개월 이상 해체 거주자, 외교관, 주한 외국 군인 + 가족)
- **표본추출**: combined census since 2015; 전수 = 행정등록 (annual); 표본 = 20% 조사구, ~5M HH / 5년
- **표본 수**: 전수 ~20M HH; 표본 ~5M HH
- **조사 방식**: 표본 = 가구방문 면접; 전수 = 등록센서스 (행정자료 연계)
- **가중치 제공**: ✅ 설계 가중값 (1/p); 2% sample = ~50/HH; 전수 = weight 1
- **마이크로데이터**: 가구 + 개인 + 주택 + 패널 (2017-2024)
- **파일 형식**: CSV/TAB + SAS/SPSS/Stata/R read scripts; DDI/DDI3 메타데이터
- **접근 방법**: ONE-ID 등록 (KOSIS 통합회원) → 로그인 → 이용목적 입력 → 즉시 다운로드 (공공용 tier)
- **이용 조건**: 통계법 시행령 제48조 + 국가통계 자료제공 및 이용에 관한 규정 제17조
  - 허위 작성 / 누설 / 통계목적 외 사용 / 미파기 / 무단 공유복제 금지
  - 재배포: ❌ 금지
  - 인용: DOI 10.23333/PN.xxxxx
- **라이선스**: 공공용 free (SDC 처리, PII 제거); 인가용 RAS/SDC paid (보안서약서)
- **업데이트 주기**: 전수 annual, 표본 quinquennial
- **품질 한계**: SDC 적용으로 일부 cell-suppression; 인가용 tier에서만 finer detail
- **시스템 용도**: Population Layer (age, sex, region, household, dwelling)
- **원문 URL**: https://mdis.mods.go.kr/infoData/detailData.do?statsConfmNo=101001
- **다운로드 일시**: _pending Phase C ingestion_
- **파일 checksum**: _pending Phase C ingestion_

---

## Entry 6: KISDI 한국미디어패널

- **기관**: 정보통신정책연구원 (KISDI)
- **조사명**: 한국미디어패널조사 (Korea Media Panel Survey, KMP/KMPS)
- **조사연도**: 2025 (16차년도)
- **공표일**: 2025-12-31
- **모집단**: 만 6세 이상 가구원, 전국 17 시도
- **표본추출**: 층화 2단 PPS 계통추출; 56 strata; 조사구=PSU, 가구=SSU, ~10 HH/tract
- **표본 수**: 3,956 가구 / 8,411 개인 (2025)
- **조사 방식**: 가구방문 1:1 면접 + 3-day media diary
- **가중치 제공**: ✅ 3 types — 횡단면 (cross-sectional), 종단 (longitudinal), 통합패널 (7차년도=2016 기준)
- **마이크로데이터**: 가구 / 개인 / 다이어리 세로 / 다이어리 가로 / 통합 (5 components)
- **파일 형식**: SPSS .sav, Stata .dta (Stata 13 — unicode translate for 14+), CSV
- **접근 방법**: 항목별 다운로드 페이지 → email + use-purpose consent popup → 즉시 다운로드
  - URL: https://stat.kisdi.re.kr/kor/dataset/rdssListPage.html?menuId=2010135&rootId=2010002
- **이용 조건**: 공공누리 제2유형 (Korea Open Government License Type 2)
  - 영리 사용 ✅, 변경 ✅, 재배포 ✅ (단, 동일 라이선스 하에서만)
  - 출처 표시: "한국미디어패널조사" 필수
  - 서브라이선싱: ❌ 금지
- **라이선스**: 공공누리 제2유형 (공공데이터표준)
- **업데이트 주기**: annual (since 2010)
- **품질 한계**: 코드북 PDF가 JavaScript-gated popup 뒤에 있어 변수명 직접 크롤링 불가 (등록 후 열람)
- **시스템 용도**: Digital Behavior Layer anchor (OTT, device ownership, payment, subscription, 기술 수용도)
- **원문 URL**: https://stat.kisdi.re.kr
- **다운로드 일시**: _pending Phase C ingestion_
- **파일 checksum**: _pending Phase C ingestion_
- **주의**: 프로젝트 초기 가정 "가구/가구원/개인/어린이 4축"은 KISDI에 부적용. 실제 구조는 위 5 components.

---

## Entry 7: KCA 소비생활지표 (CLI)

- **기관**: 한국소비자원 (Korea Consumer Agency, KCA)
- **조사명**: 한국의 소비생활지표 (Consumption Life Indicators in KOREA)
- **조사연도**: 2025
- **공표일**: 2026-04-22 (1,108pp 보고서)
- **모집단**: 전국 20세 이상 성인 남녀
- **표본추출**: 성·연령·지역별 인구비례 다단계층화추출법
- **표본 수**: 10,000 adults (4 sources confirmed: 연합뉴스, 뉴시스, 비즈월드, 대한급식신문)
- **조사 방식**: 1:1 대면 면접조사
- **가중치 제공**: 보고서 제2장 제1절에 documented (보고서 PDF에서 확인)
- **마이크로데이터**: 개인 응답 데이터 — Excel 또는 SPSS 파일로 제공
- **파일 형식**: Excel, SPSS
- **접근 방법**: 데이터신청 portal (https://www.kca.go.kr/home/sub.do?menukey=6104)
  - 활용계획서 제출 → KCA 내부 심사 (학술/정책 목적 only) → 영업일 10일 이내 이메일 결정
- **이용 조건**: 
  - 필수 출처 표시: "한국소비자원의 ○○데이터를 활용하였음"
  - 사용 목적 제한: 학술 및 정책연구 only (상업적 사용 배제)
  - 재배포: ❌ 금지 (연구자마다 개별 신청 필요)
- **라이선스**: KCA 이용약관 (공공데이터 제공 이용법 기반)
- **업데이트 주기**: biennial (홀수 연도: 2013, 2015, 2017, 2019, 2021, 2023, 2025)
- **품질 한계**: KCA portal이 JS-rendered SPA → 직접 webfetch 어려움; 메뉴 페이지를 통한 접근 필요
- **시스템 용도**: Service Decision Layer (consumer problem experience, channel usage, 구독 경험, 지속가능소비)
- **원문 URL**: https://www.kca.go.kr/home/sub.do?menukey=6171
- **다운로드 일시**: _pending Phase C ingestion + 10-business-day review_
- **파일 checksum**: _pending Phase C ingestion_
- **연락처**: 정책연구실 소비자시장연구팀 지표 담당자 / 043-880-5685 / clik@kca.go.kr

---

## Entry 10: NIA 디지털정보격차 실태조사

- **기관**: 한국지능정보사회진흥원 (NIA), 디지털접근성팀
- **조사명**: 디지털정보격차 실태조사 (Digital Divide Survey)
- **조사연도**: 2025
- **공표일**: 2026-03-27 (NIA board)
- **모집단**: 전국 17 시도 거주자 (7 groups: 일반국민, 장애인, 저소득, 농어민, 북한이탈주민, 결혼이민자, 장노년층)
- **표본추출**: 층화 다단 cluster; 2018년에 전면 재설계 (pre-2018 비교 불가)
- **표본 수**: 15,000 (일반 7,000 + 2,300 노년; 장애 2,200; 저소득 2,200; 농어민 2,200; 북한이탈 700; 결혼이민 700)
- **조사 방식**: 1:1 대면 면접 household visit; TAPI since 2021
- **가중치 제공**: 설계 + 무응답 + 사후층화
- **마이크로데이터**: ✅ 개별 응답 데이터 (2개 경로)
  - **Path A**: data.go.kr XLSX (즉시, free, 비상업)
  - **Path B**: MDIS subgroup별 파일 (2016-2024 annual)
- **파일 형식**: XLSX (codebook 포함)
- **접근 방법**:
  - Path A (data.go.kr): https://www.data.go.kr/data/15038422/fileData.do — login + 다운로드
  - Path B (MDIS): ONE-ID 등록 후 subgroup별 파일 다운로드
- **이용 조건**: 공공저작물 제2유형 (출처표시, 상업적 이용금지)
- **라이선스**: 공공저작물 제2유형 (data.go.kr) / 공공용 (MDIS)
- **업데이트 주기**: annual
- **품질 한계**: 핵심 25항목 battery는 안정적이나, 부록의 AI 항목 등은 rotating (연도별 코드북 확인 필요)
- **시스템 용도**: Digital Behavior Layer anchor (디지털 역량 14항목: PC 7 + 모바일 7)
- **원문 URL**: https://www.nia.or.kr/site/nia_kor/ex/bbs/List.do?cbIdx=81623
- **다운로드 일시**: _pending Phase C ingestion_
- **파일 checksum**: _pending Phase C ingestion_
- **주의**:
  - KISA 보안/개인정보 서비스와 혼동 금지 (별도 survey)
  - NIA 지능정보사회 이용자 패널조사와 혼동 금지 (별도 34-item Likert, 황용석 2022)

---

## Anchor Dataset 선정 근거

**Anchor**: KISDI 한국미디어패널 + NIA 디지털정보격차 (combination)

이유:
1. **개인 단위 인터넷 이용 원자료로 가장 풍부** — KISDI는 OTT/SNS/구독/e-commerce/디지털 역량 항목 광범위; NIA는 14개 디지털 역량 task 항목 (PC 7 + 모바일 7)으로 역량 측정 표준
2. **바로 다운로드 가능** — KISDI는 email+목적 즉시; NIA는 data.go.kr XLSX 즉시 (신청 없이)
3. **시계열 가능** — KISDI 2010-2025 (16년 패널); NIA 2016-2024 (annual, 2018 redesign 주의)
4. **가중치 잘 정리** — KISDI는 3가지 가중치 (횡단/종단/통합) 제공; NIA는 설계+무응답+사후층화
5. **MDIS와 보완적** — MDIS 5개 조사는 Population Layer (demographics, household, income) 강화; KISDI+NIA는 Digital Behavior Layer 강화

**Validation datasets**: MDIS 인구주택총조사 전수 + 가계금융복지조사 (별도 holdout 검증용)

---

## Governance checklist (per A10 10-rule protocol)

각 dataset 신규 도입 시 확인:

- [ ] `DATA_CATALOG.md`에 entry 추가
- [ ] `config/data_sources.yaml`에 source URL + license + access tier 추가
- [ ] `scripts/ingestion/{source}.sh` download script 작성
- [ ] `scripts/checksum/{source}.sha256` checksum file 커밋
- [ ] `data/.gitignore`가 해당 형식 차단 확인 (*.csv, *.parquet, *.sav, *.dta)
- [ ] 활용목적 (이용목적 입력용) 사전 정의 — "인공 데이터 생성 모델 훈련을 위한 분포 추정"
- [ ] `RISK_ASSESSMENT.md` (합성 데이터 공개 시)
- [ ] 출처 표시 템플릿 작성 ("○○ 데이터를 활용하였음")
- [ ] foreigner 제한 여부 확인 (MDIS: 한국 거주 + 한국 기관 필수)
- [ ] 라이선스 불명확 시 flag-and-halt (이슈 등록, 데이터 사용 중지)

## Cross-reference

- `config/data_sources.yaml` — machine-readable source registry
- `docs/METHODOLOGY.md` — how data is used in synthetic generation
- `docs/VALIDATION_PROTOCOL.md` — how synthetic output is validated against holdout
- `.omo/ulw-research/20260722-104725/wave-1-deep-A1-mdis.md` — full A1 research
- `.omo/ulw-research/20260722-104725/wave-1-deep-A2-kisdi.md` — full A2 research
- `.omo/ulw-research/20260722-104725/wave-1-deep-A3-kca.md` — full A3 research
- `.omo/ulw-research/20260722-104725/wave-1-deep-A4-nia.md` — full A4 research
