"""Rebranding a deck must not hide, misplace or flatten what the source showed."""
import unittest
from lxml import etree
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Pt
import slide_fixture as F
F.install()
import brand_slides,identity_engine as E,slide_compliance as C

NAVY,GREEN='0F172A','4FA83D'
LONG='Plant the borders early in the season so that every bed is in flower by the time guests arrive'


def badge(slide,number,label):
    F.panel(slide,(783,15,164,41),'E2E8F0',MSO_SHAPE.ROUNDED_RECTANGLE);F.panel(slide,(794,23,25,25),'2563EB',MSO_SHAPE.OVAL)
    F.text(slide,number,(783,27,48,17),13,'FFFFFF');F.text(slide,label,(827,27,116,15),12,NAVY)


def wide_body(slide):
    """Content that runs past the brand margins, so the formatter has to fit it."""
    F.panel(slide,(20,120,600,340),'E2E8F0');F.text(slide,'Body copy',(660,126,290,300),16)


class Header(unittest.TestCase):
    def test_badge_label_stays_on_its_badge(self):
        p=F.deck();s=F.titled(p,'Watering saves work','Weekly rota');wide_body(s);badge(s,'3','Prune')
        out,_=F.rebrand(p);slide=out.slides[0];flat=F.leaves(slide)
        for words in ('3','Prune'):
            at,_,b=F.find(slide,words) if words!='3' else next((i,e,q) for i,(e,q) in enumerate(flat) if E.text_of(e)=='3' and not E.shape_name(e).startswith('brand:'))
            x,y=b[0]+b[2]/2,b[1]+b[3]/2
            over=[E.shape_name(e) for e,q in flat[at+1:] if q and q[0]<=x<=q[0]+q[2] and q[1]<=y<=q[1]+q[3] and E.fill_of(e,{})[0]=='color']
            self.assertEqual(over,[],words)

    def test_the_largest_text_is_the_heading_when_nothing_is_tagged(self):
        p=F.deck();s=p.slides.add_slide(F.layout(p,'Blank'))
        F.text(s,'Seed catalogue',(46,32,866,30),28);F.text(s,'Pick and order packets',(46,64,863,20),20);badge(s,'1','Sow')
        out,_=F.rebrand(p);slide=out.slides[0]
        _,title,b=F.find(slide,'Seed catalogue');_,sub,c=F.find(slide,'Pick and')
        self.assertEqual([round(v) for v in b[:2]],[40,30]);self.assertEqual(F.runs(title)[0][1],30)
        self.assertEqual([round(v) for v in c[:2]],[40,72])

    def test_a_title_too_long_for_the_brand_size_still_takes_its_place(self):
        words='The vegetable garden behind our old school has grown by some way'   # over 880 at 30 and under it at 28, with the Mac's font or the estimate
        p=F.deck();s=F.titled(p,words,'Short line');F.panel(s,(60,130,300,200),'E2E8F0')
        self.assertGreater(C.text_width(words,30),880);self.assertLess(C.text_width(words,28),880)
        out,report=F.rebrand(p);_,title,b=F.find(out.slides[0],'The vegetable')
        self.assertEqual([round(v) for v in b[:2]],[40,30]);self.assertEqual(F.runs(title)[0][1],28)
        self.assertIn('title_size',report['compliance']['summary']);self.assertNotIn('title_position',report['compliance']['summary'])

    def test_a_long_subtitle_stays_on_one_line(self):
        p=F.deck();s=F.titled(p,'Garden plan',LONG);F.panel(s,(40,110,880,300),'E2E8F0')
        out,report=F.rebrand(p);_,sub,b=F.find(out.slides[0],'Plant the');size=F.runs(sub)[0][1]
        self.assertIn(size,(20,18,16));self.assertLessEqual(C.text_width(LONG,size),b[2]);self.assertLessEqual(b[1]+b[3],110)
        self.assertIn('subtitle_size',report['compliance']['summary'])

    def test_subtitle_that_sat_on_artwork_still_follows_its_title(self):
        p=F.deck();s=F.titled(p,'Compost in every bed','Turn each and every heap twice a month');art=F.panel(s,(300,20,640,470),'DDEEDD')
        s.shapes._spTree.remove(art._element);s.shapes._spTree.insert(2,art._element)
        out,_=F.rebrand(p);_,_,t=F.find(out.slides[0],'Compost in');_,_,b=F.find(out.slides[0],'Turn each')
        self.assertEqual([round(v) for v in t[:2]],[40,30]);self.assertEqual([round(v) for v in b[:2]],[40,72])

    def test_subtitles_share_one_size_when_many_are_long(self):
        p=F.deck()
        for line in (LONG,LONG,'Short line','Another short line'):F.titled(p,'Garden plan',line)
        out,_=F.rebrand(p)
        self.assertEqual({F.runs(F.find(s,w)[1])[0][1] for s,w in zip(out.slides,('Plant the','Plant the','Short','Another'))},{20})

    def test_one_long_subtitle_does_not_shrink_the_rest(self):
        p=F.deck()
        for line in (LONG,'One','Two','Three','Four'):F.titled(p,'Garden plan',line)
        out,_=F.rebrand(p);self.assertEqual(F.runs(F.find(out.slides[1],'One')[1])[0][1],22)

    def test_badge_moves_inside_the_margin_in_one_piece(self):
        p=F.deck();s=F.titled(p,'Watering saves work','Weekly rota');badge(s,'3','Prune')
        out,_=F.rebrand(p);flat=F.leaves(out.slides[0]);_,_,label=F.find(out.slides[0],'Prune')
        frame=next(b for e,b in flat if b and round(b[2])==164);self.assertEqual(round(frame[0]+frame[2]),920);self.assertEqual(round(label[0]-frame[0]),44)

    def test_title_is_a_title_in_the_native_file(self):
        p=F.deck();F.titled(p,'Garden plan');out,_=F.rebrand(p)
        self.assertEqual(out.slides[0].shapes.title.text_frame.text,'Garden plan')

    def test_empty_source_placeholders_are_not_left_as_stray_boxes(self):
        p=F.deck();s=p.slides.add_slide(F.layout(p,'Title and Content'));s.shapes.title.text='Only a title'
        out,_=F.rebrand(p)
        self.assertEqual([x.name for x in out.slides[0].shapes if not x.name.startswith('brand:') and not x.text_frame.text],[])

    def test_page_number_sits_where_the_template_puts_it(self):
        p=F.deck();F.titled(p,'Garden plan');out,_=F.rebrand(p)
        number=next(x for x in out.slides[0].shapes if x.name=='brand:slide-number')
        self.assertEqual(F.points(number),list(F.NUMBER_BOX))


