#!/usr/bin/env bash
# Dismiss the four historic generic-secret alerts flagged by GitHub Secret Scanning.
#
# All four values were already rotated at their providers on 2026-11-18
# per security/SECURITY_FIXES_PLAN.md; verified absent from the current tree
# via `git grep` on each pattern. See SECURITY.md "Historic credential
# disposition" for the full rationale.
#
# Run this from a terminal with a `gh` login that holds the `security_events`
# scope (or a classic PAT exported as GH_TOKEN). The Sak-Family-Agent session
# agent cannot run it because its proxy blocks /secret-scanning/alerts.
#
# Usage: scripts/dismiss-historic-secret-alerts.sh
set -euo pipefail

REPO="siam-thai/sak-family-agent"

# Alert numbers from the screenshot (2026-12-02). Confirm by browsing to
# https://github.com/Siam-Thai/Sak-Family-Agent/security/secret-scanning?query=is%3Aopen+results%3Ageneric
# if any have shifted since this was written.
declare -A ALERTS=(
    [1]="used_in_tests"   # dXNlcjpwYXNz  (base64 of literal 'user:pass') — test fixture
    [2]="revoked"         # H9hhwS50qwx... — Mistral API key (deleted 2026-11-18)
    [3]="revoked"         # KGAT_0acf2e... — Kaggle API token  (expired 2026-11-18)
    [4]="revoked"         # ck_-tCxV37L... — Composio consumer key (revoked 2026-11-18)
)

for num in "${!ALERTS[@]}"; do
    resolution=${ALERTS[$num]}
    echo "Dismissing alert #$num as $resolution..."
    gh api -X PATCH "/repos/$REPO/secret-scanning/alerts/$num" \
        -f state=resolved \
        -f "resolution=$resolution" \
        -f resolution_comment="Rotated at provider 2026-11-18 per security/SECURITY_FIXES_PLAN.md; removed from tree; historic fingerprint baselined in .gitleaksignore."
done

echo "Done. Verify at https://github.com/$REPO/security/secret-scanning?query=is%3Aopen"
