"""Host-side independent reconciliation of R2 stage and dispatch accounting.

Numerical consistency is not native allocation proof. An incomplete
managed receipt cannot become accepted through this function.
"""
def reconcile_completed(policy, receipt, dispatches, *, allow_empty=False):
    if type(receipt) is not dict or receipt.get("outcome") not in ("ok","not_found","partial"):
        return False
    rows=receipt.get("stage_records")
    if type(rows) is not list or type(dispatches) is not list or (not dispatches and allow_empty is not True):
        return False
    if any(type(x) is not dict for x in rows):return False
    if any(x.get("outcome")!="response" for x in dispatches):return False
    pos=total_in=total_out=0
    for dispatch in dispatches:
        step=dispatch["step"]
        step_id=step["id"]
        limits=policy["step_limits"][step_id]
        wire=step.get("wire",{})
        for direction,codes,initial,final,bounds in (
                ("encode",wire.get("request",[]),None,dispatch["outbound"],limits["encode_intermediate_bytes"]),
                ("decode",list(reversed(wire.get("response",[]))),dispatch["raw"],dispatch["decoded"],limits["decode_intermediate_bytes"])):
            previous=initial
            for index,code in enumerate(codes):
                if pos>=len(rows):return False
                row=rows[pos];pos+=1
                if (set(row)!={"dispatch_index","step_id","direction","stage_index","codec","input_bytes","output_bytes","outcome"}
                        or type(row["dispatch_index"]) is not int or type(row["stage_index"]) is not int
                        or (row["dispatch_index"],row["step_id"],row["direction"],row["stage_index"],row["codec"],row["outcome"])
                        !=(dispatch["index"],step_id,direction,index,code,"complete")):
                    return False
                n,m=row["input_bytes"],row["output_bytes"]
                if type(n) is not int or type(m) is not int or min(n,m)<0:return False
                if previous is not None and n!=previous:return False
                if previous is None and n>limits["representation_bytes"]:return False
                bound=final if index==len(codes)-1 else bounds[index]
                if m>bound or (index==len(codes)-1 and m!=final):return False
                if direction=="decode" and m>wire["ratio"]*dispatch["raw"]:return False
                total_in+=n;total_out+=m;previous=m
            if not codes:
                if direction=="decode" and dispatch["raw"]!=dispatch["decoded"]:return False
                if direction=="encode" and dispatch["outbound"]>limits["representation_bytes"]:return False
    if pos!=len(rows):return False
    if not (type(receipt.get("codec_input_bytes_total")) is int
            and type(receipt.get("codec_output_bytes_total")) is int
            and receipt["codec_input_bytes_total"]==total_in<=policy["codec_input_bytes_total"]
            and receipt["codec_output_bytes_total"]==total_out<=policy["codec_output_bytes_total"]):
        return False
    live,peak,count=(receipt.get(k) for k in ("managed_live_bytes","managed_peak_bytes","managed_open_copy_count"))
    backings=receipt.get("managed_open_backings")
    if (any(type(n) is not int or n<0 for n in (live,peak,count))
            or not live<=peak<=policy["managed_live_bytes"]
            or type(backings) is not list or len(backings)!=count
            or any(type(x) is not dict or set(x)!={"origin","bytes"}
                   or type(x["origin"]) is not str or type(x["bytes"]) is not int or x["bytes"]<=0 for x in backings)
            or sum(x["bytes"] for x in backings)!=live):
        return False
    return True
