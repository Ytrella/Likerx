import {createServer} from 'node:http'
import w from './dist/server/index.js'
const port=Number(process.env.PORT||process.argv[process.argv.indexOf('--port')+1])||5173
createServer(async(req,res)=>{
 try{
 const origin='http://'+req.headers.host
 if(req.url==='/mobile'){
 res.setHeader('content-type','text/html; charset=utf-8')
 return res.end('<body style="margin:0"><iframe title="Likerx" width="390" height="795" src="/" style="border:0"></iframe>')
 }
 const response=await w.fetch(new Request(new URL(req.url,origin),{method:req.method,headers:req.headers,...(req.method==='POST'?{body:req,duplex:'half'}:{})}),{})
 res.writeHead(response.status,Object.fromEntries(response.headers))
 res.end(Buffer.from(await response.arrayBuffer()))
 }catch{res.writeHead(500).end()}
}).listen(port,'0.0.0.0')
