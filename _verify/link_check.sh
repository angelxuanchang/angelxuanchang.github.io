#!/bin/sh
# Gate 5: internal link/image/script check with html-proofer. Pre-existing
# problems are fine; only failures that the baseline doesn't have count.
# usage: link_check.sh BASE_DIR NEW_DIR [--external]
set -u
BASE=$1; NEW=$2; EXTRA=""
[ "${3:-}" = "--external" ] || EXTRA="--disable-external"
run() {
  bundle exec htmlproofer "$1" $EXTRA --allow-hash-href --ignore-missing-alt --no-enforce-https \
    --checks Links,Images,Scripts 2>&1 |
  awk -v root="$1/" '
    /^\* At / { loc=$3; sub(":[0-9]+:$", "", loc); sub("^" root, "", loc); next }
    loc != "" && NF > 0 { print loc ": " $0; loc="" }' |
  sed 's/^ *//' | sort | uniq -c
}
run "$BASE" > /tmp/lc_base.$$; run "$NEW" > /tmp/lc_new.$$
echo "failures in baseline (pre-existing): $(awk '{s+=$1} END{print s+0}' /tmp/lc_base.$$)"
echo "failures in new build:               $(awk '{s+=$1} END{print s+0}' /tmp/lc_new.$$)"
if diff /tmp/lc_base.$$ /tmp/lc_new.$$ > /tmp/lc_diff.$$; then
  echo "[OK  ] identical failure lists; no new broken links"; rc=0
else
  echo "[FAIL] failure lists differ (< baseline only, > new only):"; cat /tmp/lc_diff.$$; rc=1
fi
echo "--- pre-existing (count  page: message):"; cat /tmp/lc_base.$$
rm -f /tmp/lc_base.$$ /tmp/lc_new.$$ /tmp/lc_diff.$$
exit $rc
