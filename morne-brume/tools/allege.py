"""Allege les images sans risque : ecriture dans un fichier a part, relecture, puis remplacement"""
import glob,os
from PIL import Image,ImageFile
ImageFile.MAXBLOCK=2**25;a=b=0
for f in sorted(glob.glob('../tex/*.jpg')):
    n=os.path.getsize(f)
    if n<1.0e6: continue
    im=Image.open(f);im.load();t=f+'.tmp';im.save(t,'JPEG',quality=80,subsampling=0 if '_n' in f else 2,optimize=True);Image.open(t).load();m=os.path.getsize(t)
    if m<n*.93: os.replace(t,f);a+=n;b+=m
    else: os.remove(t)
print('allegement',round(a/1e6),'->',round(b/1e6),'Mo')
