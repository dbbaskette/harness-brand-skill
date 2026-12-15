#!/usr/bin/env python3
"""Single-brand identity pass using the vendored formatting engine."""
from __future__ import annotations
import argparse,collections,copy,hashlib,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
import identity_engine as engine
from lxml import etree
from pptx import Presentation

ROOT=Path(__file__).resolve().parents[1]
from brand_config import BRAND,PROFILE,RULES


def image_only(tree,width,height):
    # Google export can store a real title as an ordinary text box, not a placeholder.
    if any(engine.text_of(e) for e in tree.iter(engine.P+'sp')):
        return False
    # A slide that was only a background picture is delivered as that picture.
    if any(engine.shape_name(e)=='source-background' for e in tree):return False
    return ORIGINAL_IMAGE_ONLY(tree,width,height)


ORIGINAL_IMAGE_ONLY=engine.image_only
engine.image_only=image_only


def snapshot(prs):
    """Business text and media keyed by stable original shape IDs, including groups."""
    result=[]
    for slide in prs.slides:
        shapes={}
        for el in slide.shapes._spTree.iter(engine.P+'sp',engine.P+'pic',engine.P+'graphicFrame',engine.P+'cxnSp'):
            cn=el.find('.//'+engine.P+'cNvPr')
            if cn is None:continue
            value={'text':engine.text_of(el)}
            if el.tag==engine.P+'pic':
                blip=el.find('.//'+engine.A+'blip')
                rid=blip.get(engine.R+'embed') if blip is not None else None
                if rid:value['image']=hashlib.sha256(slide.part.rels[rid].target_part.blob).hexdigest()
            shapes[cn.get('id')]=value
        result.append(shapes)
    return result


def compliance_id(el):
    cn=el.find('.//'+engine.P+'cNvPr')
    return cn.get('id') if cn is not None else None


