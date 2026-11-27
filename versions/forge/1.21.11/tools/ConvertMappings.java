import java.nio.file.*;
import net.fabricmc.mappingio.*;
import net.fabricmc.mappingio.tree.*;
import net.fabricmc.mappingio.format.*;
public class ConvertMappings {
 public static void main(String[] args) throws Exception {
  MemoryMappingTree tree=new MemoryMappingTree();
  MappingReader.read(Path.of(args[0]),tree);
  System.out.println(tree.getSrcNamespace()+" -> "+tree.getDstNamespaces());
  try(MappingWriter writer=MappingWriter.create(Path.of(args[1]),MappingFormat.TINY_2_FILE)){tree.accept(writer);}
 }
}
