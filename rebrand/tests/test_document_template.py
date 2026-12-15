"""Flowing a source document into a brand's Word template (document_template)."""
import io,re,sys,unittest,zipfile
from pathlib import Path
from lxml import etree
from docx import Document
from docx.oxml import parse_xml
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.section import WD_SECTION
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import document_template as D

W=D.W;M='{http://schemas.openxmlformats.org/officeDocument/2006/math}'


def template(cover=False):
    """A small template with the parts the filler relies on: named styles, sample copy, a section
    break before the last section, a headline in the header and, optionally, a cover page."""
    d=Document()
    for name in ('vmwbodycopy','vmwHeadline','vmwSubhead','vmwHeadlinepage2onwards','vmwbullet1','vmwnumbered','vmwtablebodycopy','vmwtableheadingtop'):
        d.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    import copy
    numbered=d.styles['vmwnumbered'].element;numbered.get_or_add_pPr().append(copy.deepcopy(d.styles['List Number'].element.pPr.numPr))
    header=d.sections[0].header
    header.paragraphs[0].text='Headline – Title Case';header.paragraphs[0].style=d.styles['vmwHeadline']
    header.add_paragraph('Subhead – sentence case',style='vmwSubhead')
    header.add_paragraph('WHITE PAPER Month 2026',style='vmwbodycopy')
    if cover:
        d.add_paragraph('Cover',style='vmwbodycopy')
    d.add_paragraph('Heading 1 – sentence case',style='Heading 1')
    d.add_paragraph('Sample body copy to be replaced.',style='vmwbodycopy')
    table=d.add_table(rows=1,cols=1);table.cell(0,0).text='Sample table'
    d.add_section(WD_SECTION.NEW_PAGE)
    d.add_paragraph('Sample closing copy.',style='vmwbodycopy')
    out=io.BytesIO();d.save(out);return out.getvalue()


def source(extra=None):
    d=Document()
    d.add_paragraph('A Clear Title',style='Title');d.add_paragraph('And its subtitle',style='Subtitle')
    d.add_paragraph('An opening paragraph.')
    d.add_heading('First part',1);p=d.add_paragraph('Words with ');p.add_run('emphasis').bold=True
    d.add_paragraph('One',style='List Number');d.add_paragraph('Two',style='List Number')
    d.add_paragraph('A point',style='List Bullet')
    d.add_heading('Second part',1)
    d.add_paragraph('One again',style='List Number')
    t=d.add_table(rows=2,cols=2)
    for i,row in enumerate((('Name','Value'),('alpha','1'))):
        for j,v in enumerate(row):t.cell(i,j).text=v
    d.add_heading('Last part',1);d.add_paragraph('Closing words.')
    if extra:extra(d)
    out=io.BytesIO();d.save(out);return out.getvalue()


def body(data):
    from lxml import etree
    doc=etree.fromstring(zipfile.ZipFile(io.BytesIO(data)).read('word/document.xml'))
    return doc.find(W+'body')


def paragraphs(data):
    return [(p.find(W+'pPr/'+W+'pStyle').get(W+'val') if p.find(W+'pPr/'+W+'pStyle') is not None else None,D.text_of(p)) for p in body(data).iter(W+'p') if D.text_of(p).strip()]


def made(add):
    """A titled source of two parts, with whatever `add` puts in the first."""
    d=Document();d.add_paragraph('The Title',style='Title');d.add_paragraph('Opening words of the paper, which end in a stop.');d.add_paragraph('More words.')
    d.add_heading('Part one',1);add(d);d.add_heading('Part two',1);d.add_paragraph('End words.')
    out=io.BytesIO();d.save(out);return out.getvalue()


def edited(data,**parts):
    """The package with whole parts of word/ replaced or added: numbering, endnotes, document."""
    out=io.BytesIO();new={f'word/{name}.xml':xml for name,xml in parts.items()}
    with zipfile.ZipFile(io.BytesIO(data)) as z,zipfile.ZipFile(out,'w') as w:
        for name in z.namelist():
            if name not in new:w.writestr(name,z.read(name))
        for name,xml in new.items():w.writestr(name,xml)
    return out.getvalue()


