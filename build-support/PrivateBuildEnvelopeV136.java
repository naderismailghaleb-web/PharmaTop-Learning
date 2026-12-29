import java.nio.file.*;
import java.security.*;
import java.security.spec.MGF1ParameterSpec;
import javax.crypto.*;
import javax.crypto.spec.*;
import java.util.Arrays;
import java.util.HexFormat;

public class PrivateBuildEnvelopeV136 {
 static byte[] read(String p) throws Exception {return Files.readAllBytes(Path.of(p));}
 static void write(String p, byte[] v) throws Exception {Files.write(Path.of(p),v);}
 public static void main(String[] args) throws Exception {
  if(args[0].equals("unwrap")){
   var pass=System.getenv("KEYSTORE_PASSWORD").toCharArray();
   var entryPass=System.getenv("KEY_PASSWORD").toCharArray();
   var ks=KeyStore.getInstance(Path.of(args[1]).toFile(),pass);
   var alias=System.getenv("KEY_ALIAS");
   var cert=ks.getCertificate(alias);
   if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(cert.getEncoded())).equals("30fabdd81182288a9d35c2cfe217c651cd8480e61b0100162acd6c03e9374092"))throw new SecurityException("Signing certificate mismatch");
   var key=ks.getKey(alias,entryPass);
   var cipher=Cipher.getInstance("RSA/ECB/OAEPPadding");
   cipher.init(Cipher.DECRYPT_MODE,key,new OAEPParameterSpec("SHA-256","MGF1",MGF1ParameterSpec.SHA256,PSource.PSpecified.DEFAULT));
   var raw=cipher.doFinal(read(args[2]));
   if(raw.length!=32)throw new SecurityException("Invalid session key");
   write(args[3],raw);Arrays.fill(raw,(byte)0);
  }else{
   var key=new SecretKeySpec(read(args[1]),"AES");var cipher=Cipher.getInstance("AES/GCM/NoPadding");
   var input=read(args[2]);byte[] nonce=new byte[12];
   if(args[0].equals("decrypt")||args[0].equals("decrypt-output")){
    System.arraycopy(input,0,nonce,0,12);cipher.init(Cipher.DECRYPT_MODE,key,new GCMParameterSpec(128,nonce));
    cipher.updateAAD((args[0].equals("decrypt-output")?"pharmatop-private-build-output-v1":"pharmatop-private-build-input-v1").getBytes(java.nio.charset.StandardCharsets.UTF_8));
    write(args[3],cipher.doFinal(input,12,input.length-12));
   }else if(args[0].equals("encrypt")){
    new SecureRandom().nextBytes(nonce);cipher.init(Cipher.ENCRYPT_MODE,key,new GCMParameterSpec(128,nonce));
    cipher.updateAAD("pharmatop-private-build-output-v1".getBytes(java.nio.charset.StandardCharsets.UTF_8));
    byte[] encrypted=cipher.doFinal(input),out=Arrays.copyOf(nonce,nonce.length+encrypted.length);
    System.arraycopy(encrypted,0,out,nonce.length,encrypted.length);write(args[3],out);
   }else throw new IllegalArgumentException("Unsupported mode");
  }
 }
}
