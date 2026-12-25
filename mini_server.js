const http=require('http');
const projects=[{title:'个人作品集',tag:'网页'},{title:'山茶咖啡落地页',tag:'落地页'}];
const server=http.createServer((req,res)=>{
  const send=(code,obj)=>{res.writeHead(code,{'Content-Type':'application/json; charset=utf-8'});res.end(JSON.stringify(obj));};
  if(req.method==='GET'&&req.url==='/')return send(200,{msg:'欢迎来到 pp 的小服务器'});
  if(req.method==='GET'&&req.url==='/api/projects')return send(200,{projects});
  if(req.method==='POST'&&req.url==='/api/echo'){let body='';req.on('data',c=>body+=c);req.on('end',()=>{
    try{send(200,{echo:JSON.parse(body)});}catch(e){send(400,{error:'JSON 格式不对'});}});return;}
  send(404,{error:'找不到这个地址'});
});
if(require.main===module)server.listen(3000,()=>console.log('http://localhost:3000'));
module.exports=server;
