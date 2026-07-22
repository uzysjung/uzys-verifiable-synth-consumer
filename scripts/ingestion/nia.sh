#!/usr/bin/env bash
# NIA 디지털정보격차 실태조사 ingestion script — manual procedure scaffold.
#
# NIA is the easiest source: data.go.kr XLSX is free, no auth required
# (공공저작물 제2유형 — non-commercial use only).

set -euo pipefail

DESTINATION="${1:-data/raw/nia_digital_divide}"

cat <<'PROCEDURE'
1. data.go.kr 데이터셋 페이지 접속
   https://www.data.go.kr/data/15038422/fileData.do
   License: 공공저작물 제2유형 (출처표시, 상업적 이용금지)

2. 파일 다운로드 (XLSX, 코드북 포함)

3. (선택) MDIS 인가용 RAS 원격접근 신청
   ₩80만원/년 — 더 세밀한 변수 (7 files/year per stratum)
PROCEDURE

echo ""
echo "Move downloaded files into: ${DESTINATION}/{year}/"
echo "Then record checksums: scripts/checksum/nia_digital_divide.sha256"
