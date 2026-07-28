#!/usr/bin/env bash
# KCA 한국소비자원 ingestion script — manual procedure scaffold.
#
# KCA is the slowest source: 10-business-day internal review of the
# utilization plan before any data is released.

set -euo pipefail

DESTINATION="${1:-data/raw/kca_consumer_indicators}"

cat <<'PROCEDURE'
1. 한국소비자원 데이터신청 포털 접속 + 회원가입
   https://www.kca.go.kr/home/sub.do?menukey=6104

2. 데이터셋 선택 (학술 및 정책연구 목적 ONLY)
   소비생활지표_CLI:       2013, 2015, 2017, 2019, 2021, 2023, 2025
   소비자시장평가지표_KCMEI: 2015-2024 annual
   소비자역량지수_CEI:      2010, 2014, 2018, 2022

3. 활용계획서 (Utilization Plan) 제출

4. KCA 내부 심사 대기 (영업일 10일 이내 이메일 결정 통보)

5. 승인 시 Excel 또는 SPSS 파일 이메일 전송
PROCEDURE

echo ""
echo "Move approved files into: ${DESTINATION}/{indicator}/{year}/"
echo "Then record checksums: scripts/checksum/kca_consumer_indicators.sha256"
