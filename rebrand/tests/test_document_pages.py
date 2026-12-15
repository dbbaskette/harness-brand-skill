"""Where a rendered document's headings, sidebars and figure landed (document_pages)."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import document_pages as P

PAGES=['A Clear Title\nAnd its subtitle\nAt a glance\nAn opening paragraph.\nFirst part\nWords',
       'Second part\n76 percent say so\nmore words\nFigure 1: A caption\nThird part',
       'Last part\nClosing words.']
LAYOUT={'sidebars':[{'page_of':None,'blocks':[{'type':'heading','text':'At a glance'}]},
                    {'page_of':'Second part','blocks':[{'type':'stat','text':'76 percent **say** so','attribution':'x'}]}]}
FILL={'subtitle':'And its subtitle','headings':['First part','Second part','Third part','Last part'],'captions':['Figure 1: A caption']}


class Locate(unittest.TestCase):
    def test_a_heading_is_a_whole_line_after_the_heading_before_it(self):
        pages=['Title\nWe start with the Costs and then Risks in a dry summer.\nGoals\nWords','Running head\nCosts\nWords about risks','Running head\n3. Risks in a dry\nsummer\nWords']
        found=P.locate(pages,{'headings':['Goals','Costs','Risks in a dry summer'],'captions':[]},{'sidebars':[{'page_of':'Costs'},{'page_of':'Risks in a dry summer'}]})
        self.assertEqual(found['headings'],{'Goals':1,'Costs':2,'Risks in a dry summer':3});self.assertEqual(found['sidebars_sharing_a_page'],[])
        self.assertIsNone(P.locate(['Title\nThe Costs are low.\nGoals'],{'headings':['Goals','Costs'],'captions':[]},{})['headings']['Costs'])

    def test_pages_headings_sidebars_and_the_figure_are_placed(self):
        found=P.locate(PAGES,FILL,LAYOUT)
        self.assertEqual(found['pages'],3)
        self.assertEqual(found['headings'],{'First part':1,'Second part':2,'Third part':2,'Last part':3})
        self.assertEqual(found['sidebars'],[{'page_of':None,'page':1},{'page_of':'Second part','page':2}])
        self.assertEqual(found['figures'],[2]);self.assertTrue(found['subtitle_on_one_line'])
        self.assertEqual(found['sidebars_sharing_a_page'],[])

    def test_two_sidebars_on_a_page_and_a_wrapped_subtitle_are_reported(self):
        pages=[PAGES[0].replace('And its subtitle','And its\nsubtitle'),PAGES[1],PAGES[2]]
        both={'sidebars':[LAYOUT['sidebars'][0],{'page_of':'First part','blocks':[{'type':'body','text':'More'}]}]}
        found=P.locate(pages,FILL,both)
        self.assertEqual(found['sidebars_sharing_a_page'],[1]);self.assertFalse(found['subtitle_on_one_line'])

    def test_something_not_found_has_no_page(self):
        self.assertEqual(P.locate(PAGES,{'subtitle':None,'headings':['Missing'],'captions':[]},{})['headings'],{'Missing':None})


    def test_a_contents_page_is_not_where_its_headings_are(self):
        contents='Table of contents\nFirst part\nSecond part\nThird part\nLast part'
        found=P.locate(['A Clear Title\nAnd its subtitle',contents,*PAGES],{**FILL,'contents_entries':4},LAYOUT)
        self.assertEqual(found['headings'],{'First part':3,'Second part':4,'Third part':4,'Last part':5})
        self.assertEqual(found['sidebars'],[{'page_of':None,'page':1},{'page_of':'Second part','page':4}])

    def test_a_contents_list_over_two_pages_is_passed_over(self):
        found=P.locate(['Title','Contents\nFirst part\nSecond part','Third part\nLast part',*PAGES],{**FILL,'contents_entries':4},{})
        self.assertEqual(found['headings'],{'First part':4,'Second part':5,'Third part':5,'Last part':6})


if __name__=='__main__':unittest.main()
