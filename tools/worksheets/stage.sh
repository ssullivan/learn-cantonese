#!/usr/bin/env bash
# Export only the website from a committed main revision, never local build outputs.
set -euo pipefail
revision=$1
destination=$2
[[ $revision =~ ^[0-9a-f]{40}$ ]]
git merge-base --is-ancestor "$revision" HEAD
mkdir "$destination"
git archive "$revision" -- . ':!summer-worksheets/teacher-key.pdf' ':!tools' ':!.*' ':!*.md' | tar -x -C "$destination"
printf '%s\n' "$revision" > "$destination/worksheet-revision.txt"
test -f "$destination/index.html"
test ! -e "$destination/summer-worksheets/teacher-key.pdf"
