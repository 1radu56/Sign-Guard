import net.minecraft.text.Text;
import ro.radu.signguard.SafeSignText;
public class TraversalBoundaryAudit {
 static boolean broken(String s) {
  for(int i=0;i<s.length();i++) {
   char c=s.charAt(i);
   if(Character.isHighSurrogate(c)){if(i+1>=s.length()||!Character.isLowSurrogate(s.charAt(++i)))return true;}
   else if(Character.isLowSurrogate(c))return true;
  }return false;
 }
 static void report(String label,Text input){String s=SafeSignText.flatten(input);if(broken(s))throw new AssertionError(label);System.out.println(label+": length="+s.length()+", brokenUnicode="+broken(s));}
 public static void main(String[] args) {
  Text child=Text.literal("\uD83D").append("\uDE00");
  for(int i=0;i<32;i++)child=Text.empty().append(child);
  report("depth cutoff splits pair",child);
  Text wide=Text.empty();
  for(int i=0;i<1022;i++)wide.getSiblings().add(Text.empty());
  wide.getSiblings().add(Text.literal("\uD83D"));wide.getSiblings().add(Text.literal("\uDE00"));
  report("node budget splits pair",wide);
  Text low=Text.empty().append(Text.literal("\uD83D"));
  for(int i=0;i<32;i++)low=Text.empty().append(low);
  report("depth cutoff skips high but keeps later low",Text.empty().append(low).append("\uDE00"));
 }
}
