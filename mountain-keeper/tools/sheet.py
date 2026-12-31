# 여러 장면을 한 장으로 모아 비교한다: python tools/sheet.py 결과이름 열수 폭 이름들...
import sys
from PIL import Image
out,cols,w,*names=sys.argv[1:]; cols=int(cols); w=int(w)
ims=[Image.open(f'shots/{n}.jpg') for n in names]; ims=[i.resize((w,round(i.height*w/i.width)),Image.LANCZOS) for i in ims]
h=ims[0].height; rows=-(-len(ims)//cols); S=Image.new('RGB',(w*cols,h*rows))
for k,i in enumerate(ims): S.paste(i,((k%cols)*w,(k//cols)*h))
S.save(f'shots/{out}.jpg',quality=88)
