// Independent protocol API oracle for catalog.thrift. No product code or network.
import java.util.HexFormat;
import java.util.Arrays;
import org.apache.thrift.protocol.*;
import org.apache.thrift.transport.TMemoryBuffer;

class ThriftVectors {
    static void field(TProtocol out, String name, byte type, int number) throws Exception {
        out.writeFieldBegin(new TField(name, type, (short) number));
    }
    static void end(TProtocol out) throws Exception {
        out.writeFieldStop();
        out.writeStructEnd();
    }
    public static void main(String[] args) throws Exception {
        for (String encoding : new String[]{"binary","compact","json"}) {
            for (String variant : new String[]{"call","reply","unknown","wrong","missing","method","sequence"}) {
                var buffer = new TMemoryBuffer(256);
                TProtocol out = switch (encoding) {
                    case "binary" -> new TBinaryProtocol(buffer);
                    case "compact" -> new TCompactProtocol(buffer);
                    default -> new TJSONProtocol(buffer);
                };
                boolean call = variant.equals("call");
                out.writeMessageBegin(new TMessage(variant.equals("method") ? "other" : "lookup",
                      call ? TMessageType.CALL : TMessageType.REPLY, variant.equals("sequence") ? 30 : 29));
                out.writeStructBegin(new TStruct(call ? "lookup_args" : "lookup_result"));
                field(out, call ? "row" : "success", TType.STRUCT, call ? 1 : 0);
                out.writeStructBegin(new TStruct("Item"));
                if (variant.equals("wrong")) {
                    field(out,"id",TType.STRING,1);
                    out.writeString("42");
                } else {
                    field(out,"id",TType.I32,1);
                    out.writeI32(42);
                }
                out.writeFieldEnd();
                field(out,"values",TType.LIST,4);
                out.writeListBegin(new TList(TType.I16,3));
                for (short v : new short[]{-32768,0,32767}) out.writeI16(v);
                out.writeListEnd();
                out.writeFieldEnd();
                if (!variant.equals("missing")) {
                    field(out,"available",TType.BOOL,8);
                    out.writeBool(false);
                    out.writeFieldEnd();
                }
                field(out,"label",TType.STRING,13);
                out.writeString("آب");
                out.writeFieldEnd();
                if (variant.equals("unknown")) {
                    field(out,"more",TType.I64,65);
                    out.writeI64(999);
                    out.writeFieldEnd();
                }
                end(out);
                out.writeFieldEnd();
                end(out);
                out.writeMessageEnd();
                System.out.println(encoding+"."+variant+" "+
                    HexFormat.of().formatHex(Arrays.copyOf(buffer.getArray(),buffer.length())));
            }
        }
    }
}
