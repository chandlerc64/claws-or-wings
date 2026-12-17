import sys, html
out=sys.argv[1]; files=sys.argv[2:]
items=[]
for i,f in enumerate(files):
    name=f.replace('\\','/').split('/')[-1].replace('.luau','')
    src=open(f,encoding='utf8').read()
    items.append(f'<Item class="ModuleScript" referent="RBX{i}"><Properties><string name="Name">{html.escape(name)}</string><ProtectedString name="Source"><![CDATA[{src}]]></ProtectedString></Properties></Item>')
xml='<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" version="4">'+''.join(items)+'</roblox>'
assert ']]>' not in ''.join(open(f,encoding='utf8').read() for f in files)
open(out,'w',encoding='utf8').write(xml)
print(out,len(xml))
