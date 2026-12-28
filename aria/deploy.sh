#!/bin/zsh
# Aria on the M1 Max. Everything there lives in ~/piano-player: this script, Aria's code and Python, and the model (3 GB).
#   zsh aria/deploy.sh            set up or update
#   zsh aria/deploy.sh remove     delete all of it
set -eu
cd ${0:h}
host=${ARIA_HOST:-m1max}
if [[ "${1:-}" == remove ]]; then
  ssh -T $host 'pkill -f piano-player/generator.py; rm -rf ~/piano-player'
  echo "Removed ~/piano-player from $host"
  exit
fi
ssh -T $host 'mkdir -p ~/piano-player'
scp -q generator.py $host:piano-player/
ssh -T $host 'zsh -s' <<'REMOTE'
set -eu
cd ~/piano-player
export PATH=$HOME/.local/bin:$PATH
if [[ ! -d aria ]]; then
  git clone -q https://github.com/EleutherAI/aria
  git -C aria checkout -q c2f67bc90b49335543c0249fe00fb84a9337faf8
fi
# Newer torch releases removed torch.jit.script, which Aria still needs.
[[ -x .venv/bin/python ]] || uv venv -q -p 3.12 .venv
uv pip install -q -p .venv './aria[demo]' torch==2.9.1 mlx==0.25.2
model=model/model-demo.safetensors
if [[ ! -f $model ]]; then
  mkdir -p model
  curl -fL -C - -o $model.part https://huggingface.co/loubb/aria-medium-base/resolve/main/model-demo.safetensors
  echo "e747f107204e47d91f06d87c1830cfc90293be5bd7cd154e2ba1c7b4ef232d8b  $model.part" | shasum -a 256 -c -
  mv $model.part $model
fi
.venv/bin/python generator.py < /dev/null
echo "Aria is ready in ~/piano-player ($(du -sh . | cut -f1))"
REMOTE
