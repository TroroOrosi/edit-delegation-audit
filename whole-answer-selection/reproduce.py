"""Run with python -I reproduce.py. No model, network, or packages required."""
import hashlib
import json
from collections import Counter
from pathlib import Path
from random import Random
from statistics import mean, stdev

EXPECTED = "bc748f4b76265e4fec8a76db507a7c3a2adad5ecb26f284394b50488b712a5a2"

def require(test, msg):
    if not test:
        raise ValueError(msg)

def load():
    blob = Path(__file__).with_name("counts.json").read_bytes()
    require(hashlib.sha256(blob).hexdigest() == EXPECTED, "counts.json checksum mismatch")
    obj = json.loads(blob)
    rows = [dict(zip(obj["columns"], vals, strict=True)) for vals in obj["rows"]]
    for r in rows:
        require(r["best6"] <= min(r["raw"],r["whole"],r["mbr"],r["near"]), "oracle")
        require((r["chg_whole"]>0) == (r["top"]>0), "decision")
        require((r["chg_patch"]>0) == bool(r["gate"]), "gate")
        for k in r:
            if k.startswith("chg_"):
                require(abs(r[k[4:]] - r["raw"]) <= r[k], "triangle")
        r["pick1"] = min(r["raw"],r["whole"])
        r["pick2"] = min(r["raw"],r["mbr"])
    require(len(rows)==len({(r["person"],r["doc"],r["seg"]) for r in rows})==1944, "row keys")
    require([sum(r["n"] for r in rows if r["person"]==p) for p in range(16)] ==
            [3000]*8+[2797]*8, "token totals")
    return rows,obj

