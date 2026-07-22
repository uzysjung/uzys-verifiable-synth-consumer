#!/usr/bin/env bash
# MDIS ingestion script — manual procedure scaffold.
#
# MDIS requires ONE-ID login (KOSIS 통합회원) and binds downloads to a
# 7-day expiry with a 2-download cap. There is no programmatic API; this
# script exists to document the manual procedure and (optionally) to move
# files into the canonical layout after download.
#
# Run `uzys download-data --source mdis` for the rendered checklist.

set -euo pipefail

DESTINATION="${1:-data/raw/mdis}"

cat <<'PROCEDURE'
1. ONE-ID 회원가입 (KOSIS 통합회원)
   https://kosis.kr/oneid/cmmn/login/MemberType.do?SYS_CD=M
   Requires: Korean 휴대폰 or I-PIN (bound to RRN-equivalent)

2. MDIS 포털 로그인 → 주제별/기관별 데이터 카탈로그 진입
   https://mdis.kostat.go.kr

3. 데이터셋 선택
   https://mdis.kostat.go.kr/ofrData/selectClsOfrData.do?curMenuNo=UI_POR_P9210
   Available: 인구주택총조사, 가계동향조사, 가계금융복지조사, 사회조사, 생활시간조사

4. 활용목적서 작성 + 결약
   통계법 시행령 제48조 위반 시 최대 3년 징역 또는 ₩10M 벌금

5. 다운로드 (최대 2회, 첫 다운로드 후 7일 내 만료)
PROCEDURE

echo ""
echo "Move downloaded files into: ${DESTINATION}/{year}/"
echo "Then record checksums: scripts/checksum/mdis.sha256"
