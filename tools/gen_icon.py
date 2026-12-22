# Gera o ícone da planta (supersampling 4x). Uso: python3 gen_icon.py PASTA_ICONS
import sys
from PIL import Image, ImageDraw
N=2048
def master():
    im=Image.new('RGB',(N,N)); px=im.load()
    top=(30,64,120); bot=(37,99,235)           # degradê azul vertical
    for y in range(N):
        t=y/(N-1); c=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3))
        for x in range(N): px[x,y]=c
    d=ImageDraw.Draw(im); W='#ffffff'; w=96
    # planta centralizada em área segura (maskable): ~60% do ícone
    x0,y0,x1,y1=520,560,1528,1420
    d.rounded_rectangle([x0,y0,x1,y1],radius=40,outline=W,width=w)
    xm=1010; ym=960
    d.rectangle([xm-w//2,y0,xm+w//2,ym],fill=W)            # divisória vertical superior
    hx=1000; r=250                                           # vão da porta na divisória horizontal
    d.rectangle([x0,ym-w//2,hx-r,ym+w//2],fill=W)            # parede esquerda do vão
    d.rectangle([hx,ym-w//2,1240+w//2,ym+w//2],fill=W)       # parede direita do vão
    d.rectangle([1240-w//2,ym,1240+w//2,y1],fill=W)          # parede do banheiro
    d.arc([hx-r,ym-r,hx+r,ym+r],90,180,fill='#fbbf24',width=40)   # giro da porta (âmbar)
    d.rectangle([hx-20,ym,hx+20,ym+r],fill='#fbbf24')        # folha da porta
    return im
m=master()
out=sys.argv[1]
for n,name in ((180,'apple-touch-icon.png'),(192,'icon-192.png'),(512,'icon-512.png')):
    m.resize((n,n),Image.LANCZOS).save(f'{out}/{name}')
