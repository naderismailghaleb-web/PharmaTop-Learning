package co.pharmatop.admin;
import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.net.Uri;
import android.webkit.*;
import android.view.WindowManager;
import android.util.Base64;
import org.json.JSONObject;
import java.net.URL;
import javax.net.ssl.HttpsURLConnection;
import java.io.*;
import java.nio.charset.StandardCharsets;

public final class AdminActivity extends Activity {
 private static final String ROOT="https://ldjhohgzrrawbnigzlyg.supabase.co";
 private static final String API="sb_publishable_Q5As9cYsEYbfikVeUvSXtQ_CgkliUeq";
 private WebView view;
 private ValueCallback<Uri[]> fileCallback;
 @Override public void onCreate(Bundle state){
  super.onCreate(state);
  getWindow().setFlags(WindowManager.LayoutParams.FLAG_SECURE,WindowManager.LayoutParams.FLAG_SECURE);
  view=new WebView(this);setContentView(view);
  WebView.setWebContentsDebuggingEnabled(false);
  WebSettings s=view.getSettings();
  s.setJavaScriptEnabled(true);s.setDomStorageEnabled(false);s.setAllowFileAccess(false);s.setAllowContentAccess(true);
  s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
  s.setSupportMultipleWindows(false);s.setJavaScriptCanOpenWindowsAutomatically(false);
  view.setWebViewClient(new WebViewClient(){
    @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return true;}
    @Override public boolean shouldOverrideUrlLoading(WebView w,String u){return true;}
    @Override public WebResourceResponse shouldInterceptRequest(WebView w,WebResourceRequest r){
      String u=r.getUrl().toString();
      if(u.startsWith("file:///android_asset/")||u.startsWith("content:")||u.startsWith("blob:")||u.startsWith("data:"))return null;
      return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
    }
  });
  view.setWebChromeClient(new WebChromeClient(){
   @Override public boolean onJsConfirm(WebView w,String url,String message,JsResult result){
     new android.app.AlertDialog.Builder(AdminActivity.this).setMessage(message).setPositiveButton("تأكيد",(d,i)->result.confirm()).setNegativeButton("إلغاء",(d,i)->result.cancel()).setOnCancelListener(d->result.cancel()).show();return true;
   }

   @Override public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> cb,FileChooserParams params){
    if(fileCallback!=null)fileCallback.onReceiveValue(null);fileCallback=cb;
    try{Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");i.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"image/*","application/pdf"});i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,params.getMode()==FileChooserParams.MODE_OPEN_MULTIPLE);startActivityForResult(i,21);return true;}catch(Exception e){fileCallback.onReceiveValue(null);fileCallback=null;return false;}
   }
  });
  view.addJavascriptInterface(new Bridge(),"NativeAdmin");
  view.loadUrl("file:///android_asset/index.html");
 }
 @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request!=21||fileCallback==null)return;Uri[] u=null;if(result==RESULT_OK&&data!=null){if(data.getClipData()!=null){int count=data.getClipData().getItemCount();if(count<=10){u=new Uri[count];for(int i=0;i<count;i++)u[i]=data.getClipData().getItemAt(i).getUri();}}else if(data.getData()!=null)u=new Uri[]{data.getData()};}fileCallback.onReceiveValue(u);fileCallback=null;}
 @Override protected void onDestroy(){if(view!=null){view.removeJavascriptInterface("NativeAdmin");view.destroy();}super.onDestroy();}
 final class Bridge {
  @JavascriptInterface public void openMedia(String raw){
   if(raw==null||!(raw.matches("https://www\\.youtube\\.com/watch\\?v=[A-Za-z0-9_-]{11}")||raw.matches("https://www\\.facebook\\.com/(reel|videos)/[0-9]{5,25}/")||raw.matches("https://www\\.instagram\\.com/reel/[A-Za-z0-9_-]{5,30}/")))return;
   runOnUiThread(()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(raw)));}catch(Exception e){android.widget.Toast.makeText(AdminActivity.this,"تعذر فتح الفيديو",android.widget.Toast.LENGTH_SHORT).show();}});
  }
  @JavascriptInterface public String request(String method,String path,String token,String body,String mime,boolean binary){
   HttpsURLConnection c=null;
   try{
    if(!method.matches("GET|POST|PATCH|DELETE")||!path.matches("/(?:auth/v1|rest/v1|storage/v1|functions/v1)/[^\\r\\n]*")||path.contains("..")||path.contains("#")||path.length()>4096)throw new IOException("Invalid request");
    if(binary&&body.length()>30000000)throw new IOException("File too large");
    c=(HttpsURLConnection)new URL(ROOT+path).openConnection();c.setInstanceFollowRedirects(false);c.setRequestMethod(method);c.setConnectTimeout(20000);c.setReadTimeout(30000);
    c.setRequestProperty("apikey",API);if(token!=null&&!token.isEmpty())c.setRequestProperty("Authorization","Bearer "+token);
    c.setRequestProperty("Accept","application/json");
    if(binary)c.setRequestProperty("x-upsert","false");
    if(path.startsWith("/rest/v1/")&&(method.equals("POST")||method.equals("PATCH")||method.equals("DELETE")))c.setRequestProperty("Prefer","return=representation,resolution=merge-duplicates");
    if(!method.equals("GET")&&!method.equals("DELETE")){
      byte[] data=binary?Base64.decode(body,Base64.DEFAULT):body.getBytes(StandardCharsets.UTF_8);
      if(data.length>(binary?20971520:262144))throw new IOException("Payload too large");
      c.setDoOutput(true);c.setRequestProperty("Content-Type",binary?mime:"application/json");c.setFixedLengthStreamingMode(data.length);
      try(OutputStream o=c.getOutputStream()){o.write(data);}
    }
    int code=c.getResponseCode();InputStream in=code>=200&&code<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream buf=new ByteArrayOutputStream();
    if(in!=null)try(InputStream i=in){byte[] b=new byte[8192];int n;while((n=i.read(b))!=-1){if(buf.size()+n>4000000)throw new IOException("Response too large");buf.write(b,0,n);}}
    return new JSONObject().put("status",code).put("body",buf.toString("UTF-8")).toString();
   }catch(Exception e){try{return new JSONObject().put("status",0).put("body","Network or request error").toString();}catch(Exception ignored){return "{}";}}
   finally{if(c!=null)c.disconnect();}
  }
 }
}
