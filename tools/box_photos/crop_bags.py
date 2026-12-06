import sys
from PIL import Image, ImageDraw
SP=sys.argv[1]; I='static/img/'
SRC={'one':'1f308bbfe1fde1d139be85e211d7592c.jpg','veg':'75201c003c940d98775dd5133419ea2c.jpg','fr':'66bfc3afe600d8514ad56d42aa5e3261.jpg','ath':'a2008ff2cf392f04beccef3dc9d1d45b.jpg'}
C={}
cx=[(76,226),(243,393),(404,556),(566,724)]; ry=[(60,218),(230,392),(402,562),(578,734)]
names=[['banana','mandarin','kiwi','gapple'],['pear','orange','mixapple','eggplant'],['bellpepper','lemon','zucchini','potato'],['cucumber','tomato','ginger','beet']]
for r,row in enumerate(names):
    for c,n in enumerate(row): C['one_'+n]=('one',(cx[c][0],ry[r][0],cx[c][1],ry[r][1]))
vx=[(68,244),(246,386),(386,570),(574,734)]; vy=[(76,224),(232,388),(396,558),(570,724)]
vn=[['purslane','dill','tomato','lemon'],['lettuce','parsley','squash','redonion'],['cucumber','rocket','potato','eggplant']]
for r,row in enumerate(vn):
    for c,n in enumerate(row): C['veg_'+n]=('veg',(vx[c][0],vy[r][0],vx[c][1],vy[r][1]))
for n,b in zip(['beet','pepper','zucchini','garlic','ginger'],[(60,212),(216,372),(380,528),(530,620),(624,734)]): C['veg_'+n]=('veg',(b[0],570,b[1],724))
fb={'melon':(84,64,272,250),'grapes':(278,62,508,240),'gapple':(518,62,722,248),'pear':(88,276,276,462),'mixapple':(296,276,492,462),'mandarin':(510,276,716,462),
    'kiwi':(68,532,232,722),'pineapple':(236,466,354,726),'pomegranate':(362,534,534,722),'orange':(544,532,728,722)}
for n,b in fb.items(): C['fr_'+n]=('fr',b)
ab={'pineapple':(56,140,240,600),'strawberry':(232,176,368,384),'blueberry':(230,500,364,628),'gapple':(352,140,556,398),'kiwi':(352,392,552,664),'banana':(538,170,742,610)}
for n,b in ab.items(): C['ath_'+n]=('ath',b)
ims={k:Image.open(I+v).convert('RGB') for k,v in SRC.items()}
for k,(s,b) in C.items(): ims[s].crop(b).save(f'{SP}/bags/{k}.png')
ks=sorted(C); S=160; W=Image.new('RGB',(S*8,(len(ks)//8+1)*(S+16)),'white'); d=ImageDraw.Draw(W)
for i,k in enumerate(ks):
    im=Image.open(f'{SP}/bags/{k}.png'); im.thumbnail((S,S)); x,y=(i%8)*S,(i//8)*(S+16); W.paste(im,(x,y)); d.text((x+2,y+S),k,fill='red')
W.save(f'{SP}/bags_sheet.jpg'); print(len(ks))
