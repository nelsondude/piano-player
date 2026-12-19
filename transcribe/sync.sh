#!/bin/zsh
# On the MacBook: every ten minutes, collect finished songs and rebuild the site's files. Publishes when 15 or more are new.
cd ${0:h}/..; catalog=web/public/songs/catalog.json; mkdir -p .local/transcribe; live=.local/transcribe/live-count
count() { python3 -c "import json;print(len(json.load(open('$catalog'))))" }
[ -f $live ] || count > $live
while true; do
  last=$(ssh -o ConnectTimeout=10 m1max 'tail -1 piano-library/work.log')
  if PYTHONPATH=. uv run --no-sync python transcribe/collect.py && uv run --no-sync python web/build.py; then
    now=$(count)
    if (( now >= $(cat $live) + 15 )) || [[ "$last" == *DONE && $now != $(cat $live) ]]; then
      (cd web && npx --yes vercel@latest deploy --prod --yes 2>&1 | grep -q '"READY"') && echo $now > $live && echo "PUBLISHED $now"
    fi
  fi
  echo "$(date +%T) $last"
  [[ "$last" == *DONE && $(cat $live) == $(count) ]] && break
  sleep 600
done
