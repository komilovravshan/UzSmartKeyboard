"""Local context and lossless edit spans. No global input history."""
import re
from unicodedata import normalize
from difflib import SequenceMatcher
from functools import lru_cache
TOKEN=re.compile(r"""(?P<keep>#[\w-]+|[\w]+-\d[\w-]*|(?:https?://|www\.|ftp://|mailto:|doi:|10\.\d{4,9}/|[A-Za-z]:[\\/]|[/\\]{1,2}\w|[\w.-]+@|[\w-]+(?:[.\\/][\w-]+)+|[A-Za-z]+\()[^\s]*|[^\s]*?[_@\\][^\s]*|\x60[^\x60\n]*\x60)|[\w\u0306\u0308\u0327]+(?:['’ʻ‘ʼ´\x60ʹ][\w\u0306\u0308\u0327]+)*['’ʻ‘ʼ´\x60ʹ]?""",re.I)
CUES={'eshikni','kitobni','oynani','faylni','qopqoqni','darvozani','sahifani','qutini','xonani','darchani','sumkani','dasturni'}
LIGHT={'dastur','ilova','noutbuk','qurilma','planshet','monitor','chiroq','nur','olov','elektr','kompyuter','telefon','svet','ekran','televizor','gaz','motor','tok','sham','lampa','avtomobil'}
# Subject forms only. Accusatives such as "telefonni" can mean opening the device.
def _power_subjects():
    subjects=set()
    for stem in LIGHT:
        for noun in (stem,stem+'lar'):
            subjects.add(noun)
            if noun.endswith(('a','i','o','u')):
                subjects.update(noun+x for x in ('m','ng','si','miz','ngiz'))
            else:
                for x in ('im','ing','i','imiz','ingiz'):
                    subjects.add(noun+x)
                    if noun=='chiroq':subjects.add('chirog'+x)
    return frozenset(subjects)
POWER_SUBJECTS=_power_subjects()
SKIP=frozenset('sekin yana bir ikki uch tort besh daqiqa daqiqadan soniya soniyadan ozidan tosatdan bexosdan zumda hozir ham bugun birdan darhol mutlaqo doim allaqachon hali endi butunlay juda yaxshi kecha avval keyin esa tez nihoyat darrov'.split())
APOSTROPHES = str.maketrans("", "", "'ʻʼ’‘´`ʹ")

def old_spelling(text):
    return normalize("NFC", text).lower().replace('ç','ch').replace('ş','sh').replace('ŋ','ng').replace('ö','o').replace('ğ','g').translate(APOSTROPHES)
from pro8 import fix,choose
BRANDS=frozenset('photoshop sharepoint shopify django chatgpt whatsapp github gmail youtube linkedin samsung windows microsoft teams chrome sheets bing github powerpoint shopping exchange outlook'.split())
# Productive stems with missing marks. Preserve the spelling of the suffix.
_STEMS = {"qozgot": "qo'zg'ot", "ozgin": "ozg'in", "bolarmikin": "bo'larmikin",
          "qorongil": "qorong'il"}

_RESTORE_STEM = re.compile(r"(qozgot|ozgin(?!a)|bolarmikin|qorongil)([a-z]*)$")
from refine import refine
from rules99 import convert as restore_marks,TUTUQ
NORMAL_APOS=str.maketrans({c:"'" for c in "ʻ‘’ʼ´`ʹ"})

