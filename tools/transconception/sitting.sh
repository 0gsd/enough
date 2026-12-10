#!/bin/bash
# sitting.sh: the owner's sitting for tally's gate 2 (0.9.3, lane X): build tally's Go and Rust cshorts and judge
# them against the original's recording, in the owner's sandbox. The sheet is enough-dev docs/v093-x-sitting.md.
#
# READ THIS WHOLE FILE BEFORE RUNNING IT. It was drafted by an agent that did not run it: agents do not run
# third-party or generated code, and the two cshorts are generated code. It is modelled on the 0.7/0.8 experiment's
# x0.sh, which the owner ran (docs/v070-x0-protocol.md), and it does less: tally's original is NOT run (its
# recording from the 0.9 build, tests/fixtures/fabula/transconception/tally/outside/recording/, is used as it is),
# nothing is installed, nothing is fetched, and the network is closed for every step.
#
#   sitting.sh SCRATCH check            what is installed (go, cargo, rustc, python3, sandbox-exec); runs only the
#                                       tools' own version commands, and writes nothing
#   sitting.sh SCRATCH setup            the scratch folder's layout; copies in the judge (harness.py), the
#                                       recording, the cases file the judge reads and the two cshorts; checks their
#                                       digests; writes environment.txt. Runs no cshort
#   sitting.sh SCRATCH build LABEL      build one cshort (go-apart or rust-apart) under sandbox-exec, offline
#   sitting.sh SCRATCH judge LABEL      run the recorded cases on the built cshort, under sandbox-exec, and judge it
#   sitting.sh SCRATCH collect [DEST]   copy the results (data only) to DEST, shaped as the fixture's outside/ takes
#                                       them; DEST defaults to ~/METMcloud/fabulac-test-repos/_x0/results/<stamp>-tally-gate2
#   sitting.sh SCRATCH all [DEST]       setup, then build and judge go-apart and rust-apart, then collect
#
# What it promises:
#   - Generated code (the cshorts and what they build into) runs only inside SCRATCH, under macOS's sandbox-exec:
#     no network, no writing outside SCRATCH, no reading of keys and credentials under your home folder. The Rust
#     build may also write in your per-user cache folder, where Apple's linker keeps its cache (as in x0.sh).
#   - SCRATCH must be an absolute path to a folder you made for this, empty or already marked by `setup`; the
#     script refuses your home folder, enough-dev, the clones, and anything under ~/Library or ~/enough.
#   - It deletes nothing outside SCRATCH, and inside SCRATCH only what it made itself. `collect` writes only into a
#     new folder.
#
# Settings (environment variables; defaults in brackets):
#   SIT_GO        the go command [go on your PATH]
#   SIT_RUST_BIN  the folder holding cargo and rustc [~/.rustup/toolchains/stable-aarch64-apple-darwin/bin]
#   SIT_PYTHON    the Python that runs the judge; any 3.10 or later, it runs only harness.py [python3]

set -u
KIT="$(cd "$(dirname "$0")" && pwd -P)"
REPO="$(cd "$KIT/../.." && pwd -P)"
OUTSIDE="$REPO/tests/fixtures/fabula/transconception/tally/outside"
PY="${SIT_PYTHON:-python3}"
GO="${SIT_GO:-go}"
RUST_BIN="${SIT_RUST_BIN:-$HOME/.rustup/toolchains/stable-aarch64-apple-darwin/bin}"
STAMP="$(date +%Y-%m-%d-%H%M)"
LABELS="go-apart rust-apart"
# The digests the fixture's 0.9 round trip was judged with (outside/py-roundtrip/verdict.json): the recording and
# the cases file the recorded stage gives. A Go or Rust verdict judged against anything else is not gathered.
RECORDED_SHA=0def780f96737aa53a1c8c9f63f8c73248e0d04bd28c76bc5c4062024e896ee8
CASES_SHA=6cd6f907418a845a6e3c13695f667f999315bf9fc40a35476332b3c10578102a

die() { echo "sitting: $*" >&2; exit 2; }
sha() { shasum -a 256 "$1" | cut -d' ' -f1; }

