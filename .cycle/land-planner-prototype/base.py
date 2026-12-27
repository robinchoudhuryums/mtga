import sys,csv,collections,os,re,time,glob,json
sys.path.insert(0,"/home/user/mtga/scripts"); os.chdir("/home/user/mtga")
import deck as D, lib
k=lambda s:s.split(" // ")[0].strip().lower()
P={}
for r in csv.DictReader(open("card-pool.csv")): P.setdefault(k(r["Card Name"]),r)
own=collections.Counter()
for r in csv.DictReader(open("card-library.csv")): own[k(r["Card Name"])]+=int(r["Quantity Owned"] or 0)
bk,bn,_=D.load_collection(); cd=D.load_card_data(); mana=dict(D.load_mana())
decks=[]
for f in sorted(glob.glob("decks/*/*.txt")):
    try: m,c=D.parse_deck_file(f)
    except Exception: continue
    if D.normalize_format(m.get("format"))=="brawl":
        decks.append((f,m,[list(x[:4]) for x in c]))
def island(r): return "Land" in r["Type"].split(" // ")[0]
UL={n:r for n,r in P.items() if island(r) and not own[n] and "brawl" in re.split(r"[;,]",(r["Legalities"] or "")) and "Basic" not in r["Type"]}
