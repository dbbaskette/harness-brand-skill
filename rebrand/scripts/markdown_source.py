"""Read a Markdown brief as a Word source for document_template.

Only the subset a studio hands over: '# ' the title, a whole line in _italics_ straight after it
the subtitle, '## ' and '### ' level-1 and level-2 headings, paragraphs, '- ' bullets, '1. '
numbered items, '![alt](file)' pictures on a line of their own, and **bold** and *italic* in text.
Each numbered list counts from its own first number; indented items count on their own under the
item above. Anything else is kept as plain words."""
from __future__ import annotations
import io,re
from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# The marker touches the words it marks: "5 * 3 * 2" is a sum, not emphasis.
INLINE=re.compile(r'(\*\*(?![\s*]).+?(?<!\s)\*\*|\*(?![\s*]).+?(?<![\s*])\*)')
PICTURE=re.compile(r'!\[(.*?)\]\((.+?)\)')
SUBTITLE=re.compile(r'(?:_([^_].*?)_|\*([^*].*?)\*)')


def runs(p,words):
    for piece in INLINE.split(words):
        if not piece:continue
        if piece.startswith('**') and len(piece)>4:p.add_run(piece[2:-2]).bold=True
        elif piece.startswith('*') and len(piece)>2:p.add_run(piece[1:-1]).italic=True
        else:p.add_run(piece)


def node(tag,children=(),**values):
    made=OxmlElement('w:'+tag)
    for key,value in values.items():made.set(qn('w:'+key),str(value))
    made.extend(children)
    return made


class Lists:
    """Word numbering for the numbered lists: one list for each, starting where its author started."""
    def __init__(self,d):
        self.root=d.part.numbering_part.element;self.number=None;self.indents=[]
        self.kind=max([int(a.get(qn('w:abstractNumId'))) for a in self.root.iter(qn('w:abstractNum'))]+[0])+1
        levels=[node('lvl',(node('start',val=1),node('numFmt',val=('decimal','lowerLetter','lowerRoman')[n%3]),node('lvlText',val=f'%{n+1}.'),node('lvlJc',val='left'),
                             node('pPr',(node('ind',left=360*(n+1),hanging=360),))),ilvl=n) for n in range(9)]
        first=self.root.find(qn('w:num'));made=node('abstractNum',levels,abstractNumId=self.kind)
        first.addprevious(made) if first is not None else self.root.append(made)

    def close(self):self.number=None;self.indents=[]

    def item(self,p,first,indent):
        while self.indents and self.indents[-1]>indent:self.indents.pop()
        if self.number is None:
            self.number=max([int(n.get(qn('w:numId'))) for n in self.root.iter(qn('w:num'))]+[0])+1
            self.root.append(node('num',(node('abstractNumId',val=self.kind),node('lvlOverride',(node('startOverride',val=first),),ilvl=0)),numId=self.number))
        if not self.indents or self.indents[-1]<indent:self.indents.append(indent)
        p._p.get_or_add_pPr().append(node('numPr',(node('ilvl',val=min(8,len(self.indents)-1)),node('numId',val=self.number))))


def to_docx(text,base=None):
    """Word document bytes. base is the folder pictures are read from."""
    d=Document();lines=text.splitlines();held=[];titled=False;i=0;lists=Lists(d)
    def flush():
        if held:runs(d.add_paragraph(),' '.join(held));held.clear()
    while i<len(lines):
        raw=lines[i].expandtabs(4);line=raw.strip();indent=len(raw)-len(raw.lstrip());i+=1
        if not line:flush();continue
        numbered=re.match(r'(\d+)[.)] ',line)
        if not numbered and not indent and not held:lists.close()   # anything at the margin ends a numbered list
        picture=PICTURE.fullmatch(line)
        if line.startswith('# ') and not titled:
            flush();d.add_paragraph(line[2:].strip(),style='Title');titled=True
            j=i
            while j<len(lines) and not lines[j].strip():j+=1
            found=SUBTITLE.fullmatch(lines[j].strip()) if j<len(lines) else None
            if found:d.add_paragraph(found.group(1) or found.group(2),style='Subtitle');i=j+1
        elif line.startswith('### '):flush();d.add_heading(line[4:].strip(),2)
        elif line.startswith('## '):flush();d.add_heading(line[3:].strip(),1)
        elif re.match(r'[-*] ',line):flush();runs(d.add_paragraph(style='List Bullet'),line[2:].strip())
        elif numbered:
            flush();p=d.add_paragraph(style='List Number');lists.item(p,int(numbered.group(1)),indent);runs(p,line.split(' ',1)[1].strip())
        elif picture:
            flush();file=(Path(base or '.')/picture.group(2)).resolve()
            if not file.is_file():raise ValueError(f'The picture {picture.group(2)} was not found beside the Markdown file.')
            d.add_picture(str(file))
        else:held.append(line)
    flush()
    out=io.BytesIO();d.save(out);return out.getvalue()