def part(data,name):
    with zipfile.ZipFile(io.BytesIO(data)) as z:return etree.fromstring(z.read(name))


def node(text):
    """One element written as XML, with the namespaces a Word document uses."""
    spaces=f'xmlns:w="{D.NS["w"]}" xmlns:r="{D.NS["r"]}" xmlns:m="{M[1:-1]}" xmlns:v="urn:schemas-microsoft-com:vml"'
    return parse_xml(re.sub(r'^<([\w:]+)',lambda m:f'<{m.group(1)} {spaces}',text))


def item(d,words,num,level):
    p=d.add_paragraph(words);p._p.get_or_add_pPr().append(node(f'<w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="{num}"/></w:numPr>'))


def lists(*nums,start={}):
    levels=lambda n:''.join(f'<w:lvl w:ilvl="{i}"><w:start w:val="{1 if i else start.get(n,1)}"/><w:numFmt w:val="{f}"/><w:lvlText w:val="%{i+1}."/></w:lvl>' for i,f in enumerate(('decimal','lowerLetter')))
    return f'<w:numbering xmlns:w="{D.NS["w"]}">'+''.join(f'<w:abstractNum w:abstractNumId="{n}">{levels(n)}</w:abstractNum>' for n in nums)+''.join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="{n}"/></w:num>' for n in nums)+'</w:numbering>'


def numbers(data):
    """Each list item's words, with its list and level."""
    return {D.text_of(p):(n.find(W+'numId').get(W+'val'),n.find(W+'ilvl').get(W+'val')) for p in body(data).iter(W+'p') if (n:=p.find(W+'pPr/'+W+'numPr')) is not None}


def first_number(data,ident):
    num=next(n for n in part(data,'word/numbering.xml').iter(W+'num') if n.get(W+'numId')==ident)
    return num.find(W+'lvlOverride/'+W+'startOverride').get(W+'val')


def with_notes(data):
    """The template with a footnotes part."""
    types=part(data,'[Content_Types].xml');rels=part(data,'word/_rels/document.xml.rels')
    etree.SubElement(types,types.tag.replace('Types','Override'),PartName='/word/footnotes.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml')
    etree.SubElement(rels,rels.tag.replace('Relationships','Relationship'),Id='rId900',Type=D.NS['r']+'/footnotes',Target='footnotes.xml')
    out=io.BytesIO();new={'[Content_Types].xml':types,'word/_rels/document.xml.rels':rels}
    with zipfile.ZipFile(io.BytesIO(data)) as z,zipfile.ZipFile(out,'w') as w:
        for name in z.namelist():w.writestr(name,etree.tostring(new[name]) if name in new else z.read(name))
        w.writestr('word/footnotes.xml',f'<w:footnotes xmlns:w="{D.NS["w"]}"/>')
    return out.getvalue()


def linked(d,p,address,words):
    ident=d.part.relate_to(address,D.LINK,is_external=True);p._p.append(node(f'<w:hyperlink r:id="{ident}"><w:r><w:t>{words}</w:t></w:r></w:hyperlink>'))


