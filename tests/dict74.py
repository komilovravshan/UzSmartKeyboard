from words74 import *
if __name__=='__main__':
 words=sorted(set(re.sub('[ʻ’‘ʼ`]',"'",l.split('/')[0].strip().lower()) for l in Path('data/uz.dic').read_text(encoding='utf8').splitlines()[1:]))
 words=[x for x in words if re.fullmatch("[a-z]+(?:'[a-z]*)*",x)]
 e=Engine(sys.argv[1] if len(sys.argv)>1 else 'build/app/runtime/smart_uz_kb.db');e.ng=True;e.english=True
 for drop in (True,False):
  errors=evaluate(e,words,drop,True)
  print(list(errors)[:12],flush=True)
