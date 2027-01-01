# shellcheck shell=bash
# Sourced by the e2e tasks after they choose out.
mkdir -p "$out"
out="$(cd "$out" && pwd -P)"
# Renders inside cubert must not inherit its tools and tasks from parent directories.
export MISE_CEILING_PATHS="$out"
unset MISE_PROJECT_ROOT MISE_CONFIG_ROOT MISE_ORIGINAL_CWD MISE_TASK_NAME MISE_TASK_DIR MISE_TASK_FILE
# CI runs the mise that min_version names. A newer local one can pass where CI fails.
pin="$(sed -n 's/^min_version = "\(.*\)"$/\1/p' "$(dirname "${BASH_SOURCE[0]}")/../template/.config/mise/config.toml")"
if [ "$(mise version | awk '{ print $1 }')" != "$pin" ]; then
  # Not `mise install`: it adds a mise shim, which then hides the user's own mise.
  pinned_mise="${XDG_CACHE_HOME:-$HOME/.cache}/cubert/mise-$pin"
  if [ ! -x "$pinned_mise/bin/mise" ]; then
    mkdir -p "$(dirname "$pinned_mise")"
    # Parallel e2e runs can install at once, so each one moves a finished copy in place.
    partial="$(mktemp -d "$pinned_mise.XXXXXX")"
    # From $out, so no project config applies.
    (cd "$out" && mise install-into "github:jdx/mise@$pin" "$partial/mise" >&2) || {
      rm -rf "$partial"
      exit 1
    }
    # mv would nest a second copy inside the one that another run finished first.
    perl -e 'rename $ARGV[0], $ARGV[1] or exit 1' "$partial/mise" "$pinned_mise" || [ -x "$pinned_mise/bin/mise" ]
    rm -rf "$partial"
  fi
  export PATH="$pinned_mise/bin:$PATH"
  # A nested mise must be the pinned one too.
  if [ "$(cd "$out" && mise exec -- mise version | awk '{ print $1 }')" != "$pin" ]; then
    echo "e2e: could not switch to mise $pin, the min_version that CI installs." >&2
    exit 1
  fi
  echo "e2e: using mise $pin, as CI does"
fi
