import fs from 'node:fs'
const assets={}
for(const f of fs.readdirSync('public'))assets['/'+f]=fs.readFileSync('public/'+f,'base64')
fs.mkdirSync('dist/server',{recursive:true})
fs.mkdirSync('dist/.openai',{recursive:true})
fs.copyFileSync('.openai/hosting.json','dist/.openai/hosting.json')
fs.writeFileSync('dist/server/index.js',fs.readFileSync('worker/metadata.js','utf8')+'\n'+fs.readFileSync('worker/index.js','utf8')+'\nconst assets='+JSON.stringify(assets))