def context(engine,word,prev='',after='',chosen=None):
    if not word.isascii():word=normalize("NFC",word).translate(NORMAL_APOS)
    if word.lower() in TUTUQ and word.lower() not in engine.custom:return engine.convert(word,True)
    if getattr(engine,'letters_only',False) or (not engine.english and getattr(engine,'strict_off',False)):return engine.convert(word)
    # Exact technical terms precede spell correction, language scoring and stem guesses.
    if word.lower() not in engine.custom and (word.lower() in getattr(engine,'technical',())
            or not engine.english and word.lower() in BRANDS):
        return word
    if word.lower()=='bol' and engine.auto_restore and "o'" not in engine.disabled and word.lower() not in engine.custom:
        cues=old_spelling(prev).split()[-2:]
        if cues and cues[-1] in ('asal','sof','shirin','tabiiy'):return engine.convert(word,True)
        if cues and cues[-1] in ('tayyor','hushyor','sog','omon','ehtiyot','xursand','mard','sabrli','baxtli','yaxshi','xotirjam'):
            return engine.convert(word[:2]+"'"+word[2:],True)
    if word.lower() not in engine.custom and engine.auto_restore:
        key=word.lower()
        if key=='sol' and old_spelling(prev).split()[-1:] in (['limon'],['tuz'],['shakar'],['suv'],['yog'],['un']):return word
        if key.startswith('yag') and "g'" not in engine.disabled and re.fullmatch('yag(?:di|moqda|adi|gan|yapti|ib|sa)',key):
            if set(old_spelling(prev).split()[-3:]) & {'qor','yomgir','jala','dol'}:
                return engine.convert(word[:3]+"'"+word[3:],True)
    # Strong grammatical cues take precedence over statistical backoff.
    if (word.lower().startswith(('och','oç')) and engine.auto_restore and "o'" not in engine.disabled
            and word.lower() not in engine.custom and word.lower() not in engine.protected
            and old_spelling(word) in ('ochib','ochdi','ochgan','ochmoqda','ochibdi','ochadi','ochganini','ochyapti','ochayapti','ochsa')):
        for cue in reversed(old_spelling(prev).split()[-5:]):
            if cue in SKIP or cue.isdecimal():continue
            if cue in POWER_SUBJECTS:
                return engine.convert(word[0]+"'"+word[1:],True)
            if cue in CUES or cue.endswith('ni'):return engine.convert(word,True)
            break
    result=_context(engine,word,prev,after,chosen)
    if (not engine.english or not engine.auto_restore or not engine.ken_enabled
        or engine.disabled or not word.isascii() or not word.isalpha()
        or word.lower() in engine.custom or len(word)>64):return result
    if not re.search('[ogOG]', word):return result
    result=refine(engine,word,prev,result)
    return restore_marks(engine,word,old_spelling(prev).split(),result,old_spelling(after))

def _context(engine,word,prev='',after='',chosen=None):
    if word.lower() in engine.custom or word.lower()=='girt':return engine.convert(word)
    key=old_spelling(word)
    if not engine.english and key in BRANDS:return word
    # Preserve the accusative in commands (chiroqni yoq), distinguish
    # possessives (imkoni yöq) and a stand-alone negative reply.
    if word.lower()=='yoq' and engine.auto_restore and "o'" not in engine.disabled:
        trail=old_spelling(prev).split()
        if not trail or trail[-1] in ('imkoni','imkoniyati','zamoni','joyi','sabab','sababi','foydasi','vaqti','keragi','xavfi','imkonim','imkonimiz','bori','azob','farqi','ma’nosi'):
            return engine.convert(word[:2]+"'"+word[2:],True)
    if word.lower()=='qol' and engine.auto_restore and "o'" not in engine.disabled and old_spelling(after) in ('uzatdi','uzatib','berdi','silkidi','siltadi','yuvdi','qoydi','urdi','kotardi'):
        return engine.convert(word[:2]+"'"+word[2:],True)
    if word.lower().startswith('guvilla') and engine.auto_restore and "g'" not in engine.disabled:
        return engine.convert(word[:1]+"'"+word[1:],True)
    if key=='shag' and 'sh' not in engine.disabled and word.lower()=='shag':
        return ('Ş' if word[0].isupper() else 'ş')+word[2:]
    if key.startswith('boshliq') and word.lower().startswith('boshliq'):
        return engine.convert(word,True)
    if engine.auto_restore and "o'" not in engine.disabled and key.startswith('yol') and re.fullmatch(r"yol(?:lar)?(?:im|ing|i|imiz|ingiz)?(?:ga|dan|da|ni|ning|dagi)?",key) and word.lower().startswith('yol'):
        return engine.convert(word[:2]+"'"+word[2:],True)
    if engine.auto_restore and engine.autocorrect and re.fullmatch(r"togirla[a-z]*",key) and word.isascii():
        tail=word.lower().replace("'","")[7:]
        w="to'g'rila"+tail
        for pair in ("o'","g'"):
            if pair in engine.disabled and pair not in word.lower():w=w.replace(pair,pair[0])
        if word.isupper():w=w.upper()
        elif word[0].isupper():w=w.capitalize()
        return engine.convert(w,True)
    if engine.auto_restore and word.isascii() and word.lower() not in engine.protected:
        stem = _RESTORE_STEM.fullmatch(word.lower())
        if stem and (engine.english or word.lower() not in engine.en):
            return engine.convert(word, hint=_STEMS[stem[1]] + stem[2])
    if engine.autocorrect:word=fix(engine,word)
    base=basic(engine,word,prev,after)
    if base==word and word.isascii() and word.lower() not in engine.protected and word.lower() not in engine.en and word.lower() not in engine.uz and re.search("sh|ch|ng|[og]'",word,re.I):
        base=engine.convert(word,True)
    if not getattr(engine,"ken_enabled",True):return base
    # The statistical path only ranks unresolved bare O/G readings.
    key=word.lower()
    if (not engine.auto_restore or not key.isascii() or not key.isalpha()
            or not ('o' in key or 'g' in key) or key in engine.protected):
        return base
    history=prev if chosen is None else chosen
    base=choose(engine,word,base,history)
    model=getattr(engine,'live3',None)
    if not model or not history or key not in model.lookup:return base
    return model.apply(engine,word,history,base)
