"""Local KenLM decisions and deliberately conservative spelling correction."""
import re
FIXES={
    'yaxsshi':'yaxshi','yaxshhi':'yaxshi','yaxsşi':'yaxshi',
    'bilaan':'bilan','shshahar':'shahar','bollmaydimi':'bolmaydimi',
    'bolmaydmi':'bolmaydimi','bolmiydimi':'bolmaydimi','bolmaydimii':'bolmaydimi',
    'ozbekistonn':'ozbekiston','tushuntirsh':'tushuntirish','ishllayapti':'ishlayapti',
    'ishlamatapti':'ishlamayapti','ishlayaptii':'ishlayapti','mummo':'muammo',
    'qoyadgan':'qoyadigan','ozgartirsh':'ozgartirish','shoshilnch':'shoshilinch',
    'qongiroqq':'qongiroq','ozbekistn':'ozbekiston','almashtrish':'almashtirish',
    'koriŋçi':'köriŋçi','koringchi':"ko'ringchi"
}
DUP=re.compile(r"([a-z])\1")
KEEP=frozenset('katta ikki muammo albatta millat sakkiz tabassum yaxshi issiq oddiy hamma gramm ikkinchi professor komissiya taassurot jiddiy'.split())
def fix(e,w):
    s=w.lower()
    if len(s)<5 or not (w.isupper() or w.islower() or w.istitle()):return w
    if s in KEEP or s in e.custom:return w
    t=FIXES.get(s)
    if not t:
        if s in e.en or s in e.morph.by_key or s in e.uz or s in e.prior or s in e.frequent:return w
        if not DUP.search(s):return w
        options=set()
        for m in DUP.finditer(s):
            i=m.start()
            x=s[:i]+s[i+1:]
            if x in e.frequent or x in e.prior or x in KEEP:options.add(x)
        if len(options)!=1:return w
        t=options.pop()
    return t.upper() if w.isupper() else t.capitalize() if w.istitle() else t
BACK=str.maketrans({'ö':"o'",'ğ':"g'",'ş':'sh','ç':'ch','ŋ':'ng'})
def canonical(word):return word.lower().translate(BACK)
def choose(e,raw,base,history):
    s=raw.lower()
    if not e.auto_restore or s not in e.variants or s in e.custom or s in e.protected or "'" in s or not s.isascii():return base
    if s in ('bosh','ot','ochdi','yoq','qol','soz','oqish','song','osh','ol','bol','o','g','egallash','boglanish','golibi'):return base
    if not (raw.islower() or raw.isupper() or raw.istitle()):return base
    prior=canonical(base)
    if prior not in e.variants[s]:return base
    h=history.split()[-2:]
    if not h:return base
    words=[canonical(x) for x in h]
    if len(words)==1:words.insert(0,'<s>')
    k=words[-1]+' '+s
    decision=e.ken_tri.get(words[-2]+' '+k,e.ken_bi.get(k))
    if not decision or decision==prior or decision.replace("'","")!=s:return base
    if any(a in e.disabled and a in decision for a in ("o'","g'")):return base
    spelled=decision.upper() if raw.isupper() else decision.capitalize() if raw.istitle() else decision
    return e.convert(spelled,True)
