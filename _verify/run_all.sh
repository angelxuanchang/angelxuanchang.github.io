#!/bin/sh
# Run every migration check (MIGRATION_PLAN.md §6).
#   _verify/run_all.sh local   build _site and compare it with the Docpad baseline
#   _verify/run_all.sh live    compare https://angelxuanchang.github.io with the baseline and _site
# First run: python3 -m venv _verify/.venv && _verify/.venv/bin/pip install beautifulsoup4 html5lib playwright pillow
#            && _verify/.venv/bin/playwright install chromium && bundle install
set -u
cd "$(dirname "$0")/.."
MODE=${1:-local}
PY=_verify/.venv/bin/python
LIVE=https://angelxuanchang.github.io
if [ ! -d _verify/baseline ]; then
  mkdir -p _verify/baseline && git archive docpad-final-build | tar -x -C _verify/baseline
fi
fail=0
step() { echo; echo "=================== $1"; }
step "build";        bundle exec jekyll build -q || exit 1
step "fixed baseline"; (cd _verify && ../$PY make_fixed_baseline.py baseline baseline_fixed) || fail=1
if [ "$MODE" = live ]; then
  NEW=$LIVE
  step "live files and hotlinks"; (cd _verify && ../$PY compare_live.py ../_site "$LIVE") || fail=1
else
  NEW=_site
  step "inventory (Gate 2)";   $PY _verify/compare_inventory.py _verify/baseline _site || fail=1
  step "links (Gate 5)";       _verify/link_check.sh _verify/baseline_fixed _site || fail=1
fi
step "page structure (Gate 4)"; $PY _verify/compare_html.py _verify/baseline "$NEW" || fail=1
step "behavior (Gate 5)";       (cd _verify && ../$PY check_js.py baseline "$( [ "$NEW" = _site ] && echo ../_site || echo "$NEW")") || fail=1
step "visual (Gate 5)";         (cd _verify && ../$PY screenshots.py baseline_fixed "$( [ "$NEW" = _site ] && echo ../_site || echo "$NEW")") || fail=1
echo
[ $fail = 0 ] && echo "ALL CHECKS PASSED ($MODE)" || echo "SOME CHECKS FAILED ($MODE)"
exit $fail