class Styling(unittest.TestCase):
    def test_colour_inherited_from_the_layout_survives(self):
        p=F.deck();body=next(x for x in F.layout(p,'Title and Content').placeholders if x.placeholder_format.idx==1)
        style=body._element.find('.//{*}lstStyle');a='{http://schemas.openxmlformats.org/drawingml/2006/main}'
        level=etree.SubElement(style,a+'lvl1pPr');fill=etree.SubElement(etree.SubElement(level,a+'defRPr',sz='1600'),a+'solidFill');etree.SubElement(fill,a+'srgbClr',val='0A5C9A')
        s=p.slides.add_slide(F.layout(p,'Title and Content'));s.shapes.title.text='Tools'
        s.placeholders[1].text='Sharpen blades';out,_=F.rebrand(p)
        self.assertEqual(F.runs(F.find(out.slides[0],'Sharpen')[1])[0][2],'0a5c9a')

    def test_white_text_on_colour_stays_white(self):
        p=F.deck();s=F.titled(p,'Layers');F.panel(s,(60,130,300,60),GREEN,words='Greenhouse',size=20)
        out,_=F.rebrand(p);_,el,_=F.find(out.slides[0],'Greenhouse')
        self.assertEqual(F.runs(el)[0][2],'ffffff');fill=E.fill_of(el,{})[1]
        self.assertEqual('#'+fill.lower(),F.PALETTE['forest'])

    def test_outline_that_replaces_a_shadow_uses_a_palette_colour(self):
        p=F.deck();s=F.titled(p,'Cards');card=F.panel(s,(60,130,300,60),'FFFFFF');a='{http://schemas.openxmlformats.org/drawingml/2006/main}'
        shadow=etree.SubElement(etree.SubElement(card._element.find('.//{*}spPr'),a+'effectLst'),a+'outerShdw',blurRad='50000');etree.SubElement(shadow,a+'srgbClr',val='000000')
        out,report=F.rebrand(p);self.assertEqual(report['changes']['outlines_restored'],1);self.assertTrue(report['audit']['pass'],report['audit']['summary'])

    def test_code_keeps_a_code_font(self):
        p=F.deck();s=F.titled(p,'Commands');F.text(s,'kubectl get pods',(60,130,300,30),14,font='Consolas');F.text(s,'Plain words',(60,180,300,30),14,font='Georgia')
        out,_=F.rebrand(p)
        self.assertEqual(F.runs(F.find(out.slides[0],'kubectl')[1])[0][3],'Courier New');self.assertEqual(F.runs(F.find(out.slides[0],'Plain')[1])[0][3],'Arial')

    def test_highlighted_code_is_judged_on_its_highlight(self):
        p=F.deck();s=F.titled(p,'Commands');shape=F.text(s,'garden water',(60,130,300,30),14,'1C9FD8',font='Consolas')
        props=shape._element.find('.//{*}rPr');a='{http://schemas.openxmlformats.org/drawingml/2006/main}'
        mark=etree.Element(a+'highlight');etree.SubElement(mark,a+'srgbClr',val='10204A');props.find('{*}solidFill').addnext(mark)
        out,_=F.rebrand(p);words=F.find(out.slides[0],'garden')[1]
        self.assertGreaterEqual(E.contrast(F.runs(words)[0][2],words.find('.//{*}highlight')[0].get('val')),4.5)

    def test_button_link_on_a_dark_fill_moves_to_the_button(self):
        p=F.deck();s=F.titled(p,'Demo');shape=F.panel(s,(60,130,240,50),'10204A',words='Watch it')
        shape.text_frame.paragraphs[0].runs[0].hyperlink.address='https://example.com/demo'
        plain=F.text(s,'Read more',(60,230,200,30),14);plain.text_frame.paragraphs[0].runs[0].hyperlink.address='https://example.com/more'
        out,report=F.rebrand(p,upload=True);shapes={x.text_frame.text:x for x in out.slides[0].shapes if x.has_text_frame}
        button=shapes['Watch it'];self.assertEqual(button.click_action.hyperlink.address,'https://example.com/demo')
        self.assertIsNone(button.text_frame.paragraphs[0].runs[0].hyperlink.address);self.assertEqual(F.runs(button._element)[0][2],'ffffff')
        self.assertEqual(shapes['Read more'].text_frame.paragraphs[0].runs[0].hyperlink.address,'https://example.com/more')
        self.assertEqual([r['change'] for r in report['upload']],['link moved to its button'])


