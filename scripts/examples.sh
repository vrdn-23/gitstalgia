#!/bin/sh
# Render the example pages from public repositories; the release workflow attaches them to every GitHub release.
#   scripts/examples.sh <out-dir> [only-this-stem]
# Each repository is cloned shallowly: history since 1 December of the previous year is enough for the current
# year's statistics. "New faces" needs full history and is skipped on shallow clones.
set -eu
out=${1:?usage: examples.sh <out-dir> [stem]}
only=${2:-}
year=$(date +%Y)
since="$((year - 1))-12-01"
src=$(mktemp -d)
mkdir -p "$out"

render() { # <github repo> <display name> <file stem> [extra gitstalgia flags...]
  repo=$1 name=$2 stem=$3
  shift 3
  [ -z "$only" ] || [ "$only" = "$stem" ] || return 0
  [ -d "$src/$stem" ] || git clone -q --shallow-since="$since" "https://github.com/$repo" "$src/$stem"
  gitstalgia "$src/$stem" --name "$name" --year "$year" --quiet "$@"
}

render vllm-project/vllm vLLM vllm --out "$out/vllm-$year.html"
render pytorch/pytorch PyTorch pytorch --out "$out/pytorch-$year.html"
tei=text-embeddings-inference
render huggingface/$tei $tei $tei --out "$out/$tei-$year.html"
for theme in $(gitstalgia --list-themes | awk '$1 != "wrapped" {print $1}'); do
  render huggingface/$tei $tei $tei --theme "$theme" --out "$out/$tei-$year-$theme.html"
done

rm -rf "$src"
ls "$out"
