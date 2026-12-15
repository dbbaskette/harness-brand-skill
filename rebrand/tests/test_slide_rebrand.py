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
        words='The vegetable garden behind the old school has grown by quite a bit'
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
