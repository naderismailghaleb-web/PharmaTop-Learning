#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1])
java=root/"app/src/main/java/co/pharmatop/learning"
assets=root/"app/src/main/assets"
def change(path,old,new):
    s=path.read_text(encoding="utf-8")
    if s.count(old)!=1: raise SystemExit(f"Unexpected base {path.name}: {old[:80]}")
    path.write_text(s.replace(old,new),encoding="utf-8")
change(root/"app/build.gradle","versionCode 82","versionCode 83")
change(root/"app/build.gradle","versionName '1.1.2'","versionName '1.1.3'")
change(root/"app/src/main/AndroidManifest.xml",'    <activity android:name=".MediaActivity"', '    <activity android:name=".LiveContentActivity" android:exported="false" android:configChanges="orientation|screenSize|keyboardHidden" />\n    <activity android:name=".MediaActivity"')
change(java/"PharmaAuth.java",'c.setRequestProperty("Accept","application/json");if(token!=null)', 'c.setRequestProperty("Accept","application/json");if(path.startsWith("/rest/v1/pt_media_reactions?")&&method.equals("POST"))c.setRequestProperty("Prefer","resolution=merge-duplicates,return=representation");if(token!=null)')
change(java/"PharmaAuth.java","    void close(){worker.shutdown();reads.shutdown();}",'''    // Native-only requests use the same serialized encrypted auth session as the student app.
    Future<Object> liveRequest(String method,String path,JSONObject data){
        return worker.submit(()->{
            if(!path.startsWith("/rest/v1/")||path.contains("..")||path.contains("#"))throw new IOException("invalid route");
            String t=token();if(t==null||activeUid==null||!activeUid.equals(subject(t)))throw new ApiError(401);
            return request(method,path,data,t);
        });
    }
    Future<File> liveDownload(String bucket,String path,File file,int limit){
        return worker.submit(()->{
            if(!java.util.Arrays.asList("pt-media","pt-rx","pt-books").contains(bucket)||!path.matches("[A-Za-z0-9_-]{1,100}/[A-Za-z0-9_-]{1,80}\\\\.(jpg|jpeg|png|webp|pdf)"))throw new IOException("invalid object");
            String t=token();if(t==null||activeUid==null||!activeUid.equals(subject(t)))throw new ApiError(401);
            HttpURLConnection c=(HttpURLConnection)new URL(ROOT+"/storage/v1/object/authenticated/"+bucket+"/"+path).openConnection();
            c.setInstanceFollowRedirects(false);c.setConnectTimeout(15000);c.setReadTimeout(30000);c.setRequestProperty("apikey",KEY);c.setRequestProperty("Authorization","Bearer "+t);
            boolean ok=false;try{
                if(c.getResponseCode()!=200)throw new IOException("file permission or network");
                if(c.getContentLength()>limit)throw new IOException("file size");
                try(InputStream in=c.getInputStream();OutputStream out=new FileOutputStream(file)){byte[] b=new byte[16384];int n,total=0;while((n=in.read(b))!=-1){total+=n;if(total>limit||Thread.currentThread().isInterrupted())throw new IOException("file size");out.write(b,0,n);}}
                ok=true;return file;
            }finally{c.disconnect();if(!ok)file.delete();}
        });
    }
    void close(){worker.shutdown();reads.shutdown();}''')
