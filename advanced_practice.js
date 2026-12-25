function debounce(fn,ms){let t;return(...a)=>{clearTimeout(t);t=setTimeout(()=>fn(...a),ms);};}
function makeCounter(){let n=0;return()=>++n;}
const totalPrice=items=>items.filter(i=>i.qty>0).map(i=>i.price*i.qty).reduce((a,b)=>a+b,0);
async function fetchAll(urls,fetchFn){const r=await Promise.allSettled(urls.map(u=>fetchFn(u)));return r.map(x=>x.status==='fulfilled'?x.value:null);}
if(typeof module!=='undefined')module.exports={debounce,makeCounter,totalPrice,fetchAll};
