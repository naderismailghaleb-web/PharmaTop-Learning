from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old=' assert js("Array.from(document.querySelectorAll(\'#ptExtraOptions button\')).map(x=>x.textContent)")==q[\'options\']'
assert s.count(old)==1,('canonical supplemental assertion',s.count(old))
new=""" displayed=js("Array.from(document.querySelectorAll('#ptExtraOptions button')).map(x=>({canonical:Number(x.dataset.option),text:x.textContent}))")
 assert len(displayed)==len(q['options'])
 assert sorted(x['canonical'] for x in displayed)==list(range(len(q['options'])))
 assert all(x['text']==q['options'][x['canonical']] for x in displayed)
 correct_display=next(i for i,x in enumerate(displayed) if x['canonical']==correct)
 assert displayed[correct_display]['text']==q['options'][correct]"""
s=s.replace(old,new,1)
old="click(f'#ptExtraOptions button:nth-of-type({correct+1})')"
assert s.count(old)==1,('physical canonical correct answer',s.count(old))
s=s.replace(old,"click(f'#ptExtraOptions button:nth-of-type({correct_display+1})')",1)
compile(s,str(p),'exec');p.write_text(s)
print('NATIVE_QA_SUPPLEMENTAL_CANONICAL: full bijection and exact text mapping, physically tap correct canonical display index')
