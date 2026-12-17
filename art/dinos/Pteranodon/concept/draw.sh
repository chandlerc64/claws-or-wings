#!/bin/bash
# draw.sh <name> <prompt file> [reference image]: ONE picture through Codex into gen/<name>/<name>.png. Run one at a time (RAM). Codex often hangs
# after drawing, so the picture is taken from its own folder as soon as it is there.
n=$1; mkdir -p gen/$n; P="[from Claude Code] Use your image generation tool to create ONE image. Do not post-process it, do not write any other files, do not use any MCP tools. Spec: $(cat $2)"
R=(); [ -n "$3" ] && R=(-i "$(realpath $3)"); [ -n "$4" ] && R+=("$(realpath $4)")
( cd gen/$n && exec timeout 400 codex exec --skip-git-repo-check -s workspace-write "$P" "${R[@]}" < /dev/null > log.txt 2>&1 ) &
job=$!
while kill -0 $job 2>/dev/null; do
  sleep 3; id=$(grep -o "session id: [0-9a-f-]*" gen/$n/log.txt | head -1 | cut -d" " -f3)
  f=$([ -n "$id" ] && ls ~/.codex/generated_images/$id/*.png 2>/dev/null | head -1)
  if [ -n "$f" ]; then sleep 2; cp "$f" gen/$n/$n.png; kill $job; echo "OK $n"; exit 0; fi
done
echo "FAIL $n"; tail -3 gen/$n/log.txt | cut -c1-300; exit 1
