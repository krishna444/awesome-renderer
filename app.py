import os, re, json, subprocess, tempfile
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Response, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime
class Fact(BaseModel):
    text:str=Field(min_length=1,max_length=900)
class Job(BaseModel):
    heading:str
    bullets:list[Fact]
class Degree(BaseModel):
    degree:Fact
    period:Fact|None=None
    thesis:Fact|None=None
    courses:list[Fact]=[]
class Skill(BaseModel):
    term:str
class Group(BaseModel):
    group:str
    items:list[Skill]
class CV(BaseModel):
    sectionOrder:Literal["employment_first","projects_first","career_timeline"]="projects_first"
    headline:str|None=Field(default=None,max_length=85)
    language:Literal['en','de']
    summary:str=Field(min_length=15,max_length=1200)
    employment:list[Job]=Field(min_length=1)
    projects:list[Fact]
    projectHeading:list[Fact]=[]
    education:list[Degree]
    training:list[Fact]
    certifications:list[Fact]
    skills:list[Group]
    languages:list[Fact]
class Profile(BaseModel):
    name:str
    headline:str
    contact:str
    links:str=''
profile=Profile.model_validate_json(Path(os.getenv('PROFILE','profile.json')).read_text())
app=FastAPI(title='Career Pilot CV Renderer')
escape=dict(zip('\\{}$&#%_^~', [r'\textbackslash{}',r'\{',r'\}',r'\$',r'\&',r'\#',r'\%',r'\_',r'\textasciicircum{}',r'\textasciitilde{}']))
def esc(s):
    return ''.join(escape.get(c,c) for c in ' '.join(s.split()) if c.isprintable())
def tex(cv):
    de=cv.language=='de'
    lines=[]
    labels={'Profile':'Profil','Independent projects':'Eigene Projekte','Professional experience':'Berufserfahrung','Earlier experience':'Frühere Tätigkeiten','Education':'Studium','Technical skills':'Technische Kenntnisse','Certifications and training':'Zertifikate und Weiterbildung','Languages':'Sprachen'}
    def emit(cmd,*args):
        lines.append('\\'+cmd+''.join('{'+esc(x)+'}' for x in args))
    def section(x):emit('sect',labels[x] if de else x)
    def bullet(x):emit('point',x)
    def job(j):
        head=j.heading.rstrip('.')
        # Render the supplied heading verbatim if a month range cannot be isolated.
        match=re.search(r', ((?:\d{1,2} )?[A-ZÄÖÜ][a-zäöü]+ \d{4} – (?:\d{1,2} )?[A-ZÄÖÜ][a-zäöü]+ \d{4}|\d+ [A-ZÄÖÜ][a-zäöü]+ – \d+ [A-ZÄÖÜ][a-zäöü]+ \d{4})(.*)$',head)
        if match:
            name=head[:match.start()]
            dates=re.sub(r'\b\d{1,2} (?=[A-Z])','',match[1])
            tail=match[2].strip(' ,()')
        else:name,dates,tail=head,'',''
        role,_,org=name.partition(', ')
        emit('role',role,dates)
        if org or tail: emit('org',' · '.join(v for v in [org,tail] if v))
        for b in j.bullets:bullet(b.text)
    emit('mast',profile.name.partition(' ')[0],profile.name.partition(' ')[2],(cv.headline or '').strip() or ('Softwareentwickler' if de else profile.headline),profile.contact.replace('Germany','Deutschland') if de else profile.contact,profile.links)
    section('Profile')
    emit('para',cv.summary)
    def projects():
        if not cv.projects:return
        section('Independent projects')
        for h in cv.projectHeading:emit('org',h.text)
        for r in cv.projects:bullet(r.text)
    def experience():
        section('Professional experience')
        for j in cv.employment[:3]:job(j)
    if cv.sectionOrder=="career_timeline":
        expected=("Eigene Softwareprojekte und berufliche Weiterbildung seit Dezember 2025." if de else
                  "Independent software development and professional training since December 2025.")
        if [h.text for h in cv.projectHeading]!=[expected]:
            raise HTTPException(422,'Missing or changed timeline source. Check P1 before rendering.')
        emit('sect','Beruflicher Werdegang' if de else 'Career history')
        emit('role','Eigene Softwareprojekte und berufliche Weiterbildung' if de else
             'Independent software projects and professional development',
             'Dezember 2025 – heute' if de else 'December 2025 – present')
        for r in cv.projects:bullet(r.text)
        for j in cv.employment[:3]:job(j)
    else:
        sections=(experience,projects) if cv.sectionOrder=="employment_first" else (projects,experience)
        for block in sections:block()
    lines.append(r'\newpage')
    emit('continuation',profile.name)
    if cv.employment[3:]:
        section('Earlier experience')
        for j in cv.employment[3:]:job(j)
    section('Education')
    for d in cv.education:
        title,_,org=d.degree.text.rstrip('.').partition(', ')
        dates=d.period.text.split(', ')[-1].rstrip('.') if d.period else ''
        emit('role',title,dates)
        if org:emit('org',org)
        if d.thesis:emit('para',d.thesis.text.rstrip('.'))
        if d.courses:emit('para',('Schwerpunkte: ' if de else 'Coursework: ')+', '.join(c.text.split(' — ')[-1].split(' (')[0] for c in d.courses))
    section('Technical skills')
    for g in cv.skills:emit('pair',g.group,', '.join(i.term for i in g.items))
    section('Certifications and training')
    for r in cv.certifications+cv.training:bullet(r.text)
    section('Languages')
    for r in cv.languages:emit('para',r.text.rstrip('.'))
    template=Path(__file__).with_name('layout.tex').read_text()
    if de:
        template=template.replace('Curriculum Vitae','Lebenslauf').replace('CURRICULUM VITAE','LEBENSLAUF')
    return template.replace('%%BODY%%','\n'.join(lines))
@app.get('/health')
def health():return {'status':'ok','version':'2.15'}
@app.post('/api/v1/cv/render')
def render(cv:CV):
    if len(cv.model_dump_json())>50000:raise HTTPException(413,'CV too large')
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        (root/'source').symlink_to(Path(__file__).resolve().parent/'source',target_is_directory=True)
        portrait=Path(__file__).resolve().parent/'private'/'photo.png'
        if portrait.is_file(): (root/'portrait.png').symlink_to(portrait)
        (root/'cv.tex').write_text(tex(cv))
        try:
            subprocess.run(['xelatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','cv.tex'],cwd=root,env={**os.environ,'openin_any':'p','openout_any':'p'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=40)
        except (subprocess.SubprocessError,OSError):
            raise HTTPException(422,'XeLaTeX failed. Check fonts, compiler and input.')
        log=(root/'cv.log').read_text(errors='replace')
        if not re.search(r'Output written on cv.pdf \(2 pages?',log) or 'Overfull' in log or 'Missing character:' in log:
            raise HTTPException(422,'Layout or font check failed. Shorten text or adjust layout.')
        return Response((root/'cv.pdf').read_bytes(),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="cv.pdf"','Cache-Control':'no-store'})
