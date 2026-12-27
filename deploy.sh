#!/usr/bin/env bash
# Update the live server to the version on GitHub. Run from the repo folder: ./deploy.sh
set -euo pipefail
SERVER="root@72.62.38.211"

if [[ -n "$(git status --porcelain)" ]]; then
  echo "You have uncommitted changes. Commit and push first."; exit 1
fi
git fetch -q
if [[ "$(git rev-parse HEAD)" != "$(git rev-parse '@{u}')" ]]; then
  echo "Your local version and GitHub differ. Run git push first."; exit 1
fi

echo "Deploying: $(git log -1 --oneline)"
read -r -p "Restarting drops anyone inside a session. Restart the server? [y/N] " ans
[[ "$ans" == "y" ]] || { echo "Cancelled."; exit 0; }

ssh "$SERVER" bash -s <<'REMOTE'
set -euo pipefail
cd ~/otree-coord
before=$(git rev-parse HEAD)
git pull --ff-only
if ! git diff --quiet "$before" HEAD -- requirements.txt; then
  .venv/bin/pip install -q -r requirements.txt
fi
systemctl restart otree
sleep 8
echo "Service: $(systemctl is-active otree), local HTTP $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000)"
git log -1 --oneline
REMOTE
