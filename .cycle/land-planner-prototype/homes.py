import sys; sys.path.insert(0,"/tmp/claude-0/s/267464313961/scratchpad/craft"); from sim2 import *
from multiprocessing import Pool
T=[P[k(x)]["Card Name"] for x in ("Flooded Strand","Adarkar Wastes","Hengegate Pathway")]
def job(i):
    s=ALL[i]; lock=set(s.lock); L=list(s.L); out=[]
    ts=[t for t in T if t not in L and ((t==T[0] and lock&{"W","U"}) or {"W","U"}<=lock)]
    if len(lock)<2 or not ts: return None
    b=s.ev(L,800,(5,)); w=[]
    for j in s.cuts():
        M=list(L); M[j]="#blank"; w.append((b[0]-s.ev(M,500,(5,))[0],j))
    w=[j for _,j in sorted(w)[:7]]; base=s.ev(L,1500,(71,72))
    for t in ts:
        r=[]
        for j in w:
            M=list(L); M[j]=t; e=s.ev(M,1500,(71,72)); r.append((round(e[0]-base[0],2),round(e[1]-base[1],1),L[j]))
        out.append((t,sorted(r,reverse=True)[:4]))
    return s.id,"".join(sorted(lock)),[round(x,1) for x in base[:2]],out,[t for t in T if t in s.L]
if __name__=="__main__":
    with Pool(3) as p:
        for r in p.imap(job,range(len(ALL)),chunksize=1):
            if r: print(r[0],r[1],r[2],"already:",r[4]); [print("    ",t[:18],x) for t,x in r[3]]
