def sub(p,pairs):
    s=open(p,encoding='utf8').read()
    for a,b in pairs:
        assert a in s,(p,a[:80]); s=s.replace(a,b)
    open(p,'w',encoding='utf8').write(s)
