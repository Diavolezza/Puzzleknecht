"""Künstlicher Tisch: Teile aus dem Motiv schneiden (36 x 28, Nasen zufällig), verdrehen, verfälschen."""
import cv2,numpy as np
import os
rng=np.random.default_rng(7)
UNIFORM=os.environ.get('FORM')=='gleich'
TR,KR=((.47,.53),(.19,.21)) if UNIFORM else ((.38,.62),(.17,.23))
poster=cv2.imread('poster-holz-rect.jpg')
COLS,ROWS=36,28
H,W=poster.shape[:2]; CW,CH=W/COLS,H/ROWS
S=1.8                         # Teil im Tischfoto etwa 1,8-mal so groß wie im Motiv
# Nasen: je Kante Richtung, Lage, Größe
hz=[[(rng.choice([-1,1]),rng.uniform(*TR),rng.uniform(*KR)) for c in range(COLS)] for r in range(ROWS+1)]   # waagerechte Kanten (oben von Reihe r)
vt=[[(rng.choice([-1,1]),rng.uniform(*TR),rng.uniform(*KR)) for c in range(COLS+1)] for r in range(ROWS)]   # senkrechte Kanten (links von Spalte c)
M=0.45   # Rand um die Zelle für Nasen, in Zellbreiten
def piece_mask(r,c,scale=1.0):
    """Maske des Teils in Motivkoordinaten (mal scale), samt Ursprung."""
    x0=(c-M)*CW; y0=(r-M)*CH; w=int((1+2*M)*CW*scale)+1; h=int((1+2*M)*CH*scale)+1
    m=np.zeros((h,w),np.uint8)
    def P(x,y): return (int(round((x-x0)*scale)),int(round((y-y0)*scale)))
    cv2.rectangle(m,P(c*CW,r*CH),P((c+1)*CW,(r+1)*CH),255,-1)
    def knob(cx,cy,rad,val):
        cv2.circle(m,P(cx,cy),int(rad*scale),val,-1)
    # oben: Kante r, Richtung +1 = Nase nach oben (aus diesem Teil heraus)
    for (d,t,k),(ex,ey,nx,ny,L,along) in [
        (hz[r][c],   (c*CW,r*CH,0,-1,CW,'x')),     # oben
        (hz[r+1][c], (c*CW,(r+1)*CH,0,1,CW,'x')),  # unten (Richtung umgedreht)
        (vt[r][c],   (c*CW,r*CH,-1,0,CH,'y')),     # links
        (vt[r][c+1], ((c+1)*CW,r*CH,1,0,CH,'y'))]: # rechts
        if (r==0 and ny==-1) or (r==ROWS-1 and ny==1) or (c==0 and nx==-1) or (c==COLS-1 and nx==1): continue
        sign=d if (ny==-1 or nx==-1) else -d       # gleiche Kante: Nase gehört dem einen, Loch dem anderen
        rad=k*min(CW,CH); px=ex+(t*L if along=='x' else 0); py=ey+(t*L if along=='y' else 0)
        off=rad*0.75
        if sign>0: knob(px+nx*off,py+ny*off,rad,255)
        else: knob(px-nx*off,py-ny*off,rad,0)
    return m,(x0,y0)
def rot(im,ang,interp=cv2.INTER_LINEAR,border=0):
    h,w=im.shape[:2]; cc=(w/2,h/2); R=cv2.getRotationMatrix2D(cc,ang,1)
    cos,sin=abs(R[0,0]),abs(R[0,1]); nW,nH=int(h*sin+w*cos)+1,int(h*cos+w*sin)+1
    R[0,2]+=nW/2-cc[0]; R[1,2]+=nH/2-cc[1]
    return cv2.warpAffine(im,R,(nW,nH),flags=interp,borderValue=border)
BIG=cv2.resize(poster,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
def render(r,c):
    """Teil, wie es auf dem Tisch liegt: Bild und Maske, beliebig gedreht, Licht und Unschärfe verfälscht."""
    m,(x0,y0)=piece_mask(r,c,S)
    X0,Y0=int(round(x0*S)),int(round(y0*S)); h,w=m.shape
    img=np.zeros((h,w,3),np.uint8)
    xs,ys=max(0,X0),max(0,Y0); xe,ye=min(BIG.shape[1],X0+w),min(BIG.shape[0],Y0+h)
    img[ys-Y0:ye-Y0,xs-X0:xe-X0]=BIG[ys:ye,xs:xe]
    ang=rng.uniform(0,360)
    img=rot(img,ang); m=rot(m,ang,cv2.INTER_NEAREST)
    img=img.astype(np.float32)*rng.uniform(.82,1.15)*rng.uniform(.95,1.05,3)   # Helligkeit und Farbstich
    img=cv2.GaussianBlur(img,(0,0),rng.uniform(.6,1.3))+rng.normal(0,4,img.shape)
    img=np.clip(img,0,255).astype(np.uint8)
    ok,buf=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,80]); img=cv2.imdecode(buf,1)
    m=cv2.erode(m,np.ones((3,3),np.uint8))       # Schnittkante, wie bei echter Freistellung
    return img,m,ang
