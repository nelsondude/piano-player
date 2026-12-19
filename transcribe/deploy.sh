#!/bin/zsh
# Copy the scripts and song lists to the M1 Max. Restart run.sh there to use new scripts; new songs are noticed by themselves.
cd ${0:h}; rsync -a model.py worker.py split.py run.sh ../library/jobs/*.json m1max:piano-library/
