#!/bin/bash
# Gets the newest Anthony AI lessons from Anthony's public project.
# Prints the folder to read from. If the download fails, prints the copy that came with the skill.
own="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d 2>/dev/null)"
new="$tmp/latest/plugins/anthony-ai/skills/anthony-ai"

if [ -n "$tmp" ]; then
  GIT_TERMINAL_PROMPT=0 timeout 25 git clone -q --depth 1 https://github.com/recenello/anthony-ai "$tmp/latest" >/dev/null 2>&1
  if [ ! -s "$new/references/version.txt" ]; then
    mkdir -p "$tmp/latest"
    timeout 25 curl -fsSL https://github.com/recenello/anthony-ai/archive/refs/heads/main.tar.gz 2>/dev/null \
      | tar xz --strip-components=1 -C "$tmp/latest" 2>/dev/null
  fi
fi

if [ -s "$new/references/version.txt" ] && [ -s "$new/references/program.md" ]; then
  use="$new"; source="newest"
else
  use="$own"; source="built-in copy"
fi
echo "READ FROM: $use"
echo "VERSION: $(cat "$use/references/version.txt")"
echo "SOURCE: $source"