def basic(engine,word,prev='',after=''):
    s=word.lower()
    if s in engine.custom:return engine.convert(word)
    if any(x in s for x in 'şçŋ'):
        # Recognise partially converted words without undoing existing letters.
        plain=s.replace('ş','sh').replace('ç','ch').replace('ŋ','ng')
        if plain in engine.custom or engine.auto_restore and ('o' in s or 'g' in s):
            expanded=''.join({'Ş':'SH' if word.isupper() else 'Sh','Ç':'CH' if word.isupper() else 'Ch','Ŋ':'NG' if word.isupper() else 'Ng','ş':'sh','ç':'ch','ŋ':'ng'}.get(c,c) for c in word)
            if not engine.disabled and engine.ng:
                result=context(engine,expanded,prev,after)
                if result!=expanded and all(result.lower().count(x)>=s.count(x) for x in 'şçŋ'):
                    return result
        return engine.convert(word)
    hist=old_spelling(prev).split()[-5:]
    prev=hist[-1] if hist else ''
    if s in ('ot','ochdi','ochgan','ochib','ochish','ochadi','yoq','bosh','oqish','kor'):
        for clue in reversed(hist):
            if clue not in SKIP:
                prev=clue
                break
    if s=='ot' and prev in ('ochoqda','pechda','sigirga','gulxanda','olovga') and engine.auto_restore and "o'" not in engine.disabled:
        return engine.convert(word[:1]+"'"+word[1:],True)
    if s=='chol' and prev in ('qumli','sahro','issiq','gobi','quruq') and engine.auto_restore and "o'" not in engine.disabled:
        return engine.convert(word[:3]+"'"+word[3:],True)
    if s=='ochdi' and prev=='derazani':return engine.convert(word,True)
    if engine.auto_restore and "o'" not in engine.disabled:
        if s=='on' and prev in ('bir','ikki','uch','tort','besh','olti','yetti','sakkiz','toqqiz','yuz','ming','har','yil','soni','jami','yana','taxminan','atigi','kamida','salkam'):
            return engine.convert(word[0]+"'"+word[1:],True)
        if s=='top' and prev in ('futbol','basketbol','voleybol','tennis','charm','dumaloq','bilan','tepgan','darvozaga'):
            return engine.convert(word[:2]+"'"+word[2:],True)
        if s=='oqib' and prev not in ('suv','daryo','qon','yosh','ariq','kanal','sel','yomgir','suvlari','irmoq') and not prev.endswith('dan'):
            return engine.convert(word[0]+"'"+word[1:],True)
        if s=='qol' and prev in ('ong','chap','ikki','bir','unga','menga','bilan','va','uning','u','oz','katta','kichik'):
            return engine.convert(word[:2]+"'"+word[2:],True)
        # Use the preceding noun in live typing. The document adapter can also
        # use the following word without waiting for more keystrokes.
        prevkey=prev.replace('ö','o').replace('ğ','g').replace('ŋ','ng').replace("'","")
        if s=='bosh' and (prevkey in ('joyi','xona','idish','avtobus','orin','savat','quti','katak','sahifa','zal','vaqtim','joy','stakan','maydon','fayl','sumka','stol') or after.lower() in ('joy','xona','vaqt','katak','satr','fayl','maydon','idish','quti','orin','o‘rin','örin','turibdi')):
            return engine.convert(word[:2]+"'"+word[2:],True)
        if s.startswith('oqish') and prevkey in ('suv','suvning','daryo','daryoning','qon','qonning','ariq','ariqning'):
            return engine.convert(word,True)
        if s in ('kor','koring','koriŋ') and prev.translate(str.maketrans({'ö':'o','ŋ':'ng'})).replace("'","").replace('‘','').replace('ʻ','').replace('’','') in ('ozing','ozingiz','buni','shuni','mana','qarab','sinab','tekshirib','oqib','ishlatib','yozib'):
            return engine.convert(word[:2]+"'"+word[2:],True)
        if s=='soz' and (prev in ('bir','bu','yangi','yaŋi','nechta','har','qancha','qaysi','oxirgi','ta') or after.lower() in ('yozdim','yozish','bor','kerak','bilan','aytdi')):
            return engine.convert(word[:2]+"'"+word[2:],True)
        if s=='oqish' and (prev in ('kitob','matn','universitetda','maktabda','dars','institutda') or after.lower() in ('kerak','uchun','yozish','jarayoni')):
            return engine.convert(word[:1]+"'"+word[1:],True)
    if s=='soz' and prev in ('musiqiy','cholgu','cholguni','gitarani','mashinani'):return word
    if s=='song' and (prev.endswith('dan') or prev in ('keyin','biroz','birpas')):
        if engine.auto_restore and "o'" not in engine.disabled:return engine.convert(word[:2]+"'"+word[2:],True)
    if s=='yoq' and engine.auto_restore and "o'" not in engine.disabled and prev in ('iloji','narsasi','aloqa','kim','foyda','joy','farqi','maʼlumot','ma’lumot','malumot','javob','ishonch','kuch','sabab','aloqasi','chora','dori','ehtiyoj','asos','puli','kishi','kimsa'):
        return engine.convert(word[:2]+"'"+word[2:],True)
    if s=='yoqsa' and prev in ('chiroqni','gazni','svetni','telefonni','dasturni','uni'):return word
    if s in ('yoq','yoqmi','yoqku','yoqman','yoqsiz','yoqmidi','yoqligi','yoqligini','yoqolgan','yoqoldi','yoqoladi','yoqolmaydi','yoqolib','yoqotdi','yoqotish','yoqolishi'):
        if not engine.auto_restore or "o'" in engine.disabled:return word
        if prev in ('chiroqni','olovni','gazni','televizorni','telefonni','uni','motorni','svetni','kompyuterni','yoq','ilovani','dasturni','isitgichni','pechni') or (prev.endswith('ni') and not prev.endswith('gani')):
            return word
        if s!='yoq' or (prev and prev not in ('ng','sh','ch','toliq','endi','va','yoki','shuni','qayta','yana','faqat','iltimos','oldin','tez','borib','qil','olib','keyin','ochirib','avval')) or prev in ('ham','bor','hali','pul','vaqt','hech','umuman','menda','hecham','hechkim','kerak','narsa','muammo','iloji','natija','pulim','vaqtim','ish','internet','imkon','yo','xabar','gap') or prev.endswith(('gani','ganiŋ','ganim','ligi','da','man','miz')):
            return engine.convert(word[:2]+"'"+word[2:],True)
        return word
    if s in ('ochdi','ochgan','ochib','ochish','ochadi','ochirdi','ochir','ochirish','ochibdi','ochirildi','ochmoqda','ochganini','ochirgan','ot'):
        if (s=='ot' and after.lower() in ('yoqdi','yoqish','yoqib','yondi')) or (s!='ot' and prev in POWER_SUBJECTS):
            if engine.auto_restore and "o'" not in engine.disabled:
                return engine.convert(word[:1]+"'"+word[1:],True)
        if s.startswith('ochir') and engine.auto_restore and "o'" not in engine.disabled:
            return engine.convert(word[:1]+"'"+word[1:],True)
        if s in ('ochdi','ochish','ochib','ochgan','ochadi','ochmoqda','ochibdi','ochganini') or s.startswith('och') and prev in CUES and not s.startswith('ochir'):
            return engine.convert(word,True)
        return word
    if hist and engine.auto_restore and ('o' in s or 'g' in s) and "'" not in s and s not in ('bosh','qosh','osh','ol','qolgan','olma','soz','song','oq','on','top','or','shop','chat','share','shell','short','push'):
        for i in range(len(hist)):
            choice=engine.history_rules.get(' '.join(hist[i:]+[s]))
            if choice and choice.replace("'","")==s:
                return engine.convert(word,hint=choice)
    return engine.convert(word)

