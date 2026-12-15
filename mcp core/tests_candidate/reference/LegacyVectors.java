// Offline reference generation only. No external input or network.
import java.io.ByteArrayOutputStream;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import com.caucho.burlap.io.BurlapOutput;
import com.caucho.hessian.io.Hessian2Output;
import com.caucho.hessian.io.HessianOutput;
import com.caucho.hessian.io.AbstractHessianOutput;
import flex.messaging.io.SerializationContext;
import flex.messaging.io.amf.*;

class LegacyVectors {
    static final String METHOD = "catalog.read";

    static void emit(String name, ByteArrayOutputStream buffer) {
        System.out.println(name + " " + HexFormat.of().formatHex(buffer.toByteArray()));
    }

    public static void main(String[] args) throws Exception {
        for (String kind : new String[]{"call", "reply", "fault"}) {
            var row = new LinkedHashMap<String,Object>();
            row.put("id", 42);
            row.put("label", "آب");
            row.put("active", false);
            Object[] params = {"آب", 42, false, null};
            Object[] rows = {row, row};
            boolean call = kind.equals("call");
            boolean fault = kind.equals("fault");
            for (int version : new int[]{1,2}) {
                var buf = new ByteArrayOutputStream();
                AbstractHessianOutput out = version == 1 ? new HessianOutput(buf) : new Hessian2Output(buf);
                if (call) out.call(METHOD, params);
                else if (fault) {
                    out.writeFault("NotFound", "missing", null);
                } else {
                    out.startReply();
                    out.writeObject(rows);
                    out.completeReply();
                }
                out.flush();
                emit("hessian"+version+"."+kind, buf);
            }
            var buf = new ByteArrayOutputStream();
            var xml = new BurlapOutput(buf);
            if (call) xml.call(METHOD, params);
            else {
                xml.startReply();
                if (fault) xml.writeFault("NotFound", "missing", null);
                else xml.writeObject(rows);
                xml.completeReply();
            }
            emit("burlap."+kind, buf);

            for (int version : new int[]{0,3}) {
                var body = new ByteArrayOutputStream();
                var context = new SerializationContext();
                var amf = new AmfMessageSerializer();
                amf.initialize(context, body, null);
                var msg = new ActionMessage(version);
                var error = new LinkedHashMap<String,String>();
                error.put("code", "NotFound");
                error.put("message", "missing");
                msg.addBody(new MessageBody(call ? METHOD : fault ? "/1/onStatus" : "/1/onResult",
                    call ? "/1" : "null", call ? params : fault ? error : rows));
                amf.writeMessage(msg);
                emit("amf"+version+"."+kind, body);
            }
        }
    }
}
