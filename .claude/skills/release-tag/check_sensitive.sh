#!/usr/bin/env bash
# check_sensitive.sh [BASE_REF] [EXTRA_FILE ...]
# check_sensitive.sh --changes FILE ...
#
# Scans what a push would publish: the commits in BASE_REF..HEAD (default:
# the upstream of the current branch) plus any EXTRA_FILE (e.g. the tag
# notes). Prints FAIL lines for things that must not be pushed and REVIEW
# lines for things a person should look at. Exit 1 if anything FAILs.
#
# --changes scans only what each FILE adds against HEAD (staged or not; the
# whole file when HEAD lacks it) for never-push paths (1) and secrets and
# machine details (2). The `sensitive-changes` hook in .pre-commit-config.yaml
# runs it, so `prek run --files` and `make validate` catch a leak before it
# is committed: once committed, only a history rewrite takes it out.
set -uo pipefail

default_base='@{upstream}'
changes=0
if [ "${1:-}" = "--changes" ]; then
  changes=1
  shift
  changed_files=("$@")
  extra_files=()
else
  base="${1:-$default_base}"
  shift || true
  extra_files=("$@")
fi
self_dir=".claude/skills/release-tag"
fails=0

fail() { echo "FAIL   $*"; fails=$((fails + 1)); }
review() { echo "REVIEW $*"; }

# 1. Files that must never be published.
never='(^|/)\.env($|\.)|(^|/)\.mcp\.json$|settings\.local\.json$|^\.claude/private-hand-off/|^\.claude/worktrees/|^(samples|data)/(?!README\.md$|\.gitignore$|test/)|\.log$|\.(pem|key|p12|pfx)$|(^|/)id_(rsa|ed25519)|credentials'

if [ "$changes" -eq 1 ]; then
  added=""
  for path in "${changed_files[@]}"; do
    [ -f "$path" ] || continue
    if git cat-file -e "HEAD:$path" 2>/dev/null; then
      git diff --quiet HEAD -- "$path" && continue
      diff="$(git diff HEAD -- "$path")"
    else
      diff="$(git diff --no-index -- /dev/null "$path")"
    fi
    if grep -qP "$never" <<<"$path" && [[ "$path" != ".env.example" && "$path" != */.env.example ]]; then
      fail "file must not be committed: $path"
    fi
    [[ "$path" == "$self_dir"/* ]] && continue
    added+=$'\n'"$(grep -E '^\+[^+]' <<<"$diff" || true)"
  done
else

if ! git rev-parse --verify --quiet "$base" >/dev/null; then
  echo "unknown base ref: $base" >&2
  exit 2
fi
range="$base..HEAD"
echo "Scanning $range ($(git rev-list --count "$range") commits)${extra_files[*]:+ + ${extra_files[*]}}"

while IFS= read -r path; do
  [ -z "$path" ] && continue
  [[ "$path" == ".env.example" || "$path" == */.env.example ]] && continue
  fail "file must not be pushed: $path"
done < <(git diff --name-only --diff-filter=AM "$range" | grep -P "$never" || true)

# 1b. Every input of the release set (published in full) is listed by its
#     sha256 in SOURCES.md, which says where it comes from, and has its
#     licence beside it: <input>.license, whose SPDX-License-Identifier has
#     its full text in LICENSES/. Every bundle made from the set carries
#     its notice (LICENSE.md, written by convert_release_set.py).
set_dir="data/test/release-set"
set_inputs="$set_dir/inputs/"
set_sources="$set_dir/SOURCES.md"
sha256() { if command -v sha256sum >/dev/null; then sha256sum; else shasum -a 256; fi | cut -d' ' -f1; }
listed="$(git show "HEAD:$set_sources" 2>/dev/null || true)"
while IFS= read -r path; do
  [ -z "$path" ] && continue
  [[ "$path" == *.license ]] && continue
  sum="$(git cat-file blob "HEAD:$path" | sha256)"
  grep -qF "$sum" <<<"$listed" || fail "release-set input whose sha256 is not in $set_sources: $path ($sum)"
  spdx="$(git show "HEAD:$path.license" 2>/dev/null | sed -n 's/^SPDX-License-Identifier:[[:space:]]*//p' | head -1)"
  if [ -z "$spdx" ]; then
    fail "release-set input without its licence sidecar ($path.license, with an SPDX-License-Identifier): $path"
  elif ! git cat-file -e "HEAD:$set_dir/LICENSES/$spdx.txt" 2>/dev/null; then
    fail "release-set input whose licence text is not in $set_dir/LICENSES/: $path ($spdx)"
  fi
