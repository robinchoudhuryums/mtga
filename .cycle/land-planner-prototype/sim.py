from base import *
NAMES="""Flooded Strand|Polluted Delta|Bloodstained Mire|Arid Mesa|Marsh Flats|Scalding Tarn|Adarkar Wastes|Barkchannel Pathway|Blackcleave Cliffs|Blooming Marsh|Botanical Sanctum|Brushland|Canopy Vista|Clearwater Pathway|Darkslick Shores|Deathcap Glade|Drowned Catacomb|Foreboding Ruins|Fortified Village|Game Trail|Glacial Fortress|Hengegate Pathway|Llanowar Wastes|Mount Doom|Necroblossom Snarl|Nurturing Peatland|Port Town|Prairie Stream|Razorverge Thicket|Seachrome Coast|Shineshadow Snarl|Shipwreck Marsh|Smoldering Marsh|Sulfurous Springs|Sundown Pass|Sunken Hollow|Sunpetal Grove|Waterlogged Grove|Urborg, Tomb of Yawgmoth|Yavimaya, Cradle of Growth|Tarnished Citadel""".split("|")
NAMES=[n for n in NAMES if k(n) in UL]
_o=D._sim_mana_masks
def masks(ip):
    o=_o(ip); nm={x["name"] for x in ip}; b=(4 if "Urborg, Tomb of Yawgmoth" in nm else 0)|(16 if "Yavimaya, Cradle of Growth" in nm else 0)
    return [m|b for m in o] if b else o
D._sim_mana_masks=masks
PURE=re.compile(r"^(\(?\{T\}(, Pay \d+ life)?: Add \{[^.]*\.( This land deals 1 damage to you\.)?\)?|.*enters?(ed)? (the battlefield )?tapped.*|.*don't, (it|this land) enters tapped.*|When this land enters, (scry 1|surveil 1|you gain 1 life|it deals 1 damage).*|\{T\}(, Pay 1 life)?, Sacrifice this land: Search your library.*|.*Activate only if you control an? .*|.*choose a color.*|\{T\}: Add one mana of (any|the chosen) color\.?.*|\{T\}: Add \{C\}\.|\(.*\)|As this land enters, you may.*)$",re.I)
class Deck:
    def __init__(s,f,m,c):
        s.id=re.sub(r"^\d+-","",os.path.basename(os.path.dirname(f))); s.id=f.split("/")[1].split("-")[0]+("" if f.endswith("deck.txt") or not os.path.basename(f)[:2].isdigit() else "")
        b=os.path.basename(f); s.id=(b.split("-")[0] if b[0].isdigit() else f.split("/")[1].split("-")[0]); s.name=m["name"]; s.f=f;s.m=m;s.c=c
        s.lock=set(D.commander_identity_lock(m,cd) or m["colors"]); s.cm=D.deck_commander_colors(m,cd)
        s.L=[];s.other=0
        for q,n,a,b_ in c:
            r=bk.get((n.lower(),a.lower(),b_.lower())) or bn.get(n.lower()); x=cd.get(n.lower()) or cd.get(k(n)); t=(r or {}).get("Type") or (x or {}).get("type") or ""
            if n.lower() in D.BASICS or "Land" in D._primary_type(t): s.L+= [n]*q
            else: s.other+=q
        src,_,N,_n=D.deck_source_profile(c,bk,bn,cd,deck_meta=m)
        s.req={}; s.cmd=k(m.get("commander") or "")
        for p,n,t,strict,*_ in D.cast_on_curve_rows(c,mana,src,N,bk,bn,True):
            d=tuple(sorted((D._COLOR_BIT[x],v) for x,v in strict.items() if x in D._COLOR_BIT and v>0)); s.req.setdefault(n,(t,t,d))
        # collapse identical requirements for speed
        s.w=collections.Counter(s.req.values()); s.u={v:v for v in s.w}; s.cr=next((v for n,v in s.req.items() if k(n)==s.cmd),None)
        s.mm={}
    def model(s,n):
        if n is None: return None
        if n not in s.mm:
            if n=="#blank": s.mm[n]=D.sim_land_model("#blank","{T}: Add {C}.","Land")
            else:
                x=cd.get(n.lower()) or cd.get(k(n)); s.mm[n]=D.sim_land_model(n,"" if n.lower() in D.BASICS else x["text"],"Basic Land" if n.lower() in D.BASICS else x["type"],(x or {}).get("colors"),s.cm)
        return s.mm[n]
    def ev(s,L,games=1500,seeds=(1,)):
        a=b=0
        for sd in seeds:
            h=D.simulate_tempo([s.model(n) for n in L]+[None]*s.other,s.u,games=games,seed=sd)["tempo"]
            a+=100*sum(h[r]*w for r,w in s.w.items())/sum(s.w.values()); b+=100*h[s.cr] if s.cr else 0
        return a/len(seeds),b/len(seeds)
    def cuts(s):
        o=[];cnt=collections.Counter(s.L)
        for i,n in enumerate(s.L):
            if n in s.L[:i]: continue
            if n.lower() in D.BASICS:
                if cnt[n]>=2 and not (s.id=="85" and n=="Mountain"): o.append(i)
                continue
            if n=="White Lotus Hideout": continue
            x=(cd.get(n.lower()) or cd.get(k(n)))["text"]
            if s.id in("95","104") and "gain 1 life" in x: continue
            if all(PURE.match(l.strip()) for l in re.split(r"\n| // ",x) if l.strip()): o.append(i)
        return o
    def cands(s):
        have={k(n) for n in s.L}; o=[]
        for n in NAMES:
            if k(n) in have: continue
            r=UL[k(n)]; ci=lib.card_colors(r["Color(s)"])
            if ci and not ci<=s.lock: continue
            m=s.model(r["Card Name"]); cov=(m["fetch"] or 0)
            if not ci and m["fetch"] and not cov & D._mask(s.lock): continue
            if n.startswith("Urborg") and "B" not in s.lock or n.startswith("Yavimaya") and "G" not in s.lock: continue
            o.append(r["Card Name"])
        return o
ALL=[Deck(*d) for d in decks]
