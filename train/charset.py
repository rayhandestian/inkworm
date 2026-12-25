import unicodedata
ASCII=''.join(chr(i) for i in range(32,127))
TYPO='‘’“”„«»–—…•·°€£¥©®™×±→←✓§½²³µ¿¡'
ACC={'\u0300':'aeiou','\u0301':'aeiouyzcnslr','\u0302':'aeiou','\u0303':'ano','\u0308':'aeiouy','\u030a':'au','\u0327':'cstgklnr','\u0328':'aeiu','\u030c':'cdenrstzl','\u0306':'ag','\u0307':'zegI','\u0304':'aeiou','\u030b':'ou','\u0326':'st'}
OTHER='æøåœßðþłđıÆØŒÐÞŁĐ'.replace('å','')
comp={}   # composed char -> (base, accent index)
accs=list(ACC)
for k,(a,bs) in enumerate(ACC.items()):
    for b in bs:
        for c in (b,b.upper()):
            ch=unicodedata.normalize('NFC',c+a)
            if len(ch)==1 and ch not in 'İ' or (ch=='İ'): comp[ch]=(c,k)
# comma-below s/t look the same as cedilla s/t: read them all as the comma-below forms used in Romanian? keep the Turkish cedilla for s, comma for t
SAME={'ș':'ş','Ș':'Ş','ţ':'ț','Ţ':'Ț'}
for a in SAME: comp.pop(a,None)
BASE=ASCII+TYPO+OTHER
CHARS=BASE+''.join(comp)           # class 0 is blank, class i+1 is CHARS[i]
IDX={c:i+1 for i,c in enumerate(CHARS)}
MAP={'\u00a0':' ','\u202f':' ','\u2009':' ','\u2002':' ','\u2003':' ','\u2212':'–','\u2010':'-','\u2011':'-','\u2012':'–','\u2015':'—','\u2022':'•','\u25cf':'•','\u00b4':"'",'\u2032':"'",'\u02bc':'’','\u201a':',','\u2039':'<','\u203a':'>','\u00ba':'°','\u2713':'✓','\u2714':'✓','\u03bc':'µ','\t':' ',**SAME}
def norm(s): 
    s=unicodedata.normalize('NFC',s)
    return ''.join(MAP.get(c,c) for c in s)
if __name__=='__main__':
    print(len(BASE),len(comp),len(CHARS),len(accs)); print(''.join(comp))
