#!/usr/bin/env sh
# MindLayer One-Command Installer (macOS / Linux)
# Installs portable MindLayer Agent Skills into your project or global agent directory.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.sh | sh
#   curl -fsSL https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.sh | sh -s -- --global
#   curl -fsSL https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.sh | sh -s -- --agent claude --skill change-review

set -eu

REPO="miladinovst/mindlayer"
REF="main"
AGENT="agents"
SCOPE="local"
SKILL="all"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --global|-g) SCOPE="global"; shift ;;
    --agent|-a)  AGENT="$2"; shift 2 ;;
    --skill|-s)  SKILL="$2"; shift 2 ;;
    --ref)       REF="$2"; shift 2 ;;
    -h|--help)
      echo "MindLayer Installer"
      echo "  --global, -g           Install to user home directory instead of current project"
      echo "  --agent,  -a <name>    Target agent: agents (default), claude, cursor, copilot, gemini, codex, opencode, windsurf"
      echo "  --skill,  -s <name>    Install a single skill (default: all 12 skills)"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

# Validate skill name (strict lowercase-hyphen alphanumeric only)
case "$SKILL" in
  all) ;;
  *[!a-z0-9-]*|"")
    echo "Error: invalid skill name '$SKILL'" >&2
    exit 1
    ;;
esac

resolve_target_dir() {
  if [ "$SCOPE" = "global" ]; then
    case "$AGENT" in
      agents)   echo "$HOME/.agents/skills" ;;
      claude)   echo "$HOME/.claude/skills" ;;
      cursor)   echo "$HOME/.cursor/skills" ;;
      copilot)  echo "$HOME/.copilot/skills" ;;
      gemini)   echo "$HOME/.gemini/skills" ;;
      codex)    echo "$HOME/.codex/skills" ;;
      opencode) echo "$HOME/.config/opencode/skills" ;;
      windsurf) echo "$HOME/.codeium/windsurf/skills" ;;
      *) echo "Unsupported agent: $AGENT" >&2; exit 1 ;;
    esac
  else
    case "$AGENT" in
      agents)   echo ".agents/skills" ;;
      claude)   echo ".claude/skills" ;;
      cursor)   echo ".cursor/skills" ;;
      copilot)  echo ".github/skills" ;;
      gemini)   echo ".gemini/skills" ;;
      codex)    echo ".codex/skills" ;;
      opencode) echo ".opencode/skills" ;;
      windsurf) echo ".windsurf/skills" ;;
      *) echo "Unsupported agent: $AGENT" >&2; exit 1 ;;
    esac
  fi
}

TARGET_DIR="$(resolve_target_dir)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

echo "Installing MindLayer ($SKILL) -> $TARGET_DIR ..."
curl -fsSL "https://github.com/${REPO}/archive/refs/heads/${REF}.tar.gz" | tar -xz -C "$TMP_DIR"
SRC_ROOT="$TMP_DIR/mindlayer-${REF}/skills"

mkdir -p "$TARGET_DIR"

if [ "$SKILL" = "all" ]; then
  count=0
  for dir in "$SRC_ROOT"/*; do
    if [ -d "$dir" ] && [ -f "$dir/SKILL.md" ]; then
      name="$(basename "$dir")"
      rm -rf "${TARGET_DIR:?}/$name"
      cp -R "$dir" "$TARGET_DIR/$name"
      count=$((count + 1))
    fi
  done
  echo "Installed $count MindLayer skills into $TARGET_DIR"
else
  if [ ! -f "$SRC_ROOT/$SKILL/SKILL.md" ]; then
    echo "Error: skill '$SKILL' not found in MindLayer." >&2
    exit 1
  fi
  rm -rf "${TARGET_DIR:?}/$SKILL"
  cp -R "$SRC_ROOT/$SKILL" "$TARGET_DIR/$SKILL"
  echo "Installed MindLayer skill '$SKILL' into $TARGET_DIR/$SKILL"
fi

echo ""
echo "Ready! Open your repo in your AI coding agent and ask:"
echo '  "Review my current diff and tell me what could break before I ship to Azure."'