def analysis(rows,obj):
    methods = "raw whole patch mbr near always loo partner none opus6 peer pick1 pick2 best6".split()
    docs = sum(obj["batches"], [])
    require(len(set(docs))==len(docs)==19, "documents")
    rng = Random(20261225)
    # For each sampled document list, all eight people per language share its denominator.
    # Store resampled weights so differences remain paired across people and methods.
    bydoc = [[ [r for r in rows if r["doc"]==d and r["person"]//8==l]
               for d in docs] for l in (0,1)]
    totals = [[sum(r["n"] for r in g) for g in groups] for groups in bydoc]
    weights = []
    for _ in range(2000):
        draw = Counter(rng.choice(b) for b in obj["batches"] for _ in b)
        coeff = []
        for lang in range(2):
            den = sum(draw[d]*v for d,v in zip(docs,totals[lang]))
            coeff.extend(500*draw[d]/den for d in docs)
        weights.append(coeff)
    people = [[r for r in rows if r["person"]==p] for p in range(16)]
    def rates(k):
        return [1000*sum(r[k] for r in person)/sum(r["n"] for r in person) for person in people]
    person = {k:rates(k) for k in methods}
    vector = {k:[sum(r[k] for r in g) for groups in bydoc for g in groups] for k in methods}
    def contrast(k,b):
        dif = [x-y for x,y in zip(person[k],person[b])]
        pairs = [(x+y)/2 for x,y in zip(dif[::2],dif[1::2])]
        m = mean(pairs)
        h = 2.3646*stdev(pairs)/(8**0.5)
        dv = [x-y for x,y in zip(vector[k],vector[b])]
        boot = sorted(sum(x*y for x,y in zip(dv,w)) for w in weights)
        print(f"{k+'-'+b:<16} {m:+7.2f} [{m-h:+7.2f},{m+h:+7.2f}] [{boot[50]:+7.2f},{boot[1950]:+7.2f}]"
              f"  {sum(t<0 for t in pairs)}/8 {sum(t<0 for t in dif):2d}/16  {mean(dif[:8]):+7.2f} {mean(dif[8:]):+7.2f}")
        return m+h,boot[1950]
    print("1944 editor-segments | 16 editors | 8 pairs | 19 documents | checks OK")
    print("method   rework  change count   (- / = / + among changed)  saved   added   absolute")
    print(f"raw      {mean(person['raw']):7.2f}")
    for k in methods[1:-3]:
        ch = [r for r in rows if r["chg_"+k]]
        ds = [r[k]-r["raw"] for r in ch]
        saved = sum(500*max(0,r["raw"]-r[k])/sum(totals[r["person"]//8]) for r in ch)
        added = sum(500*max(0,r[k]-r["raw"])/sum(totals[r["person"]//8]) for r in ch)
        print(f"{k:<8} {mean(person[k]):7.2f} {mean(rates('chg_'+k)):7.2f} {len(ds):4d}   "
              f"{sum(x<0 for x in ds):4d} {ds.count(0):4d} {sum(x>0 for x in ds):4d}             "
              f"{saved:6.2f}  {added:6.2f}  {added+saved:6.2f}")
    print("contrast           mean      pair 95%         doc 95%      improved       IT      NL")
    for k in methods[1:]:
        limits = contrast(k,"raw")
        if k=="whole":
            primary = limits
    for k in ["partner","none","opus6","peer","patch","mbr","near","loo"]:
        contrast("whole",k)
    print("Distance rule (both upper bounds < -20):", "PASS" if max(primary)<-20 else "FAIL")
    print("Exploratory: weighted savings if 80% of available benefit is retained")
    for k in ["whole","near","mbr"]:
        gain = sum(500*max(0,r["raw"]-r[k])/sum(totals[r["person"]//8]) for r in rows)
        loss = sum(500*max(0,r[k]-r["raw"])/sum(totals[r["person"]//8]) for r in rows)
        need = 1-(0.8*gain-20)/loss
        veto = "impossible" if need>1 else f"{100*max(0,need):.2f}%"
        print(f"{k}: if 80% of harm is also avoided {0.8*gain-0.2*loss:.2f}, harm to avoid for 20: {veto}")
    for r in rows:
        r["both"] = min(r["raw"],r["near"],r["mbr"])
    print("Exploratory: perfect choice between raw, near and mbr saves",
          f"{mean(person['raw'])-mean(rates('both')):.2f}")
    print("Whole - raw, per editor:", " ".join(f"{a-b:+.2f}" for a,b in zip(person["whole"],person["raw"])))
    def split(label,pred,k,b,renorm=False):
        subset = [r for r in rows if pred(r)]
        dif = []
        for l in (0,1):
            rr = [r for r in subset if r["person"]//8==l]
            n = sum(r["n"] for r in rr) if renorm else sum(totals[l])
            dif.append(1000*sum(r[k]-r[b] for r in rr)/n)
        print(f"{label:<24} n={len(subset):4d} {k}-{b} {mean(dif):+7.2f}")
    print("Diagnostics (contribution per 1000 across all rows except domain rates)")
    split("accepted",lambda r:r["top"]>0,"whole","patch")
    split("declined after gate",lambda r:r["gate"] and r["top"]<=0,"whole","patch")
    split("mbr outside gate",lambda r:not r["gate"],"always","raw")
    for name,yes in [("social",True),("biomedical",False)]:
        split(name,lambda r:(r["doc"] in obj["social"])==yes,"whole","raw",True)
    for lang,name in enumerate(["IT","NL"]):
        rr = [r for r in rows if r["person"]//8==lang]
        print(name,"gate, accepted, declined, zero, unchanged:",sum(r["gate"] for r in rr),
              sum(r["top"]>0 for r in rr),sum(r["gate"] and r["top"]<=0 for r in rr),
              sum(r["gate"] and r["top"]==0 for r in rr),sum(r["top"]<=0 for r in rr))
        for code,label in enumerate(["sample","old positive","same rows now"]):
            a = [(rows[i],y) for i,c,y in obj["audit"] if c==code and rows[i]["person"]//8==lang]
            print(f"  {label}: {len(a)} rows, {len({(r['doc'],r['seg']) for r,y in a})} distinct IDs,"
                  f" severe {sum(y==1 for r,y in a)}, uncertain {sum(y==2 for r,y in a)},"
                  f" changed {sum(r['chg_patch' if code==1 else 'chg_whole']>0 for r,y in a)}")
if __name__ == "__main__":
    analysis(*load())
