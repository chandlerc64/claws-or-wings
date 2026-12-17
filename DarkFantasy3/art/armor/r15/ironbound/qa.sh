#!/bin/bash
# qa.sh - blender-asset-qa (roblox profile) on every armour piece of Ironbound.blend (run after build_ironbound.py)
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; PY=${PY:-python}
objs=$("$B" -b Ironbound.blend --python-expr "import bpy;print('OBJS', ' '.join(o.name for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('IB_') and not o.hide_render))" 2>/dev/null | grep OBJS | cut -d' ' -f2-)
"$B" -b Ironbound.blend -P "$(cygpath -w ~/.claude/skills/blender-asset-qa/scripts/qa_check.py)" -- --profile roblox --objects $objs 2>&1 | "$PY" -c "
import sys,json
t=sys.stdin.read(); i=t.find('{'); d=json.loads(t[i:t.rfind('}')+1])
print('QA pass', d['pass'], 'errors', len(d['errors']), 'warnings', len(d['warnings']))
[print(' E',e) for e in d['errors']]; [print(' W',w) for w in d['warnings']]"
