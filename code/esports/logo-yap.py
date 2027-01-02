# emblem cards 7:8 (1050x1200): the untouched public-domain logo from Wikimedia Commons, centred by weight on one plain colour. argv: folder with the PNGs, folder for the cards
import sys,json,os
import numpy as np
from PIL import Image,ImageDraw
S,O=sys.argv[1:3];D,L='#0b0b0d','#ffffff'
T={'t1esports':('t1',D,.60,['t1']),'sentinelsesports':('sentinels',D,.50,['sentinels']),'astralis':('astralis',D,.50,['astralis']),'paperrex':('paperrex','#000000',.66,['paperrex','prx']),'fazeclan':('faze',L,.60,['faze','fazeclan']),
'geng':('geng',L,.44,['geng','gengesports']),'karminecorp':('karminecorp',L,.52,['karminecorp','kc']),'paingaming':('pain',L,.54,['pain','paingaming']),'edwardgaming':('edg',L,.58,['edg','edwardgaming']),'nrgesports':('nrg',L,.62,['nrg','nrgesports']),'100thieves':('100t',L,.60,['100thieves','100t']),'cloud9b':('cloud9',L,.56,['cloud9','c9']),'blg':('blg',L,.58,['bilibiligaming','blg']),'dplus':('dplus',L,.62,['dpluskia','dplus','dk']),'drx':('drx',L,.44,['drx']),
'evilgeniuses':('eg',L,.36,['evilgeniuses','eg'])}
M=json.load(open(O+'/isim.json'));W,H=1050,1200;cards=[]
for f,(n,bg,w,names) in T.items():
    a=Image.open(f'{S}/{f}.png').convert('RGBA');a=a.crop(a.getchannel('A').point(lambda v:255*(v>8)).getbbox());k=min(W*w/a.width,H*.56/a.height);a=a.resize((round(a.width*k),round(a.height*k)),Image.LANCZOS)
    m=np.asarray(a.getchannel('A')).astype('f4');cx=(m.sum(0)*np.arange(a.width)).sum()/m.sum();cy=(m.sum(1)*np.arange(a.height)).sum()/m.sum();x=W/2-(cx+a.width/2)/2;y=H/2-(cy+a.height/2)/2   # half weight, half box: looks centred
    c=Image.new('RGB',(W,H),bg);c.paste(a,(round(x),round(y)),a);c.save(f'{O}/{n}.jpg',quality=94,subsampling=0);cards.append((n,c))
    for z in names: M[z]=n+'.jpg'
json.dump(M,open(O+'/isim.json','w'),indent=0,sort_keys=True)
P=Image.new('RGB',(6*270,3*310),(120,120,120))
for i,(n,c) in enumerate(cards): P.paste(c.resize((262,299),Image.LANCZOS),(i%6*270+4,i//6*310+5))
P.save(S+'/kartlar.png');print(len(cards),'cards',len(M),'names')
