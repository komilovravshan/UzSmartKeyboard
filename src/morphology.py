"""Match actual dictionary roots and bounded Uzbek affix sequences offline."""
import re

CASE=r'(?:ning|ni|dan|da|ga|ka|qa|gacha|dagi(?:lar(?:ni|dan|ga|ning|da)?)?)?'
POS=r'(?:imiz|ingiz|im|ing|si|i|miz|ngiz|m|ng)?'
NOUN=r'(?:lar)?'+POS+CASE
PERSON=r'(?:man|san|miz|siz(?:lar)?|lar|di(?:lar)?)?'
FINITE=r'(?:di(?:m|ng|k|ngiz|lar)?|sa(?:m|ng|k|ngiz|lar)?|(?:a|y|moqchi|moqda|moqchimas|ar|r)'+PERSON+r'|a?yap(?:man|san|miz|siz(?:lar)?|ti(?:lar)?)|(?:ay|y)(?:lik)?|sin(?:lar)?|ing(?:lar)?|ng(?:lar)?)'
PART=r'(?:gan|kan|qan|ayotgan|yotgan|adigan|ydigan|moq|ish|sh|maslik|maslig|uvchi|vchi|ilgan|iladigan|ayotganlik|ganlik|ganlig|olmagan)'
VERB=re.compile(r"(?:(?:il|in|n|tiril|tir|dir|ish)?(?:ma)?(?:"+FINITE+'|'+PART+'(?:'+NOUN+'|'+PERSON+r'|di(?:m|ng|k|ngiz)?)|i?b(?:di(?:lar|miz|ngiz|m|ng)?)?|may|mas)|ma|maydi|mayman|maymiz|mayapti)(?:mi|chi|da|ku)?')
NOMINAL=re.compile(r'(?:cha|chi|li|siz|lik|lig|chilik|dagi)?'+NOUN+r'(?:mi|dir|chi|dek|dekkina|gina)?')
# Prefer the verb reading only when the suffix is evidence for a verb.
# Common readings for ambiguous roots. Context in language.py takes precedence.
VERB_READING={"toldir":"to'ldir","ostir":"o'stir"}
NOUN_READING={k+"ish":v+"ish" for k,v in VERB_READING.items()}
NOUN_READING.update({"ogil":"o'g'il","soz":"so'z","bolish":"bo'lish","oqish":"o'qish"})
# Common verb stems can compete with longer roots (bor+a+di vs bo'ra+di).
PLAIN_VERBS=('bor','ol','sot','qol','och','sol','osh','yoz','bos','top','yot')
def plain_verb(word):
    if not word.startswith(PLAIN_VERBS):return False
    for root in PLAIN_VERBS:
        if word.startswith(root) and VERB.fullmatch(word[len(root):]):return True
    return False

class Morphology:
    def __init__(self,db):
        self.by_key={}
        for root,verb,noun in db.execute('SELECT root,verb,noun FROM root_rules'):
            self.by_key.setdefault(root.replace("'",''),[]).append((root,verb,noun))
    def noun(self,w):
        for i in range(min(12,len(w)),2,-1):
            key=w[:i]
            if key in PREFERRED and DECLENSION.fullmatch(w[i:]):
                return PREFERRED[key]+w[i:]
        return None
    def voiced(self,w):
        # Possessives can change final q into ğ, as in quchoq -> quchoği.
        if 'gi' not in w:return None
        for m in re.finditer('gi',w):
            i=m.start()
            if i<3 or not re.fullmatch(r'i(?:m|ng|miz|ngiz)?'+CASE,w[i+1:]):continue
            if any(r==w[:i+1] for r,_,_ in self.by_key.get(w[:i+1],())):continue
            choices=[r for r,_,n in self.by_key.get(w[:i]+'q',()) if n]
            if len(choices)==1:return choices[0][:-1]+"g'"+w[i+1:]
        return None
    def suggest(self,w):
        if not w.isascii() or not w.isalpha() or len(w)>64:return None
        # Accept only a full declension and never rewrite a guessed suffix.
        known=self.noun(w)
        if known and known.replace("'",'')==w:return known
        if len(w)<4:return None
        for i in range(len(w)-1,max(1,len(w)-26),-1):
            opts=self.by_key.get(w[:i])
            if not opts:continue
            end=w[i:]
            if any(v for _,v,_ in opts) and VERB.fullmatch(end):
                choices=[r for r,v,_ in opts if v]
                if len(choices)==1:return choices[0]+end
                return VERB_READING.get(w[:i],w[:i])+end
            if NOMINAL.fullmatch(end):
                choices=[r for r,_,n in opts if n]
                preferred=NOUN_READING.get(w[:i])
                if preferred and any(r==preferred for r,_,_ in opts):return preferred+end
                if len(choices)==1:return choices[0]+end
                if choices:return w
        return None


# Productive noun families, including vowel loss before a possessive suffix.
DECLENSION=re.compile(NOUN+r'(?:dek|dir|mi|gina|niki|cha|gacha|ki)?')
PREFERRED={w.replace("'",""):w for w in (
    "ko'ngl ko'z ko'krak ko'ks ko'cha ko'prik ko'rpa ko'zgu ko'mir ko'l ko'ngil "
    "bo'lim so'm so'mlik qo'lqop chog' bog'cha g'oz o'quv o'qituvchi o'yin "
    "o'tin yo'l yo'llanma yo'lovchi o'rin o'rn o'g'it og'z bag'r "
    "to'rt bo'ron yomg'ir to'lqin tog' qo'ng'iroq qo'g'irchoq "
    "g'oya qo'shiq chirog' o'rtog' oyog' quchog' bolalig' yoshlig' boshog' "
    "qayig' qo'shni o'lka og'riq o'simlik o'rmon o'rdak o'lchov bo'shliq"
).split()}

def separate_n_ga(canonical):
    """Offset of a verified stem-final n before case -ga, or -1."""
    if not canonical.endswith('nga'):return -1
    stem=canonical[:-2]
    if stem.endswith(('iston','xonadon','bon','mon')) or stem in {
            'inson','osmon','non','jon','vatan','vagon','ekran','telefon','maydon',
            'tuman','qon','jahon'}:
        return len(stem)-1
    return -1
