"""Restyling a document must not erase what its tables and code say (brand_docs, brand_ooxml)."""
import io,unittest
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
import slide_fixture as F
F.install()
import brand_config,brand_ooxml

NAVY=F.PALETTE['navy'].lstrip('#').upper()


def table(d,rows,fills={},header=True):
    grid=d.add_table(len(rows),len(rows[0]));look=grid._tbl.tblPr.find(qn('w:tblLook'))
    for key in list(look.attrib):del look.attrib[key]
    look.set(qn('w:val'),'0020' if header else '0600')
    for i,row in enumerate(rows):
        for j,words in enumerate(row):
            grid.cell(i,j).text=words
            if (i,j) not in fills:continue
            shade=OxmlElement('w:shd');shade.set(qn('w:val'),'clear');shade.set(qn('w:fill'),fills[i,j]);grid.cell(i,j)._tc.get_or_add_tcPr().append(shade)
    return grid


def restyled(d):
    raw=io.BytesIO();d.save(raw);return Document(io.BytesIO(brand_ooxml.brand_office(raw.getvalue())[0]))


def fills(grid):return [[c._tc.tcPr.find(qn('w:shd')).get(qn('w:fill')).upper() for c in row.cells] for row in grid.rows]


class Restyle(unittest.TestCase):
    def setUp(self):
        self.rules=dict(brand_config.RULES);logo=F.Path(F.WORK.name)/'logo.png';Image.new('RGB',(200,40),'navy').save(logo)
        brand_config.RULES.update(doc_logo='logo.png',doc_rule='10204A')

    def tearDown(self):brand_config.RULES.clear();brand_config.RULES.update(self.rules)

    def test_status_cells_and_tables_without_a_header_keep_their_meaning(self):
        d=Document();table(d,[['Bed','State'],['Roses',''],['Beans','late'],['Herbs','']],{(1,1):'00AA00',(2,1):'EE1111',(3,1):'00AA00'})
        table(d,[['Region','North'],['Owner','Ana']],header=False);table(d,[['Remember to water']],{(0,0):'F5F5F5'},False)
        status,plain,note=[fills(t) for t in restyled(d).tables]
        self.assertEqual(status[0],[NAVY,NAVY]);self.assertEqual(status[1][1],status[3][1]);self.assertEqual(len({status[1][1],status[2][1],status[1][0],NAVY}),4)
        self.assertNotIn(NAVY,sum(plain,[]));self.assertNotEqual(note,[[NAVY]])

    def test_two_status_colours_do_not_become_one(self):
        d=Document();table(d,[['Bed','State'],['Roses',''],['Beans','']],{(1,1):'EA4335',(2,1):'C01030'})
        found=fills(restyled(d).tables[0]);self.assertNotEqual(found[1][1],found[2][1])

    def test_code_keeps_its_font(self):
        d=Document();d.add_paragraph('Run ').add_run('garden water').font.name='Consolas'
        d.styles.add_style('Sample',1).font.name='Courier New';d.add_paragraph('garden prune',style='Sample')
        out=restyled(d);first,second=[p for p in out.paragraphs if p.text]
        self.assertEqual([r.font.name for r in first.runs],[brand_config.BRAND['font'],'Consolas'])
        self.assertIn(second.runs[0].font.name,(None,'Courier New'));self.assertEqual(out.styles['Sample'].font.name,'Courier New')

    def test_a_damaged_file_is_refused_in_words(self):
        with self.assertRaisesRegex(ValueError,'damaged'):brand_ooxml.brand_office(b'not a zip')


if __name__=='__main__':unittest.main()