class Roles(unittest.TestCase):
    def test_thank_you_drawn_on_the_layout_becomes_a_closing_slide(self):
        p=F.deck();F.titled(p,'First');end=F.layout(p,'Blank');end.name='Thank You / Closing'
        donor=p.slides[0];shape=F.text(donor,'Thank You',(500,200,300,60),40);shape.text_frame.paragraphs[0].alignment=3;end.shapes._spTree.append(shape._element)
        p.slides.add_slide(end);out,report=F.rebrand(p)
        self.assertEqual(report['compliance']['roles']['2'],'closing');self.assertEqual(out.slides[1].slide_layout.name,'Closing')
        found=[b for el,b in F.leaves(out.slides[1]) if E.text_of(el)=='Thank You'];self.assertEqual(len(found),1);self.assertEqual(round(found[0][1]),150)
        self.assertEqual({e.get('algn','l') for el,_ in F.leaves(out.slides[1]) if E.text_of(el)=='Thank You' for e in el.iter('{*}pPr')},{'l'})

    def test_a_statement_fills_the_slide_instead_of_a_corner(self):
        words='Seeds kept in a drawer are only very small promises that nobody has planted out yet'
        p=F.deck();blank=F.layout(p,'Blank');blank.name='Big Statement';s=p.slides.add_slide(blank);F.text(s,words,(46,176,486,180),32)
        out,_=F.rebrand(p);_,el,b=F.find(out.slides[0],'Seeds kept')
        self.assertEqual([round(b[0]),round(b[2])],[40,880]);self.assertGreaterEqual(F.runs(el)[0][1],32)
        self.assertEqual(el.find('.//{*}bodyPr').get('anchor'),'ctr')


