#!/usr/bin/env bash
# Builds dist/vibe-code-docs-skill.zip for uploading to the Claude apps (claude.ai / desktop).
# The claude.ai skill is the main "document" skill, renamed to vibe-code-docs, with
# Claude-Code-only frontmatter removed and the sibling health-check/explain workflows bundled
# as extra reference files.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/plugins/vibe-code-docs/skills"
OUT="$ROOT/dist"
STAGE="$(mktemp -d)/vibe-code-docs"

mkdir -p "$STAGE" "$OUT"
cp -r "$SRC/document/." "$STAGE/"
cp "$SRC/health-check/SKILL.md" "$STAGE/references/workflow-health-check.md"
cp "$SRC/explain/SKILL.md" "$STAGE/references/workflow-explain.md"
find "$STAGE" -name '__pycache__' -type d -prune -exec rm -rf {} +

python3 - "$STAGE/SKILL.md" <<'PY'
import re, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
s = s.replace("name: document", "name: vibe-code-docs", 1)
s = re.sub(r"^argument-hint:.*\n", "", s, flags=re.M)            # Claude Code-only key
s = s.replace("${CLAUDE_PLUGIN_ROOT}/skills/document", "the folder containing this SKILL.md")
s = s.replace("/vibe-code-docs:explain <file>", "\"explain <file>\"")
s += ("\n## Other workflows in this skill\n\n"
      "- Only a security/health audit requested → follow `references/workflow-health-check.md`.\n"
      "- Asked to explain one file, folder or flow → follow `references/workflow-explain.md`.\n"
      "In both, `SKILL_DIR` is the folder containing this SKILL.md.\n")
open(p, "w", encoding="utf-8").write(s)
PY

# point the bundled workflows at this folder instead of the plugin path
for f in "$STAGE/references/workflow-health-check.md" "$STAGE/references/workflow-explain.md"; do
  sed -i.bak -e 's#\${CLAUDE_PLUGIN_ROOT}/skills/document#SKILL_DIR (the folder containing SKILL.md)#g' \
             -e 's#/vibe-code-docs:document#"document this app"#g' "$f" && rm -f "$f.bak"
done

rm -f "$OUT/vibe-code-docs-skill.zip"
(cd "$(dirname "$STAGE")" && zip -qr "$OUT/vibe-code-docs-skill.zip" vibe-code-docs)
echo "Built $OUT/vibe-code-docs-skill.zip"