class Kept(unittest.TestCase):
    """Nothing the source says goes missing without being named."""
    def test_equations_are_carried(self):
        def add(d):
            p=d.add_paragraph('The yield is ');p._p.append(node('<m:oMath><m:r><m:t>Y=2n+7</m:t></m:r></m:oMath>'));p.add_run(' a year.')
            d.add_paragraph()._p.append(node('<m:oMathPara><m:oMath><m:r><m:t>A=b*h</m:t></m:r></m:oMath></m:oMathPara>'))
        data,_,expected=D.fill(template(),made(add));said=lambda x:[''.join(t.text for t in e.iter(M+'t')) for e in x.iter(M+'oMath')]
        self.assertEqual(said(body(data)),['Y=2n+7','A=b*h'])
        doc=part(data,'word/document.xml');gone=next(doc.iter(M+'oMath'));gone.getparent().remove(gone);lost=edited(data,document=etree.tostring(doc))
        self.assertIn('an equation was lost',D.placed(lost,expected));self.assertIn('an equation did not survive',D.returned(lost,expected))

    def test_endnotes_are_set_as_footnotes(self):
        def add(d):d.add_paragraph('A claim.').add_run()._r.append(node('<w:endnoteReference w:id="2"/>'))
        notes=f'<w:endnotes xmlns:w="{D.NS["w"]}"><w:endnote w:id="2"><w:p><w:r><w:endnoteRef/></w:r><w:r><w:t>Seed Review, 2026, page 12.</w:t></w:r></w:p></w:endnote></w:endnotes>'
        data,_,_=D.fill(with_notes(template()),edited(made(add),endnotes=notes))
        self.assertIn('Seed Review, 2026, page 12.',D.text_of(part(data,'word/footnotes.xml')));self.assertEqual(len(list(body(data).iter(W+'footnoteReference'))),1)

    def test_a_link_written_as_a_field_stays_a_link(self):
        def add(d):
            p=d.add_paragraph('See ')
            for piece in ('<w:fldChar w:fldCharType="begin"/>','<w:instrText> HYPERLINK "https://example.com/beds" </w:instrText>','<w:fldChar w:fldCharType="separate"/>'):p.add_run()._r.append(node(piece))
            p.add_run('the plan');p.add_run()._r.append(node('<w:fldChar w:fldCharType="end"/>'));p.add_run(' and ')
            p._p.append(node('<w:fldSimple w:instr=" HYPERLINK &quot;https://example.com/rota&quot; "><w:r><w:t>the rota</w:t></w:r></w:fldSimple>'))
        data,_,_=D.fill(template(),made(add));targets={r.get('Id'):r.get('Target') for r in part(data,'word/_rels/document.xml.rels')}
        self.assertEqual({D.text_of(x):targets[x.get(D.R+'id')] for x in body(data).iter(W+'hyperlink')},{'the plan':'https://example.com/beds','the rota':'https://example.com/rota'})
        self.assertIn('See the plan and the rota',[t for _,t in paragraphs(data)])

    def test_every_use_of_a_link_is_counted(self):
        def add(d):
            for words in ('first','second'):linked(d,d.add_paragraph('The '),'https://example.com/a',words)
        data,_,expected=D.fill(template(),made(add));doc=part(data,'word/document.xml');next(doc.iter(W+'hyperlink')).tag=W+'smartTag'
        self.assertIn('a link was lost',D.placed(edited(data,document=etree.tostring(doc)),expected))

    def test_a_line_with_a_link_is_not_taken_for_the_subtitle(self):
        d=Document();d.add_paragraph('The Title',style='Title');linked(d,d.add_paragraph('Read the '),'https://example.com/annex','annex first')
        d.add_heading('Part one',1);d.add_paragraph('Words.');out=io.BytesIO();d.save(out)
        data,report,_=D.fill(template(),out.getvalue())
        self.assertIsNone(report['subtitle']);self.assertEqual([D.text_of(x) for x in body(data).iter(W+'hyperlink')],['annex first'])

    def test_tracked_changes_are_refused(self):
        for change in ('<w:ins w:id="1" w:author="x"><w:r><w:t>new</w:t></w:r></w:ins>','<w:moveTo w:id="1" w:author="x"><w:r><w:t>moved</w:t></w:r></w:moveTo>','<w:del w:id="1" w:author="x"><w:r><w:delText>old</w:delText></w:r></w:del>'):
            with self.subTest(change),self.assertRaisesRegex(D.TemplateError,'tracked changes'):D.fill(template(),made(lambda d:d.add_paragraph('Price ')._p.append(node(change))))

    def test_what_a_template_has_no_place_for_is_named(self):
        def add(d):
            d.sections[0].header.paragraphs[0].text='Contract 47, third draft';d.sections[0].footer.paragraphs[0].text='Page 3 of 9'
            d.add_paragraph()._p.append(node('<w:r><w:pict><v:shape><v:textbox><w:txbxContent><w:p><w:r><w:t>Boxed words</w:t></w:r></w:p></w:txbxContent></v:textbox></v:shape></w:pict></w:r>'))
            inner=d.add_table(rows=1,cols=1).cell(0,0).add_table(1,2);inner.cell(0,0).text='inner';inner.cell(0,1).text='grid'
        data,report,_=D.fill(template(),made(add));said=' | '.join(report['not_carried'])
        for words in ('header “Contract 47, third draft”','text box “Boxed words”','table inside a table'):self.assertIn(words,said)
        self.assertNotIn('Page 3',said);self.assertLessEqual({'inner','grid'},{D.text_of(p) for p in body(data).iter(W+'p')})

    def test_right_to_left_text_keeps_its_direction(self):
        def add(d):
            p=d.add_paragraph();props=p._p.get_or_add_pPr();props.append(node('<w:bidi/>'));props.append(node('<w:jc w:val="start"/>'))
            p.add_run('نص عربي')._r.get_or_add_rPr().append(node('<w:rtl/>'));d.add_paragraph('Left to right.')
        data,_,_=D.fill(template(),made(add));found={D.text_of(p):p for p in body(data).iter(W+'p')};p=found['نص عربي']
        self.assertIsNotNone(p.find(W+'pPr/'+W+'bidi'));self.assertEqual(p.find(W+'pPr/'+W+'jc').get(W+'val'),'start');self.assertIsNotNone(p.find(W+'r/'+W+'rPr/'+W+'rtl'))
        self.assertIsNone(found['Left to right.'].find(W+'pPr/'+W+'bidi'))

    def test_a_damaged_file_is_refused_in_words(self):
        with self.assertRaisesRegex(D.TemplateError,'damaged'):D.fill(template(),b'not a zip')
        with self.assertRaisesRegex(D.TemplateError,'damaged'):D.fill(template(),edited(source(),document='<w:document'))