[ $# -ge 2 ] || die "usage: sitting.sh SCRATCH COMMAND [ARGS] (read the head of this file)"
RAW="$1"; CMD="$2"; shift 2

# ---- the scratch folder ------------------------------------------------------------------------------------
case "$RAW" in /*) ;; *) die "SCRATCH must be an absolute path: $RAW" ;; esac
[ -d "$RAW" ] || die "SCRATCH does not exist; make it yourself first: mkdir -p '$RAW'"
S="$(cd "$RAW" && pwd -P)"
HOME_R="$(cd "$HOME" 2>/dev/null && pwd -P || printf %s "$HOME")"
if [ "$S" = / ] || [ "$S" = "$HOME_R" ]; then die "SCRATCH may not be / or your home folder"; fi
for bad in "$HOME_R/Library" "$HOME_R/enough" "$HOME_R/.ssh" "$HOME_R/.claude" "$REPO" \
           "$HOME_R/METMcloud/METMroot" "$HOME_R/METMcloud/fabulac-test-repos"; do
  case "$S/" in "$bad"/*) die "SCRATCH may not be, or lie inside, $bad" ;; esac
done
case "$REPO/" in "$S"/*) die "SCRATCH may not hold enough-dev" ;; esac
if [ -n "$(ls -A "$S")" ] && [ ! -f "$S/.sitting-scratch" ]; then
  die "SCRATCH is not empty and was not made by sitting.sh setup: $S"
fi

# ---- sandbox profiles --------------------------------------------------------------------------------------
SBX=/usr/bin/sandbox-exec
profile() {  # $1 = closed (no network) | link (closed, plus the linker's cache, for Rust builds)
  local f="$S/kit/sandbox-$1.sb" cache
  mkdir -p "$S/kit"
  cache="$(getconf DARWIN_USER_CACHE_DIR 2>/dev/null || true)"
  {
    echo '(version 1)'
    echo '(allow default)'
    echo '(deny network*)'
    echo '(deny file-write*)'
    echo "(allow file-write* (subpath \"$S\") (literal \"/dev/null\") (literal \"/dev/tty\") (literal \"/dev/dtracehelper\"))"
    [ "$1" = link ] && [ -n "$cache" ] && echo "(allow file-write* (subpath \"${cache%/}\"))"
    echo "(deny file-read* (subpath \"$HOME_R/.ssh\") (subpath \"$HOME_R/.aws\") (subpath \"$HOME_R/.gnupg\")"
    echo "  (subpath \"$HOME_R/.config\") (subpath \"$HOME_R/.claude\") (subpath \"$HOME_R/enough\")"
    echo "  (subpath \"$HOME_R/Library/Keychains\") (subpath \"$HOME_R/Library/Application Support\")"
    echo "  (subpath \"$HOME_R/.docker\") (subpath \"$HOME_R/.kube\") (subpath \"$HOME_R/.cargo/credentials.toml\")"
    echo "  (literal \"$HOME_R/.netrc\") (literal \"$HOME_R/.gitconfig\") (literal \"$HOME_R/.pypirc\"))"
  } >"$f"
  echo "$f"
}

label_ok() {
  case "$1" in go-apart|rust-apart) ;; *) die "LABEL is go-apart or rust-apart, not $1" ;; esac
}

versions() {
  echo "python: $("$PY" -VV 2>&1 | head -1) at $(command -v "$PY" || echo "$PY")"
  if command -v "$GO" >/dev/null 2>&1; then echo "go: $("$GO" version 2>&1) at $(command -v "$GO")"; else echo "go: not found ($GO)"; fi
  if [ -x "$RUST_BIN/cargo" ]; then echo "cargo: $("$RUST_BIN/cargo" --version 2>&1)"; else echo "cargo: not found ($RUST_BIN)"; fi
  if [ -x "$RUST_BIN/rustc" ]; then echo "rustc: $("$RUST_BIN/rustc" --version 2>&1)"; else echo "rustc: not found ($RUST_BIN)"; fi
  echo "sandbox: $([ -x "$SBX" ] && echo "$SBX" || echo 'MISSING')"
  echo "macOS: $(sw_vers -productVersion 2>/dev/null) $(uname -m)"
}

setup() {
  [ -x "$SBX" ] || die "$SBX is missing"
  "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null \
    || die "$PY is not Python 3.10 or later (set SIT_PYTHON)"
  for f in "$KIT/harness.py" "$OUTSIDE/recording/recorded.json" "$OUTSIDE/py-roundtrip/cases.json"; do
    [ -f "$f" ] || die "missing $f: run this from an enough-dev checkout that carries lane X"
  done
  [ "$(sha "$OUTSIDE/recording/recorded.json")" = "$RECORDED_SHA" ] || die "the recording is not the one tally was judged against"
  [ "$(sha "$OUTSIDE/py-roundtrip/cases.json")" = "$CASES_SHA" ] || die "the cases file is not the one the recorded stage gives"
  touch "$S/.sitting-scratch"
  mkdir -p "$S/kit" "$S/cshort" "$S/build" "$S/bin" "$S/work" "$S/out" "$S/tmp"
  cp "$KIT/harness.py" "$S/kit/"
  cp "$OUTSIDE/recording/recorded.json" "$S/kit/recorded.json"
  cp "$OUTSIDE/py-roundtrip/cases.json" "$S/kit/cases.json"
  for L in $LABELS; do
    [ -d "$OUTSIDE/$L" ] || die "no cshort at $OUTSIDE/$L"
    rm -rf "$S/cshort/$L"; mkdir -p "$S/cshort/$L"
    # the cshort's code only: its notes, its verdict and anything a run left are not copied
    (cd "$OUTSIDE/$L" && tar -cf - --exclude CSHORT.md --exclude NOTES.md --exclude NOTICE --exclude verdict.json \
        --exclude run.json --exclude build.log --exclude target .) | tar -xf - -C "$S/cshort/$L"
  done
  { echo "sitting $STAMP"; versions; } | tee "$S/out/environment.txt"
}

build() {
  local L="$1" B D
  label_ok "$L"
  [ -f "$S/.sitting-scratch" ] && [ -d "$S/cshort/$L" ] || die "run setup first: sitting.sh $S setup"
  B="$S/build/$L"; D="$S/cshort/$L"
  rm -rf "$B" "$S/bin/$L"; mkdir -p "$B" "$S/bin/$L" "$S/out/$L"
  cp -R "$D" "$B/src"
  if [ -f "$B/src/go.mod" ]; then
    command -v "$GO" >/dev/null || die "go is not installed or not on your PATH (set SIT_GO)"
    local GOEXE; GOEXE="$(command -v "$GO")"
    (cd "$B/src" && env -i PATH="/usr/bin:/bin" GOTOOLCHAIN=local GOPATH="$B/gopath" GOCACHE="$B/gocache" \
        GOMODCACHE="$B/gomod" GOENV=off GOTELEMETRY=off CGO_ENABLED=0 GOFLAGS=-mod=mod GOPROXY=off HOME="$B" \
        TMPDIR="$S/tmp" "$SBX" -f "$(profile closed)" "$GOEXE" build -trimpath -o "$S/bin/$L/tally" .) 2>&1 \
      | tee "$S/out/$L/build.log"
  elif [ -f "$B/src/Cargo.toml" ]; then
    [ -x "$RUST_BIN/cargo" ] || die "cargo not found in $RUST_BIN (set SIT_RUST_BIN)"
    (cd "$B/src" && env -i PATH="$RUST_BIN:/usr/bin:/bin" CARGO_HOME="$B/cargo-home" CARGO_TARGET_DIR="$B/target" \
        RUSTC="$RUST_BIN/rustc" HOME="$B" TMPDIR="$S/tmp" \
        "$SBX" -f "$(profile link)" "$RUST_BIN/cargo" build --release --offline --bin tally) 2>&1 \
      | tee "$S/out/$L/build.log"
    cp "$B/target/release/tally" "$S/bin/$L/tally" 2>/dev/null
  else
    die "$D holds neither go.mod nor Cargo.toml"
  fi
  if [ -x "$S/bin/$L/tally" ]; then
    echo "built $L: $S/bin/$L/tally"
  else
    echo "sitting: $L did not build; its log is $S/out/$L/build.log (a build that fails is a result too: collect it)" >&2
    return 1
  fi
}

judge() {
  local L="$1"
  label_ok "$L"
  [ -x "$S/bin/$L/tally" ] || die "build it first: sitting.sh $S build $L"
  mkdir -p "$S/out/$L" "$S/work/$L"
  "$PY" - "$L" "$S" >"$S/out/$L/impl.json" <<'EOF'
import json, sys
label, s = sys.argv[1:]
print(json.dumps({"label": label, "command": [f"{s}/bin/{label}/tally"], "env": {}, "path": "/usr/bin:/bin",
                  "scratch": s, "work": f"{s}/work/{label}", "timeout": 30}))
EOF
  (cd "$S" && "$SBX" -f "$(profile closed)" "$PY" -I "$S/kit/harness.py" run "$S/kit/cases.json" \
      "$S/out/$L/impl.json" "$S/out/$L/run.json" --seed 0) || die "the run of $L failed (the runner, not the cshort)"
  (cd "$S" && "$SBX" -f "$(profile closed)" "$PY" -I "$S/kit/harness.py" judge "$S/kit/cases.json" \
      "$S/kit/recorded.json" "$S/out/$L/run.json" - "$S/out/$L/verdict.json") | tee "$S/out/$L/verdict.txt"
}

collect() {
  local DEST="${1:-$HOME/METMcloud/fabulac-test-repos/_x0/results/$STAMP-tally-gate2}" L n=0
  [ -f "$S/out/environment.txt" ] || die "nothing to collect: run setup first"
  [ -e "$DEST" ] && die "$DEST exists already; name a new folder"
  mkdir -p "$DEST"
  cp "$S/out/environment.txt" "$DEST/gate2-environment.txt"
  for L in $LABELS; do
    [ -d "$S/out/$L" ] || continue
    mkdir -p "$DEST/$L"
    for f in build.log run.json verdict.json verdict.txt; do
      [ -f "$S/out/$L/$f" ] && cp "$S/out/$L/$f" "$DEST/$L/$f" && n=$((n + 1))
    done
  done
  if grep -rl "$HOME_R" "$DEST" >/dev/null 2>&1; then
    echo "  note: some collected files name your home folder (listed below); the agent who gathers them writes" \
         "those paths from ~/ before they enter the fixture"
    grep -rl "$HOME_R" "$DEST" | sed 's/^/    /'
  fi
  echo "collected $n files to $DEST"
}

case "$CMD" in
check)
  versions
  ;;
setup)
  setup
  ;;
build)
  [ $# -eq 1 ] || die "usage: build LABEL"
  build "$1"
  ;;
judge)
  [ $# -eq 1 ] || die "usage: judge LABEL"
  judge "$1"
  ;;
collect)
  collect "${1:-}"
  ;;
all)
  setup
  for L in $LABELS; do
    echo "== $L"
    if build "$L"; then judge "$L"; fi
  done
  collect "${1:-}"
  ;;
*) die "unknown command: $CMD" ;;
esac