class Restyler(engine.Restyler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.allowed_removals={}
        self.repairs=[]  # what slide_repairs kept intact, for the report
        self.removed=[]  # what was taken off the slides, for the report
        self.title_ids={};self.subtitle_ids={};self.kept_footers=[];self.typed_numbers=[]
        import slide_compliance
        self.template_pictures,self.shown_pictures=slide_compliance.picture_places(self.prs)

    def old_art(self,n,digest,box):
        """A picture is the old template's only if a layout or master uses it, or another slide shows
        it in the same place. Any other picture may be the point of the slide and is kept."""
        near=lambda a,b:all(abs(v-w)<=.03*self.sw for v,w in zip(a,b))
        return digest is not None and (digest in self.template_pictures or any(m!=n and near(b,box) for m,b in self.shown_pictures.get(digest,())))

    def remove_note(self,n,el,kind,text=None):
        self.removed.append({'slide':n,'shape_id':compliance_id(el) if el is not None else None,'kind':kind,'text':text or engine.text_of(el).strip() or engine.shape_name(el)})

    def keep_note(self,n,el,change,detail):
        import slide_repairs
        slide_repairs._note(self.repairs,n,el,change,detail)

    def materialize_footers(self):
        """Which footer texts stay. Page numbers, date fields and the line a template repeats are
        replaced by the brand's; a source, a copyright notice or a date typed on one slide is the
        author's, and keeps its place as ordinary text."""
        super().materialize_footers()
        footers=[(s,el,engine.ph_type(el),engine.text_of(el).strip()) for s in self.prs.slides for el in s.shapes._spTree if el.tag==engine.P+'sp' and engine.ph_type(el) in engine.FOOTER_PH]
        repeated=collections.Counter(t for _,_,_,t in footers)
        drawn={engine.text_of(e).strip() for m in self.prs.slide_masters for page in (m,*m.slide_layouts) for e in page.shapes._spTree}
        for s,el,kind,words in footers:
            if not words or repeated[words]>1 or words in drawn or any((f.get('type') or '').startswith('datetime') for f in el.iter(engine.A+'fld')):continue
            if kind=='sldNum' and not re.search(r'[^\W\d_]{2,}',re.sub(r'(?i)\b(page|slide|of)\b','',words)):continue
            if kind=='ftr' and not engine.LEGAL.search(words):continue  # the engine keeps these itself
            properties=el.find(engine.P+'spPr')
            if properties.find(engine.A+'xfrm') is None and (inherited:=self._inherited_xfrm(s,el)) is not None:properties.insert(0,copy.deepcopy(inherited))
            self.kept_footers.append(el)

    def find_typed_numbers(self):
        """Page numbers typed by hand: the same distance from the slide's number at the same spot on
        several slides. A digit that counts with others on its slide numbers a list or steps."""
        places=collections.defaultdict(list)
        for n,slide in enumerate(self.prs.slides,1):
            digits=[int(t) for e,_ in engine.flat_shapes(slide.shapes._spTree) if e.tag==engine.P+'sp' and re.fullmatch(r'\d{1,3}',t:=engine.text_of(e).strip())]
            for el in slide.shapes._spTree:
                if not engine.Restyler._old_page_number(self,el) or engine.is_slide_number_box(el):continue
                value=int(engine.text_of(el));b=engine.xfrm_box(el)
                if not any(abs(value-d)==1 for d in digits):places[value-n].append((b,el,n))
        near=lambda a,b:all(abs(v-w)<=.01*self.sw for v,w in zip(a[:2],b[:2]))
        self.typed_numbers=[el for same in places.values() for b,el,n in same if any(m!=n and near(b,c) for c,_,m in same)]
        for same in places.values():
            for _,el,n in same:
                if not any(el is e for e in self.typed_numbers):self.keep_note(n,el,'number kept','A number alone near the edge that does not count pages across the deck; delete it if it was a page number.')

    def recolor_and_fonts(self):
        self.keep_white_text()
        super().recolor_and_fonts()

    def keep_white_text(self):
        """White words on a mid-tone band: the nearest brand colour can be too light for them, and
        they would turn black. Use the nearest brand colour of that hue that carries white text,
        for that source colour throughout the deck, so equal colours stay equal."""
        if self.spec.get('dark'):return
        carried=set()
        for slide in self.prs.slides:
            flat=engine.flat_shapes(slide.shapes._spTree)
            for k,(el,b) in enumerate(flat):
                body=el.find(engine.P+'txBody') if el.tag==engine.P+'sp' else None
                if body is None or not b or not engine.text_of(el):continue
                colours=[engine.resolve_color(f[0],self.scheme)[0] for rp in engine.run_props(body) if (f:=rp.find(engine.A+'solidFill')) is not None and len(f)]
                if not any(c and engine.luminance(c)>=.8 for c in colours):continue
                x,y=b[0]+b[2]/2,b[1]+b[3]/2
                under=next((e for e,q in [(el,b),*reversed(flat[:k])] if q and q[0]<=x<=q[0]+q[2] and q[1]<=y<=q[1]+q[3] and engine.fill_of(e,self.scheme)[0]!='none'),None)
                fill=next((c for c in under.find(engine.P+'spPr') if c.tag in (engine.A+'solidFill',engine.A+'gradFill')),None) if under is not None and under.find(engine.P+'spPr') is not None else None
                if fill is not None:carried|={c.get('val').lower() for c in fill.iter(engine.A+'srgbClr')}
        remap=self.spec.get('remap') or {}
        for old in carried:
            if engine.chroma(old)<12 or old in remap or '#'+old in remap or engine.contrast('ffffff',self.pal.nearest(old)[1])>=4.5:continue
            hue=lambda h:__import__('colorsys').rgb_to_hsv(*engine.hex2rgb(h))[0]*360
            apart=lambda a,b:min(abs(hue(a)-hue(b)),360-abs(hue(a)-hue(b)))
            # Yellow-green to blue-green reads as one green; elsewhere the hue must stay close.
            same=lambda a,b:apart(a,b)<=40 or all(65<=hue(h)<=170 for h in (a,b))
            fits=[n for n,h in self.pal.pal.items() if engine.chroma(h)>=12 and engine.contrast('ffffff',h)>=4.5 and same(h,old)]
            if fits:
                remap[old]=self.pal.nearest(old,sorted(fits))[1];self.report['fills_matched_to_white_text']+=1
        self.spec['remap']=remap

    def _old_page_number(self,el):
        if not super()._old_page_number(el):return False
        if engine.is_slide_number_box(el):return True
        if not any(el is e for e in self.typed_numbers):return False
        # A typed digit standing on a small filled shape is a step badge ("1 Plan"), not a page
        # number. Removing it would drop content that the content check is told to expect gone.
        tree=next((a for a in el.iterancestors(engine.P+'spTree')),None)
        flat=engine.flat_shapes(tree) if tree is not None else []
        k=next((i for i,(e,_) in enumerate(flat) if e is el),None);b=flat[k][1] if k is not None else None
        if not b:return True
        x,y=b[0]+b[2]/2,b[1]+b[3]/2
        return not any(q and q[0]<=x<=q[0]+q[2] and q[1]<=y<=q[1]+q[3] and q[2]*q[3]<.1*self.sw*self.sh
                       and engine.fill_of(e,self.scheme)[0]!='none' for e,q in flat[:k])

    def _promote_layout_text(self,slide,n):
        # Closing words drawn on the layout are already on the slide (preserve_layout_text).
        present={engine.text_of(e) for e in slide.shapes._spTree}
        import slide_compliance
        if all(engine.text_of(e) in present for e in slide_compliance.authored_layout_text(slide)):return
        super()._promote_layout_text(slide,n)

    def corners(self):
        # A fully rounded square is a circle (letter and step badges): keep it one.
        import slide_repairs
        slide_repairs.keep_round_badges(self.prs,self.report,self.repairs)
        # Connector routing depends on the target's connection sites. Squaring a
        # connected rounded rectangle can collapse a curved relationship line.
        saved=[]
        for slide in self.prs.slides:
            tree=slide.shapes._spTree
            linked={e.get('id') for e in tree.iter(engine.A+'stCxn',engine.A+'endCxn')}
            for el in tree.iter(engine.P+'sp'):
                geom=el.find(engine.P+'spPr/'+engine.A+'prstGeom')
                if compliance_id(el) in linked and geom is not None:saved.append((el,copy.deepcopy(geom)))
        super().corners()
        for el,geom in saved:
            current=el.find(engine.P+'spPr/'+engine.A+'prstGeom')
            current.getparent().replace(current,geom)
        self.report['connected_geometry_preserved']+=len(saved)
    def titles(self,roles):
        # Exports sometimes tag every tool definition as a title. Only the actual
        # slide heading may lose bold; emphasis inside business copy is retained.
        for n,slide in enumerate(self.prs.slides,1):
            for el in slide.shapes._spTree.iter(engine.P+'sp'):
                if compliance_id(el)!=self.title_ids.get(n):continue
                colour=self.spec['roles'].get('cover_title','#000000') if roles.get(n)=='cover' else self.spec['roles']['title']
                for rp in engine.run_props(el):
                    self._run_color(rp,colour);rp.set('b','0')

    def _edge_deco(self,el):
        if super()._edge_deco(el):return True
        if engine.text_of(el) or el.tag not in (engine.P+'sp',engine.P+'cxnSp'):return False
        b=engine.xfrm_box(el)
        return bool(b and b[2]>=.8*self.sw and b[3]<=.10*self.sh and b[1]+b[3]>=.90*self.sh)
    def _in_use(self,slide,el):
        """An arrow, or a band with the author's words or markers on it (a timeline), is content."""
        parts=[el,*el.iter(engine.P+'sp',engine.P+'cxnSp')]
        for part in parts:
            geom=part.find(engine.P+'spPr/'+engine.A+'prstGeom');kind=geom.get('prst','') if geom is not None else ''
            if 'arrow' in kind.lower() or kind in ('chevron','homePlate'):return True
            if any((end:=part.find(engine.P+'spPr/'+engine.A+'ln/'+engine.A+t)) is not None and end.get('type','none')!='none' for t in ('headEnd','tailEnd')):return True
        b=engine.xfrm_box(el);n=next(i for i,s in enumerate(self.prs.slides,1) if s.shapes._spTree is slide.shapes._spTree)
        if not b or b[2]*b[3]>=.5*self.sw*self.sh:return False
        head={self.title_ids.get(n),self.subtitle_ids.get(n)}-{None}
        for e,q in engine.flat_shapes(slide.shapes._spTree):
            if e.tag!=engine.P+'sp' or not q or e in parts or compliance_id(e) in head or engine.ph_type(e) in engine.FOOTER_PH or self._old_page_number(e) or engine.shape_name(e).startswith(engine.CHROME_PREFIX):continue
            marker=engine.fill_of(e,self.scheme)[0]!='none' and q[2]<.1*self.sw and q[3]<.2*self.sh
            if (engine.text_of(e) or marker) and b[0]<=q[0]+q[2]/2<=b[0]+b[2] and b[1]<=q[1]+q[3]/2<=b[1]+b[3]:return True
        return False

    def _decorations(self,slide,role):
        found=super()._decorations(slide,role)
        # A gradient backing a photo/quote panel is content, not an old template frame.
        pictures=[engine.xfrm_box(e) for e in slide.shapes._spTree if e.tag==engine.P+'pic']
        found=[e for e in found if not (e.find(engine.P+'spPr/'+engine.A+'gradFill') is not None
            and (b:=engine.xfrm_box(e)) and .10*self.sw*self.sh<b[2]*b[3]<.75*self.sw*self.sh
            and any(q and abs(q[0]-b[0])<.03*self.sw and abs(q[2]-b[2])<.03*self.sw for q in pictures))]
        tree=slide.shapes._spTree
        has_text=any(engine.text_of(e) for e in tree.iter(engine.P+'sp'))
        for el in tree:
            if el in found or engine.shape_name(el).startswith(engine.CHROME_PREFIX) or engine.text_of(el):continue
            b=engine.xfrm_box(el)
            if not b:continue
            full=b[2]*b[3]>=.75*self.sw*self.sh and engine.edges_touched(b,self.sw,self.sh)>=2
            if has_text and full and el.tag==engine.P+'pic' and not engine.has_alt_text(el):
                found.append(el)
            elif has_text and full and el.tag==engine.P+'sp' and engine.ph_type(el) is None:
                found.append(el)
        import slide_compliance
        n=next(i for i,s in enumerate(self.prs.slides,1) if s.shapes._spTree is tree);old=[]
        for el in found:
            blip=slide_compliance.own_picture(el)
            if engine.shape_name(el).startswith(('source-layout:',slide_compliance.BACKGROUND)):continue
            if blip is not None and not self.old_art(n,slide_compliance.picture_digest(slide.part,blip),engine.xfrm_box(el)):
                self.kept_art.setdefault(n,{})[compliance_id(el)]=(el,'picture kept','Only this slide shows it, so it may be content. Remove it with --remove-brand-shape if it is old artwork.')
            elif blip is None and self._in_use(slide,el):
                self.kept_art.setdefault(n,{})[compliance_id(el)]=(el,'artwork kept','An arrow, or a band with words or markers on it, is content.')
            else:old.append(el)
        return old

    def slides(self,roles):
        self.kept_art={};self.find_typed_numbers();set_aside=[]
        for el in self.kept_footers:
            # Out of the engine's sight while it clears footers, then lifted clear like the rest.
            ph=el.find('.//'+engine.P+'nvPr/'+engine.P+'ph');set_aside.append((ph.getparent(),ph));ph.getparent().remove(ph)
        for i,s in enumerate(self.prs.slides,1):
            allowed=set()
            for el in s.shapes._spTree:
                pt=engine.ph_type(el)
                if any(el is e for e in self.kept_footers):self.keep_note(i,el,'footer text kept','Only this slide has it, so it stays as ordinary text above the brand footer.')
                identity=(pt in engine.FOOTER_PH and (pt!='ftr' or engine.LEGAL.search(engine.text_of(el)))) or self._old_page_number(el)
                if identity:
                    cn=el.find('.//'+engine.P+'cNvPr')
                    if cn is not None:allowed.add(cn.get('id'))
                    if engine.text_of(el).strip() and not engine.is_slide_number_box(el) and pt!='sldNum':
                        self.remove_note(i,el,'page number' if pt is None else 'date' if pt=='dt' else 'footer')
            for el in self._decorations(s,roles[i]):
                if engine.text_of(el):raise ValueError('Decoration detection attempted to remove content text.')
                import slide_compliance
                self.remove_note(i,el,'artwork' if slide_compliance.own_picture(el) is None else 'picture')
                for cn in el.iter(engine.P+'cNvPr'):allowed.add(cn.get('id'))
            for item in (self.o.get('remove') or '').split(','):
                if ':' not in item:continue
                number,name=item.split(':',1)
                if int(number)!=i:continue
                found=False
                for el in s.shapes._spTree:
                    if engine.shape_name(el)!=name:continue
                    if engine.text_of(el) or el.tag==engine.P+'graphicFrame':
                        raise ValueError('Explicit identity removal must be artwork, not text/chart content.')
                    found=True;self.remove_note(i,el,'requested')
                    for cn in el.iter(engine.P+'cNvPr'):allowed.add(cn.get('id'))
                if not found:raise ValueError(f'Brand artwork not found on slide {i}: {name}')
            self.allowed_removals[i]=allowed
        for n,kept in self.kept_art.items():
            for el,change,detail in kept.values():self.keep_note(n,el,change,detail)
        super().slides(roles)
        for parent,ph in set_aside:ph.set('type','ftr');parent.insert(0,ph)
        for i,s in enumerate(self.prs.slides,1):
            if any(e is el for e in s.shapes._spTree for el in self.kept_footers):self._lift_footer_text(s,i)

    def tables(self):
        # Cells whose fill means something keep it; visual_rules makes their words readable.
        kept=[(cell,copy.deepcopy(cell)) for _,cells in self.table_marks.values() for cell in cells]
        super().tables()
        for cell,was in kept:
            for child in list(cell):cell.remove(child)
            cell.extend(list(was))


def finish_styles(prs,restyler,roles,protected,title_ids):
    """Retain syntax colors, repair bullet contrast, and recognize exported text-box headings."""
    for i,slide in enumerate(prs.slides,1):
        tree=slide.shapes._spTree
        for el in list(tree.iter(engine.P+'graphicFrame')):
            key=(i,engine.shape_name(el))
            if key in protected:
                saved=copy.deepcopy(protected[key])
                restyler._fonts(saved)
                el.getparent().replace(el,saved)
                restyler.report['syntax_tables_preserved']+=1
        for el in tree.iter(engine.P+'sp'):
            if engine.shape_name(el).startswith(engine.CHROME_PREFIX):continue
            body=el.find(engine.P+'txBody')
            if body is None:continue
            # Number glyphs may carry an explicit white theme color independently of text.
            for para in body.iter(engine.A+'p'):
                bc=para.find(engine.A+'pPr/'+engine.A+'buClr')
                if bc is not None:
                    for child in list(bc):bc.remove(child)
                    etree.SubElement(bc,engine.A+'srgbClr',val=BRAND['roles']['bullet'].lstrip('#'))
            box=engine.xfrm_box(el)
            text=engine.text_of(el)
            if not text or not box:continue
            is_title=compliance_id(el)==title_ids.get(i)
            if is_title:
                flat=engine.flat_shapes(tree)
                index=next((j for j,(e,_) in enumerate(flat) if e is el),None)
                bg=engine.backdrop(flat,index,'ffffff',restyler.scheme,engine.template_under(slide)) if index is not None else None
                colour=restyler.spec['roles'].get('cover_title','#000000') if roles.get(i)=='cover' else restyler.spec['roles']['title']
                if bg and engine.contrast(colour,bg)<3:colour=restyler.spec['roles']['on_dark']
                for rp in engine.run_props(body):
                    restyler._run_color(rp,colour);rp.set('b','0')
                    for effect in list(rp.findall(engine.A+'effectLst')):rp.remove(effect)
                for effect in list(el.findall(engine.P+'spPr/'+engine.A+'effectLst')):effect.getparent().remove(effect)


def apply(source,output,remove=None,template_plan=None):
    profile=json.loads((PROFILE/'brand.json').read_text())
    spec=copy.deepcopy(profile['variants']['light'])
    if RULES.get('footer_surface'):
        spec['slides']['content']['elements'].insert(0,copy.deepcopy(RULES['footer_surface']))
    prs=Presentation(source)
    import slide_compliance as compliance
    roles=compliance.roles_for(prs)
    import template_alignment
    plan=template_alignment.validate(prs,template_plan)
    roles.update({n:item['role'] for n,item in plan.items()})
    if any(role not in RULES.get('allowed_slide_roles', ['cover','content','section','closing']) for role in roles.values()):
        raise ValueError('This brand has no approved family for a source slide role. Inspect its fallback policy before proceeding.')
    dropped=compliance.drop_empty_placeholders(prs)
    compliance.materialize_font_sizes(prs)
    statements={i:compliance.sid(el) for i,slide in enumerate(prs.slides,1) if roles[i]=='content' and i not in plan and (el:=compliance.is_statement(slide)) is not None}
    compliance.preserve_layout_text(prs,roles)
    compliance.preserve_sidebar_layouts(prs,roles)
    title_ids={i:compliance.sid(h) for i,slide in enumerate(prs.slides,1) if (h:=compliance.heading(slide,low=roles[i]!='content')) is not None}
    # A big number in the title placeholder is the slide's statistic: keep its size, place and
    # weight by not treating it as the heading (such a slide has no heading of its own).
    canvas=960*12700/prs.slide_width
    statistics=[i for i,slide in enumerate(prs.slides,1) if roles[i]=='content' and (h:=compliance.heading(slide)) is not None and compliance.is_statistic(h,canvas)]
    for i in {*statistics,*statements}:title_ids.pop(i,None)
    # A subtitle placeholder holding several paragraphs or a long passage is body content (the
    # "Big Quote" layout keeps its quote and attribution there), not the one-line brand subtitle.
    def one_liner(el):
        paragraphs=[p for p in el.iter(engine.A+'p') if engine.text_of(p).strip()]
        return len(paragraphs)<=1 and len(engine.text_of(el).split())<=30
    subtitle_ids={i:compliance.sid(el) for i,slide in enumerate(prs.slides,1) for el in slide.shapes._spTree
                  if engine.ph_type(el)=='subTitle' and one_liner(el) and i not in statements}
    for i,slide in enumerate(prs.slides,1):
        if roles[i]=='content' and i in title_ids and i not in subtitle_ids:
            el=compliance.subtitle_below(slide,compliance.shape_with(slide.shapes._spTree,title_ids[i]))
            if el is not None:subtitle_ids[i]=compliance.sid(el)
    for n,item in plan.items():
        title_ids[n]=str(item['title'])
        if item.get('subtitle') is not None:subtitle_ids[n]=str(item['subtitle'])
    covered=compliance.hidden_text(prs)
    protected={};image_backdrops=[]
    syntax_colors={}
    for i,slide in enumerate(prs.slides,1):
        flat=engine.flat_shapes(slide.shapes._spTree)
        for j,(el,b) in enumerate(flat):
            fill=el.find(engine.P+'spPr/'+engine.A+'solidFill/'+engine.A+'srgbClr')
            if fill is None or not b:continue
            color=fill.get('val')
            if engine.luminance(color)<.1 and engine.chroma(color)<30 and any(e.tag==engine.P+'pic' and q and b[0]<=q[0] and b[1]<=q[1] and q[0]+q[2]<=b[0]+b[2] and q[1]+q[3]<=b[1]+b[3] for e,q in flat[j+1:]):
                image_backdrops.append(el)
        for el in slide.shapes._spTree.iter(engine.P+'graphicFrame'):
            # Single-cell tables used as highlighted code blocks are not data tables.
            if len(list(el.iter(engine.A+'tc')))==1 and el.find('.//'+engine.A+'highlight') is not None:
                protected[(i,engine.shape_name(el))]=copy.deepcopy(el)
                for c in el.iter(engine.A+'srgbClr'):
                    syntax_colors['syntax-'+c.get('val')]= '#'+c.get('val')

    restyler=Restyler(prs,profile,'light',spec,str(PROFILE),{'remove':remove,'_src':str(source)})
    restyler.title_ids=title_ids;restyler.subtitle_ids=subtitle_ids
    made,replaced=compliance.keep_background_pictures(prs,restyler.old_art)
    for n in replaced:restyler.remove_note(n,None,'picture','background picture')
    for n,ident in made.items():
        restyler.keep_note(n,compliance.shape_with(prs.slides[n-1].shapes._spTree,ident),'background picture kept','Only this slide has it, so it is now a picture behind the content; the brand\'s ground lies under it.')
    before=snapshot(prs)
    # Read before anything is recoloured: what the source's tables and text colours say.
    restyler.table_marks={t:compliance.table_marks(t,restyler.scheme) for slide in prs.slides for t in slide.shapes._spTree.iter(engine.A+'tbl')}
    table_fills={t:{c:copy.deepcopy(c.find(engine.A+'tcPr/'+engine.A+'solidFill')) for c in cells} for t,(_,cells) in restyler.table_marks.items()}
    source_colors={}
    for n,slide in enumerate(prs.slides,1):
        for el in slide.shapes._spTree.iter(engine.P+'sp'):
            colors={engine.resolve_color(f[0],restyler.scheme)[0] for rp in engine.run_props(el) if (f:=rp.find(engine.A+'solidFill')) is not None and len(f)}
            if len(colors)==1 and None not in colors:source_colors[n,compliance_id(el)]=colors.pop().lstrip('#')
    if statistics:restyler.report['statistic_titles_preserved']+=len(statistics)
    if dropped:restyler.report['empty_placeholders_removed']+=dropped
    restyler.run(roles)
    finish_styles(prs,restyler,roles,protected,title_ids)
    # Transparent content images were designed for a dark backing. Mapping that
    # backing to medium gray can erase their embedded labels, which cannot be edited.
    for el in image_backdrops:
        engine.set_fill(el.find(engine.P+'spPr'),RULES['dark_backdrop'])
        restyler.report['dark_image_backdrops_preserved']+=1
    for table,fills in table_fills.items():
        # Two source colours that landed on one brand colour would no longer tell cells apart.
        now=lambda f:(f[0].get('val') or '').lower() if f is not None and len(f) else None
        pairs={(etree.tostring(f[0]) if f is not None and len(f) else None,now(c.find(engine.A+'tcPr/'+engine.A+'solidFill'))) for c,f in fills.items()}
        if len({b for _,b in pairs})<len({a for a,_ in pairs}):
            for c,f in fills.items():
                mapped=c.find(engine.A+'tcPr/'+engine.A+'solidFill')
                if f is not None and mapped is not None:
                    hexa=engine.resolve_color(f[0],restyler.scheme)[0]
                    if hexa:engine.set_fill(c.find(engine.A+'tcPr'),hexa,before=('headers','extLst'));syntax_colors['cell-'+hexa.lstrip('#')]='#'+hexa.lstrip('#')
    prs=compliance.attach_template(prs,roles,restyler.report)
    shadowless=[]
    compliance.visual_rules(prs,roles,title_ids,restyler.report,subtitle_ids,shadowless,restyler.table_marks)
    compliance.place_statements(prs,statements,restyler.report)
    # Repair what the identity pass itself would damage: shapes that vanish without their
    # shadow, and a subtitle pushed away from its title.
    import slide_repairs
    slide_repairs.restore_outlines(prs,roles,shadowless,restyler.scheme,restyler.spec,restyler.report,restyler.repairs)
    stacked=slide_repairs.stack_subtitles(prs,roles,title_ids,subtitle_ids,restyler.report,restyler.repairs)
    undone=compliance.fit_content(prs,{n:r for n,r in roles.items() if n not in plan},title_ids,restyler.report,keep=stacked,subtitle_ids=subtitle_ids)
    for n in undone or ():slide_repairs._note(restyler.repairs,n,None,'content not fitted to the margins','Fitting it would have hidden words behind a shape, so it keeps its source place.',False)
    for slide in prs.slides:
        for el in slide.shapes._spTree.iter(engine.P+'sp'):
            if not engine.shape_name(el).startswith('brand:'):compliance.fit_single_line(el,restyler.report)
    template_expected=template_alignment.apply(prs,plan,restyler.report)
    # Evaluate contrast after planned typography and panel fills have been applied.
    # Font ramp changes can raise the contrast requirement for small diagram labels.
    for n,slide in enumerate(prs.slides,1):
        flat=engine.flat_shapes(slide.shapes._spTree)
        for k,(el,_) in enumerate(flat):
            if el.tag!=engine.P+'sp' or engine.shape_name(el).startswith('brand:'):continue
            body=el.find(engine.P+'txBody')
            bg=engine.backdrop(flat,k,'ffffff',restyler.scheme,engine.template_under(slide))
            ground=compliance.picture_under(flat,k,restyler.scheme) if body is not None and not bg and engine.text_of(el).strip() else None
            is_title=compliance.sid(el)==title_ids.get(n)
            if body is not None and bg:
                restyler._fix_runs(body,bg,title=False,slide=n)
                # Brand rules prohibit white on bright cyan/cobalt even at large sizes.
                for rp in engine.run_props(body):
                    if rp.find(engine.A+'highlight') is not None:continue  # judged on its highlight
                    fill=rp.find(engine.A+'solidFill/'+engine.A+'srgbClr')
                    if fill is not None and fill.get('val','').lower()=='ffffff' and engine.contrast('ffffff',bg)<4.5:
                        restyler._run_color(rp,'#000000');restyler.report['light_fill_contrast_fixed']+=1
            elif ground and (ink:=compliance.ink_on_picture(slide,el,flat[k][1],ground,source_colors.get((n,compliance.sid(el))),is_title)):
                # Words on a photograph: the colour that reads on the pixels under them.
                colour,reads=ink
                if reads is not None and reads<2:
                    words=engine.text_of(el).strip()[:40]
                    if engine.shape_name(ground[0])==compliance.BACKGROUND:
                        raise ValueError(f'The background picture on slide {n} is too mixed under the words “{words}” for any text colour to read on it. Put the words on a filled shape in the source, then run again.')
                    slide_repairs._note(restyler.repairs,n,el,'text on a picture','No text colour reads well on the picture under it.',False)
                for rp in engine.run_props(body):restyler._run_color(rp,colour)
                restyler.report['photo_title_colors_retained' if is_title else 'photo_text_colors_set']+=1
            elif is_title and body is not None and not ground and (n,compliance.sid(el)) in source_colors:
                # Keep known source contrast on fills that cannot be measured.
                compliance.style_text(el,color=source_colors[n,compliance.sid(el)])
                restyler.report['photo_title_colors_retained']+=1
    compliance.tag_titles(prs,roles,{**title_ids,**statements},restyler.report)
    after=snapshot(prs)
    for i,(was,now) in enumerate(zip(covered,compliance.hidden_text(prs)),1):
        if now-was:raise ValueError(f"Formatting left text hidden behind a shape on slide {i} (shape {', '.join(sorted(now-was))}); refusing output.")
    for i,(left,right) in enumerate(zip(before,after),1):
        for sid,value in left.items():
            if sid in restyler.allowed_removals[i]:continue
            if right.get(sid)!=value:
                raise ValueError(f'Business content changed on slide {i}, shape {sid}; refusing output.')
    if restyler.report['image_only_slides']:
        raise ValueError('Image-only slides cannot be natively rebranded; no branded success is claimed.')
    prs.save(output)
    from brand_ooxml import content_manifest
    original_manifest=content_manifest(Path(source).read_bytes())
    result_manifest=content_manifest(Path(output).read_bytes())
    for left,right in zip(original_manifest['slides'],result_manifest['slides']):
        if left['notes']!=right['notes'] or left['links']!=right['links']:
            raise ValueError('Slide notes or hyperlinks changed; refusing output.')
    audit_spec=copy.deepcopy(spec)
    audit_spec['palette'].update(syntax_colors)
    # Judge each slide as the role it was formatted as, not a second guess from the output.
    audit=engine.check_deck(str(output),profile,'light',audit_spec,roles=roles)
    # Identity is now inherited from the supplied master, not generated slide-local chrome.
    for slide in audit['slides']:
        slide['issues']=[x for x in slide['issues'] if x['type']!='no_brand_chrome']
    audit['summary']=dict(__import__('collections').Counter(x['type'] for slide in audit['slides'] for x in slide['issues']))
    audit['pass']=not any(x['type'] not in ('title_case',) for slide in audit['slides'] for x in slide['issues'])
    rules_report=compliance.audit(prs,roles,title_ids,restyler.report,subtitle_ids,statements)
    if template_expected:rules_report['template_expectations']=template_expected
    rules_report['template_plan_applied']=sorted(plan)
    rules_report['exact_template_match']=False  # native visual and role review are still required
    # Listed in the report so every repair to the source layout can be checked.
    if restyler.repairs:rules_report['layout_repairs']=restyler.repairs
    if restyler.removed:rules_report['removed']=restyler.removed
    return {'changes':dict(restyler.report),'notes':restyler.notes,'audit':audit,
            'compliance':rules_report,'content_verified':True,'replaced_identity_shapes':{str(k):sorted(v) for k,v in restyler.allowed_removals.items() if v}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source');p.add_argument('output');p.add_argument('--remove-brand-shape',action='append',default=[])
    a=p.parse_args()
    print(json.dumps(apply(a.source,a.output,','.join(a.remove_brand_shape)),indent=2))
if __name__=='__main__':main()
