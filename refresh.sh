#!/bin/sh
set -eu

cd "$(dirname "$0")"
through=${1:-$(date +%F)}
output=${2:-outputs/Java-Patch-List-$through.xlsx}
runtime=${JAVA_PATCH_RUNTIME:-$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node}
node=${JAVA_PATCH_NODE:-$runtime/bin/node}
JAVA_PATCH_NODE_MODULES=${JAVA_PATCH_NODE_MODULES:-$runtime/node_modules}
export JAVA_PATCH_NODE_MODULES

if [ ! -x "$node" ] || [ ! -f "$JAVA_PATCH_NODE_MODULES/@oai/artifact-tool/package.json" ]; then
    echo 'The Codex Node.js and spreadsheet runtime is required. See README.md.' >&2
    exit 1
fi

mkdir -p "$(dirname "$output")"
scratch=$(mktemp -d "$(dirname "$output")/.java-patch-list.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT
python3 collect_releases.py --through "$through" > "$scratch/releases.json"
"$node" build_workbook.mjs "$scratch/releases.json" "$scratch/base.xlsx"
python3 add_workbook_links.py "$scratch/releases.json" "$scratch/base.xlsx" "$scratch/linked.xlsx"
mv "$scratch/linked.xlsx" "$output"
printf '%s\n' "$output"
