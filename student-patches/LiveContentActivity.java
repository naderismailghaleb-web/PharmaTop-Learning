package co.pharmatop.learning;

import android.app.*;
import android.os.*;
import android.content.*;
import android.graphics.*;
import android.graphics.pdf.PdfRenderer;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

/** Live catalog and reviewed prescription cases. Native auth, private files, no token in HTML. */
public final class LiveContentActivity extends Activity {
    private static PharmaAuth pending;
    static void open(Activity owner,PharmaAuth auth,String mode,boolean dark){
        pending=auth;
        owner.startActivity(new Intent(owner,LiveContentActivity.class).putExtra("mode",mode).putExtra("dark",dark));
    }
    private PharmaAuth auth;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private LinearLayout root,body;
    private TextView status;
    private boolean closed,busy;
    private int generation=0,ink,bg;
    private String mode;
    private PdfRenderer renderer;
    private File pdfFile;
    private ImageView pageImage;
    private Bitmap pageBitmap;
    private int page;
    private String caseEvent;
    private JSONArray caseSelection;
    private static JSONObject obj(Object... a) throws JSONException{JSONObject r=new JSONObject();for(int i=0;i<a.length;i+=2)r.put((String)a[i],a[i+1]);return r;}
    int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    TextView text(String s,int size){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(ink);t.setPadding(dp(6),dp(8),dp(6),dp(8));return t;}
    Button button(String s,Runnable r){Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setOnClickListener(v->{if(!busy)r.run();});return b;}
    void status(String s){status.setText(s);}
    @Override public void onCreate(Bundle b){super.onCreate(b);getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);auth=pending;pending=null;if(auth==null){finish();return;}mode=getIntent().getStringExtra("mode");boolean dark=getIntent().getBooleanExtra("dark",false);ink=dark?0xfff0f7f4:0xff1f3e52;bg=dark?0xff142c38:0xffedf5f2;root=new LinearLayout(this);root.setOrientation(1);root.setLayoutDirection(View.LAYOUT_DIRECTION_RTL);root.setBackgroundColor(bg);root.setPadding(dp(14),dp(18),dp(14),dp(12));root.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(dp(14),i.getSystemWindowInsetTop()+dp(8),dp(14),i.getSystemWindowInsetBottom()+dp(8));return i;});root.addView(button("رجوع",this::finish));root.addView(text("books".equals(mode)?"مكتبة فارماتوب":"فك شفرة الروشتات",24));status=text("",14);root.addView(status);ScrollView sc=new ScrollView(this);body=new LinearLayout(this);body.setOrientation(1);sc.addView(body);root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));setContentView(root);root.requestApplyInsets();load();}
    interface Work{Object run()throws Exception;}
    interface Done{void run(Object value)throws Exception;}
    void task(String label,Work work,Done done){if(busy||closed)return;busy=true;status(label);final int g=++generation;worker.execute(()->{Object value=null;Exception error=null;try{value=work.run();}catch(Exception e){error=e;}final Object result=value;final Exception err=error;runOnUiThread(()->{if(closed||g!=generation){if(result instanceof File)((File)result).delete();return;}busy=false;try{if(err!=null)throw err;status("");done.run(result);}catch(Exception e){status("تعذر إكمال العملية. تحقق من الاتصال والصلاحية ثم أعد المحاولة.");}});});}
    Object read(String path)throws Exception{return auth.liveRequest("GET",path,null).get();}
    Object rpc(String name,JSONObject args)throws Exception{return auth.liveRequest("POST","/rest/v1/rpc/"+name,args).get();}
    void load(){closePdf();body.removeAllViews();body.addView(button("تحديث",this::load));task("جارٍ تحديث المحتوى…",()->{
        if("books".equals(mode)){
            JSONObject r=new JSONObject();r.put("books",read("/rest/v1/pt_books?select=id,title,description,file_path&active=eq.true&order=updated_at.desc&limit=100"));r.put("rights",read("/rest/v1/pt_book_entitlements?select=book_id,active,expires_at&active=eq.true&limit=200"));return r;
        }
        if(!"plus".equals(rpc("learning_get_access",new JSONObject())))return "PLUS_REQUIRED";
        return read("/rest/v1/pt_rx_cases?select=id,title,difficulty,image_path,options,revision&status=eq.published&order=published_at.desc&limit=100");
    },v->{if("books".equals(mode))catalog((JSONObject)v);else if(v instanceof String)status("هذا القسم لمشتركي PharmaTop Plus فقط.");else cases((JSONArray)v);});}
    void catalog(JSONObject data)throws Exception{
        JSONArray a=data.getJSONArray("books"), rights=data.getJSONArray("rights");Set<String> allowed=new HashSet<>();for(int i=0;i<rights.length();i++){JSONObject r=rights.getJSONObject(i);if(!r.optBoolean("active"))continue;String expires=r.optString("expires_at","");if(r.isNull("expires_at")||expires.isEmpty()||parseDate(expires)>System.currentTimeMillis())allowed.add(r.optString("book_id"));}
        body.addView(text("شراء الكتب مستقل عن الاشتراك Plus.",14));if(a.length()==0){body.addView(text("لا توجد كتب منشورة حاليًا.",16));return;}
        for(int i=0;i<a.length();i++){JSONObject r=a.getJSONObject(i);body.addView(text(r.optString("title"),20));if(!r.optString("description").isEmpty())body.addView(text(r.optString("description"),15));boolean entitled=allowed.contains(r.optString("id"));body.addView(button(entitled?"فتح الكتاب":"غير مشترك — تواصل مع الإدارة",()->{if(entitled)openBook(r);else status("يجب منح حسابك صلاحية هذا الكتاب من الإدارة.");}));}
    }
    static long parseDate(String s){try{return java.time.OffsetDateTime.parse(s).toInstant().toEpochMilli();}catch(Exception e){return 0;}}
    void openBook(JSONObject r){task("جارٍ تحميل الكتاب المحمي…",()->{
        File f=File.createTempFile("ptbook-",".pdf",getCacheDir());try{return auth.liveDownload("pt-books",r.getString("file_path"),f,50*1024*1024).get();}catch(Exception e){f.delete();throw e;}
    },v->{File f=(File)v;try{closePdf();pdfFile=f;renderer=new PdfRenderer(ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_READ_ONLY));f.delete();page=0;body.removeAllViews();body.addView(button("رجوع إلى المكتبة",this::load));body.addView(text(r.optString("title"),20));LinearLayout row=new LinearLayout(this);row.addView(button("السابق",()->render(page-1)),new LinearLayout.LayoutParams(0,-2,1));row.addView(button("التالي",()->render(page+1)),new LinearLayout.LayoutParams(0,-2,1));body.addView(row);pageImage=new ImageView(this);pageImage.setAdjustViewBounds(true);pageImage.setScaleType(ImageView.ScaleType.FIT_CENTER);body.addView(pageImage,new LinearLayout.LayoutParams(-1,-2));render(0);}catch(Exception e){f.delete();closePdf();throw e;}});}
    void render(int n){if(renderer==null||n<0||n>=renderer.getPageCount())return;try(PdfRenderer.Page p=renderer.openPage(n)){int w=Math.min(1400,Math.max(600,getResources().getDisplayMetrics().widthPixels));int h=Math.max(1,Math.min(2200,Math.round((float)w*p.getHeight()/p.getWidth())));Bitmap b=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);b.eraseColor(Color.WHITE);p.render(b,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);Bitmap old=pageBitmap;pageBitmap=b;pageImage.setImageBitmap(b);if(old!=null)old.recycle();page=n;status("الصفحة "+(n+1)+" من "+renderer.getPageCount());}catch(Exception e){status("تعذر عرض الصفحة");}}
    void closePdf(){if(pageImage!=null)pageImage.setImageDrawable(null);if(pageBitmap!=null){pageBitmap.recycle();pageBitmap=null;}if(renderer!=null){try{renderer.close();}catch(Exception ignored){}renderer=null;}if(pdfFile!=null){pdfFile.delete();pdfFile=null;}}
    void cases(JSONArray a)throws Exception{if(a.length()==0){body.addView(text("لا توجد روشتات جديدة منشورة حاليًا.",16));return;}for(int i=0;i<a.length();i++){JSONObject c=a.getJSONObject(i);body.addView(button(c.optString("title")+" · "+c.optString("difficulty"),()->openCase(c)));}}
    void openCase(JSONObject c){caseEvent=UUID.randomUUID().toString();caseSelection=null;task("جارٍ تحميل صورة الروشتة…",()->{
        File f=File.createTempFile("ptrx-",".jpg",getCacheDir());try{return auth.liveDownload("pt-rx",c.getString("image_path"),f,4*1024*1024).get();}catch(Exception e){f.delete();throw e;}
    },v->{File f=(File)v;Bitmap b;try{b=MediaActivity.readBitmap(f,1800);}finally{f.delete();}if(b==null)throw new IOException("image");body.removeAllViews();body.addView(button("رجوع إلى الروشتات",this::load));body.addView(text(c.optString("title"),20));ImageView im=new ImageView(this);im.setAdjustViewBounds(true);im.setImageBitmap(b);body.addView(im,new LinearLayout.LayoutParams(-1,-2));im.setOnClickListener(w->{Dialog d=new Dialog(this);ImageView z=new ImageView(this);z.setImageBitmap(b);z.setAdjustViewBounds(true);z.setScaleType(ImageView.ScaleType.FIT_CENTER);d.setContentView(z);d.show();});JSONArray opts=c.getJSONArray("options");ArrayList<CheckBox> checks=new ArrayList<>();for(int i=0;i<opts.length();i++){CheckBox check=new CheckBox(this);check.setTextColor(ink);check.setText(opts.getString(i));checks.add(check);body.addView(check);}TextView feedback=text("",16);Button submit=button("تحقق من الإجابة",()->{if(caseSelection==null){JSONArray selected=new JSONArray();for(int i=0;i<checks.size();i++)if(checks.get(i).isChecked())selected.put(i);if(selected.length()==0){status("حدد خيارًا واحدًا على الأقل.");return;}caseSelection=selected;for(CheckBox ch:checks)ch.setEnabled(false);}final JSONArray picked=caseSelection;task("جارٍ تصحيح الإجابة…",()->rpc("pt_rx_submit_v1",obj("p_id",c.getString("id"),"p_revision",c.getInt("revision"),"p_event_id",caseEvent,"p_selected",picked)),r->{JSONObject x=(JSONObject)r;feedback.setText((x.optBoolean("correct")?"إجابة صحيحة!":"راجع الإجابات الصحيحة.")+" "+x.optString("explanation",""));JSONArray keys=x.optJSONArray("correct_options");if(keys!=null)for(int i=0;i<keys.length();i++){int k=keys.optInt(i,-1);if(k>=0&&k<checks.size())checks.get(k).setTextColor(0xff218653);}status("تم التصحيح على الخادم. لا تُمنح XP لهذه الحالات بعد.");});});body.addView(submit);body.addView(feedback);});}
    @Override protected void onDestroy(){closed=true;generation++;worker.shutdownNow();closePdf();super.onDestroy();}
}
