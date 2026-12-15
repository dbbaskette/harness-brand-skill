"""Render a Word document and say which page its headings, sidebars and figure landed on.

LibreOffice makes the PDF and pdftotext reads each page. Word may break pages a line or two
differently, so this is a check of the layout, not a promise about Word."""
from __future__ import annotations
import re,shutil,subprocess,tempfile
from pathlib import Path
from render import find,SOFFICE

PDFTOTEXT=find('pdftotext',['/opt/homebrew/bin/pdftotext','/usr/local/bin/pdftotext'])


def squeeze(words):return ' '.join(str(words).split())


def page_texts(docx,pdf=None):
    """Each page's text, or None when LibreOffice or pdftotext is absent. The PDF is kept at pdf when given."""
    if not SOFFICE or not PDFTOTEXT:return None
    docx=Path(docx)
    with tempfile.TemporaryDirectory() as tmp:
        made=subprocess.run([SOFFICE,f'-env:UserInstallation=file://{tmp}/profile','--headless','--convert-to','pdf','--outdir',tmp,str(docx)],
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300)
        out=Path(tmp)/(docx.stem+'.pdf')
        if made.returncode or not out.exists():return None
        text=subprocess.run([PDFTOTEXT,str(out),'-'],stdout=subprocess.PIPE,text=True,timeout=120).stdout
        if pdf:shutil.copyfile(out,pdf)
    pages=text.split('\f')
    return pages[:-1] if pages and not pages[-1].strip() else pages


def contents_end(flat,fill):
    """How many leading pages the table of contents takes up to its last entry: it names every heading, in order, before the sections."""
    left=[squeeze(h) for h in fill.get('headings') or []]
    if not left or (fill.get('contents_entries') or 0)<len(left):return 0
    for n,text in enumerate(flat,1):
        while left and left[0] in text:left.pop(0)
        if not left:return n
    return 0


def locate(pages,fill,layout):
    """fill: {'subtitle','headings','captions'} from the source; layout: the layout that was applied."""
    flat=[squeeze(p) for p in pages]
    start=contents_end(flat,fill)
    # A heading is whole lines of a page, at or after the heading before it. Its words inside a
    # sentence, or in a running head repeated on later pages, are not the heading.
    rows=[(n,squeeze(line)) for n,page in enumerate(pages,1) if n>start for line in page.splitlines() if squeeze(line)]
    plain=lambda said:re.sub(r'^[\dA-Z]{0,3}[\d.)]+ ','',said)   # the template may number its headings
    def whole(words,at):
        for i in range(at,len(rows)):
            for said in dict.fromkeys((rows[i][1],plain(rows[i][1]))):
                end=i+1
                while words.startswith(said+' ') and end<len(rows) and rows[end][0]==rows[i][0]:said+=' '+rows[end][1];end+=1
                if said==words:return i,end
        return None
    headings={};at=0
    for heading in fill.get('headings') or []:
        found=whole(squeeze(heading),at) if squeeze(heading) else None
        if heading not in headings:headings[heading]=rows[found[0]][0] if found else None
        if found:at=found[1]
    page_of=lambda words:headings[words] if words in headings else next((n for n,text in enumerate(flat,1) if n>start and squeeze(words) and squeeze(words) in text),None)
    # A sidebar is fixed to the page of the paragraph it is anchored to, which follows its heading. Its own
    # words are no guide: in a narrow column they wrap, and the page's text interleaves them with the main column.
    bars=[{'page_of':bar.get('page_of') or None,'page':page_of(bar['page_of']) if bar.get('page_of') else (1 if pages else None)} for bar in layout.get('sidebars') or []]
    used=[b['page'] for b in bars if b['page']]
    lines=[squeeze(line) for line in pages[0].splitlines()] if pages else []
    return {'pages':len(pages),'headings':headings,'sidebars':bars,
            'sidebars_sharing_a_page':sorted({n for n in used if used.count(n)>1}),
            'figures':[page_of(c) for c in fill.get('captions') or []],
            'subtitle_on_one_line':(squeeze(fill['subtitle']) in lines) if fill.get('subtitle') else None}
