const ROOT=Deno.env.get("SUPABASE_URL")||"";
const SERVICE=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")||"";
const ANON=Deno.env.get("SUPABASE_ANON_KEY")||"";
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const reply=(status:number,body:unknown)=>new Response(JSON.stringify(body),{status,headers:{"Content-Type":"application/json","Cache-Control":"no-store"}});
class Fault extends Error{constructor(public status:number,public code:string){super(code)}}
async function call(path:string,method:string,key:string,token:string,body?:unknown,prefer?:string){
 const h:Record<string,string>={apikey:key,Authorization:"Bearer "+token,Accept:"application/json"};
 if(body!==undefined)h["Content-Type"]="application/json";
 if(prefer)h.Prefer=prefer;
 const r=await fetch(ROOT+path,{method,headers:h,body:body===undefined?undefined:JSON.stringify(body),redirect:"error",signal:AbortSignal.timeout(15000)});
 const raw=await r.text();let data;try{data=JSON.parse(raw)}catch{data=null}
 return {ok:r.ok,status:r.status,data};
}
function svc(path:string,method="GET",body?:unknown,prefer?:string){return call(path,method,SERVICE,SERVICE,body,prefer)}
const enc=encodeURIComponent;
async function allowed(token:string){
 const u=await call("/auth/v1/user","GET",ANON,token);
 if(!u.ok||!UUID.test(u.data?.id||""))throw new Fault(401,"AUTH_REQUIRED");
 const a=await call("/rest/v1/rpc/pt_admin_live_v2","POST",ANON,token,{});
 if(!a.ok||a.data!==true)throw new Fault(403,"ADMIN_MFA_REQUIRED");
 return u.data.id as string;
}
function pw(value:unknown){if(typeof value!=="string"||value.length<12||value.length>72||!/[A-Za-z]/.test(value)||!/[0-9]/.test(value)||/[\u0000-\u001f]/.test(value))throw new Fault(400,"PASSWORD_12_72_LETTERS_DIGITS");return value}
async function audit(actor:string,target:string,action:string){const r=await svc("/rest/v1/rpc/pt_admin_audit_v2","POST",{p_actor:actor,p_target:target,p_action:action});return r.ok}
function b64u(bytes:Uint8Array){return btoa(String.fromCharCode(...bytes)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/g,"")}
const utf=new TextEncoder();
async function firebaseToken(config:{client_email:string,private_key:string}){
 const now=Math.floor(Date.now()/1000),jwt=b64u(utf.encode(JSON.stringify({alg:"RS256",typ:"JWT"})))+"."+b64u(utf.encode(JSON.stringify({iss:config.client_email,scope:"https://www.googleapis.com/auth/firebase.messaging",aud:"https://oauth2.googleapis.com/token",iat:now,exp:now+3600})));
 const pem=config.private_key.replace(/-----BEGIN PRIVATE KEY-----|-----END PRIVATE KEY-----|\s/g,"");
 const key=await crypto.subtle.importKey("pkcs8",Uint8Array.from(atob(pem),x=>x.charCodeAt(0)),{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["sign"]);
 const signed=jwt+"."+b64u(new Uint8Array(await crypto.subtle.sign("RSASSA-PKCS1-v1_5",key,utf.encode(jwt))));
 const r=await fetch("https://oauth2.googleapis.com/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:new URLSearchParams({grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer",assertion:signed}),redirect:"error",signal:AbortSignal.timeout(12000)});
 const data=await r.json();if(!r.ok||typeof data.access_token!=="string")throw new Fault(503,"FCM_AUTH_FAILED");return data.access_token as string;
}
async function sendPush(id:string){
 if(!UUID.test(id))throw new Fault(400,"INVALID_NOTIFICATION_ID");
 const cfg=Deno.env.get("PT_FCM_SERVICE_ACCOUNT_JSON");if(!cfg)throw new Fault(503,"FCM_NOT_CONFIGURED");
 let config;try{config=JSON.parse(cfg)}catch{throw new Fault(503,"FCM_NOT_CONFIGURED")}
 if(config.project_id!=="pharmatop-learning"||typeof config.client_email!=="string"||typeof config.private_key!=="string")throw new Fault(503,"FCM_WRONG_PROJECT");
 const n=await svc("/rest/v1/app_notifications?select=id,title,body,published_at&id=eq."+enc(id)+"&limit=1");
 const row=n.data?.[0];if(!n.ok||!row)throw new Fault(404,"NOTIFICATION_NOT_FOUND");
 if(!row.published_at||Date.parse(row.published_at)>Date.now())throw new Fault(400,"PUBLISH_NOTIFICATION_FIRST");
 if(typeof row.title!=="string"||typeof row.body!=="string"||utf.encode(row.title+row.body).length>2000)throw new Fault(400,"PUSH_TEXT_TOO_LONG");
 const access=await firebaseToken(config);
 const claim=await svc("/rest/v1/pt_notification_push_v2","POST",{notification_id:id,status:"sending"},"return=representation");
 if(!claim.ok){
  const prior=await svc("/rest/v1/pt_notification_push_v2?select=status,provider_id&notification_id=eq."+enc(id));
  if(prior.ok&&prior.data?.[0])return {status:prior.data[0].status,already_claimed:true};
  throw new Fault(503,"PUSH_CLAIM_FAILED");
 }
 let status="unknown",provider_id=null;
 try{
  const result=await fetch("https://fcm.googleapis.com/v1/projects/pharmatop-learning/messages:send",{method:"POST",headers:{Authorization:"Bearer "+access,"Content-Type":"application/json"},body:JSON.stringify({message:{topic:"pharmatop_general",data:{title:row.title,body:row.body,notification_id:id},android:{priority:"HIGH"}}}),redirect:"error",signal:AbortSignal.timeout(12000)});
  const response=await result.json();status=result.ok&&typeof response.name==="string"?"sent":result.status>=500?"unknown":"failed";provider_id=status==="sent"?response.name:null;
 }catch{status="unknown"}
 const finish=await svc("/rest/v1/pt_notification_push_v2?notification_id=eq."+enc(id),"PATCH",{status,provider_id,finished_at:new Date().toISOString()},"return=representation");
 if(!finish.ok)throw new Fault(503,"PUSH_RECEIPT_UNCERTAIN_DO_NOT_RESEND");
 return {status,already_claimed:false};
}
Deno.serve(async(req)=>{
 try{
  if(req.method!=="POST")return reply(405,{error:"METHOD_NOT_ALLOWED"});
  if(!ROOT||!SERVICE||!ANON)return reply(503,{error:"SERVER_CONFIGURATION_MISSING"});
  const token=(req.headers.get("Authorization")||"").match(/^Bearer ([A-Za-z0-9._-]+)$/)?.[1];if(!token)return reply(401,{error:"AUTH_REQUIRED"});
  const actor=await allowed(token);
  const raw=await req.text();if(utf.encode(raw).length>16384)throw new Fault(413,"PAYLOAD_TOO_LARGE");
  let b;try{b=JSON.parse(raw)}catch{throw new Fault(400,"INVALID_JSON")}
  if(!b||typeof b!=="object"||Array.isArray(b))throw new Fault(400,"INVALID_REQUEST");
  if(b.action==="create_student"){
   const email=typeof b.email==="string"?b.email.trim().toLowerCase():"",name=typeof b.display_name==="string"?b.display_name.trim():"",phone=typeof b.phone==="string"?b.phone.trim():"";
   if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)||email.length>254||name.length<2||name.length>60||phone.length>30||b.email_verified_by_admin!==true)throw new Fault(400,"VERIFY_EMAIL_AND_STUDENT_DETAILS");
   const password=pw(b.password);
   const created=await svc("/auth/v1/admin/users","POST",{email,password,email_confirm:true});
   const id=created.data?.id||created.data?.user?.id;
   if(!created.ok||!UUID.test(id||""))throw new Fault(created.status===422||created.status===400?409:503,"CREATE_ACCOUNT_FAILED_OR_EMAIL_EXISTS");
   const profile=await svc("/rest/v1/learning_profiles","POST",{user_id:id,display_name:name,phone:phone||null,status:"enabled"},"return=representation,resolution=ignore-duplicates");
   const logged=await audit(actor,id,"create_student").catch(()=>false);
   return reply(200,{status:profile.ok?"created":"account_created_profile_pending",user_id:id,email,audit_recorded:logged});
  }
  if(b.action==="reset_password"){
   const id=b.user_id;if(typeof id!=="string"||!UUID.test(id)||id===actor)throw new Fault(400,"INVALID_STUDENT");
   const password=pw(b.password);
   const exists=await svc("/rest/v1/learning_profiles?select=user_id&user_id=eq."+enc(id)+"&limit=1");
   const admin=await svc("/rest/v1/rpc/pt_admin_target_is_admin_v2","POST",{p_target:id});
   if(!exists.ok||!exists.data?.length||!admin.ok||admin.data!==false)throw new Fault(403,"STUDENT_ONLY");
   const r=await svc("/auth/v1/admin/users/"+enc(id),"PUT",{password});
   if(!r.ok)throw new Fault(502,"RESET_FAILED");
   const logged=await audit(actor,id,"reset_password").catch(()=>false);
   return reply(200,{status:"reset",audit_recorded:logged});
  }
  if(b.action==="send_push")return reply(200,await sendPush(String(b.notification_id||"")));
  throw new Fault(400,"UNKNOWN_ACTION");
 }catch(e){if(e instanceof Fault)return reply(e.status,{error:e.code});return reply(503,{error:"REQUEST_FAILED_OR_RESULT_UNCERTAIN"})}
});