def words_on(slide):return [E.text_of(el) for el,_ in F.leaves(slide) if E.text_of(el) and not E.shape_name(el).startswith('brand:')]
def pictures(slide):return [b for el,b in F.leaves(slide) if el.tag==E.P+'pic']
def removed(report):return [(e['slide'],e['kind'],e['text']) for e in report['compliance'].get('removed',[])]
def fills(table):return [[(f[0].get('val') if (f:=c._tc.find('{*}tcPr/{*}solidFill')) is not None else None) for c in row.cells] for row in table.rows]


class Pictures(unittest.TestCase):
    def test_a_full_width_picture_is_content_unless_it_repeats(self):
        p=F.deck();s=F.titled(p,'Greenhouse layout');s.shapes.add_picture(F.picture(1280,620),0,Pt(75),Pt(960),Pt(465))
        for i in range(2):t=F.titled(p,f'Bed {i}');t.shapes.add_picture(F.picture(colour='#ddccbb'),0,0,Pt(960),Pt(540))
        out,report=F.rebrand(p)
        self.assertEqual([len(pictures(x)) for x in out.slides],[1,0,0])
        self.assertEqual([(n,k) for n,k,_ in removed(report)],[(2,'picture'),(3,'picture')])
        self.assertIn('picture kept',[r['change'] for r in report['compliance']['layout_repairs']])

    def test_a_picture_background_stays_behind_the_words(self):
        p=F.deck();s=F.titled(p,'Harbour at night');F.text(s,'Boats come in before dusk',(40,120,500,30),16,'FFFFFF');F.background(s,F.picture(colour='#0b2233',circle=None))
        F.background(F.blank(p),F.picture())
        for i in range(2):F.background(F.titled(p,f'Bed {i}'),F.picture(colour='#ddccbb'))
        out,report=F.rebrand(p)
        self.assertEqual([pictures(x) for x in out.slides],[[[0,0,960,540]],[[0,0,960,540]],[],[]])
        slide=out.slides[0];self.assertEqual(F.leaves(slide)[0][0].tag,E.P+'pic')
        for words in ('Harbour','Boats'):self.assertEqual(F.runs(F.find(slide,words)[1])[0][2],'ffffff')
        self.assertEqual(removed(report),[(3,'picture','background picture'),(4,'picture','background picture')])

    def test_words_on_a_full_picture_keep_their_place(self):
        p=F.deck();s=p.slides.add_slide(F.layout(p,'Title Slide'));s.shapes.title.text='Harbour';s.placeholders[1].text='Winter'
        F.box(s.shapes.title,500,400,300,50);F.box(s.placeholders[1],500,460,300,30);F.background(s,F.picture())
        out,report=F.rebrand(p);self.assertEqual(report['compliance']['roles']['1'],'cover')
        self.assertEqual([[round(v) for v in F.find(out.slides[0],w)[2]] for w in ('Harbour','Winter')],[[500,400,300,50],[500,460,300,30]])

    def test_words_no_colour_can_read_on_a_background_are_refused(self):
        from PIL import Image
        import io
        stripes=Image.new('RGB',(1280,720),'white');stripes.paste('black',(0,0,1280,720))
        for x in range(0,1280,80):stripes.paste('white',(x,0,x+40,720))
        data=io.BytesIO();stripes.save(data,'PNG');data.seek(0)
        p=F.deck();F.background(F.titled(p,'A title right across the stripes of the awning'),data)
        with self.assertRaisesRegex(ValueError,'background picture on slide 1'):F.rebrand(p)


