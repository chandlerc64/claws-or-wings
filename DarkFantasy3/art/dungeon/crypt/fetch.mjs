import fs from 'node:fs'
import crypto from 'node:crypto'
fs.mkdirSync('cache',{recursive:true})
for (const id of ['castle_wall_slates','stone_floor','rock_boulder_dry']){
 const data=await (await fetch('https://api.polyhaven.com/files/'+id)).json()
 for(const kind of ['Diffuse','AO','nor_gl','Rough']){
 const {url,md5}=data[kind]['1k'].jpg
 const b=Buffer.from(await (await fetch(url)).arrayBuffer())
 if(crypto.createHash('md5').update(b).digest('hex')!==md5) throw Error(url)
 fs.writeFileSync('cache/'+id+kind+'.jpg',b)
 console.log(id,kind,b.length)
 }
}
