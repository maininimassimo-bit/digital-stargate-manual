#!/usr/bin/env bash
set -euo pipefail

remote="${F9_GIT_REMOTE:-origin}"
branch="${F9_GIT_BRANCH:-main}"
projection="docs/data/observation-planner-f9-current-night.json"
max_attempts=3

cd "$(git rev-parse --show-toplevel)"
baseline="$(git ls-tree HEAD -- "$projection")"
if [[ "$baseline" != "100644 blob "* ]]; then
  echo "::error::F9 projection must be a regular tracked file."
  exit 1
fi
desired_blob="$(git hash-object -w --no-filters -- "$projection")"
desired_entry="$(printf '100644 blob %s\t%s' "$desired_blob" "$projection")"
if [[ "$baseline" == "$desired_entry" ]]; then
  echo "F9 projection unchanged; nothing to publish."
  exit 0
fi

# Build the commit from the remote tree without materialising unrelated files.
scratch="$(mktemp -d)"
trap 'rm -f -- "$scratch/index"; rmdir -- "$scratch"' EXIT
export GIT_INDEX_FILE="$scratch/index"
export GIT_AUTHOR_NAME="github-actions[bot]"
export GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME"
export GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"

for ((attempt = 1; attempt <= max_attempts; attempt++)); do
  git fetch "$remote" "$branch"
  base="$(git rev-parse FETCH_HEAD)"
  remote_entry="$(git ls-tree "$base" -- "$projection")"
  if [[ "$remote_entry" == "$desired_entry" ]]; then
    echo "F9 projection already published."
    exit 0
  fi
  if [[ "$remote_entry" != "$baseline" ]]; then
    echo "::error::F9 projection conflicts with the current main branch; publication stopped without overwriting remote data."
    exit 1
  fi

  git read-tree "$base"
  git update-index --cacheinfo "100644,$desired_blob,$projection"
  tree="$(git write-tree)"
  commit="$(git commit-tree "$tree" -p "$base" -m "data(observation-planner): refresh governed current-night forecast")"
  if git push "$remote" "$commit:refs/heads/$branch"; then
    echo "F9 sanitised projection published on $branch."
    exit 0
  fi

  if (( attempt < max_attempts )); then
    echo "F9 push failed; refreshing the base and retrying ($attempt/$max_attempts)."
    sleep "$attempt"
  fi
done

echo "::error::Could not publish the F9 projection after $max_attempts fast-forward attempts."
exit 1
