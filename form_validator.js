function validateName(n){n=(n||"").trim();return n.length>=2&&n.length<=20;}
function validateEmail(e){e=(e||"").trim();return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e);}
function validateMessage(m){m=(m||"").trim();return m.length>=5&&m.length<=500;}
function validateForm(f){const errors=[];if(!validateName(f.name))errors.push("name");if(!validateEmail(f.email))errors.push("email");if(!validateMessage(f.message))errors.push("message");return{ok:errors.length===0,errors};}
if(typeof module!=="undefined")module.exports={validateName,validateEmail,validateMessage,validateForm};
