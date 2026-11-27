import java.util.Random;
import net.minecraft.network.chat.Component;
import ro.radu.signguard.SafeSignText;
public class GeneratedAudit {
 static boolean broken(String s){for(int i=0;i<s.length();i++){char c=s.charAt(i);if(Character.isHighSurrogate(c)){if(i+1>=s.length()||!Character.isLowSurrogate(s.charAt(++i)))return true;}else if(Character.isLowSurrogate(c))return true;}return false;}
 public static void main(String[] args){
  Random random=new Random(140263);int broken=0,splitBroken=0;
  for(int test=0;test<2000;test++){
   StringBuilder plain=new StringBuilder();for(int i=0,n=random.nextInt(8000);i<n;i++)plain.append(random.nextInt(8)==0?"😀":"x");
   // Each component in this cohort is individually valid Unicode.
   Component root=Component.empty();int offset=0;
   while(offset<plain.length()){
    int end=Math.min(plain.length(),offset+1+random.nextInt(30));
    if(end<plain.length()&&Character.isHighSurrogate(plain.charAt(end-1)))end++;
    Component child=Component.literal(plain.substring(offset,end));
    for(int j=0,n=random.nextInt(40);j<n;j++)child=Component.empty().append(child);
    root.getSiblings().add(child);offset=end;
   }
   String result=SafeSignText.flatten(root);if(result.length()>384)throw new AssertionError("Length limit exceeded");if(broken(result))broken++;
  }
  for(int i=0;i<100;i++){
   Component root=Component.empty();for(int j=0;j<1022;j++)root.getSiblings().add(Component.empty());
   root.getSiblings().add(Component.literal("\uD83D"));root.getSiblings().add(Component.literal("\uDE00"));
   if(broken(SafeSignText.flatten(root)))splitBroken++;
  }
  if(broken!=0||splitBroken!=0)throw new AssertionError("Generated Unicode regression: "+broken+" / "+splitBroken);
  System.out.println("Generated individually-valid-component trees: 2000; malformed outputs="+broken+"; no exceptions or length overruns");
  System.out.println("Split-surrogate node-budget cases: 100; malformed outputs="+splitBroken);
 }
}
