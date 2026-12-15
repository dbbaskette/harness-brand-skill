"""Apply the bundled document identity without replacing document text."""
from __future__ import annotations
import io,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
import identity_engine as E
from docx import Document
from docx.shared import Inches,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
from brand_config import BRAND,PROFILE,RULES
from brand_ooxml import is_code_face
from table_meaning import meaning


def cells_of(table):return [row.findall(qn('w:tc')) for row in table.findall(qn('w:tr'))]


def fill_of(cell):
    shade=cell.find(qn('w:tcPr')+'/'+qn('w:shd'));fill=(shade.get(qn('w:fill')) or '').lower() if shade is not None else ''
    return None if fill in ('','auto','ffffff') else fill


def marks(table):
    """(is the first row a header, {(row, column): its own fill} of the cells that keep it)."""
    rows=cells_of(table);first=table.find(qn('w:tr')+'/'+qn('w:trPr')+'/'+qn('w:tblHeader'))
    on=lambda node:node is not None and node.get(qn('w:val')) not in ('0','false','off')
    look=table.find(qn('w:tblPr')+'/'+qn('w:tblLook'))
    stated=look is not None and (look.get(qn('w:firstRow')) in ('1','true') or look.get(qn('w:firstRow')) is None and bool(int(look.get(qn('w:val'),'0'),16)&0x20))
    def bold(row):
        runs=[r for cell in row for r in cell.iter(qn('w:r')) if any((t.text or '').strip() for t in r.iter(qn('w:t')))]
        return bool(runs) and all(on(r.find(qn('w:rPr')+'/'+qn('w:b'))) for r in runs)
    fills=[[fill_of(c) for c in row] for row in rows]
    header,kept=meaning(fills,[bold(row) for row in rows[:2]],True if on(first) or stated else None,lambda f:E.chroma(f)>=25)
    return header,{(i,j):fills[i][j] for i,j in kept}


def apply(data,source=None):
    """`source` is the document before its colours were mapped: what its tables say is read there."""
    doc=Document(io.BytesIO(data))
    told=[marks(table) for table in Document(io.BytesIO(source or data)).element.iter(qn('w:tbl'))]
    stats={'heading_styles':0,'table_cells':0,'header_logos':0}
    for style in doc.styles:
        if style.type==1:
            if not is_code_face(style.font.name):style.font.name=BRAND['font']
            if style.name.startswith(('Heading','Title','Subtitle')):
                style.font.color.rgb=RGBColor.from_string(BRAND['roles']['title'].lstrip('#'))
                style.font.bold=False
    # Preserve run text, links, lists, bookmarks, drawings and fields, including nested cells.
    for p in doc.element.iter(qn('w:p')):
        pp=p.find(qn('w:pPr'))
        ps=pp.find(qn('w:pStyle')) if pp is not None else None
        if ps is not None and ps.get(qn('w:val'),'').lower().startswith(('heading','title','subtitle')):
            for run in p.iter(qn('w:r')):
                rp=run.get_or_add_rPr()
                color=rp.find(qn('w:color'))
                if color is None:color=OxmlElement('w:color');rp.append(color)
                color.set(qn('w:val'),BRAND['roles']['title'].lstrip('#'))
                for a in ('themeColor','themeTint','themeShade'):color.attrib.pop(qn('w:'+a),None)
            stats['heading_styles']+=1
    for table,(header,kept) in zip(doc.element.iter(qn('w:tbl')),told):
        rows=cells_of(table);now={at:fill_of(rows[at[0]][at[1]]) for at in kept}
        if len(set(now.values()))<len(set(kept.values())):now=kept   # two meanings must not become one brand colour
        for i,row in enumerate(rows):
            for j,cell in enumerate(row):
                if (i,j) in kept:
                    if not now[i,j]:continue
                    cell.find(qn('w:tcPr')+'/'+qn('w:shd')).set(qn('w:fill'),now[i,j].upper())
                    for run in cell.iter(qn('w:r')):
                        rp=run.get_or_add_rPr();color=rp.find(qn('w:color'));ink=color.get(qn('w:val')) if color is not None else None
                        if E.contrast(ink if ink and ink!='auto' else '000000',now[i,j])>=4.5:continue
                        if color is None:color=OxmlElement('w:color');rp.append(color)
                        color.set(qn('w:val'),max(('FFFFFF','000000'),key=lambda c:E.contrast(c,now[i,j])))
                        for a in ('themeColor','themeTint','themeShade'):color.attrib.pop(qn('w:'+a),None)
                    stats['table_cells_kept']=stats.get('table_cells_kept',0)+1;continue
                props=cell.get_or_add_tcPr()
                shade=props.find(qn('w:shd'))
                if shade is None:shade=OxmlElement('w:shd');props.append(shade)
                shade.set(qn('w:fill'),BRAND['table']['header_fill' if i==0 and header else 'band1' if i%2 else 'band2'].lstrip('#'))
                shade.set(qn('w:val'),'clear')
                for a in ('themeFill','themeFillTint','themeFillShade'):shade.attrib.pop(qn('w:'+a),None)
                for run in cell.iter(qn('w:r')):
                    rp=run.get_or_add_rPr();color=rp.find(qn('w:color'))
                    if color is None:color=OxmlElement('w:color');rp.append(color)
                    color.set(qn('w:val'),BRAND['table']['header_text' if i==0 and header else 'text'].lstrip('#'))
                    for a in ('themeColor','themeTint','themeShade'):color.attrib.pop(qn('w:'+a),None)
                stats['table_cells']+=1
    seen=set()
    for section in doc.sections:
        headers=[section.header]
        if section.different_first_page_header_footer:headers.append(section.first_page_header)
        if doc.settings.odd_and_even_pages_header_footer:headers.append(section.even_page_header)
        for header in headers:
            if str(header.part.partname) in seen:continue
            seen.add(str(header.part.partname))
            if any(e.get('name')==RULES.get('doc_logo_name',BRAND['name']+' logo') for e in header._element.iter(qn('wp:docPr'))):continue
            paragraph=header.add_paragraph()
            inline=paragraph.add_run().add_picture(str(PROFILE/RULES['doc_logo']),width=Inches(1.65))
            inline._inline.docPr.set('name',RULES.get('doc_logo_name',BRAND['name']+' logo'))
            props=paragraph._p.get_or_add_pPr();borders=OxmlElement('w:pBdr');bottom=OxmlElement('w:bottom')
            for k,v in {'val':'single','sz':'12','color':RULES['doc_rule'],'space':'8'}.items():bottom.set(qn('w:'+k),v)
            borders.append(bottom);props.append(borders)
            stats['header_logos']+=1
    out=io.BytesIO();doc.save(out)
    return out.getvalue(),stats
