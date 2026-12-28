#!/bin/zsh
# On the MacBook: every ten minutes, collect finished songs and rebuild the site's files. Publishes what is new or corrected,
# at most once an hour, and at the end.
cd ${0:h}/..; mkdir -p .local/transcribe; live=.local/transcribe/live-songs
state() { cat web/public/songs/* | md5 }
while true; do
  last=$(ssh -o ConnectTimeout=10 m1max 'tail -1 piano-library/work.log')
  if PYTHONPATH=. uv run --no-sync python transcribe/collect.py && uv run --no-sync python web/build.py; then
    now=$(state)
    if [[ $now != "$(cat $live 2>/dev/null)" ]] && [[ "$last" == *DONE || -z "$(find $live -mmin -60 2>/dev/null)" ]]; then
      (cd web && npx --yes vercel@latest deploy --prod --yes 2>&1 | grep -q '"READY"') && echo $now > $live && echo "PUBLISHED"
    fi
    [[ "$last" == *DONE && $now == "$(cat $live)" ]] && { echo "$(date +%T) $last"; break }
  fi
  echo "$(date +%T) $last"
  sleep 600
done
