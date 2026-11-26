#!/bin/zsh
# PAID. Loads the API key from .env and runs run_all.py --confirm-paid with the arguments given.
# Safe to run again after a crash or Ctrl-C: finished CSV rows and finished labels are skipped.
cd "${0:A:h}/../.." || exit 1
set -a; source .env; set +a
unset OPENAI_BASE_URL
# Upstream breaks exact ties at the top-k phrase cut by set order, which follows the string hash seed.
# Pinning it makes the run repeatable and gives every config in the run the same tie-break.
export PYTHONHASHSEED=0
echo "started: $(date)   args: $*"
# -i blocks idle sleep, -s blocks system sleep on AC power. Neither survives a closed lid on battery.
exec caffeinate -is .venv/bin/python -u experiments/supersession/run_all.py --confirm-paid "$@"
