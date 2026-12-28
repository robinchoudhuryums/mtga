#!/bin/sh
# SessionStart hook body (called from .claude/settings.json).
#
# The full pytest suite (~1-2 min in parallel, several times that in sequence) used to
# run on EVERY session resume; one long
# session resumed ~a dozen times and spent ~half an hour re-proving an unchanged
# tree. It also caught a real regression at startup once (the _printing_of DFC
# display bug greeted a resume as "1 failed"), so the tripwire must stay armed —
# the fix is to skip only when NOTHING the suite reads has changed:
#
#   sig = HEAD tree hashes of scripts/ + tests/ + Makefile/pytest.ini blobs,
#         and ONLY when the working tree is clean for those paths.
#
# On a green run the sig is stored (gitignored); a matching sig on the next start
# skips pytest and says so. Any edit under scripts/ or tests/ — committed or not —
# reruns the full suite. Deck/CSV edits alone do not, which is correct: the suite's
# fixtures are synthetic by design (C-07), and check_all (below, always run) is the
# gate that reads live data.
set -u
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

# A CRASH must be visible (BS11-55): `2>/dev/null` swallowed the traceback, so a broken
# gate simply printed no integrity line at all — which reads as "nothing to report".
# stderr stays out of the banner on a normal run (the soft warnings go there), but a
# non-zero exit with no `[card-library]` line is reported with the traceback's tail.
ca_err=$(mktemp 2>/dev/null || echo "/tmp/check_all.$$.err")
ca_line=$(python3 scripts/check_all.py --quiet 2>"$ca_err"); ca_rc=$?
[ -n "$ca_line" ] && echo "$ca_line"
case "$ca_line" in
    *"[card-library]"*) ;;
    *) if [ "$ca_rc" -ne 0 ]; then
           echo "[card-library] check_all CRASHED (exit $ca_rc) — run: python3 scripts/check_all.py"
           tail -3 "$ca_err"
       fi ;;
esac
rm -f "$ca_err"

if ! python3 -c 'import pytest' 2>/dev/null; then
    echo '[unit tests] pytest not installed — run: make test-units'
    exit 0
fi

SIG_FILE=".cycle/.tests-green-sig"
sig=""
if [ -z "$(git status --porcelain scripts tests Makefile pytest.ini 2>/dev/null)" ]; then
    sig=$(git rev-parse HEAD:scripts HEAD:tests HEAD:Makefile HEAD:pytest.ini 2>/dev/null | tr '\n' ' ')
fi

if [ -n "$sig" ] && [ -f "$SIG_FILE" ] && [ "$(cat "$SIG_FILE")" = "$sig" ]; then
    echo "[unit tests] unchanged since last green run — skipped (rm $SIG_FILE to force)"
    exit 0
fi

# In parallel when pytest-xdist is installed; without it the same suite runs in sequence.
par=""
python3 -c 'import xdist' 2>/dev/null && par="-n auto --dist loadfile"
# shellcheck disable=SC2086  # $par is a list of flags, or nothing
result=$(python3 -m pytest $par 2>&1 | grep -aE '[0-9]+ (passed|failed|error)' | tail -1)
echo "[unit tests] $result"
case "$result" in
    *failed*|*error*) rm -f "$SIG_FILE" ;;
    *passed*) [ -n "$sig" ] && printf '%s' "$sig" > "$SIG_FILE" ;;
esac
exit 0
