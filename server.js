// 中等全栈项目: 小商家预约系统 (登录+服务管理+客户预约+数据持久化)
const http=require('http'),fs=require('fs'),path=require('path'),crypto=require('crypto');
const DB=path.join(__dirname,'db.json');
let db={users:{},services:[],bookings:[]};
try{db=JSON.parse(fs.readFileSync(DB,'utf8'))}catch(e){}
const save=()=>fs.writeFileSync(DB,JSON.stringify(db,null,2));
const hash=p=>crypto.createHash('sha256').update(p).digest('hex');
const sessions={};
function send(res,code,obj){res.writeHead(code,{'Content-Type':'application/json'});res.end(JSON.stringify(obj));}
function body(req){return new Promise(r=>{let d='';req.on('data',c=>d+=c);req.on('end',()=>{try{r(JSON.parse(d||'{}'))}catch(e){r(null)}});});}
const server=http.createServer(async(req,res)=>{
  const u=new URL(req.url,'http://x'),m=req.method;
  if(m==='GET'&&u.pathname==='/'){res.writeHead(200,{'Content-Type':'text/html;charset=utf-8'});return res.end(fs.readFileSync(path.join(__dirname,'index.html')));}
  const b=await body(req); if(b===null)return send(res,400,{err:'JSON不合法'});
  const token=req.headers['x-token'], user=sessions[token];
  if(m==='POST'&&u.pathname==='/api/register'){
    if(!b.username||!b.password||b.password.length<6)return send(res,400,{err:'账号必填,密码至少6位'});
    if(db.users[b.username])return send(res,409,{err:'用户已存在'});
    db.users[b.username]=hash(b.password);save();return send(res,201,{ok:1});}
  if(m==='POST'&&u.pathname==='/api/login'){
    if(db.users[b.username]!==hash(b.password||''))return send(res,401,{err:'账号或密码错误'});
    const t=crypto.randomUUID();sessions[t]=b.username;return send(res,200,{token:t});}
  if(m==='GET'&&u.pathname==='/api/services')return send(res,200,db.services);
  if(m==='POST'&&u.pathname==='/api/services'){
    if(!user)return send(res,401,{err:'未登录'});
    if(!b.name||!(b.price>=0))return send(res,400,{err:'服务名和价格必填'});
    const s={id:crypto.randomUUID(),owner:user,name:String(b.name).slice(0,50),price:Number(b.price)};
    db.services.push(s);save();return send(res,201,s);}
  if(m==='POST'&&u.pathname==='/api/bookings'){
    if(!b.serviceId||!b.customer||!b.phone||!b.time)return send(res,400,{err:'预约信息不全'});
    if(!/^1\d{10}$/.test(b.phone))return send(res,400,{err:'手机号不合法'});
    if(!db.services.find(s=>s.id===b.serviceId))return send(res,404,{err:'服务不存在'});
    const bk={id:crypto.randomUUID(),serviceId:b.serviceId,customer:String(b.customer).slice(0,30),phone:b.phone,time:b.time,status:'pending'};
    db.bookings.push(bk);save();return send(res,201,bk);}
  if(m==='GET'&&u.pathname==='/api/bookings'){
    if(!user)return send(res,401,{err:'未登录'});
    const mine=db.services.filter(s=>s.owner===user).map(s=>s.id);
    return send(res,200,db.bookings.filter(x=>mine.includes(x.serviceId)));}
  if(m==='PATCH'&&u.pathname.startsWith('/api/bookings/')){
    if(!user)return send(res,401,{err:'未登录'});
    const bk=db.bookings.find(x=>x.id===u.pathname.split('/')[3]);
    if(!bk)return send(res,404,{err:'预约不存在'});
    if(!['confirmed','cancelled','done'].includes(b.status))return send(res,400,{err:'状态不合法'});
    bk.status=b.status;save();return send(res,200,bk);}
  send(res,404,{err:'接口不存在'});
});
if(require.main===module)server.listen(process.env.PORT||3000,()=>console.log('running'));
module.exports=server;
