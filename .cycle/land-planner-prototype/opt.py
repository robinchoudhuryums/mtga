import sys,csv,collections,re,json,time
sys.path.insert(0,"/home/user/mtga/scripts"); import os; os.chdir("/home/user/mtga")
import deck as D, lib
def k(s): return s.split(" // ")[0].strip().lower()
P={}
for r in csv.DictReader(open("card-pool.csv")): P.setdefault(k(r["Card Name"]),r)
own=collections.Counter()
for r in csv.DictReader(open("card-library.csv")): own[k(r["Card Name"])]+=int(r["Quantity Owned"] or 0)
bas={"plains":"W","island":"U","swamp":"B","mountain":"R","forest":"G","wastes":""}
did=sys.argv[1]; G=int(sys.argv[2]) if len(sys.argv)>2 else 600
d=D.find_deck(did); meta,cards=D.parse_deck_file(d["path"]); cards=[list(c[:4]) for c in cards]
by_key,by_name,_=D.load_collection(); cd=D.load_card_data(); mana=dict(D.load_mana())
colors=set(meta["colors"]); cmd=k(meta.get("commander") or ""); fmt=D.pool_format_key(meta["format"])
def ev(cs,games=G,seed=None):
    src,n,N,notes=D.deck_source_profile(cs,by_key,by_name,cd,deck_meta=meta)
    kw={} if seed is None else {"seed":seed}
    rows,mt,mu=D.tempo_cast_rows(cs,mana,src,N,by_key,by_name,cd,deck_meta=meta,games=games,**kw)
    tm=sum(r[4]*(5 if k(r[0])==cmd else 1) for r in rows)/(len(rows)+(4 if any(k(r[0])==cmd for r in rows) else 0))
    cm=next((r[4] for r in rows if k(r[0])==cmd),None)
    return tm,dict(mean=round(100*sum(r[4] for r in rows)/len(rows),1),cost=round(100*sum(r[3]-r[4] for r in rows)/len(rows),1),cmdr=cm and round(100*cm,1),src="".join(f"{c}{src[c]} " for c in "WUBRG" if c in colors),t2=round(100*mt.get(2,0)),t3=round(100*mt.get(3,0)))
def island(n): return "Land" in P[k(n)]["Type"].split("//")[0]
PLAIN=re.compile(r"(enters tapped|enters? (the battlefield )?tapped|\{T\}: Add|gain 1 life|scry 1|surveil 1|cycling|^\(|pay 2 life|deals 1 damage to (you|target opponent)|Activate only if you control|As this land enters)",re.I)
def utility(n):
    r=P[k(n)]
    if "//" in r["Card Name"]: 
        return "Land" not in r["Type"].split("//")[-1]
    return any(l.strip() and not PLAIN.search(l) for l in r["Card Text"].split("\n"))
L=[c for c in cards if island(c[1])]; inn={k(c[1]) for c in cards}
deckb={bas[k(c[1])] for c in L if k(c[1]) in bas}
KEEP={'secluded courtyard','unclaimed territory','cavern of souls'}|{k(x) for x in os.environ.get('KEEP','').split(';') if x}
BAN={'lotus field'}|{k(x) for x in os.environ.get('BAN','').split(';') if x}
adds=[];util=[]
lock=D.commander_identity_lock(meta,cd)
for n,r in P.items():
    if n in inn or not own[n] or "Land" not in r["Type"].split("//")[0] or n in bas or n.startswith("snow-covered"): continue
    if fmt not in (r["Legalities"] or "").split(";"): continue
    ci=lib.card_colors(r["Color(s)"])
    if not ci<=set(lock or colors): continue
    pr=lib.land_production(r["Card Text"],r["Color(s)"],commander=lock)
    got=(set(pr["free"])|set(pr.get("gated") or {})|(deckb if pr["fetch"] else set()))&colors
    u=utility(r["Card Name"])
    if n in BAN: continue
    if len(got)>=2 or (len(colors)==1 and got): adds.append(r["Card Name"])
    if u: util.append(r["Card Name"])
t0=time.time()
base,bi=ev(cards); print(f"=== {did} {meta['name']} [{meta['colors']}] base {bi}")
print("  lands:",", ".join((f"{q}x " if q>1 else "")+n+("*" if utility(n) and k(n) not in bas else "") for q,n,*_ in L),"(* = has an ability; never auto-cut)")
cur=[list(c) for c in cards]; cs=base; done=[]
def variant(cs_,cut,add):
    out=[]
    for c in cs_:
        if k(c[1])==k(cut):
            r=P[k(add)]; new=[1,r["Card Name"],r["Set Code"],r["Collector #"]]
            if c[0]>1: out.append([c[0]-1]+list(c[1:])); out.append(new)
            else: out.append(new)
        else: out.append(list(c))
    return out
MAXS=int(sys.argv[3]) if len(sys.argv)>3 else 8
while len(done)<MAXS and time.time()-t0<float(sys.argv[4] if len(sys.argv)>4 else 60):
    cuts=[c[1] for c in cur if island(c[1]) and (k(c[1]) in bas or not utility(c[1])) and k(c[1]) not in KEEP and c[1] not in [a for _,a,_ in done]]
    # pick start cut: always-tapped first
    best=None
    av=[a for a in adds if k(a) not in {k(c[1]) for c in cur}]
    if not av or not cuts: break
    def tapk(n): 
        kd=lib.tapland_kind(P[k(n)]["Card Text"],deckb) if k(n) not in bas else None
        return {"unconditional":0,"conditional":1}.get(kd,2)
    seedcut=sorted(cuts,key=lambda n:(tapk(n),n))[0]
    ra=sorted(((ev(variant(cur,seedcut,a),games=G//2)[0],a) for a in av),reverse=True)[:3]
    for _,a in ra[:2]:
        rc=sorted(((ev(variant(cur,c,a),games=G//2)[0],c) for c in cuts),reverse=True)[:3]
        for _,c in rc:
            s,i=ev(variant(cur,c,a))
            if best is None or s>best[0]: best=(s,c,a,i)
    if best[0]-cs<0.003: break
    done.append((best[1],best[2],round(100*(best[0]-cs),2))); cur=variant(cur,best[1],best[2]); cs=best[0]
    print(f"  -{best[1]} +{best[2]}  (score {100*best[0]:.1f}) {best[3]}",flush=True)
b2=ev(cards,4000,777)[1]; a2=ev(cur,4000,777)[1]
print("  CHECK other seed, 6000 games: before",b2,"-> after",a2)
pass
json.dump(done,open(f"/tmp/claude-0/s/267464313961/scratchpad/lands/{did}.json","w"))
print(f"  {time.time()-t0:.0f}s")
