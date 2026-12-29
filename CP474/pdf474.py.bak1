"""Career Pilot 4.7.0. Render the approved HTML subset as escaped text."""
import os, re, base64, tempfile, subprocess
from pathlib import Path
from threading import Lock
from html.parser import HTMLParser
from typing import Literal
from fastapi import HTTPException, Response
from pydantic import BaseModel, Field
from pdf446 import app
from app import esc
ROOT=Path(__file__).resolve().parent
gate446=Lock()
class Packet(BaseModel):
    language:Literal['de','en','fr','es']
    portrait:bool=True
    requestId:str=Field(default='',max_length=120)
    cv:str=Field(default='',max_length=55000)
    letter:str=Field(default='',max_length=25000)

class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tag=None
        self.rows=[]
        self.page=1
        self.header=False
        self.links=[];self.contact=''
        self.language=''
    def handle_starttag(self,t,attrs):
        if t=='a':
            link=dict(attrs).get('href','')
            if re.fullmatch(r'https?://[a-zA-Z0-9./-]{1,125}',link):self.links.append(link)
        if t=='html': self.language=dict(attrs).get('lang')
        if t=='header': self.header=True
        if t=='section' and self.rows:self.page=2
        if t=='br' and self.tag:self.buf+='\n'
        if t in ('div','time','small','h1','h2','h3','p','li','b'):
            self.tag=t
            self.buf=''
    def handle_data(self,d):
        if self.tag:self.buf+=d
        elif self.header:self.contact+=d
    def handle_endtag(self,t):
        if t=='header':self.header=False
        if self.tag==t:
            if self.buf.strip():self.rows.append((self.page,t,self.buf.strip()))
            self.tag=None
def cmd(k,*args):
    return chr(92)+k+''.join('{'+esc(x)+'}' for x in args)
# Career Pilot 5.2.1: keep document text escaped, including label and date fields.
def detail(section, text, de):
    parts = re.split(r'\s+·\s+', text)
    title, rest = parts[0], parts[1:]
    def bold(value):
        return cmd('textbf', value)
    def line(value):
        return r'\CPspace{4}' + value + r'\par'
    def row(label, fields):
        return line(bold(label) + (r'\enspace ' + esc(' · '.join(fields)) if fields else ''))
    if section in ('Studium', 'Education'):
        if len(parts) >= 3 and re.search(r'\d{4}', parts[2]):
            return cmd('CProle', title, parts[2]) + cmd('CPorg', ' · '.join([parts[1]] + parts[3:]))
        rules = [
            (r'Masterarbeit an der Universität Uppsala – ', 'Masterarbeit'),
            (r'Bachelorarbeit – ', 'Bachelorarbeit'),
            (r'Ausgewählte Module: ', 'Schwerpunkte'),
            (r'Bachelorabschluss an der Tribhuvan University mit dem Ergebnis ', 'Abschluss'),
            (r'Zu den Fächern im Bachelorstudium gehörten ', 'Schwerpunkte'),
            (r'Das Bachelorstudium umfasste ', 'Weitere Module'),
            (r'Uppsala University master[’\x27]s thesis — ', 'Master’s thesis'),
            (r'Bachelor[’\x27]s thesis — ', 'Bachelor’s thesis'),
            (r'Selected coursework: ', 'Coursework'),
            (r'Tribhuvan University bachelor[’\x27]s result — ', 'Result'),
            (r'Bachelor[’\x27]s coursework included ', 'Coursework')]
        for pattern, label in rules:
            match = re.match(pattern, text)
            if match:
                value = text[match.end():].rstrip('.').replace('; ', ', ')
                return (r'\CPspace{2.5}\hangindent=12pt\hangafter=1\makebox[12pt][l]{\color{cpGreen}•}'
                        + bold(label + ':') + ' ' + esc(value) + r'\par')
        return cmd('CPbullet', text)
    if section in ('Languages','Sprachen') and len(parts)%2==0:
        return line(r'\qquad '.join(bold(a)+r'\enspace '+esc(b) for a,b in zip(parts[::2],parts[1::2])))
    if section in ('Certifications','Zertifikate'):
        return line(bold(title) + (r'\hfill\quad{\color{cpSoft}\small ' + esc(' · '.join(rest)) + '}' if rest else ''))
    if section in ('Professional training','Weiterbildung'):
        if title == 'AI Engineering' and len(rest)>1 and 'COMCAVE' in rest[1]:
            title += ' · ' + rest.pop(0)
        return row(title, rest)
    if section in ('Earlier experience','Frühere Stationen'):
        return row(title, rest)
    return cmd('CPline', text)

