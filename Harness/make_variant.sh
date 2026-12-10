#!/bin/bash
# Make a copy of a Harbor task set up for one experiment condition.
#
# Usage: make_variant.sh <task_dir> <out_dir> <baseline|concise|ponytail|caveman>
#
# Every condition gets the same tools (Claude Code + Node.js), so the only
# difference between conditions is the skill itself. The "concise" condition
# uses the same image as baseline; its one-line prompt is added at run time
# with --ak append_system_prompt=...
#
# Skills are copied into the image from pinned release tags while it is built
# (the task has no internet at run time). They are switched on per run as
# Claude Code plugins (with their hooks) by run_experiment.sh, via --settings.
set -euo pipefail

SRC="$1"; OUT="$2"; COND="$3"
case "$COND" in baseline|concise|ponytail|caveman) ;; *) echo "Unknown condition: $COND"; exit 1;; esac

[ -f "$SRC/environment/Dockerfile" ] || { echo "Error: $SRC/environment/Dockerfile not found"; exit 1; }

rm -rf "$OUT"
mkdir -p "$(dirname "$OUT")"
cp -r "$SRC" "$OUT"
DF="$OUT/environment/Dockerfile"

# Pre-download build dependencies while the image is built (it has internet then),
# because scoring runs with the internet off and Rust/Java builds otherwise fail
# trying to download. Same step for every condition, so conditions stay identical.
REBUILD="$OUT/tests/rebuild.sh"
if [ -f "$REBUILD" ] && ! grep -q "Pre-download build dependencies" "$DF"; then
  if grep -q "cargo " "$REBUILD"; then
    cat >> "$DF" <<'EOF'

# Pre-download build dependencies (Rust): every crate in Cargo.lock, incl. test-only ones
RUN cd /testbed && cargo fetch
ENV CARGO_NET_OFFLINE=true
EOF
  elif grep -qE "mvnw|mvn " "$REBUILD"; then
    cp "$REBUILD" "$OUT/environment/_prewarm_build.sh"
    cat >> "$DF" <<'EOF'

# Pre-download build dependencies (Maven): run the task's own build once, then go offline
COPY _prewarm_build.sh /tmp/_prewarm_build.sh
RUN bash /tmp/_prewarm_build.sh; rm -f /tmp/_prewarm_build.sh; \
    mkdir -p "$HOME/.m2"; \
    [ -f "$HOME/.m2/settings.xml" ] || printf '<settings><offline>true</offline></settings>\n' > "$HOME/.m2/settings.xml"
EOF
  elif grep -q "gradlew\|gradle " "$REBUILD"; then
    cp "$REBUILD" "$OUT/environment/_prewarm_build.sh"
    cat >> "$DF" <<'EOF'

# Pre-download build dependencies (Gradle): run the task's own build once
COPY _prewarm_build.sh /tmp/_prewarm_build.sh
RUN bash /tmp/_prewarm_build.sh; rm -f /tmp/_prewarm_build.sh
EOF
  fi
fi

# Claude Code 2.1.332, installed at build time (the task has no internet at run time).
# Skipped if the task's Dockerfile already installs it.
if ! grep -q "claude.ai/install.sh" "$DF"; then
  cat >> "$DF" <<'EOF'

# Claude Code 2.1.332 (installed at build time; Harbor's own install is skipped)
RUN curl -fsSL https://claude.ai/install.sh | bash -s 2.1.332 \
 && ln -sf /root/.local/bin/claude /usr/local/bin/claude \
 && claude --version
EOF
fi

# Node.js for every condition (the skills' hooks need it; baseline gets it too, so tools match)
cat >> "$DF" <<'EOF'

# Node.js 22.12.0 (all conditions, so every condition has the same tools)
RUN curl -fsSL https://nodejs.org/dist/v22.12.0/node-v22.12.0-linux-x64.tar.gz \
  | tar -xz -C /usr/local --strip-components=1 \
 && node --version
EOF

case "$COND" in
  ponytail)
    cat >> "$DF" <<'EOF'

# Ponytail v5.3.3 (plugin with hooks), level "full"
ENV PONYTAIL_DEFAULT_MODE=full
RUN git clone --depth 1 --branch v5.3.3 https://github.com/DietrichGebert/ponytail /opt/ponytail \
 && test -f /opt/ponytail/.claude-plugin/plugin.json
EOF
    ;;
  caveman)
    cat >> "$DF" <<'EOF'

# Caveman v5.1.0 (plugin with hooks), mode "caveman".
# CAVEMAN_DEFAULT_MODE is required: caveman is off by default in scripted runs.
ENV CAVEMAN_DEFAULT_MODE=caveman
RUN git clone --depth 1 --branch v5.1.0 https://github.com/JuliusBrussee/caveman /opt/caveman \
 && test -f /opt/caveman/.claude-plugin/plugin.json
EOF
    ;;
esac

# Give the task a name that includes the condition
sed -i -E "s|^name = \"(.*)\"|name = \"\1-$COND\"|" "$OUT/task.toml"

echo "Made $OUT ($COND)"
