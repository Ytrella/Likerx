// Build the private Chrome test edition without a server or any user records.
// Usage from repository root: node android/prepare-web.mjs /path/to/empty/dist
import {execFileSync} from 'node:child_process'
import {readFileSync,writeFileSync,readdirSync} from 'node:fs'
import {join} from 'node:path'
import {Script} from 'node:vm'
const target=process.argv[2]
if(!target||readdirSync(target).length)throw Error('Provide an empty output directory')
function patch(input,from,to){
 const output=String(input).replace(from,to)
 if(output===String(input))throw Error('Expected v10 source pattern '+from)
 return output
}
const files=execFileSync('git',['ls-files','-z','public'],{encoding:'utf8'}).split('\0').filter(Boolean)
for(const file of files){
 const name=file.slice('public/'.length)
 if(!/^[a-zA-Z0-9_-]+\.(js|css|html|txt|ttf|webp|mp4|png|webmanifest)$/.test(name))throw Error(name)
 let bytes=readFileSync(file)
 if(name==='app.js')bytes=patch(bytes,'let page=-10,','let page=-3,')
 if(name==='intake.js')bytes=patch(bytes,/demo=!records.length/g,'demo=false')
 if(name==='library.js')bytes=patch(bytes,/async function currentScope\(\)\{[\s\S]*?\n\}/,"async function currentScope(){return ''}")
 if(name==='profile.js')bytes="function offlineOnly(){tip('В этой сборке доступна локальная библиотека')}\nplay=sortBox=offlineOnly\nfunction profileBox(){offlineOnly()}\n"
 if(name==='app.webmanifest'){
   const manifest=JSON.parse(bytes)
   delete manifest.share_target
   manifest.name=manifest.short_name='Likerx Local'
   bytes=JSON.stringify(manifest)
 }
 if(name==='index.html')bytes=patch(bytes,'<meta charset="utf-8">',`<meta charset="utf-8"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-src 'none'; form-action 'none'; base-uri 'none'">`)
 if(name.endsWith('.js'))new Script(String(bytes),{filename:name})
 writeFileSync(join(target,name),bytes)
}
console.log(files.length+' checked assets')
