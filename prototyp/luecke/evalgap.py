"""Lückensuche messen: Ziel-Zelle gegeben, unter N Kandidaten das richtige Teil finden. Bild, Form, beides."""
import cv2,numpy as np,sys,time,json
from synth import *
N=40; STEP=5
rng2=np.random.default_rng(3)
Lp=cv2.cvtColor(poster,cv2.COLOR_BGR2Lab).astype(np.float32)
# Zellmerkmale für farbähnliche Kandidaten und zur Einteilung Himmel/Struktur
feat=np.zeros((ROWS,COLS,6)); tex=np.zeros((ROWS,COLS))
for r in range(ROWS):
    for c in range(COLS):
        p=Lp[int(r*CH):int((r+1)*CH),int(c*CW):int((c+1)*CW)].reshape(-1,3)
        feat[r,c,:3]=p.mean(0); feat[r,c,3:]=p.std(0)
        g=cv2.cvtColor(poster[int(r*CH):int((r+1)*CH),int(c*CW):int((c+1)*CW)],cv2.COLOR_BGR2GRAY).astype(np.float32)
        tex[r,c]=np.abs(cv2.Laplacian(cv2.GaussianBlur(g,(0,0),1),cv2.CV_32F)).mean()
inner=[(r,c) for r in range(1,ROWS-1) for c in range(1,COLS-1)]
# Teile einmal rendern (nur, was gebraucht wird)
cache={}
def piece(rc):
    if rc not in cache: cache[rc]=render(*rc)
    return cache[rc]
def to_poster_scale(img,m):
    s=1/S; return cv2.resize(img,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),(cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)>128).astype(np.uint8)
def img_scores(rc,cand):
    """Bild: Kandidat gedreht an der Ziel-Stelle im Motiv, mit etwas Spiel; Wert je Drehung."""
    r,c=rc; cx,cy=(c+.5)*CW,(r+.5)*CH
    R=int(1.45*(0.5+M)*max(CW,CH)+0.3*CW)
    win=poster[max(0,int(cy-R)):int(cy+R),max(0,int(cx-R)):int(cx+R)]
    img,m=to_poster_scale(*cand[:2]); out=[]
    for a in range(0,360,STEP):
        t=rot(img,a); mk=rot(m,a,cv2.INTER_NEAREST)
        x,y,w,h=cv2.boundingRect(mk); t=t[y:y+h,x:x+w]; mk=mk[y:y+h,x:x+w]
        if t.shape[0]>win.shape[0] or t.shape[1]>win.shape[1]: out.append(-1); continue
        res=cv2.matchTemplate(win,t,cv2.TM_CCOEFF_NORMED,mask=mk); res[~np.isfinite(res)]=-1
        out.append(float(res.max()))
    return np.array(out)
def shape_scores(rc,cand,gap):
    """Form: Umriss der Lücke gegen den Umriss des Kandidaten, Schwerpunkte übereinander, IoU je Drehung."""
    _,m=to_poster_scale(*cand[:2]); out=[]
    G=gap
    for a in range(0,360,STEP):
        mk=rot(m,a,cv2.INTER_NEAREST)
        mm=cv2.moments(mk); gm=cv2.moments(G)
        if mm['m00']==0: out.append(0); continue
        dx=gm['m10']/gm['m00']-mm['m10']/mm['m00']; dy=gm['m01']/gm['m00']-mm['m01']/mm['m00']
        A=np.float32([[1,0,dx],[0,1,dy]]); w=cv2.warpAffine(mk,A,(G.shape[1],G.shape[0]),flags=cv2.INTER_NEAREST)
        inter=np.logical_and(w,G).sum(); uni=np.logical_or(w,G).sum(); out.append(inter/uni)
    return np.array(out)
def gap_mask(rc):
    """Lücke, wie sie im gelegten Puzzle gemessen würde: echte Form, leicht verrauscht, in Motivgröße."""
    m,_=piece_mask(*rc,1.0)
    big=cv2.resize(m,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST)
    noise=cv2.GaussianBlur(rng2.normal(0,1,big.shape).astype(np.float32),(0,0),6)
    big=((cv2.GaussianBlur(big.astype(np.float32),(0,0),3)/255+noise*0.6)>0.5).astype(np.uint8)
    g=cv2.resize(big,(m.shape[1],m.shape[0]),interpolation=cv2.INTER_AREA)
    pad=20; return cv2.copyMakeBorder(g,pad,pad,pad,pad,cv2.BORDER_CONSTANT,0)
def rank(scores,true_i): return int((scores>scores[true_i]).sum())+1
ARR=[]
def run(targets,mode):
    res=[]
    for rc in targets:
        others=[x for x in inner if x!=rc]
        if mode=='zufällig': idx=rng2.choice(len(others),N-1,replace=False); cands=[others[i] for i in idx]
        else:
            d=np.linalg.norm((feat[rc]-np.array([feat[x] for x in others]))*[1,1,1,.5,.5,.5],axis=1)
            cands=[others[i] for i in np.argsort(d)[:N-1]]
        cands=[rc]+cands; gap=gap_mask(rc)
        I=np.array([img_scores(rc,piece(x)) for x in cands]); F=np.array([shape_scores(rc,piece(x),gap) for x in cands])
        sI=I.max(1); sF=F.max(1); sB=(F+0.5*I).max(1)
        res.append(dict(rc=rc,img=rank(sI,0),form=rank(sF,0),beide=rank(sB,0)))
        ARR.append((mode,rc,I,F))
    return res
if __name__=='__main__':
    order=sorted(inner,key=lambda x:tex[x])
    sky=[order[i] for i in rng2.choice(len(order)//4,int(sys.argv[1]),replace=False)]          # glatteste Viertel
    st=[order[len(order)//2+i] for i in rng2.choice(len(order)//2,int(sys.argv[1]),replace=False)]   # strukturierte Hälfte
    out={}
    for name,tg in (('glatt',sky),('Struktur',st)):
        for mode in ('zufällig','farbähnlich'):
            t0=time.time(); r=run(tg,mode); out[name+'/'+mode]=r
            def frac(k,n): return sum(x[k]<=n for x in r)/len(r)
            print(f"{name:9s} {mode:12s} n={len(r)}  "+"  ".join(f"{k}: top1 {frac(k,1):.0%} top3 {frac(k,3):.0%}" for k in ('img','form','beide'))+f"   {time.time()-t0:.0f}s",flush=True)
    import pickle,os; pickle.dump(ARR,open('arr-%s.pkl'%os.environ.get('FORM','viel'),'wb'))
    json.dump({k:[dict(v,rc=list(map(int,v['rc']))) for v in vs] for k,vs in out.items()},open('evalgap.json','w'))
