#!/bin/bash
# qa.sh <Set> <prefix> - blender-asset-qa (roblox profile) on every piece of <set dir>/<Set>.blend; run from the set's folder
# after its build (e.g. cd wizard && ../kit/qa.sh Wizard WZ). PY = a python for the JSON summary.
SET=$1; PRE=$2
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; PY=${PY:-python}
objs=$("$B" -b $SET.blend --python-expr "import bpy;print('OBJS', ' '.join(o.name for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('${PRE}_') and not o.hide_render))" 2>/dev/null | grep OBJS | cut -d' ' -f2-)
"$B" -b $SET.blend -P "$(cygpath -w ~/.claude/skills/blender-asset-qa/scripts/qa_check.py)" -- --profile roblox --objects $objs 2>&1 | "$PY" -c "
import sys,json
t=sys.stdin.read(); i=t.find('{'); d=json.loads(t[i:t.rfind('}')+1])
print('QA pass', d['pass'], 'errors', len(d['errors']), 'warnings', len(d['warnings']))
[print(' E',e) for e in d['errors']]; [print(' W',w) for w in d['warnings']]"
