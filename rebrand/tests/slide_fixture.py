"""A made-up brand and small decks for the slide rebranding tests.

The real brands are private downloads, so nothing here reads or resembles one: `brand_config` is
replaced by an invented profile whose template is python-pptx's default, resized."""
import copy,io,json,sys,tempfile,types
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Pt
SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path[:0]=[str(SCRIPTS),str(SCRIPTS/'vendor')]

W,H=960,540
PALETTE={'white':'#ffffff','black':'#000000','navy':'#10204a','blue':'#0a5c9a','sky':'#1c9fd8','leaf':'#5fae1a',
         'forest':'#0b6b3a','red':'#c01030','gray':'#555a60','mist':'#e9ecef'}
TEXT={k:PALETTE[k] for k in ('black','navy','blue','forest','red','gray')}
NUMBER_BOX=(20,510,20,10)
WORK=tempfile.TemporaryDirectory(prefix='synthetic-brand-')


def box(shape,left,top,width,height):
    shape.left,shape.top,shape.width,shape.height=(Pt(v) for v in (left,top,width,height))
    return shape


def points(shape):return [round(v/12700) for v in (shape.left,shape.top,shape.width,shape.height)]


def _template(path):
    p=Presentation();p.slide_width,p.slide_height=Pt(W),Pt(H)
    master=p.slide_masters[0]
    for shape in list(master.placeholders):
        if shape.placeholder_format.type.name in ('DATE','FOOTER','SLIDE_NUMBER'):shape._element.getparent().remove(shape._element)
    for layout in master.slide_layouts:
        for shape in list(layout.placeholders):
            kind=shape.placeholder_format.type.name
            if kind in ('DATE','FOOTER','SLIDE_NUMBER'):shape._element.getparent().remove(shape._element)
            elif kind=='TITLE':box(shape,40,30,880,36)
            elif kind=='CENTER_TITLE':box(shape,40,150,600,220)
    titles=next(l for l in master.slide_layouts if l.name=='Title Slide')
    titles.name='Cover'
    closing=next(l for l in master.slide_layouts if l.name=='Section Header');closing.name='Closing'
    # The template's own page number, as a text box on the master.
    number=copy.deepcopy(_textbox_xml(p,NUMBER_BOX))
    master.shapes._spTree.append(number)
    p.save(path)


def _textbox_xml(p,where):
    slide=p.slides.add_slide(p.slide_layouts[6]);shape=box(slide.shapes.add_textbox(0,0,0,0),*where)
    para=shape.text_frame.paragraphs[0]._p;a='{http://schemas.openxmlformats.org/drawingml/2006/main}'
    field=etree.SubElement(para,a+'fld',id='{00000000-0000-4000-8000-000000000001}',type='slidenum')
    etree.SubElement(field,a+'rPr',lang='en-US',sz='800');etree.SubElement(field,a+'t').text='‹#›'
    element=shape._element;entry=p.slides._sldIdLst[0];p.part.drop_rel(entry.rId);p.slides._sldIdLst.remove(entry)
    element.find('.//{*}cNvPr').set('id','90')
    return element


def install():
    """Put the invented brand in place of the private one and return its profile folder."""
    folder=Path(WORK.name)
    if 'brand_config' in sys.modules and getattr(sys.modules['brand_config'],'SYNTHETIC',False):return folder
    _template(folder/'template.pptx')
    roles={'surface':'#ffffff','ink':'#000000','title':PALETTE['blue'],'bullet':PALETTE['red'],'on_dark':'#ffffff','panel':'#e9ecef'}
    table={'header_fill':PALETTE['navy'],'header_text':'#ffffff','band1':'#e9ecef','band2':'#ffffff','text':'#000000'}
    ground={'background':{'solid':'#ffffff'},'elements':[{'name':'slide-number','type':'slide_number','box':[12,680,40,16],'size':8,'color':'#000000'}]}
    theme={'dk1':'000000','lt1':'FFFFFF','dk2':'10204A','lt2':'E9ECEF','accent1':'0A5C9A','accent2':'1C9FD8','accent3':'5FAE1A',
           'accent4':'C01030','accent5':'0B6B3A','accent6':'555A60','hlink':'1C9FD8','folHlink':'555A60'}
    profile={'name':'Example','canvas':[1280,720],'variants':{'light':{'dark':False,'font':'Arial','theme':theme,'palette':PALETTE,
             'text_colors':TEXT,'roles':roles,'square_corners':True,'table':table,'slides':{k:ground for k in ('content','cover','section','closing')}}}}
    (folder/'brand.json').write_text(json.dumps(profile))
    rules={'master_index':0,'layouts':{'cover':'Cover','section':'Cover','content':'Title Only','closing':'Closing'},
           'display_size':50,'title_size':30,'subtitle_size':22,'body_size':22,'header_size':22,'detail_size':10,'content_bottom':498,'margin':40,
           'title_boxes':{'cover':[80,170,700,120],'section':[40,180,600,60],'content':[40,30,880,36],'closing':[40,150,600,220]},
           'subtitle_boxes':{'cover':[80,310,700,40],'content':[40,72,880,28]},
           'title_colors':{'cover':'#000000','section':'#000000','content':PALETTE['blue'],'closing':'#000000'},
           'section_text_box':[40,300,600,24],'section_text_color':'#000000','table_total':'#555a60','chapter_metadata':False,
           'dark_backdrop':'#10204a','light_backdrop':'#e9ecef','exact_template':True}
    module=types.ModuleType('brand_config');module.SYNTHETIC=True
    module.BRAND={'id':'example','name':'Example','font':'Arial','palette':PALETTE,'roles':roles,'table':table}
    module.PROFILE=folder;module.RULES=rules;module.ASSET_VERSION={};module.ROOT=folder;module.REVIEW_GUIDE=folder/'guide.md'
    module.ICON_LIBRARY=folder/'none.zip'
    sys.modules['brand_config']=module
    return folder


