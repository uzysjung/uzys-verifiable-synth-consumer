# Wave 1 — A10 PIPA Governance (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_570f52f3` / session `ses_0780dadb5ffexXi8F5nE1I1UMw`
- **Duration**: 6m 44s
- **Status**: complete (output truncated at end; core content captured)

## Bottom line

**Synthetic consumer data is IN PIPA scope by default**. Exits only via PIPC deliberation committee assessment per the **December 2024 PIPC 합성데이터 생성·활용 안내서**. Raw Korean public-agency microdata may NEVER be redistributed (commit to git etc.) under 통계법 Art 39/41(3). The project must adopt a "store provenance + process, not data" safe-harbor pattern.

## A. PIPA scope

### A.1 Personal info definition — PIPA Art 2(1)

Three prongs:
- (a) Info identifying individual by name, RRN, image, etc.
- (b) Info that "may be easily combined" with other info to identify — **relational/mosaic test**
- (c) Pseudonymized info incapable of identifying without restoration info

Prong (b) mirrors GDPR Recital 26 "all means reasonably likely."

### A.2 Synthetic data falls under PIPA — YES, by default

- **PIPC "합성데이터 생성·활용 안내서" 18 Dec 2024** ([press release](https://www.pipc.go.kr/eng/user/ltn/new/noticeDetail.do?bbsId=BBSMSTR_000000000001&nttId=2749)):
  - Synthetic = personal info **by default**
  - **5-phase procedure**: ① 사전준비 → ② 합성데이터 생성 → ③ 안전성 및 유용성 검증 → ④ 심의위원회 평가 → ⑤ 활용 및 안전한 관리
  - "Synthetic data intended to be shared with the general public… can be used as **anonymized data (익명정보)** after carrying out assessments by the deliberation committee"
  - **Voluntary** guidelines but only PIPC-issued benchmark
- **PIPC 합성데이터 생성 참조모델** May 2024 — 5 sector exemplars (oral images, helmet images, blood-glucose, telco membership, corporate shareholder)

**Implication**: A "synthetic consumer population" is NOT automatically outside PIPA. Treating it as exempt because "records are fake" contradicts PIPC framing.

### A.3 가명정보 (Pseudonymous) regime — PIPA Arts 28-2 to 28-7

| Article | Content |
|---|---|
| 28-2(1) | Pseudonymous may be processed **WITHOUT consent** for **statistical, scientific-research, public-interest archiving** only |
| 28-2(2) | Third-party provision: must not include info usable to identify individual |
| 28-3 | **Cross-controller combination MUST go through 전문기관** designated by PIPC |
| 28-4 | Technical/organisational/physical safety measures; restoration info separately; processing records kept |
| 28-5 | **PROHIBITED**: processing pseudonymous for purpose of identifying individual |
| 28-6 | **Penalty**: up to **3% of total sales** or **₩400M**, whichever greater |
| 28-7 | Scope exclusion — many PIPA provisions don't apply |

**Pseudonymous ≠ anonymous.** Pseudonymous still personal info under Art 2(1)(c). Anonymous (익명정보) outside PIPA entirely — bar is deliberation committee assessment.

가명정보 처리 가이드라인 (latest rev March 2026; original 24 Sep 2020, amended Apr 2022): 5-step procedure (목적 설정 → 위험성 검토 → 가명처리 → 적정성 검토 → 안전한 관리).

### A.4 비식별조치 가이드라인 2016 — SUPERSEDED

Pre-2020 standard; 4-step (사전검토 → 비식별 조치 → 적정성 평가 → 사후 관리). **Stage 3 mandated k-anonymity**. JKSCI paper (journal.kci.go.kr/jksci/archive/articlePdf?artiId=ART002851459) confirms.

2022 가이드라인 PDF explicit: *"「개인정보 비식별조치 가이드라인」('16)은 더 이상 현행법에 따른 가이드라인이 아니므로 활용하지 않음"* — 2016 superseded; 2020+ requires 위험도 측정 (no fixed k).

### A.5 KISA toolkits

- **"데이터 맥락 기반 가명익명처리 절차 개선 및 실증 용역" 2020** ([kisa.or.kr/201/form?postSeq=12027](https://www.kisa.or.kr/201/form?lang_type=KO&page=1&postSeq=12027))
- Structure: 비식별 조치 기본 → 가명·익명 프레임워크 → 처리 절차/방법 → 적정성 평가 → 결합전문기관 반출심사 → 실증 (CDM medical with Asan Hospital)
- **개인정보 위험도 분석 기준 및 해설서 (2020.12, PIPC)** — quantitative risk-analysis standard under PIPA Art 24(3), Art 29 + 시행령 Art 30

## B. Re-identification risk for synthetic populations

### B.1 Why "records are fake" ≠ safe

1. **Attribute-combination singling out**: synthetic record's rare quasi-identifier tuple (age+ZIP+gender+income band) can match real person → infer sensitive attrs. **Rocher, Hendrickx & de Montjoye 2019** *Nature Communications* 10:3069:
   - **99.98% of Americans** re-identified with **15 demographic attributes**, even heavy sub-sampling
   - Generative model predicts correctness AUC 0.84-0.97; FDR <6.7% at 95% confidence
   - **"Seriously challenges GDPR anonymization standards"**
   - **Sweeney**: 87% US population from ZIP + gender + DOB alone (Korea's RRN sharper)

2. **Membership inference**: model trained on real microdata leaks whether specific individual was in training set. **Stadler, Troncoso & Chatzikokolakis 2022** "Synthetic Data — Anonymisation's Stern Guardian or a Trojan Horse?" — synthetic vulnerable; being "synthetic" not defense.

### B.2 k-anon, l-diversity, t-closeness for synthetic

- **k-anonymity** (Samarati & Sweeney 1998): quasi-id tuple ≥ k records; doesn't protect attribute disclosure. Attacks: homogeneity, background-knowledge, downcoding (Cohen USENIX 2022). NP-hard; weak on high-dim (Aggarwal 2005).
- **l-diversity** (Machanavajjhala 2007): k-group ≥ l well-represented sensitive values
- **t-closeness** (Li, Li & Venkatasubramaniam 2007): group's sensitive distribution within EMD t of global. Strongest, most utility-destroying.

For synthetic: shift to **population uniqueness (Rocher method), membership-inference success rate, DCR (distance to closest record), NNDR (nearest-neighbor distance ratio)**. PIPC 2024 Phase 3 asks for "safety and utility metrics" — these are them. **DP (ε)** is strongest formal guarantee.

### B.3 통계청 small-cell suppression

- Rules-based SDC: minimum cell-count **5 or 10** (Ritchie 2022 "10 is the safest number")
- Tools: **τ-Argus, sdcTable** ([github.com/sdcTools/tauargus](https://github.com/sdcTools/tauargus)), **SACRO** ([github.com/AI-SDC](https://github.com/AI-SDC))
- MDIS terms: **복제 및 대여 금지, 통계목적 이외 사용 금지, 개별 자료에 의거 알게 된 사항 누설 금지** (incl. via linkage)

## C. Redistribution rights

### C.1 MDIS licensing tiers

| Tier | Cost | Redistribution? |
|---|---|---|
| 공공용 Download | Free | **No** — 복제·대여 금지 |
| 온라인분석 | Free | Output only, SDC-governed |
| 인가용 RAS | Paid (₩20K/MB+) | No raw data leaves enclave |
| 인가용 SDC | Paid | Same |
| 주문형 | Paid | Output only |

**통계법 Art 39, 41(3) + 시행령 Art 48(2)**: violation = **up to 3 years imprisonment or ₩10M fine** + ₩1M 과태료 + service suspension.

**Bottom line**: even 공공용 (free, de-identified) MDIS microdata **may NOT be re-published**. "Free to download" ≠ "free to redistribute."

### C.2 KISDI/KCA/NIA — same pattern

- All under 공공데이터 제공 이용법 framework
- Terms typically distinguish 학술연구용 from 영리목적
- Almost universally forbid microdata redistribution; only aggregates/metadata may be re-published
- Exact clause must be read per dataset

### C.3 데이터 3법 (effective 5 Aug 2020)

1. **PIPA** — introduced 가명정보 (Arts 28-2~28-7); elevated PIPC
2. **Network Act** (정보통신망법) — info-comm privacy folded into PIPA; residual governs security/breach
3. **Credit Information Act** (신용정보법) — FSC parallel pseudonymization guideline (6 Aug 2020)

Created lawful basis for pseudonymous processing without consent. **Did NOT create redistribution right** for public-agency microdata.

### C.4 Raw microdata on GitHub

**NO.** Given (i) 통계법 redistribution prohibition, (ii) agency EULAs, (iii) re-identifiability (Rocher, Sweeney), **committing raw Korean public-agency microdata to public/private GitHub is unsafe legally and technically.** Private repo also risky if collaborators exceed licensee count or repo later made public.

## D. Safe-harbor pattern (concrete for this project)

```
repo/
├── DATA_CATALOG.md          # source URL, license, redistributable flag per dataset
├── data/.gitignore          # ignores *.csv *.parquet *.db etc
├── scripts/
│   ├── fetch/<dataset>.sh   # download script
│   └── checksum/<dataset>.sha256
└── checks/verify_data.sh    # recompute sha256, compare to committed, fail on mismatch
```

Committed: scripts, checksums, metadata, transformation code, license headers.
Local-only (gitignored): actual microdata + derived synthetic populations.
Verification: contributor runs verify_data.sh — downloads, recomputes checksum, confirms identity — **without data entering git**.

Same pattern as ML reproducibility repos (DVC); only pattern that survives 통계법 audit.

## E. Comparable regimes

| Dimension | Korea (PIPA) | EU (GDPR) | US (HIPAA) |
|---|---|---|---|
| Personal-data test | Art 2(1)(b) "easily combined" | Recital 26 "all means reasonably likely" | "Identifiable" — case law |
| Pseudonymous | Still personal; processing allowed w/o consent for stats/research/archival | Still personal; reduced duties | Not a HIPAA category |
| Anonymous exit | 익명정보 via deliberation committee | Case-by-case Recital 26 test | Safe Harbor 18 IDs OR Expert Determination |
| Synthetic data | In PIPA by default; exits via committee | Case-by-case (likely in scope per Rocher) | In scope unless Expert Det. clears |
| Cross-controller combination | Mandatory 전문기관 | Controller's responsibility | Not regulated |
| Penalty | Up to 3% revenue or ₩400M | Up to 4% global turnover | Not directly |

Korea **stricter than HIPAA** (no statutory 18-identifier checklist) and **comparable to GDPR** on relational test, but adds **전문기관 gatekeeper** and **synthetic-data-specific deliberation pathway**.

## 10-RULE governance protocol for `uzys-verifiable-synth-consumer`

1. **No raw Korean public-agency microdata in git, ever** — 통계법 Art 39, 41(3)
2. **DATA_CATALOG.md with license header per dataset** — source URL, access tier, "redistributable: NO" for all MDIS/KISDI/KCA/NIA, checksum path, statutory basis
3. **Checksum-verified, not redistributed** — verify_data.sh fails loud on mismatch
4. **Treat every synthetic population as PIPA-scope until cleared** — PIPC Dec 2024 합성데이터 가이드라인; RISK_ASSESSMENT.md per dataset; Phase-3 metrics (population uniqueness, DCR/NNDR, membership-inference, ε if DP)
5. **Quasi-identifier hygiene on published synthetic** — PIPA Art 2(1)(b); generalise 주소→시/도, 생년월일→5-yr band; population uniqueness ≤ 0.10; min synthetic group k ≥ 5
6. **No 주민등록번호, ever, in any form** — 주민등록법 Art 23; PIPA 고유식별정보
7. **Cross-controller combination via 전문기관** — PIPA Art 28-3
8. **Purpose limitation documented** — PIPA Art 28-2(1) limits to 통계작성/과학적 연구/공익적 기록보존
9. **Flag-and-halt on ambiguity** — PIPA Art 28-5; AGENTS.md Rule 12 (fail loud)
10. **Pseudonymized data, if local, gets Art 28-4 treatment** — encryption-at-rest, access log, separate keystore

## EXPAND markers (partial — output truncated)

- **LEAD: PIPC 2024 synthetic-data guideline — sector-specific exemplars (5 reference datasets)** — WHY: telco membership exemplar directly applicable to consumer simulation — ANGLE: fetch the 5 exemplar documents from 가명정보 지원 플랫폼 (dataprivacy.go.kr).
- **LEAD: PIPC deliberation committee operational procedure** — WHY: synthetic → 익명정보 transition requires committee approval; need exact submission requirements, timeline, rejection criteria — ANGLE: search 심의위원회 합성데이터 평가 절차 on pie.go.kr.
- **LEAD: 전문기간 list and onboarding requirements** — WHY: cross-source combination (e.g., MDIS + KISDI + private CRM) requires designated institution — ANGLE: search 결합전문기관 지정 현황 PIPC.

(Full EXPAND markers in original session output, partially truncated in retrieval.)

## Claims supported

- CLAIM-A10-1: Synthetic consumer data is IN PIPA scope by default; exits only via PIPC deliberation committee (Dec 2024 guidelines) — strongly affects I5.1 governance.
- CLAIM-A10-2: Raw Korean public-agency microdata CANNOT be redistributed to git under 통계법 Art 39/41(3) — strongly affects repo design.
- CLAIM-A10-3: Safe-harbor pattern = "store provenance + process, not data" with checksum verification — concrete implementation for project.
- CLAIM-A10-4: Rocher 2019 Nature Comm (99.98% re-id with 15 attrs) is the keystone evidence — published synthetic population MUST compute population uniqueness + DCR + NNDR before release.
- CLAIM-A10-5: Korea's regime is stricter than HIPAA and comparable to GDPR with institutional gatekeeper (전문기관) — affects cross-border collaboration.
