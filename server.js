// 中型全栈: 小商城 (商品/购物车/订单/库存/商家后台/幂等下单)
const http=require('http'),fs=require('fs'),path=require('path'),crypto=require('crypto');
const DB=path.join(__dirname,'db.json');
let db={users:{},products:[],orders:[],idem:{}};
try{db=JSON.parse(fs.readFileSync(DB,'utf8'))}catch(e){}
const save=()=>fs.writeFileSync(DB,JSON.stringify(db,null,2));
const hash=p=>crypto.createHash('sha256').update(p).digest('hex');
const sessions={};
const send=(res,c,o)=>{res.writeHead(c,{'Content-Type':'application/json'});res.end(JSON.stringify(o));};
const body=req=>new Promise(r=>{let d='';req.on('data',c=>d+=c);req.on('end',()=>{try{r(JSON.parse(d||'{}'))}catch(e){r(null)}});});
const server=http.createServer(async(req,res)=>{
  const u=new URL(req.url,'http://x'),m=req.method;
  if(m==='GET'&&u.pathname==='/'){res.writeHead(200,{'Content-Type':'text/html;charset=utf-8'});return res.end(fs.readFileSync(path.join(__dirname,'index.html')));}
  const b=await body(req);if(b===null)return send(res,400,{err:'JSON不合法'});
  const user=sessions[req.headers['x-token']];
  if(m==='POST'&&u.pathname==='/api/register'){
    if(!b.username||!b.password||b.password.length<6)return send(res,400,{err:'账号必填,密码至少6位'});
    if(db.users[b.username])return send(res,409,{err:'用户已存在'});
    db.users[b.username]={pw:hash(b.password),role:b.role==='merchant'?'merchant':'customer'};save();return send(res,201,{ok:1});}
  if(m==='POST'&&u.pathname==='/api/login'){
    const rec=db.users[b.username];
    if(!rec||rec.pw!==hash(b.password||''))return send(res,401,{err:'账号或密码错误'});
    const t=crypto.randomUUID();sessions[t]=b.username;return send(res,200,{token:t,role:rec.role});}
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
