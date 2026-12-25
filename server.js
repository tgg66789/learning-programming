// 中型全栈: 小商城 (商品/购物车/订单/库存/商家后台/幂等下单)
const http=require('http'),fs=require('fs'),path=require('path'),crypto=require('crypto');
const DB=path.join(__dirname,'db.json');
let db={users:{},products:[],orders:[],idem:{}};
try{db=JSON.parse(fs.readFileSync(DB,'utf8'))}catch(e){}
// 原子写: 先写临时文件再 rename 覆盖, 崩溃时不会留下写一半的 JSON
const save=()=>{const tmp=DB+'.tmp';fs.writeFileSync(tmp,JSON.stringify(db,null,2));fs.renameSync(tmp,DB);};
// 密码哈希: scrypt + 每用户随机盐 (Node 内置, 作用同 bcrypt: 慢哈希抗暴力破解)
const hash=p=>{const salt=crypto.randomBytes(16).toString('hex');return 'scrypt$'+salt+'$'+crypto.scryptSync(p,salt,64).toString('hex');};
const verify=(p,stored)=>{
  if(typeof stored==='string'&&stored.startsWith('scrypt$')){
    const[,salt,h]=stored.split('$');
    const calc=crypto.scryptSync(p,salt,64);
    return calc.length===Buffer.from(h,'hex').length&&crypto.timingSafeEqual(calc,Buffer.from(h,'hex'));}
  return stored===crypto.createHash('sha256').update(p).digest('hex');}; // 兼容旧账号, 登录成功后自动升级
const TOKEN_TTL_MS=Number(process.env.TOKEN_TTL_MS||24*60*60*1000); // Token 有效期 24 小时
const sessions={}; // token -> {user, exp}
const send=(res,c,o)=>{res.writeHead(c,{'Content-Type':'application/json'});res.end(JSON.stringify(o));};
const body=req=>new Promise(r=>{let d='';req.on('data',c=>d+=c);req.on('end',()=>{try{r(JSON.parse(d||'{}'))}catch(e){r(null)}});});
const server=http.createServer(async(req,res)=>{
  const u=new URL(req.url,'http://x'),m=req.method;
  if(m==='GET'&&u.pathname==='/'){res.writeHead(200,{'Content-Type':'text/html;charset=utf-8'});return res.end(fs.readFileSync(path.join(__dirname,'index.html')));}
  const b=await body(req);if(b===null)return send(res,400,{err:'JSON不合法'});
  const sess=sessions[req.headers['x-token']];
  const user=sess&&sess.exp>Date.now()?sess.user:null;
  if(sess&&!user)delete sessions[req.headers['x-token']]; // 过期 Token 直接失效
  if(m==='POST'&&u.pathname==='/api/register'){
    if(!b.username||!b.password||b.password.length<6)return send(res,400,{err:'账号必填,密码至少6位'});
    if(db.users[b.username])return send(res,409,{err:'用户已存在'});
    db.users[b.username]={pw:hash(b.password),role:b.role==='merchant'?'merchant':'customer'};save();return send(res,201,{ok:1});}
  if(m==='POST'&&u.pathname==='/api/login'){
    const rec=db.users[b.username];
    if(!rec||!verify(b.password||'',rec.pw))return send(res,401,{err:'账号或密码错误'});
    if(!rec.pw.startsWith('scrypt$')){rec.pw=hash(b.password);save();} // 旧 SHA-256 哈希自动升级为 scrypt
    const t=crypto.randomUUID();sessions[t]={user:b.username,exp:Date.now()+TOKEN_TTL_MS};
    return send(res,200,{token:t,role:rec.role,expiresIn:TOKEN_TTL_MS/1000});}
  if(m==='GET'&&u.pathname==='/api/products'){
    const q=(u.searchParams.get('q')||'').toLowerCase();
    return send(res,200,db.products.filter(p=>p.name.toLowerCase().includes(q)));}
  if(m==='POST'&&u.pathname==='/api/products'){
    if(!user||db.users[user].role!=='merchant')return send(res,403,{err:'仅商家可上架'});
    if(!b.name||!(b.price>0)||!(b.stock>=0))return send(res,400,{err:'商品信息不全'});
    const p={id:crypto.randomUUID(),owner:user,name:String(b.name).slice(0,60),price:Number(b.price),stock:Math.floor(b.stock)};
    db.products.push(p);save();return send(res,201,p);}
  if(m==='POST'&&u.pathname==='/api/orders'){
    if(!user)return send(res,401,{err:'未登录'});
    const key=b.idempotencyKey; if(!key)return send(res,400,{err:'缺少幂等键'});
    if(db.idem[key])return send(res,200,db.orders.find(o=>o.id===db.idem[key]));
    if(!Array.isArray(b.items)||!b.items.length)return send(res,400,{err:'购物车为空'});
    let total=0;const lines=[];
    for(const it of b.items){
      const p=db.products.find(x=>x.id===it.productId);
      if(!p)return send(res,404,{err:'商品不存在'});
      if(!(it.qty>0)||p.stock<it.qty)return send(res,409,{err:p.name+'库存不足'});
      total+=p.price*it.qty;lines.push({productId:p.id,name:p.name,price:p.price,qty:it.qty});}
    for(const l of lines)db.products.find(x=>x.id===l.productId).stock-=l.qty;
    const o={id:crypto.randomUUID(),buyer:user,lines,total:+total.toFixed(2),status:'pending',createdAt:new Date().toISOString()};
    db.orders.push(o);db.idem[key]=o.id;save();return send(res,201,o);}
  if(m==='GET'&&u.pathname==='/api/orders'){
    if(!user)return send(res,401,{err:'未登录'});
    const role=db.users[user].role;
    return send(res,200,role==='merchant'?db.orders:db.orders.filter(o=>o.buyer===user));}
  if(m==='PATCH'&&u.pathname.startsWith('/api/orders/')){
    if(!user)return send(res,401,{err:'未登录'});
    const o=db.orders.find(x=>x.id===u.pathname.split('/')[3]);
    if(!o)return send(res,404,{err:'订单不存在'});
    const flow={pending:['paid','cancelled'],paid:['shipped'],shipped:['done'],cancelled:[],done:[]};
    if(!flow[o.status].includes(b.status))return send(res,409,{err:'状态流转不合法:'+o.status+'->'+b.status});
    if(b.status==='cancelled')for(const l of o.lines){const p=db.products.find(x=>x.id===l.productId);if(p)p.stock+=l.qty;}
    o.status=b.status;save();return send(res,200,o);}
  send(res,404,{err:'接口不存在'});
});
if(require.main===module)server.listen(process.env.PORT||3000,()=>console.log('running'));
module.exports=server;