class Fill(unittest.TestCase):
    def test_source_words_replace_the_sample_copy_in_template_styles(self):
        data,report,_=D.fill(template(),source())
        found=paragraphs(data);texts=[t for _,t in found]
        for sample in ('Sample body copy to be replaced.','Sample table','Sample closing copy.','Heading 1 – sentence case'):self.assertNotIn(sample,texts)
        self.assertIn(('Heading1','First part'),found);self.assertIn(('vmwbodycopy','Words with emphasis'),found)
        self.assertIn(('vmwbullet1','A point'),found);self.assertIn(('vmwnumbered','Two'),found)
        self.assertIn(('vmwtableheadingtop','Name'),found);self.assertIn(('vmwtablebodycopy','alpha'),found)
        self.assertEqual(report['blocks'],{'h1':3,'h2':0,'h3':0,'body':3,'bullet':1,'number':3,'table':1})
        self.assertTrue(report['content_verified']);self.assertEqual(report['not_carried'],[])

    def test_title_and_subtitle_go_to_the_header_not_the_body(self):
        data,report,_=D.fill(template(),source(),when='March 2027')
        parts=zipfile.ZipFile(io.BytesIO(data));headers=''.join(parts.read(n).decode() for n in parts.namelist() if 'header' in n)
        self.assertIn('A Clear Title',headers);self.assertIn('And its subtitle',headers);self.assertNotIn('Headline – Title Case',headers)
        self.assertIn('March 2027',headers);self.assertNotIn('Month 2026',headers)
        self.assertNotIn('A Clear Title',[t for _,t in paragraphs(data)])
        self.assertEqual((report['title'],report['subtitle']),('A Clear Title','And its subtitle'))

    def test_a_source_without_a_title_takes_the_given_name(self):
        def untitled():
            d=Document();d.add_heading('Only part',1);d.add_paragraph('Words.');out=io.BytesIO();d.save(out);return out.getvalue()
        _,report,_=D.fill(template(),untitled(),name='From the file name')
        self.assertEqual(report['title'],'From the file name');self.assertIsNone(report['subtitle'])

    def test_a_first_heading_is_the_title_when_no_title_style_is_used(self):
        def headed():
            d=Document();d.add_heading('The Paper Itself',1);d.add_paragraph('A short line under it, with no full stop')
            d.add_paragraph('The opening paragraph ends with a full stop.');d.add_heading('First part',1);d.add_paragraph('Words.')
            out=io.BytesIO();d.save(out);return out.getvalue()
        data,report,_=D.fill(template(),headed())
        self.assertEqual((report['title'],report['subtitle'],report['guessed']),('The Paper Itself','A short line under it, with no full stop',['title','subtitle']))
        texts=[t for _,t in paragraphs(data)];self.assertNotIn('The Paper Itself',texts);self.assertIn('The opening paragraph ends with a full stop.',texts)

    def test_a_long_subtitle_is_set_smaller_and_a_short_one_is_not(self):
        def titled(words):
            d=Document();d.add_paragraph('Title',style='Title');d.add_paragraph(words,style='Subtitle');d.add_heading('Part',1);d.add_paragraph('Words.')
            out=io.BytesIO();d.save(out);return out.getvalue()
        _,short,_=D.fill(template(),titled('A short subtitle'))
        self.assertEqual(short['subtitle_scale'],1)
        data,long,_=D.fill(template(),titled('A subtitle written as a whole sentence, which goes on well past the hundred and forty characters a cover has room for, and then a little further still.'))
        self.assertEqual(long['subtitle_scale'],0.75)
        header=next(n for n in zipfile.ZipFile(io.BytesIO(data)).namelist() if 'header' in n and b'whole sentence' in zipfile.ZipFile(io.BytesIO(data)).read(n))
        self.assertIn(b'w:sz w:val="21"',zipfile.ZipFile(io.BytesIO(data)).read(header))   # 28 half-points by default, at 75%

    def test_an_italic_line_under_a_styled_title_is_the_subtitle(self):
        def made(line,italic=True,then='heading'):
            d=Document();d.add_paragraph('The Title',style='Title');d.add_paragraph().add_run(line).italic=italic
            if then=='heading':d.add_heading('Part',1)
            d.add_paragraph('Body words that end with a full stop.');d.add_heading('Other part',1);d.add_paragraph('More.')
            out=io.BytesIO();d.save(out);return out.getvalue()
        _,report,_=D.fill(template(),made('A tagline under the title.'))
        self.assertEqual((report['subtitle'],report['guessed']),('A tagline under the title.',['subtitle']))
        # An ordinary opening sentence, as long as what follows it, stays in the body.
        data,report,_=D.fill(template(),made('Body words that begin the paper end with a stop.',italic=False,then='body'))
        self.assertIsNone(report['subtitle']);self.assertIn('Body words that begin the paper end with a stop.',[t for _,t in paragraphs(data)])

    def test_a_long_title_is_shortened_in_the_running_head_only(self):
        def titled(words):
            d=Document();d.add_paragraph(words,style='Title');d.add_heading('Part',1);d.add_paragraph('Words.');out=io.BytesIO();d.save(out);return out.getvalue()
        tpl=Document(io.BytesIO(template()));tpl.sections[0].header.add_paragraph('Headline Page 2 Onwards',style='vmwHeadlinepage2onwards')
        packed=io.BytesIO();tpl.save(packed)
        long='From Provenance to Protection: Why Runtime Posture Defaults Are the Essential Follow-On to Trusted Artifacts'
        data,report,_=D.fill(packed.getvalue(),titled(long))
        headers=''.join(zipfile.ZipFile(io.BytesIO(data)).read(n).decode() for n in zipfile.ZipFile(io.BytesIO(data)).namelist() if 'header' in n)
        self.assertEqual(report['running_head'],'From Provenance to Protection');self.assertEqual(report['title'],long)
        self.assertIn('>From Provenance to Protection<',headers);self.assertIn(long,headers)
        _,plain,_=D.fill(packed.getvalue(),titled('A very long title without any colon in it that simply keeps going and going well beyond eighty characters'))
        self.assertTrue(plain['running_head'].endswith('…'));self.assertLessEqual(len(plain['running_head']),81)
        _,short,_=D.fill(packed.getvalue(),titled('Short title'));self.assertIsNone(short['running_head'])

    def test_bold_is_kept_and_other_formatting_is_dropped(self):
        def styled(d):
            run=d.add_paragraph('Plain ').add_run('loud');run.bold=True;run.font.name='Comic Sans MS';run.font.size=__import__('docx').shared.Pt(30)
        data,_,_=D.fill(template(),source(styled))
        xml=zipfile.ZipFile(io.BytesIO(data)).read('word/document.xml').decode()
        self.assertIn('loud',xml);self.assertNotIn('Comic Sans',xml);self.assertNotIn('w:sz w:val="60"',xml)
        loud=next(r for r in body(data).iter(W+'r') if D.text_of(r)=='loud');self.assertIsNotNone(loud.find(W+'rPr/'+W+'b'))

    def test_a_list_the_source_continues_after_a_heading_goes_on_counting(self):
        # "One again" uses the same source list as "One" and "Two", so the source shows it as 3.
        data,_,_=D.fill(template(),source());ids=numbers(data)
        self.assertEqual(ids['One'],ids['Two']);self.assertEqual(ids['One'],ids['One again'])

    def test_list_levels_starts_and_separate_lists_are_kept(self):
        def steps(d):
            for words,num,level in (('Dig',71,0),('Mark out',71,1),('Lift turf',71,1),('Sow',71,0)):item(d,words,num,level)
            d.add_table(rows=1,cols=1).cell(0,0).text='Tools'
            item(d,'Water',71,0);item(d,'Other list',72,0);item(d,'From five',73,0)
        data,_,_=D.fill(template(),edited(made(steps),numbering=lists(71,72,73,start={73:5})));ids=numbers(data)
        self.assertEqual([ids[w][1] for w in ('Dig','Mark out','Lift turf','Sow','Water')],['0','1','1','0','0'])
        self.assertEqual(len({ids[w][0] for w in ('Dig','Mark out','Sow','Water')}),1)
        self.assertEqual(len({ids[w][0] for w in ('Dig','Other list','From five')}),3)
        self.assertEqual([first_number(data,ids[w][0]) for w in ('Dig','Other list','From five')],['1','1','5'])

    def test_last_part_opens_the_closing_section_when_there_is_no_cover(self):
        data,report,_=D.fill(template(),source())
        self.assertEqual(report['closing_section'],'Last part')
        children=list(body(data));split=next(i for i,c in enumerate(children) if c.find(W+'pPr/'+W+'sectPr') is not None)
        after=[D.text_of(c) for c in children[split+1:] if c.tag==W+'p' and D.text_of(c)]
        self.assertEqual(after,['Last part','Closing words.'])

    def test_closing_from_names_the_section_that_opens_the_closing_section(self):
        data,report,_=D.fill(template(),source(),closing_from='Second part')
        self.assertEqual(report['closing_section'],'Second part')
        children=list(body(data));split=next(i for i,c in enumerate(children) if c.find(W+'pPr/'+W+'sectPr') is not None)
        after=[D.text_of(c) for c in children[split+1:] if c.tag==W+'p' and D.text_of(c)]
        self.assertEqual(after[0],'Second part');self.assertIn('Closing words.',after)

    def test_closing_from_must_match_one_later_heading(self):
        with self.assertRaises(D.TemplateError):D.fill(template(),source(),closing_from='No such part')
        with self.assertRaises(D.TemplateError):D.fill(template(),source(),closing_from='First part')

    def test_the_report_lists_headings_and_the_paragraph_after_each_picture(self):
        def picture(d):
            from PIL import Image
            raw=io.BytesIO();Image.new('RGB',(40,10),'navy').save(raw,'PNG');raw.seek(0)
            d.add_picture(raw);d.add_paragraph('Figure 1: A caption')
        _,report,_=D.fill(template(),source(picture))
        self.assertEqual(report['headings'],['First part','Second part','Last part'])
        self.assertEqual(report['captions'],['Figure 1: A caption'])

    def test_pictures_are_carried_and_fitted_to_the_column(self):
        from PIL import Image
        def pictured(d):
            raw=io.BytesIO();Image.new('RGB',(400,100),'navy').save(raw,'PNG');raw.seek(0)
            d.add_picture(raw,width=__import__('docx').shared.Inches(12))
        data,report,_=D.fill(template(),source(pictured))
        self.assertEqual(report['pictures'],1)
        names=zipfile.ZipFile(io.BytesIO(data)).namelist();self.assertIn('word/media/source1.png',names)
        extent=next(body(data).iter(D.WP+'extent'));self.assertLessEqual(int(extent.get('cx')),6*914400+1)

    def test_words_inside_a_drawing_shrink_with_it(self):
        from lxml import etree
        from PIL import Image
        def pictured(d):
            raw=io.BytesIO();Image.new('RGB',(400,100),'navy').save(raw,'PNG');raw.seek(0)
            d.add_picture(raw,width=__import__('docx').shared.Inches(12))
        made=source(pictured);parts={}
        with zipfile.ZipFile(io.BytesIO(made)) as z:parts={i.filename:z.read(i) for i in z.infolist()}
        doc=etree.fromstring(parts['word/document.xml']);inline=next(doc.iter(D.WP+'inline'))
        # A callout on the picture, as Google Docs exports a drawing: a text box with 20 pt type and one with none given.
        box=etree.SubElement(inline,W+'txbxContent')
        for size in ('40',None):
            run=etree.SubElement(etree.SubElement(box,W+'p'),W+'r')
            if size:etree.SubElement(etree.SubElement(run,W+'rPr'),W+'sz').set(W+'val',size)
            etree.SubElement(run,W+'t').text='Callout'
        parts['word/document.xml']=etree.tostring(doc);packed=io.BytesIO()
        with zipfile.ZipFile(packed,'w') as z:
            for name,data in parts.items():z.writestr(name,data)
        data,_,_=D.fill(template(),packed.getvalue())
        sizes=[int(x.get(W+'val')) for x in body(data).iter(W+'sz') if any(a.tag==W+'txbxContent' for a in x.iterancestors())]
        self.assertEqual(sizes[0],20);self.assertEqual(len(sizes),2);self.assertLess(sizes[1],22)   # 12 in drawing in a 6 in column: half size

    def test_lost_words_are_caught_in_a_converted_copy(self):
        data,_,expected=D.fill(template(),source())
        self.assertEqual(D.returned(data,expected),[])
        broken=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(data)) as z,zipfile.ZipFile(broken,'w') as out:
            for item in z.infolist():
                raw=z.read(item)
                if item.filename=='word/document.xml':raw=raw.replace(b'Closing words.',b'Other words.')
                out.writestr(item,raw)
        self.assertIn('did not survive',' '.join(D.returned(broken.getvalue(),expected)))

    def test_an_empty_source_and_a_template_without_sections_are_refused(self):
        empty=io.BytesIO();Document().save(empty)
        with self.assertRaisesRegex(D.TemplateError,'no text to place'):D.fill(template(),empty.getvalue())
        plain=io.BytesIO();Document().save(plain)
        with self.assertRaisesRegex(D.TemplateError,'section structure'):D.fill(plain.getvalue(),source())


if __name__=='__main__':unittest.main()
