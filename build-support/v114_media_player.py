#!/usr/bin/env python3
"""Fix YouTube ID parsing and render an official inline player for live Media."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
java=root/"app/src/main/java/co/pharmatop/learning"
def change(path,old,new):
    s=path.read_text(encoding="utf-8")
    if s.count(old)!=1: raise SystemExit(f"Unexpected base {path.name}: {old[:100]}")
    path.write_text(s.replace(old,new),encoding="utf-8")
change(root/"app/build.gradle","versionCode 83","versionCode 84")
change(root/"app/build.gradle","versionName '1.1.3'","versionName '1.1.4'")
change(java/"MediaRules.java","    static String youtubeId(String raw){\n        try{","    static String youtubeId(String raw){\n        if(raw==null)return null;\n        if(raw.matches(\"[A-Za-z0-9_-]{11}\"))return raw;\n        try{")
change(root/"tests/MediaRulesTest.java",'        check(id.equals(MediaRules.youtubeId("https://www.youtube.com/watch?v="+id)),"watch URL");','''        check(id.equals(MediaRules.youtubeId(id)),"server-supplied bare video ID");
        check("Pj05akgI910".equals(MediaRules.youtubeId("Pj05akgI910")),"reported PharmaTop video ID");
        check(MediaRules.youtubeId("bad&x")==null,"reject malformed bare ID");
        check(MediaRules.youtubeId(null)==null,"reject null");
        check(id.equals(MediaRules.youtubeId("https://www.youtube.com/watch?v="+id)),"watch URL");''')
change(root/"tests/MediaRulesTest.java","28 assertions","32 assertions")
p=java/"MediaActivity.java"
change(p,"Dialog activeDialog; WebView player;","Dialog activeDialog; WebView player;\n    private WebView inlinePlayer; private FrameLayout inlineBox; private Runnable inlineRestore; private Dialog inlineFullscreen; private boolean firstVideoShown; private String feedError=\"\";")
change(p,"    void refresh(){generation++;shown=0;","    void refresh(){releaseInline(false);firstVideoShown=false;generation++;shown=0;")
change(p,'String title=tab.equals("saved")?"لا توجد محفوظات":"لا يوجد محتوى متاح حاليًا";','String title=loadingFeed?"جارٍ تحميل PharmaTop Media…":!feedError.isEmpty()?feedError:tab.equals("saved")?"لا توجد محفوظات":"لا يوجد محتوى متاح حاليًا";')
change(p,'loadingFeed=true;final JSONObject before','loadingFeed=true;feedError="";if(feed.isEmpty())refresh();final JSONObject before')
change(p,'loadingFeed=false;say("تعذر تحديث Media. تحقق من تسجيل الدخول والإنترنت.");','loadingFeed=false;feedError="تعذر تحديث Media. تحقق من تسجيل الدخول والإنترنت.";if(feed.isEmpty())refresh();else say(feedError);')
change(p,'''if(!p.optString("kind").equals("post")&&id!=null){Button play=button(p.optString("kind").equals("reel")?"▶  مشاهدة الريلز":"▶  مشاهدة الفيديو",()->play(p));accent(play);LinearLayout.LayoutParams vp=new LinearLayout.LayoutParams(-1,dp(48));vp.topMargin=dp(6);c.addView(play,vp);}''','''if(!p.optString("kind").equals("post")&&id!=null){inlineVideo(c,p,id);}''')
change(p,'    void loadVideo(WebView w,String id){w.loadUrl("https://www.youtube.com/embed/"+id+"?playsinline=1&controls=1&autoplay=0&fs=1",Collections.singletonMap("Referer","https://"+getPackageName()+"/"));}',r'''    void loadVideo(WebView w,String id){
        // Official iframe with the app's HTTPS origin as Referer, no token or private data.
        if(!id.matches("[A-Za-z0-9_-]{11}"))return;
        String base="https://"+getPackageName()+"/";
        String html="<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><meta name='referrer' content='strict-origin'></head><body style='margin:0;background:#000'><iframe title='YouTube video' style='position:absolute;inset:0;width:100%;height:100%;border:0' src='https://www.youtube.com/embed/"+id+"?playsinline=1&amp;controls=1&amp;autoplay=0&amp;fs=1' referrerpolicy='strict-origin' allow='accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen' allowfullscreen></iframe></body></html>";
        w.loadDataWithBaseURL(base,html,"text/html","UTF-8",null);
    }
    void inlineVideo(LinearLayout card,JSONObject post,String id){
        FrameLayout box=new FrameLayout(this);box.setBackgroundColor(Color.BLACK);
        int width=Math.max(dp(200),getResources().getDisplayMetrics().widthPixels-dp(52));
        int height=post.optString("kind").equals("reel")?Math.min(dp(480),Math.round(width*16f/9)):Math.max(dp(200),Math.round(width*9f/16));
        card.addView(box,new LinearLayout.LayoutParams(-1,height));
        Runnable activate=()->showInline(box,id,post.optString("title"));
        Runnable preview=()->showVideoPreview(box,id,activate);
        preview.run();
        LinearLayout actions=new LinearLayout(this);
        Button watch=button("▶ مشاهدة داخل التطبيق",activate),full=button("ملء الشاشة",()->{releaseInline(true);play(post);});
        actions.addView(watch,new LinearLayout.LayoutParams(0,dp(48),1));
        actions.addView(full,new LinearLayout.LayoutParams(0,dp(48),1));card.addView(actions);
        if(!firstVideoShown){firstVideoShown=true;showInline(box,id,post.optString("title"));}
    }
    void showVideoPreview(FrameLayout box,String id,Runnable activate){
        box.removeAllViews();ImageView thumb=new ImageView(this);thumb.setScaleType(ImageView.ScaleType.FIT_CENTER);thumb.setContentDescription("معاينة فيديو YouTube");thumb.setOnClickListener(v->activate.run());box.addView(thumb,new FrameLayout.LayoutParams(-1,-1));
        TextView hint=text("▶",34,true);hint.setTextColor(Color.WHITE);hint.setGravity(Gravity.CENTER);hint.setContentDescription("تشغيل الفيديو داخل التطبيق");hint.setOnClickListener(v->activate.run());box.addView(hint,new FrameLayout.LayoutParams(dp(64),dp(64),Gravity.CENTER));
        String key="youtube-thumb:"+id;Bitmap cached=cache.get(key);if(cached!=null){thumb.setImageBitmap(cached);return;}
        if(!id.matches("[A-Za-z0-9_-]{11}")||closed)return;
        final int g=generation;
        images.execute(()->{Bitmap bitmap=null;java.net.HttpURLConnection connection=null;try{
            connection=(java.net.HttpURLConnection)new java.net.URL("https://i.ytimg.com/vi/"+id+"/hqdefault.jpg").openConnection();connection.setConnectTimeout(7000);connection.setReadTimeout(7000);connection.setInstanceFollowRedirects(false);
            if(connection.getResponseCode()!=200)return;try(InputStream in=connection.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[8192];int n,total=0;while((n=in.read(b))!=-1){total+=n;if(total>1024*1024)return;out.write(b,0,n);}byte[] data=out.toByteArray();bitmap=BitmapFactory.decodeByteArray(data,0,data.length);}
            if(bitmap!=null)cache.put(key,bitmap);
        }catch(Exception ignored){}finally{if(connection!=null)connection.disconnect();}
        final Bitmap result=bitmap;runOnUiThread(()->{if(!closed&&g==generation&&result!=null&&thumb.getParent()==box)thumb.setImageBitmap(result);});});
    }
    void showInline(FrameLayout box,String id,String title){
        if(closed)return;if(inlineBox==box&&inlinePlayer!=null)return;releaseInline(true);
        box.removeAllViews();WebView w=new WebView(this);inlineBox=box;inlinePlayer=w;
        inlineRestore=()->showVideoPreview(box,id,()->showInline(box,id,title));
        WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setMediaPlaybackRequiresUserGesture(true);s.setGeolocationEnabled(false);s.setJavaScriptCanOpenWindowsAutomatically(false);if(Build.VERSION.SDK_INT>=26)s.setSafeBrowsingEnabled(true);
        w.setWebViewClient(new WebViewClient(){public boolean shouldOverrideUrlLoading(WebView a,WebResourceRequest r){if(!r.isForMainFrame())return false;Uri u=r.getUrl();return !("https".equals(u.getScheme())&&getPackageName().equals(u.getHost()));}public void onReceivedError(WebView a,WebResourceRequest r,WebResourceError e){if(r.isForMainFrame())say("تعذر تشغيل الفيديو. تحقق من الاتصال.");}});
        w.setWebChromeClient(new WebChromeClient(){public void onShowCustomView(View v,CustomViewCallback cb){
            if(inlineFullscreen!=null){cb.onCustomViewHidden();return;}
            Dialog full=new Dialog(MediaActivity.this,android.R.style.Theme_Material_NoActionBar_Fullscreen);
            inlineFullscreen=full;full.setContentView(v);full.setOnDismissListener(d->{if(inlineFullscreen==full)inlineFullscreen=null;cb.onCustomViewHidden();});full.show();
        }public void onHideCustomView(){if(inlineFullscreen!=null)inlineFullscreen.dismiss();}});
        box.addView(w,new FrameLayout.LayoutParams(-1,-1));loadVideo(w,id);
    }
    void releaseInline(boolean restore){
        if(inlineFullscreen!=null){inlineFullscreen.dismiss();inlineFullscreen=null;}
        WebView old=inlinePlayer;FrameLayout box=inlineBox;Runnable preview=inlineRestore;inlinePlayer=null;inlineBox=null;inlineRestore=null;
        if(old!=null){old.stopLoading();old.onPause();if(box!=null)box.removeView(old);old.destroy();}
        if(restore&&!closed&&preview!=null)preview.run();
    }''')
change(p,"    @Override protected void onStop(){super.onStop();","    @Override protected void onStop(){super.onStop();releaseInline(true);")
change(p,"    @Override protected void onDestroy(){closed=true;","    @Override protected void onDestroy(){closed=true;releaseInline(false);")
# Update legacy offline-only guard to reflect the existing authenticated feed.
test=root/"tests/media-student-only.test.cjs"
change(test,"'media_official_v1'","'media-live-','pt_media_page_v1','inlineVideo(','loadDataWithBaseURL(','releaseInline('")
change(test,r"versionCode 81\s+versionName '1\.1\.1'",r"versionCode 84\s+versionName '1\.1\.4'")
print("1.1.4 media: raw YouTube IDs supported, inline official player and feed status")
