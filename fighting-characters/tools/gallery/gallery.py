"""python build_gallery.py <기존 뷰어.html> <gallery.tpl.html> <out.html>   기존 뷰어의 모델, 동작, 재질 코드를 가져와 목록 화면에 넣는다"""
import re,sys
src,tpl,out=sys.argv[1:]; t=open(src,encoding='utf-8').read(); h=open(tpl,encoding='utf-8').read()
S=[m.group(0) for m in re.finditer(r'<script[^>]*>.*?</script>',t,re.S)]
three=next(s for s in S if 'var THREE=' in s[:60]); data=next(s for s in S if 'const DATA=' in s[:60]); app=S[-1]
a=app.index(" const pic=async"); b=app.index(" scene.add(root);root.updateMatrixWorld")
for k,v in (('<!--THREE-->',three),('<!--DATA-->',data),('/*ENGINE*/',app[a:b].rstrip()),('/*FX*/',app[app.index(' // ---- 타격 연출'):app.index(' // ---- 연출 끝')].rstrip())):
    assert h.count(k)==1; h=h.replace(k,v)
open(out,'w',encoding='utf-8',newline='\n').write(h); print(len(h))
