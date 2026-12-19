#!/bin/zsh
# On the M1 Max: one downloader, two converters and the stem splitter, until every song is done.
# Two converters is the fastest there; three gain nothing and four are far slower.
cd ~/piano-library; export PATH=/opt/homebrew/bin:$PATH; rm -f downloads-done
echo "$(date +%H:%M) STARTED" >> work.log
caffeinate -i .venv/bin/python worker.py download >> errors.log 2>&1 &
caffeinate -i .venv/bin/python split.py >> split.log 2>&1 &
for i in 1 2; do
  ( until [[ "$(tail -1 work.log)" == *(DONE|"still blocked") ]]; do .venv/bin/python worker.py convert >> errors.log 2>&1; sleep 5; done ) &
  sleep 3
done
wait