def deck():
    p=Presentation();p.slide_width,p.slide_height=Pt(W),Pt(H)
    return p


def layout(p,name):return next(l for l in p.slide_layouts if l.name==name)


def text(slide,words,where,size=14,colour=None,bold=None,font=None):
    shape=box(slide.shapes.add_textbox(0,0,0,0),*where);run=shape.text_frame.paragraphs[0].add_run()
    shape.text_frame.word_wrap=True;run.text=words;run.font.size=Pt(size)
    if colour:run.font.color.rgb=RGBColor.from_string(colour)
    if bold is not None:run.font.bold=bold
    if font:run.font.name=font
    return shape


def panel(slide,where,fill,kind=MSO_SHAPE.RECTANGLE,words=None,colour='FFFFFF',size=14):
    shape=box(slide.shapes.add_shape(kind,0,0,0,0),*where);shape.fill.solid();shape.fill.fore_color.rgb=RGBColor.from_string(fill);shape.line.fill.background()
    if words:
        run=shape.text_frame.paragraphs[0].add_run();run.text=words;run.font.size=Pt(size);run.font.color.rgb=RGBColor.from_string(colour)
    return shape


def titled(p,title,subtitle=None,size=28):
    """A content slide with real title and subtitle placeholders a little off the brand's positions."""
    slide=p.slides.add_slide(layout(p,'Title Only'));box(slide.shapes.title,46,33,866,30)
    run=slide.shapes.title.text_frame.paragraphs[0].add_run();run.text=title;run.font.size=Pt(size)
    for shape in list(slide.placeholders):
        if shape.placeholder_format.idx!=0:shape._element.getparent().remove(shape._element)
    if subtitle:
        shape=text(slide,subtitle,(47,64,863,20),20);nv=shape._element.find('.//{*}nvPr')
        etree.SubElement(nv,'{http://schemas.openxmlformats.org/presentationml/2006/main}ph',type='subTitle',idx='1')
    return slide


def picture(width=1280,height=720,colour='#3366cc',circle='white'):
    """A PNG with a circle in the middle, as a file object."""
    from PIL import Image,ImageDraw
    image=Image.new('RGB',(width,height),colour)
    if circle:ImageDraw.Draw(image).ellipse((width//4,height//4,3*width//4,3*height//4),fill=circle)
    data=io.BytesIO();image.save(data,'PNG');data.seek(0);return data


def background(slide,file):
    """Set a picture as the slide's own background."""
    a,r='http://schemas.openxmlformats.org/drawingml/2006/main','http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    _,ident=slide.part.get_or_add_image_part(file)
    slide._element.find('{*}cSld').insert(0,etree.fromstring(f'<p:bg xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="{a}" xmlns:r="{r}"><p:bgPr><a:blipFill><a:blip r:embed="{ident}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'))


def placeholder(shape,kind,idx):
    """Turn a text box into a placeholder of this kind (a footer, a date, a subtitle)."""
    etree.SubElement(shape._element.find('.//{*}nvPr'),'{http://schemas.openxmlformats.org/presentationml/2006/main}ph',type=kind,idx=str(idx))
    return shape


def blank(p):
    """A slide with nothing on it and nothing tagged as its title."""
    slide=p.slides.add_slide(layout(p,'Blank'))
    for shape in list(slide.placeholders):shape._element.getparent().remove(shape._element)
    return slide


def table(slide,rows,where,fills=None,header=True):
    grid=slide.shapes.add_table(len(rows),len(rows[0]),*(Pt(v) for v in where)).table;grid.first_row=header
    for r,row in enumerate(rows):
        for c,words in enumerate(row):
            grid.cell(r,c).text=words
            if (r,c) in (fills or {}):grid.cell(r,c).fill.solid();grid.cell(r,c).fill.fore_color.rgb=RGBColor.from_string(fills[r,c])
    return grid


def rebrand(p,upload=False):
    """Run the formatter. With `upload`, also the repairs made for Google's import."""
    install()
    import brand_slides,round_trip
    source,target=Path(WORK.name)/'in.pptx',Path(WORK.name)/'out.pptx';p.save(source)
    report=brand_slides.apply(source,target);data=target.read_bytes()
    if upload:data,report['upload']=round_trip.prepare(data)
    return Presentation(io.BytesIO(data)),report


def leaves(slide):
    """(element, box in points) bottom to top, groups resolved."""
    import identity_engine as E
    return [(el,[v/12700 for v in b] if b else None) for el,b in E.flat_shapes(slide.shapes._spTree)]


def find(slide,words):
    """(position in the stack, element, box) of the shape holding these words."""
    import identity_engine as E
    return next((i,el,b) for i,(el,b) in enumerate(leaves(slide)) if words in E.text_of(el))


def runs(el):
    """[(text, size, colour, font)] as written in the file."""
    out=[]
    for r in el.iter('{*}r'):
        props=r.find('{*}rPr');fill=props.find('{*}solidFill');face=props.find('{*}latin')
        out.append((r.findtext('{*}t'),int(props.get('sz','0'))/100,fill[0].get('val').lower() if fill is not None else None,face.get('typeface') if face is not None else None))
    return out