class Tables(unittest.TestCase):
    def test_a_status_colour_survives_in_its_cell(self):
        p=F.deck();s=F.titled(p,'Beds')
        F.table(s,[['Bed','State'],['Roses',''],['Beans','late'],['Herbs','']],(40,110,600,200),{(1,1):'5FAE1A',(2,1):'C01030',(3,1):'5FAE1A'})
        out,_=F.rebrand(p);table=next(x for x in out.slides[0].shapes if x.has_table).table
        self.assertEqual([row[1] for row in fills(table)][1:],['5FAE1A','C01030','5FAE1A'])
        self.assertEqual(len({row[0] for row in fills(table)[:2]}),2)
        self.assertEqual(F.runs(table.cell(2,1)._tc)[0][2],'ffffff')

    def test_status_colours_that_map_to_one_brand_colour_stay_apart(self):
        p=F.deck();s=F.titled(p,'Beds');F.table(s,[['Bed','State'],['Roses',''],['Beans','']],(40,110,600,200),{(1,1):'EA4335',(2,1):'C01030'})
        out,_=F.rebrand(p);table=next(x for x in out.slides[0].shapes if x.has_table).table
        self.assertEqual([row[1] for row in fills(table)][1:],['EA4335','C01030'])

    def test_a_table_without_a_header_gets_none(self):
        p=F.deck();s=F.titled(p,'Plot');F.table(s,[['Region','North'],['Owner','Ana'],['Size','40 m2']],(40,110,400,120),None,False);F.table(s,[['Remember to water']],(500,110,400,40),{(0,0):'E9ECEF'},False)
        out,_=F.rebrand(p);first,note=[x.table for x in out.slides[0].shapes if x.has_table]
        navy=F.PALETTE['navy'].lstrip('#').upper();self.assertNotIn(navy,[f.upper() for row in fills(first) for f in row]);self.assertEqual(fills(note),[['E9ECEF']])


class Numbers(unittest.TestCase):
    def test_numbers_of_a_list_are_not_page_numbers(self):
        p=F.deck();s=F.titled(p,'Agenda')
        for i in range(6):F.text(s,str(i+1),(44,100+i*68,40,40),28);F.text(s,f'Topic {i+1}',(100,100+i*68,600,40),20)
        out,report=F.rebrand(p);self.assertEqual([w for w in words_on(out.slides[0]) if w.isdigit()],list('123456'));self.assertEqual(removed(report),[])

    def test_a_number_that_follows_the_slides_is_replaced(self):
        p=F.deck()
        for i in range(3):F.text(F.titled(p,'Rows'),str(i+1),(900,505,40,20),9)
        s=F.titled(p,'One figure');F.text(s,'40',(900,505,40,20),9)
        out,report=F.rebrand(p);self.assertEqual([[w for w in words_on(x) if w.isdigit()] for x in out.slides],[[],[],[],['40']])
        self.assertEqual(removed(report),[(n,'page number',str(n)) for n in (1,2,3)])


