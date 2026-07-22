#!/usr/bin/env bash
# KISDI 한국미디어패널 ingestion script — manual procedure scaffold.
#
# KISDI offers immediate download after email + use-purpose consent popup.
# 16 years of panel data (2010-2025) × 5 components × 3 formats.

set -euo pipefail

DESTINATION="${1:-data/raw/kisdi_media_panel}"

cat <<'PROCEDURE'
1. KISDI 회원가입 (이메일 인증)
   https://stat.kisdi.re.kr

2. 학술 목적 이메일 신청 (use-purpose consent popup 통과)
   https://stat.kisdi.re.kr/kor/contents/ContentsList.html?sub_div=D&subject=MICRO10

3. 데이터셋 선택 (5 components × 16년 2010-2025)
   https://stat.kisdi.re.kr/kor/dataset/rdssListPage.html?menuId=2010135&rootId=2010002
   Components: 가구 / 개인 / 다이어리 세로 / 다이어리 가로 / 통합
   Formats:    SPSS .sav / Stata .dta (Stata 13 호환) / CSV

4. 다운로드 → 영구 보관 가능 (재다운로드도 자유로움)
PROCEDURE

echo ""
echo "Move downloaded files into: ${DESTINATION}/{year}/"
echo "Then record checksums: scripts/checksum/kisdi_media_panel.sha256"