change(java/"MainActivity.java",'if("open-pediatric-purchased".equals(message.getData())) return;\n                    else if("open-pediatric-preview".equals(message.getData())) return;','if("open-live-books".equals(message.getData())&&auth!=null)runOnUiThread(()->LiveContentActivity.open(this,auth,"books",darkTheme));')
change(java/"MainActivity.java",'&& "open".equals(message.getData())) {\n                    runOnUiThread(()->startActivity(new Intent(this,MediaActivity.class).putExtra("dark",darkTheme)));','&& auth!=null) {\n                    if("open".equals(message.getData()))runOnUiThread(()->MediaActivity.openLive(this,auth,darkTheme));\n                    else if("open-live-rx".equals(message.getData()))runOnUiThread(()->LiveContentActivity.open(this,auth,"rx",darkTheme));')
change(assets/"index.html",'<p class="sub">لا توجد كتب متاحة حاليًا. شراء الكتب مستقل عن Plus.</p>','<p class="sub">شراء الكتب مستقل عن Plus.</p><button id="openLiveBooks">فتح المكتبة</button>')
change(assets/"index.html",'<button id="rxStart" disabled>عرض وصفة تدريبية</button>','<button id="rxStart" disabled>عرض وصفة تدريبية</button><button id="openLiveRx" class="secondary">الوصفات الجديدة من الإدارة</button>')
change(assets/"media-v117.js",";",";\ndocument.getElementById('openLiveBooks').onclick=()=>window.PharmaBooks?.postMessage('open-live-books');\ndocument.getElementById('openLiveRx').onclick=()=>window.PharmaMedia?.postMessage('open-live-rx');\n") if False else None
p=assets/"media-v117.js"
p.write_text(p.read_text(encoding="utf-8")+"\ndocument.getElementById('openLiveBooks').onclick=()=>window.PharmaBooks?.postMessage('open-live-books');\ndocument.getElementById('openLiveRx').onclick=()=>window.PharmaMedia?.postMessage('open-live-rx');\n",encoding="utf-8")
change(java/"MainActivity.java","PharmaMessagingService.subscribeIfAllowed(this);refreshInbox();","PharmaMessagingService.subscribeIfAllowed(this);refreshInbox(true);")
p=java/"MediaActivity.java"
change(p,"    final ExecutorService images=Executors.newFixedThreadPool(2);",'''    private static PharmaAuth pendingAuth;
    private PharmaAuth liveAuth;
    private final ExecutorService feedWorker=Executors.newSingleThreadExecutor();
    private final java.util.concurrent.ConcurrentHashMap<String,String> remoteImages=new java.util.concurrent.ConcurrentHashMap<>();
    private boolean loadingFeed,moreRemote=true;
    private JSONObject cursor;
    static void openLive(Activity owner,PharmaAuth auth,boolean dark){pendingAuth=auth;owner.startActivity(new Intent(owner,MediaActivity.class).putExtra("dark",dark));}
    final ExecutorService images=Executors.newFixedThreadPool(2);''')