class Footers(unittest.TestCase):
    def test_only_the_line_that_repeats_goes(self):
        p=F.deck()
        for i in range(3):F.placeholder(F.text(F.titled(p,'Rows'),'© Old Co. Confidential',(300,505,400,20),9),'ftr',11)
        s=F.titled(p,'Market');F.placeholder(F.text(s,'Source: © Seed Review 2026, p. 12',(300,505,400,20),9),'ftr',11);F.placeholder(F.text(s,'Draft of 14 May',(40,505,200,20),9),'dt',10)
        out,report=F.rebrand(p)
        self.assertEqual([words_on(x) for x in out.slides][0],['Rows'])
        self.assertLessEqual({'Source: © Seed Review 2026, p. 12','Draft of 14 May'},set(words_on(out.slides[3])))
        self.assertEqual(removed(report),[(n,'footer','© Old Co. Confidential') for n in (1,2,3)])

    def test_a_timeline_at_the_bottom_stays(self):
        p=F.deck();s=F.titled(p,'Seasons');F.panel(s,(0,500,960,40),'10204A');F.text(s,'Spring',(60,508,100,24),12,'FFFFFF');F.text(s,'Autumn',(500,508,100,24),12,'FFFFFF')
        s=F.titled(p,'Arrow');F.panel(s,(0,500,960,40),'10204A',MSO_SHAPE.RIGHT_ARROW)
        s=F.titled(p,'Bar');F.panel(s,(0,500,960,40),'10204A')
        out,report=F.rebrand(p);bands=lambda x:[b for el,b in F.leaves(x) if b and b[2]>800 and b[3]<50 and not E.text_of(el) and el.tag==E.P+'sp']
        self.assertEqual([len(bands(x)) for x in out.slides],[1,1,0]);self.assertEqual([k for _,k,_ in removed(report)],['artwork'])

    def test_the_report_never_says_verified_over_removed_words(self):
        import json,tempfile,reporting
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            module=reporting.ASSET_VERSION;reporting.ASSET_VERSION={'sha256':'0'}
            try:
                reporting.save({'status':'branded','local_content_verified':True,'compliance':{'removed':[{'slide':n,'shape_id':'4','kind':'footer','text':'© Old Co.'} for n in (1,2)]}},folder)
                said=(Path(folder)/'report.md').read_text();self.assertNotIn('preservation: verified',said);self.assertIn('| 1, 2 | footer | © Old Co. |',said)
                reporting.save({'status':'branded','local_content_verified':True,'compliance':{'removed':[{'slide':1,'shape_id':'4','kind':'artwork','text':'Bar'}]}},folder)
                self.assertIn('Local business content preservation: verified',(Path(folder)/'report.md').read_text())
            finally:reporting.ASSET_VERSION=module


class Titles(unittest.TestCase):
    def unmoved(self,p,words):
        out,report=F.rebrand(p);self.assertIn('title',[e['rule'] for e in report['compliance']['exceptions']])
        self.assertNotIn('1',report['compliance']['titles']);return [[round(v) for v in F.find(out.slides[0],w)[2]] for w in words]

    def test_a_source_note_is_not_a_title(self):
        p=F.deck();s=F.blank(p);F.table(s,[['a','b'],['c','d']],(40,90,880,300));F.text(s,'Source: garden survey, n=412',(40,470,500,16),10)
        self.assertEqual(self.unmoved(p,['Source']),[[40,470,500,16]])

    def test_column_heads_are_not_titles(self):
        p=F.deck();s=F.blank(p)
        for i,w in enumerate(('Dig','Sow','Reap')):F.text(s,w,(50+i*300,40,200,30),20,bold=True)
        self.assertEqual(self.unmoved(p,['Dig','Sow','Reap']),[[50+i*300,40,200,30] for i in range(3)])

    def test_a_figure_under_the_title_is_not_the_title(self):
        p=F.deck();s=F.blank(p);F.text(s,'Harvest this year',(40,24,800,36),24);F.text(s,'4x larger',(40,84,280,70),48);F.text(s,'12 beds',(340,84,280,70),48)
        self.assertEqual(self.unmoved(p,['4x larger','12 beds']),[[40,84,280,70],[340,84,280,70]])


class Fit(unittest.TestCase):
    def columns(self,p):
        s=F.titled(p,'Three phases')
        for i,w in enumerate(('Dig','Sow','Reap')):
            x=20+i*310;F.panel(s,(x,76,300,28),'10204A');F.text(s,w,(x,74,300,32),16,'FFFFFF',True);F.panel(s,(x,108,300,395),'E9ECEF')
        return s

    def test_heads_stay_with_their_columns(self):
        p=F.deck();self.columns(p);out,_=F.rebrand(p);slide=out.slides[0]
        bands=[b for el,b in F.leaves(slide) if b and round(b[3])==27 and not E.text_of(el)]
        self.assertEqual([round(F.find(slide,w)[2][0]-b[0]) for w,b in zip(('Dig','Sow','Reap'),bands)],[0,0,0])

    def test_a_fit_that_hides_words_is_undone_on_that_slide_only(self):
        p=F.deck();self.columns(p);F.titled(p,'Second');real=C.covered_words;calls=[]
        def covered(tree,scheme):
            calls.append(1);return real(tree,scheme)|({'99'} if any(E.shape_name(e)=='Brand content fit' for e in tree) else set())
        C.covered_words=covered
        try:
            install=C.hidden_text;C.hidden_text=lambda prs:[set() for _ in prs.slides]
            try:out,report=F.rebrand(p)
            finally:C.hidden_text=install
        finally:C.covered_words=real
        self.assertEqual(round(F.find(out.slides[0],'Dig')[2][0]),20);self.assertEqual(len(out.slides),2)
        self.assertIn('content not fitted to the margins',[r['change'] for r in report['compliance']['layout_repairs']])


