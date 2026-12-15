package co.pharmatop.ai;

import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.net.Uri;
import android.webkit.*;
import android.graphics.Color;
import android.view.Window;
import android.widget.Toast;
import org.json.JSONObject;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;
import java.util.zip.GZIPInputStream;

public class MainActivity extends Activity {
    private WebView web;
    private final ExecutorService executor=Executors.newSingleThreadExecutor();
    private static final String ENTRY="file:///android_asset/index.html";
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        Window win=getWindow();win.setStatusBarColor(Color.rgb(31,62,82));win.setNavigationBarColor(Color.rgb(13,31,42));
        web=new WebView(this);web.setBackgroundColor(Color.rgb(13,31,42));
        WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);
        s.setBlockNetworkLoads(true);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setJavaScriptCanOpenWindowsAutomatically(false);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest req){return !ENTRY.equals(req.getUrl().toString());}
            @Override public boolean shouldOverrideUrlLoading(WebView view,String url){return !ENTRY.equals(url);}
        });
        web.addJavascriptInterface(new Bridge(),"PharmaAI");setContentView(web);web.loadUrl(ENTRY);
    }
    private String asset(String name,boolean compressed){
        try(InputStream raw=getAssets().open(name);InputStream in=compressed?new GZIPInputStream(raw):raw){
            return read(in, 2_000_000);
        }catch(Exception e){return "[]";}
    }
    static String read(InputStream in,int limit)throws IOException{
        ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n,total=0;
        while((n=in.read(buf))!=-1){total+=n;if(total>limit)throw new IOException("oversize");out.write(buf,0,n);}
        return out.toString(StandardCharsets.UTF_8.name());
    }
    private void callback(String id,JSONObject result){
        runOnUiThread(()->{if(web!=null)web.evaluateJavascript("window.ptCloudResult("+JSONObject.quote(id)+","+JSONObject.quote(result.toString())+")",null);});
    }
    private JSONObject error(String code){JSONObject o=new JSONObject();try{o.put("ok",false);o.put("error",code);}catch(Exception ignored){}return o;}
    private String safeSource(String raw){
        try{URI u=new URI(raw);String h=u.getHost();
            if(!"https".equals(u.getScheme())||h==null||u.getUserInfo()!=null||u.getPort()!=-1)return null;
            if(h.equals("medlineplus.gov")||h.equals("dailymed.nlm.nih.gov")||h.equals("www.merckmanuals.com")||h.equals("www.fda.gov")||h.equals("pubmed.ncbi.nlm.nih.gov"))return u.toString();
        }catch(Exception ignored){}return null;
    }
    static boolean safeEndpoint(String raw){
        try{URI u=new URI(raw);String h=u.getHost();return "https".equals(u.getScheme())&&h!=null&&h.endsWith(".workers.dev")&&h.length()>".workers.dev".length()&&u.getPort()==-1&&u.getUserInfo()==null&&u.getFragment()==null&&u.getQuery()==null&&"/ask".equals(u.getPath());}catch(Exception e){return false;}
    }
    final class Bridge {
        @JavascriptInterface public String knowledge(){return asset("knowledge.json",false);}
        @JavascriptInterface public String drugs(){return asset("drug-index.json.gz",true);}
        @JavascriptInterface public void copy(String text){runOnUiThread(()->{if(text==null)return;((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("PharmaTop AI",text));Toast.makeText(MainActivity.this,"تم النسخ",Toast.LENGTH_SHORT).show();});}
        @JavascriptInterface public void share(String text){runOnUiThread(()->{if(text==null)return;Intent i=new Intent(Intent.ACTION_SEND);i.setType("text/plain");i.putExtra(Intent.EXTRA_TEXT,text);startActivity(Intent.createChooser(i,"PharmaTop AI"));});}
        @JavascriptInterface public void openSource(String url){String s=safeSource(url);if(s!=null)runOnUiThread(()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(s)));}catch(Exception ignored){}});}
        @JavascriptInterface public void ask(String id,String endpoint,String code,String json){
            if(id==null||id.length()>60||!safeEndpoint(endpoint)||code==null||code.length()<24||code.length()>150||json==null||json.length()>4000){callback(id==null?"":id,error("bad_config"));return;}
            executor.submit(()-> {
                HttpURLConnection conn=null;
                try{
                    JSONObject body=new JSONObject(json);String q=body.optString("question","");if(q.isEmpty()||q.length()>600)throw new IOException("question");
                    conn=(HttpURLConnection)new URL(endpoint).openConnection();conn.setConnectTimeout(15000);conn.setReadTimeout(35000);conn.setInstanceFollowRedirects(false);
                    conn.setRequestMethod("POST");conn.setRequestProperty("Content-Type","application/json");conn.setRequestProperty("Authorization","Bearer "+code);conn.setDoOutput(true);
                    byte[] data=json.getBytes(StandardCharsets.UTF_8);conn.setFixedLengthStreamingMode(data.length);try(OutputStream os=conn.getOutputStream()){os.write(data);}
                    int status=conn.getResponseCode();InputStream in=status>=200&&status<300?conn.getInputStream():conn.getErrorStream();
                    if(in==null){callback(id,error("http_"+status));return;}String result;try(InputStream stream=in){result=read(stream,120_000);}
                    if(status>=300&&status<400){callback(id,error("redirect"));return;}
                    JSONObject parsed=new JSONObject(result);if(status<200||status>=300){callback(id,error(parsed.optString("error","http_"+status)));return;}
                    callback(id,parsed);
                }catch(Exception e){callback(id,error("network"));}
                finally{if(conn!=null)conn.disconnect();}
            });
        }
    }
    @Override public void onBackPressed(){if(web!=null)web.evaluateJavascript("window.ptBack&&window.ptBack()",result->{if("false".equals(result)||"null".equals(result))finish();});}
    @Override protected void onDestroy(){executor.shutdownNow();if(web!=null){web.removeJavascriptInterface("PharmaAI");web.destroy();web=null;}super.onDestroy();}
}
