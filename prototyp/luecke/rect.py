import sys,cv2,numpy as np
sys.path.insert(0,'/home/claude/gh-puzzelknecht/prototyp')
from rahmen import current, inner_frame
for name in ['poster-holz','poster-stein']:
    img=cv2.imread(name+'.jpg'); outer=current(img)[0]; q,info=inner_frame(img,outer)
    print(name,img.shape,info)
    w=np.linalg.norm(q[1]-q[0]); h=np.linalg.norm(q[3]-q[0]); print('inner size',w,h, w/h)
    W=2000; H=int(round(W*h/w))
    M=cv2.getPerspectiveTransform(q.astype(np.float32),np.float32([[0,0],[W,0],[W,H],[0,H]]))
    cv2.imwrite(name+'-rect.jpg',cv2.warpPerspective(img,M,(W,H),flags=cv2.INTER_CUBIC),[cv2.IMWRITE_JPEG_QUALITY,95])