class TwoLines(unittest.TestCase):
    LINE='The beds along the south wall carry twice as much fruit as those in the shade, so we plant there first and move the rest next year'
    def test_the_subtitle_stays_clear_of_a_two_line_title(self):
        p=F.deck();s=F.titled(p,self.LINE);F.box(s.shapes.title,40,24,880,70);F.placeholder(F.text(s,'Figures from three summers',(40,92,880,20),16),'subTitle',1);F.panel(s,(40,112,880,340),'E9ECEF')
        out,_=F.rebrand(p);slide=out.slides[0];title=F.find(slide,'The beds');sub=F.find(slide,'Figures')[2]
        size=F.runs(title[1])[0][1];self.assertGreater(C.text_width(self.LINE,size),title[2][2])
        self.assertGreaterEqual(sub[1],title[2][1]+2*size*1.2);self.assertLessEqual(sub[1]+sub[3],112)

    def test_full_width_characters_are_one_em_wide(self):
        self.assertAlmostEqual(C.text_width('園'*10,30),300,delta=1)


class Canvas(unittest.TestCase):
    def test_a_four_by_three_slide_is_scaled_evenly_and_centred(self):
        from pptx import Presentation
        p=Presentation();p.slide_width,p.slide_height=Pt(720),Pt(540);s=F.titled(p,'Four by three');F.box(s.shapes.title,36,24,648,50)
        s.shapes.add_picture(F.picture(400,400),Pt(60),Pt(120),Pt(200),Pt(200));F.panel(s,(300,120,200,200),'0A5C9A',MSO_SHAPE.OVAL,'Circle')
        out,_=F.rebrand(p);slide=out.slides[0]
        self.assertEqual([round(v) for v in pictures(slide)[0]],[180,120,200,200]);self.assertEqual([round(v) for v in F.find(slide,'Circle')[2]],[420,120,200,200])


class Ends(unittest.TestCase):
    def test_a_presenter_line_keeps_a_cover_a_cover_and_an_address_a_closing(self):
        p=F.deck();s=p.slides.add_slide(F.layout(p,'Title Slide'));s.shapes.title.text='Garden plan';s.placeholders[1].text='What we grow';F.text(s,'Ana Lopez, May 2026',(80,400,400,24),14)
        F.titled(p,'Middle');s=p.slides.add_slide(F.layout(p,'Title Slide'));s.shapes.title.text='Thank you';s.placeholders[1].text='ana@example.com'
        out,report=F.rebrand(p);self.assertEqual(report['compliance']['roles'],{'1':'cover','2':'content','3':'closing'})
        _,_,line=F.find(out.slides[0],'Ana');_,_,sub=F.find(out.slides[0],'What we');self.assertEqual(round(line[0]),round(sub[0]));self.assertGreaterEqual(line[1],sub[1]+sub[3])
        _,_,mail=F.find(out.slides[2],'ana@');_,_,head=F.find(out.slides[2],'Thank');self.assertGreaterEqual(mail[1],head[1]+head[3])


class Guard(unittest.TestCase):
    def test_text_hidden_by_formatting_is_refused(self):
        p=F.deck();s=F.titled(p,'Layers');F.panel(s,(60,130,300,60),'10204A');F.text(s,'On top',(80,140,200,30),14,'FFFFFF')
        fit=C.fit_content
        def bury(prs,*args,**kwargs):
            fit(prs,*args,**kwargs);tree=prs.slides[0].shapes._spTree;tree.insert(2,F.find(prs.slides[0],'On top')[1])
        C.fit_content=bury
        try:
            with self.assertRaisesRegex(ValueError,'hidden behind'):F.rebrand(p)
        finally:C.fit_content=fit


if __name__=='__main__':unittest.main()
