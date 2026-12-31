import math,urllib.request,os,numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
Z=14
def xy(lat,lon):
    n=2**Z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
# Kauai
x0,y0=map(int,xy(22.24,-159.81)); x1,y1=map(int,xy(21.86,-159.28))
def get(t):
    x,y=t;f=f'dem/{Z}_{x}_{y}.png'
    if not os.path.exists(f):
        for k in range(4):
            try: urllib.request.urlretrieve(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png',f);break
            except Exception as e: err=e
    return x,y,np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
T=[(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]
H=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),np.float32)
with ThreadPoolExecutor(16) as ex:
    for x,y,a in ex.map(get,T):
        H[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
mpp=156543.03392*math.cos(math.radians(22.1))/2**Z
print(H.shape,H.min(),H.max(),mpp); np.save('dem/kauai.npy',H)
gy,gx=np.gradient(H,mpp); s=np.clip(.55+(-gx*.7-gy*.7)*.55,0,1)
c=np.where(H>0.5,s*230,40).astype(np.uint8); im=Image.fromarray(c); im.resize((im.width//2,im.height//2)).save('dem/kauai.png')