change(p,'store=new File(getFilesDir(),"media_official_v1");store.mkdirs();reader();','liveAuth=pendingAuth;pendingAuth=null;store=new File(getCacheDir(),"media-live-"+UUID.randomUUID());store.mkdirs();reader();loadFeed(true);')
change(p,'root.addView(head);','head.addView(button("تحديث",()->loadFeed(true)));root.addView(head);')
change(p,'if(!feed.isEmpty()&&(!query.isEmpty()||!category.isEmpty()))','if(moreRemote&&!loadingFeed)c.addView(button("تحميل المزيد من الخادم",()->loadFeed(false)));if(!feed.isEmpty()&&(!query.isEmpty()||!category.isEmpty()))')
change(p,'if(shown<list.size())cards.addView(button("عرض المزيد ("+(list.size()-shown)+")",()->more(list)));','if(shown<list.size())cards.addView(button("عرض المزيد ("+(list.size()-shown)+")",()->more(list)));else if(moreRemote&&!loadingFeed)cards.addView(button("تحميل المزيد من الخادم",()->loadFeed(false)));')
change(p,'Bitmap b=readBitmap(f,target);','Bitmap b=readLiveBitmap(f,target);')
change(p,'Bitmap b=readBitmap(imageFile(p,i),MediaRules.MAX_SIDE);','Bitmap b=readLiveBitmap(imageFile(p,i),MediaRules.MAX_SIDE);')
change(p,'like.setOnClickListener(v->{prefs.edit().putBoolean("like:"+key,!prefs.getBoolean("like:"+key,false)).apply();likeLabel.run();});','like.setOnClickListener(v->react(p,!prefs.getBoolean("like:"+key,false),prefs.getBoolean("saved:"+key,false),likeLabel));')
change(p,'bookmark.setOnClickListener(v->{boolean b=!prefs.getBoolean("saved:"+key,false);prefs.edit().putBoolean("saved:"+key,b).apply();savedLabel.run();if(tab.equals("saved")&&!b)refresh();});','bookmark.setOnClickListener(v->{boolean b=!prefs.getBoolean("saved:"+key,false);react(p,prefs.getBoolean("like:"+key,false),b,()->{savedLabel.run();if(tab.equals("saved")&&!b)refresh();});});')
change(p,'    void share(JSONObject p)', '''    void loadFeed(boolean restart){
        if(loadingFeed||closed)return;if(liveAuth==null){say("سجّل الدخول ثم افتح Media مرة أخرى.");return;}
        loadingFeed=true;final JSONObject before=restart?null:cursor;
        feedWorker.execute(()->{try{
            JSONObject args=new JSONObject().put("p_limit",15);
            if(before!=null){args.put("p_before_pinned",before.getBoolean("pinned"));args.put("p_before_at",before.getString("published_at"));args.put("p_before_id",before.getString("id"));}
            JSONArray rows=(JSONArray)liveAuth.liveRequest("POST","/rest/v1/rpc/pt_media_page_v1",args).get();
            ArrayList<JSONObject> next=new ArrayList<>();
            for(int i=0;i<rows.length();i++){JSONObject r=rows.getJSONObject(i);String id=r.getString("id");UUID.fromString(id);String folder=id+"-"+UUID.randomUUID();r.put("folder",folder);r.put("video",r.optString("video_id",""));r.put("publishedAt",LiveContentActivity.parseDate(r.optString("published_at")));JSONArray list=r.optJSONArray("images");int count=list==null?0:Math.min(10,list.length());r.put("imageCount",count);for(int k=0;k<count;k++)remoteImages.put(new File(new File(store,folder),"img-"+k).getAbsolutePath(),list.getJSONObject(k).getString("path"));next.add(r);}
            runOnUiThread(()->{if(closed)return;loadingFeed=false;if(restart){feed.clear();cursor=null;}for(JSONObject r:next){boolean exists=false;for(JSONObject old:feed)if(old.optString("id").equals(r.optString("id")))exists=true;if(!exists)feed.add(r);prefs.edit().putBoolean("like:"+r.optString("id"),r.optBoolean("liked")).putBoolean("saved:"+r.optString("id"),r.optBoolean("saved")).apply();}if(!next.isEmpty())cursor=next.get(next.size()-1);moreRemote=rows.length()==15;reader();});
        }catch(Exception e){runOnUiThread(()->{if(!closed){loadingFeed=false;say("تعذر تحديث Media. تحقق من تسجيل الدخول والإنترنت.");}});}});
    }
    Bitmap readLiveBitmap(File f,int target){try{if(!f.exists()){String path=remoteImages.get(f.getAbsolutePath());if(path==null||liveAuth==null)return null;File parent=f.getParentFile();if(parent==null||(!parent.exists()&&!parent.mkdirs()))return null;File tmp=File.createTempFile("img-",".tmp",parent);try{liveAuth.liveDownload("pt-media",path,tmp,4*1024*1024).get();if(!tmp.renameTo(f)&&!f.exists())return null;}finally{tmp.delete();}}return readBitmap(f,target);}catch(Exception e){return null;}}
    void react(JSONObject p,boolean liked,boolean saved,Runnable repaint){
        if(liveAuth==null||closed)return;String id=p.optString("id");feedWorker.execute(()->{try{JSONObject data=new JSONObject().put("post_id",id).put("liked",liked).put("saved",saved);
        liveAuth.liveRequest("POST","/rest/v1/pt_media_reactions?on_conflict=user_id,post_id",data).get();
        runOnUiThread(()->{if(closed)return;prefs.edit().putBoolean("like:"+id,liked).putBoolean("saved:"+id,saved).apply();repaint.run();});}catch(Exception e){runOnUiThread(()->say("تعذر حفظ التفاعل"));}});
    }
    void share(JSONObject p)''')
change(p,'images.shutdownNow();cache.evictAll();super.onDestroy();','images.shutdownNow();feedWorker.shutdownNow();cache.evictAll();deleteFiles(store);super.onDestroy();')
change(p,'    @Override protected void onDestroy()','    private static void deleteFiles(File f){if(f==null)return;File[] children=f.listFiles();if(children!=null)for(File c:children)deleteFiles(c);f.delete();}\n    @Override protected void onDestroy()')
print("Live content integration overlay applied")
