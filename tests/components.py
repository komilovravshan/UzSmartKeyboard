"""Single-component ablations. Fixed samples with no future words for live mode."""
from pathlib import Path
import sys,json,hashlib,random,time
sys.path.insert(0,'src')
import language
from smart_keyboard import Engine
try:
    from held_review import gold,key
except ModuleNotFoundError as error:
    raise SystemExit("NOT RUN: independent held_review.py and original reference corpus are missing. No accuracy claimed.") from error
from contextlib import ExitStack
from unittest.mock import patch

def evaluate(seq,mode):
    with ExitStack() as st:
        e=Engine('build/app/runtime/smart_uz_kb.db')
        e.ng=e.english=e.autocorrect=True
        if mode=='no_autocorrect':e.autocorrect=False
        elif mode=='no_guess':e.auto_restore=False
        elif mode=='no_morph':
            for name in ('suggest','voiced','noun'):st.enter_context(patch.object(e.morph,name,lambda x:None))
            e.morph.by_key={}
            e.stems={};e.apos_stems={}
        elif mode=='no_static':st.enter_context(patch.object(language,'choose',lambda e,w,b,h:b))
        elif mode=='no_refine':st.enter_context(patch.object(language,'refine',lambda e,w,p,b:b))
        elif mode=='no_restore_rules':st.enter_context(patch.object(language,'restore_marks',lambda e,w,h,b,a:b))
        elif mode=='no_history_rules':e.history_rules={}
        elif mode=='no_live':e.live3=None
        elif mode=='no_long':e.live3.long_ptr=None
        elif mode=='no_prior':e.prior={}
        elif mode=='no_lexicon':e.restore={};e.ambiguous={};e.apos_stems={}
        elif mode=='no_3gram':
            score=e.live3._score
            st.enter_context(patch.object(e.live3,'_score',lambda ptr,h,o:[] if ptr==e.live3.ptr else score(ptr,h,o)))
        n=ok=targets=matches=0
        started=time.perf_counter()
        for words in seq:
            h=[];c=[]
            for i,token in enumerate(words):
                raw=token.replace("o'",'o').replace("g'",'g')
                after=''
                if mode=='document' and i+1<len(words):after=words[i+1].replace("o'",'o').replace("g'",'g')
                goal=gold(token)
                pred=language.context(e,raw,' '.join(h[-5:]),after,chosen=' '.join(c[-4:]))
                h.append(raw);c.append(pred)
                n+=1;ok+=int(pred==goal)
                if raw!=goal:targets+=1;matches+=int(pred==goal)
        print(json.dumps(dict(mode=mode,n=n,ok=ok,targets=targets,matches=matches,seconds=round(time.perf_counter()-started,3))),flush=True)
if __name__=='__main__':
    held,fit=sys.argv[1:3]
    seen={key(x) for path in sys.argv[2:] for x in open(path)}
    rows=[x for x in Path(held).read_text().splitlines() if key(x) not in seen]
    random.Random(72615).shuffle(rows)
    seq=[];n=0
    for line in rows:
        w=line.split()[:100000-n]
        seq.append(w)
        n+=len(w)
        if n==100000:break
    assert hashlib.sha256(''.join(' '.join(ws)+'\n' for ws in seq).encode()).hexdigest()=='4ffbf1d35f7d81cd2f145eea0261bb39f9c724a59573d1d97dcc0d13423e6318'
    for mode in ('full','no_autocorrect','no_guess','no_morph','no_static','no_refine','no_restore_rules','no_history_rules','no_live','no_long','no_3gram','no_prior','no_lexicon','document'):
        evaluate(seq,mode)
    other=[x.split() for x in rows[len(seq):]]
    assert not {key(x) for x in rows[:len(seq)]}&{key(x) for x in rows[len(seq):]}
    evaluate(other,'remaining_unseen')
