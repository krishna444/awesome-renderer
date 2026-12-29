"""Small live translation check inside the running renderer container."""
from localize import translate,seed
assert len(seed)==133
print('German seed entries',len(seed))
for lang in ['fr','es']:
    text='Developed REST APIs using Java 17 and Spring Boot.'
    first,stats=translate(lang,[text],'document')
    second,retry=translate(lang,[text],'document')
    assert first==second and retry['hits']==1 and first[text]!=text
    print(lang,first[text],stats,'repeat',retry)
