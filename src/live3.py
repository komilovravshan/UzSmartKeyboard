"""In-process scoring. No text log or per-word process."""
import ctypes as c,os,gzip,weakref
from pro8 import canonical
from collections import defaultdict
class Live3:
    def __init__(self,root):
        suffix='dll' if os.name=='nt' else 'so'
        self.lib=d=c.CDLL(str(root/('usk_ken.'+suffix)))
        d.open_lm.argtypes=[c.c_char_p];d.open_lm.restype=c.c_void_p
        d.close_lm.argtypes=[c.c_void_p];d.close_lm.restype=None
        d.rank_lm.restype=c.c_int
        d.rank_lm.argtypes=[c.c_void_p,c.POINTER(c.c_char_p),c.c_int,c.c_int,c.POINTER(c.c_float),c.POINTER(c.c_int)]
        self.ptr=d.open_lm(b'uz3.klm' if os.name=='nt' and root==__import__('pathlib').Path.cwd() else os.fsencode(root/'uz3.klm'))
        if not self.ptr:raise OSError('KenLM 3 modelini oçib bölmadi')
        weakref.finalize(self,d.close_lm,self.ptr)
        self.long_ptr=None
        if hasattr(d,'order_lm'):
            d.order_lm.argtypes=[c.c_void_p];d.order_lm.restype=c.c_int
            if d.order_lm(self.ptr)!=3:raise OSError('uz3.klm order')
            if (root/'uz5.klm').is_file():
                ptr=d.open_lm(os.fsencode(root/'uz5.klm'))
                if ptr and d.order_lm(ptr)==5:
                    self.long_ptr=ptr
                    weakref.finalize(self,d.close_lm,ptr)
                elif ptr:d.close_lm(ptr)
        lookup=defaultdict(list)
        with gzip.open(root/'variants3.gz','rt') as src:
            for line in src:
                key,w,known=line.split()
                lookup[key].append((w,known=='1'))
        self.lookup=dict(lookup)
        self.calls=0
    def score(self,history,opts):
        if self.long_ptr and len(history)>=3:
            long=self._score(self.long_ptr,history[-4:],opts)
            if len(long)>1 and long[0][1]>=4 and long[0][0]-long[1][0]>=1.5:return long
        return self._score(self.ptr,history[-2:],opts)
    def _score(self,ptr,history,opts):
        n=len(opts);h=len(history)
        tokens=(c.c_char_p*(h+n))(*(w.encode() for w in history+opts))
        scores=(c.c_float*n)();matches=(c.c_int*n)()
        if not self.lib.rank_lm(ptr,tokens,h,n,scores,matches):return []
        self.calls+=1
        return sorted(zip(scores,matches,opts),reverse=True)
    def apply(self,e,raw,history,base):
        if not history or not e.auto_restore or e.disabled:return base
        key=raw.lower()
        if key not in self.lookup or key in e.protected or key in e.custom:return base
        if key in ('ot','ochdi','bosh','yoq','qol','kor','oqish','ol','o','g'):return base
        if not (raw.islower() or raw.istitle() or raw.isupper()):return base
        b=canonical(base)
        if b.replace("o'",'o').replace("g'",'g')!=key:return base
        forms=dict(self.lookup[key]);forms.setdefault(b,False)
        if len(forms)<2:return base
        ranked=self.score([canonical(x) for x in history.split()[-4:]],list(forms))
        if len(ranked)<2:return base
        s,n,a=ranked[0]
        if a==b or n<2 or s-ranked[1][0]<(1.5 if forms[a] else 2.0) or (n<3 and not forms[a]):return base
        text=a.upper() if raw.isupper() else a.capitalize() if raw.istitle() else a
        return e.convert(text,True)
