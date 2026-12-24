import numpy as np,random
from PIL import Image,ImageFilter
def cloud(seed,W,H,n):
    random.seed(seed);np.random.seed(seed)
    hz=np.full((H,W),-1.0);yy,xx=np.mgrid[0:H,0:W]
    for i in range(n):
        x=random.gauss(W/2,W*.17);r=random.uniform(.12,.3)*H*(1.25-abs(x-W/2)/(W*.45));y=H*.70-r*random.uniform(.1,.9)
        if r<8:continue
        z=1-((xx-x)**2+(yy-y)**2)/r**2;hz=np.maximum(hz,np.where(z>0,np.sqrt(np.maximum(z,0))*r/H,-1))
    m=(hz>0).astype(float);hz=np.maximum(hz,0)
    A=np.asarray(Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.GaussianBlur(9))).astype(float)/255
    Z=np.asarray(Image.fromarray((hz/hz.max()*255).astype('uint8')).filter(ImageFilter.GaussianBlur(5))).astype(float)/255
    gy,gx=np.gradient(Z*60);l=np.clip(.72-gy*.38-gx*.16,0,1)
    base=np.clip((yy/H-.42)/.4,0,1);A=np.clip((A-.15)/.7,0,1)*(1-base**2.2*.9)
    s=np.clip(l*(1-.22*base),0,1)[...,None];c=np.array([176,198,220])*(1-s)+np.array([255,255,255])*s
    return Image.fromarray(np.dstack([c,A*255]).astype('uint8'),'RGBA')
cloud(3,640,260,46).save('v9/cloud_a.webp',quality=82);cloud(11,560,220,34).save('v9/cloud_b.webp',quality=82)