_NEXT={'bosh':{'joy','xona','vaqt','idish','katak','satr','quti','maydon'},
       'ot':{'yoqdi','yondi','yoqish','yoqib'},
       'qol':{'uzatdi','uzatib','silkidi','yuvdi','siltadi','kotardi'}}
def recheck(engine,token,earlier,shown,after):
    key=token.lower()
    if (not shown or after.lower() not in _NEXT.get(key,()) or
        key in engine.custom or "o'" in engine.disabled or not engine.auto_restore):return None
    prior=shown[-1]
    if not prior or old_spelling(prior)!=key or 'ö' in prior.lower():return None
    revised=context(engine,token,' '.join(earlier[-5:]),after,chosen=' '.join(shown[:-1]))
    if prior[0].isupper() and revised:revised=revised[0].upper()+revised[1:]
    if revised.lower()!=prior.lower().replace('o','ö',1):return None
    return revised

def changes(text,engine,*,checkpoint=None,batch_size=500):
    @lru_cache(4096)
    def rule(w,new):
        if w==new:return ()
        # Keep adjacent replacements separate for different font/style runs.
        edits=[]
        pos=0
        for letter in new:
            if pos<len(w) and w[pos]==letter:
                pos+=1
                continue
            ch=letter.lower()
            pair=w[pos:pos+2].lower()
            if ch in ('ö','ğ') and pair[:1]=={'ö':'o','ğ':'g'}[ch]:
                width=2 if len(pair)==2 and pair[1] in "'’ʻ‘ʼ´`ʹ" else 1
            elif pair in ('sh','ch','ng') and ch=={'sh':'ş','ch':'ç','ng':'ŋ'}[pair]:width=2
            else:break
            edits.append((pos,pos+width,letter))
            pos+=width
        else:
            if pos==len(w):return tuple(edits)
        return tuple((i,j,new[x:y]) for op,i,j,x,y in SequenceMatcher(None,w,new,autojunk=False).get_opcodes() if op!='equal')
    matches=iter(TOKEN.finditer(text))
    previous=[];chosen=[]
    prev=None
    cur=next(matches,None)
    # Bound analysis intervals without breaking lookahead, token offsets or history.
    tokens=0
    while cur:
        if checkpoint is not None and tokens%batch_size==0:checkpoint()
        tokens+=1
        nxt=next(matches,None)
        if not cur.lastgroup and len(cur.group())<=64 and re.fullmatch("[A-Za-zÇçĞğÖöŞşŊŋ'’ʻ‘ʼ´\x60ʹ\u0306\u0308\u0327]+",cur.group()):
            def neighbor(m,lo,hi):
                return m.group() if m and not m.lastgroup and text[lo:hi].strip(' \t')=='' else ''
            b=neighbor(prev,prev.end() if prev else 0,cur.start())
            if not b:previous.clear();chosen.clear()
            b=' '.join(previous)
            previous=(previous+[cur.group()])[-5:]
            a=neighbor(nxt,cur.end(),nxt.start() if nxt else 0)
            start=cur.start()
            new=context(engine,cur.group(),b,a,chosen=' '.join(chosen))
            chosen=(chosen+[new])[-4:]
            for i,j,val in rule(cur.group(),new):
                yield start+i,start+j,val
        else:previous.clear();chosen.clear()
        prev,cur=cur,nxt

def converted(text,engine):
    parts=[]; last=n=0
    for i,j,v in changes(text,engine):
        parts.extend((text[last:i],v));last=j;n+=1
    return ''.join(parts)+text[last:],n