def build(raw,lang,letter,level):
    a=Reader();a.feed(raw);a.close()
    if a.language!=lang or not a.contact.strip():raise ValueError('Invalid header or language')
    name=next((v for _,k,v in a.rows if k=='h1'),'')
    label=next((v for _,k,v in a.rows if k=='small'),'')
    subject=next((v for _,k,v in a.rows if k=='h3'),'')
    if not name or bool(subject)!=letter:raise ValueError('Unexpected document structure')
    de=lang=='de'
    title=('Anschreiben' if de else 'Cover letter') if letter else ('Lebenslauf' if de else 'Curriculum vitae')
    if lang in ('fr','es'):title=({'fr':'Lettre de motivation','es':'Carta de presentación'}[lang] if letter else 'Curriculum vitae')
    body=[cmd('CPtop',name,a.contact, title if letter else label)]
    if letter:
        when=next((v for _,k,v in a.rows if k=='time'),'')
        body.append(cmd('CPwhen',when))
        paras=[s for _,k,s in a.rows if k=='p']
        if len(paras)<4:raise ValueError('Incomplete letter')
        body+=[cmd('CPsubject',label,subject)]+[cmd('CPletter',v) for v in paras[:-1]]
        body.extend(cmd('CPsign',v) for v in paras[-1].splitlines())
    else:
        if a.links:
            body.append(r'\CPlinks{'+r' \enspace · \enspace '.join(r'\href{'+x+'}{'+esc(re.sub(r'^https?://(www\.)?','',x))+'}' for x in a.links[:3])+'}')
        second=False; sec=''
        if not any(k=='b' for _,k,s in a.rows):raise ValueError('Missing employment')
        for page,k,s in a.rows:
            if page==2 and not second:
                body.append(cmd('CPnext',name,label));second=True
            if k=='div' and not any(l.split('://')[-1].replace('www.','') in s for l in a.links):
                body.append(cmd('CPlevel',s))
            if k=='h2':
                sec=s;body.append(cmd('CPsection',s))
            elif k=='b':
                left,_,date=s.partition(' | ')
                date,_,note=date.partition(' · ')
                role,_,org=left.partition(' · ')
                if not date:
                    m=re.search(r', ((?:\d{1,2} )?[A-Za-z]+ (?:\d{4} )?– (?:\d{1,2} )?[A-Za-z]+ \d{4})(.*)$',s)
                    if m:role,date,note=s[:m.start()],m[1],m[2].strip(' .')
                if len(role)+len(date)>83:body.append(cmd('CProle',role,'')+cmd('CPorg',date))
                else:body.append(cmd('CProle',role,date))
                if org or note:body.append(cmd('CPorg',' · '.join(v for v in [org,note] if v)))
            elif k=='li':body.append(cmd('CPbullet',s))
            elif k=='p':
                if not sec:body.append(cmd('CPsummary',s))
                elif sec in ('Eigenständige Projekte','Independent projects','Projets personnels','Proyectos personales'):
                    body.append(cmd('CPlead' if re.search(r'^(Seit |Since |Depuis |Desde )| since ',s,re.I) else 'CPbullet',s))
                elif sec in ('Kenntnisse','Skills','Compétences','Competencias') and ' · ' in s:body.append(cmd('CPskills',*s.split(' · ',1)))
                elif page==2 and lang in ('de','en'):body.append(detail(sec,s,de))
                else:body.append(cmd('CPline',s))
        if not second:raise ValueError('Missing continuation section')
    size,leading,gap=([(12,18.6,1.16),(11,15,0.82),(10.3,13.8,0.68)] if letter else [(10.7,14.1,1.08),(10,12.4,0.83),(9.5,11.4,0.68)])[level]
    return (ROOT/'cp470.tex').read_text().replace('@mode','1' if letter else '0').replace('@size',str(size)).replace('@lead',str(leading)).replace('@gap',str(gap)).replace('@footer',esc(title)).replace('@pages','1' if letter else '2').replace('%%BODY%%','\n'.join(body))
def render446(raw,lang,letter,portrait):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        (path/'source').symlink_to(ROOT/'source',target_is_directory=True)
        if not letter and portrait and (ROOT/'portrait470.png').is_file():
            (path/'portrait.png').symlink_to(ROOT/'portrait470.png')
        for level in range(3):
            (path/'result.tex').write_text(build(raw,lang,letter,level))
            proc=subprocess.run(['xelatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','result.tex'],cwd=d,env={**os.environ,'openin_any':'p','openout_any':'p'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=42)
            if proc.returncode:raise ValueError('XeLaTeX compilation failed')
            log=(path/'result.log').read_text(errors='replace')
            if 'Missing character:' in log:raise ValueError('Unsupported character')
            if 'Overfull' in log or not re.search(r'Output written on result.pdf \('+('1 page' if letter else '2 pages')+r'[,)]',log):continue
            return dict(base64=base64.b64encode((path/'result.pdf').read_bytes()).decode(),pages=1 if letter else 2,layout=level)
        raise ValueError('Page or overflow check failed. Shorten text.')
@app.get('/api/v2/application/health')
def health446():return {'version':'4.7.0'}
@app.post('/api/v2/application/render')
def application446(packet:Packet,response:Response):
    response.headers['Cache-Control']='no-store'
    if not packet.cv and not packet.letter:raise HTTPException(422,'Missing documents')
    result={'requestId':packet.requestId,'version':'4.7.0','documents':{},'errors':{}}
    with gate446:
        for key in ('cv','letter'):
            raw=getattr(packet,key)
            if not raw:continue
            try:result['documents'][key]=render446(raw,packet.language,key=='letter',packet.portrait)
            except ValueError as exc:result['errors'][key]=str(exc)
            except (OSError,subprocess.TimeoutExpired):result['errors'][key]='Renderer unavailable or timed out'
    return result

import localize
app.post('/api/v2/application/profile474')(localize.profile)
class Request474(Packet):
    target:Literal['de','en','fr','es']
@app.post('/api/v2/application/render474')
def render474(packet:Request474,response:Response):
    target=packet.target
    if packet.language!=('en' if target in ('fr','es') else target):raise HTTPException(422,'Invalid draft language')
    docs,stats={},dict(hits=0,generated=0)
    if target!=packet.language:
        docs,stats=localize.documents(packet,target)
        packet=Packet(requestId=packet.requestId,language=target,portrait=packet.portrait,**docs)
    return dict(application446(packet,response),target=target,localized=docs,cache=stats)
