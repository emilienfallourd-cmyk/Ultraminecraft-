"""data/*.bin -> data/*.txt (deflate + base64) : le jeu ne charge que des fichiers texte, servis partout"""
import base64,glob,os,zlib
for f in sorted(glob.glob('../data/*.bin')):
    b=open(f,'rb').read()
    if os.path.basename(f) in ('relief.bin','biomes.bin'): b=zlib.decompress(b)
    t=base64.b64encode(zlib.compress(b,9)); g=f[:-4]+'.txt'; open(g,'wb').write(t)
    assert zlib.decompress(base64.b64decode(open(g,'rb').read()))==b; os.remove(f); print(os.path.basename(g),round(len(t)/1e6,2),'Mo')