done < <(git ls-tree -r --name-only HEAD -- "$set_inputs")
while IFS= read -r run; do
  [ -z "$run" ] && continue
  bundle="${run%/run.json}"
  git cat-file -e "HEAD:$bundle/LICENSE.md" 2>/dev/null || fail "release-set bundle without its LICENSE.md: $bundle"
done < <(git ls-tree -r --name-only HEAD -- "$set_dir/conversions/" | grep '/run\.json$' || true)

# 2. Added lines (outside this skill, whose docs name the patterns).
added="$(git diff "$range" -- . ":(exclude)$self_dir" | grep -E '^\+[^+]' || true)"
for f in "${extra_files[@]}"; do
  added+=$'\n'"$(sed 's/^/+/' "$f")"
done
fi

secret_patterns=(
  'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}'
  'hf_[A-Za-z0-9]{30,}'
  # A key starts a token: "Risk-Score-Interfaces" (a paper's name) is none.
  '(^|[^A-Za-z0-9])sk-(ant-)?[A-Za-z0-9_-]{20,}'
  'AKIA[0-9A-Z]{16}'
  'xox[abprs]-[A-Za-z0-9-]{10,}'
  '-----BEGIN [A-Z ]*PRIVATE KEY-----'
  '(api|secret|access|auth)[_-]?(key|token)["'"'"']?[[:space:]]*[:=][[:space:]]*["'"'"'][^"'"'"']{12,}'
)
for pat in "${secret_patterns[@]}"; do
  hits="$(grep -oE -- "$pat" <<<"$added" | sort -u | head -3)"
  [ -n "$hits" ] && fail "secret-like string: $(echo "$hits" | cut -c1-12 | tr '\n' ' ')..."
done

user="$(whoami)"
host="$(hostname -s 2>/dev/null || hostname)"
machine_patterns=(
  "/home/[A-Za-z0-9._-]+"
  "/Users/[A-Za-z0-9._-]+"
  'C:\\\\Users\\\\'
  "/tmp/claude"
  "\\b${user}\\b"
  "\\b${host}\\b"
  '\b(10\.[0-9]{1,3}|192\.168|172\.(1[6-9]|2[0-9]|3[01]))\.[0-9]{1,3}\.[0-9]{1,3}\b'
)
for pat in "${machine_patterns[@]}"; do
  hits="$(grep -oE -- "$pat" <<<"$added" | sort -u | head -3)"
  [ -n "$hits" ] && fail "machine-specific detail ($pat): $(echo "$hits" | tr '\n' ' ')"
done

if [ "$changes" -eq 1 ]; then
  if [ "$fails" -gt 0 ]; then
    echo "$fails problem(s): remove them from these files before committing (rules: $self_dir/SKILL.md step 6)."
    exit 1
  fi
  exit 0
fi

# 3. For a person to judge.
emails="$(grep -oE '\b[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}' <<<"$added" | sort -u | head -10)"
[ -n "$emails" ] && review "email addresses in added lines: $(echo "$emails" | tr '\n' ' ')"
while read -r size path; do
  review "large file (${size} bytes): $path"
done < <(git diff --name-only --diff-filter=AM "$range" | while IFS= read -r p; do
  [ -f "$p" ] && s=$(stat -c %s "$p" 2>/dev/null || stat -f %z "$p") && [ "$s" -gt 5000000 ] && echo "$s $p"
done)
review "commit authors: $(git log --format='%an <%ae>' "$range" | sort -u | tr '\n' ' ')"

if [ "$fails" -gt 0 ]; then
  echo "$fails problem(s): fix them (or drop the files from the commits) before pushing."
  exit 1
fi
echo "OK: nothing that must not be pushed."
