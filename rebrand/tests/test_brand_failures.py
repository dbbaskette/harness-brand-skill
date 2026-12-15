"""Once there is a copy or a finished file, every failure still leaves a report that names it (brand)."""
import contextlib,io,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest import mock
import slide_fixture as F
F.install()
import brand as B,brand_config
from test_document_template import source,template

URL='https://docs.google.com/document/d/COPY'
DOCS='application/vnd.google-apps.document';SLIDES='application/vnd.google-apps.presentation'


class Google:
    """Drive, failing where told: on 'import', on the 'export' of the copy, or returning a 'damaged' copy."""
    def __init__(self,kind,fails,raw=None,error=None):self.kind,self.fails,self.raw,self.error=kind,fails,raw,error or B.BrandError('Google Drive network failure.')
    def metadata(self,ident):return {'id':ident,'name':'Plan','mimeType':self.kind,'version':'1','modifiedTime':'t','capabilities':{},'webViewLink':URL}
    def import_native(self,*args):
        if self.fails=='import':raise self.error
        return {'id':'COPY','webViewLink':URL}
    def export(self,ident,mime):
        if ident!='COPY':return self.raw
        if self.fails=='damaged':return b'PK damaged'
        raise self.error


class Failures(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        folder=brand_config.PROFILE/'documents';folder.mkdir(exist_ok=True);(folder/'paper.docx').write_bytes(template());(self.root/'plan.docx').write_bytes(source())
        documents={'paper':{'file':'paper.docx','name':'Paper'}}
        for patch in (mock.patch.dict(brand_config.BRAND,documents=documents),mock.patch.dict(brand_config.ASSET_VERSION,sha256='0'*64),mock.patch.dict('os.environ')):patch.start();self.addCleanup(patch.stop)

    def run_it(self,google,*args):
        run=self.root/'run';err=io.StringIO()
        with mock.patch.object(B,'Drive',lambda account:google),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(err):code=B.main([*args,'--run-dir',str(run)])
        return code,json.loads((run/'result.json').read_text()),(run/'report.md').read_text()

    def test_the_word_file_is_reported_when_google_fails(self):
        for fails,error,link in (('import',None,False),('export',None,True),('damaged',None,True),('export',KeyError('version'),True)):
            with self.subTest(fails=fails,error=error),tempfile.TemporaryDirectory() as tmp:
                self.root=Path(tmp)/'w';self.root.mkdir();(self.root/'plan.docx').write_bytes(source())
                code,result,report=self.run_it(Google(DOCS,fails,error=error),str(self.root/'plan.docx'),'--document','paper')
                self.assertEqual((code,result['status']),(1,'incomplete'));self.assertTrue(Path(result['outputs']['word']).is_file());self.assertIn('Word file: [open]',report)
                self.assertTrue(result['error'].endswith('.'));self.assertEqual(result.get('url'),URL if link else None);self.assertEqual(URL in report,link)

    def test_the_copy_is_reported_when_a_deck_cannot_be_checked(self):
        deck=F.deck();F.text(F.titled(deck,'A plan'),'Body words',(40,150,400,30));raw=io.BytesIO();deck.save(raw)
        for fails,error in (('export',None),('damaged',None),('export',KeyError('version'))):
            with self.subTest(fails=fails,error=error),tempfile.TemporaryDirectory() as tmp:
                self.root=Path(tmp);code,result,report=self.run_it(Google(SLIDES,fails,raw.getvalue(),error),'SOURCE')
                self.assertEqual((code,result['status'],result['url']),(1,'incomplete',URL));self.assertIn(URL,report);self.assertTrue(Path(result['preview_file']).is_file())

    def test_a_damaged_word_file_is_an_ordinary_error(self):
        (self.root/'plan.docx').write_bytes(b'PK not a document')
        code,result,_=self.run_it(None,str(self.root/'plan.docx'),'--document','paper','--output','word')
        self.assertEqual((code,result['status']),(1,'error'));self.assertIn('damaged',result['error'])

    def test_a_renderer_that_hangs_does_not_lose_the_word_file(self):
        import document_pages
        layout=self.root/'layout.json';layout.write_text('{"page_break_before":["First part"]}')
        with mock.patch.object(document_pages,'page_texts',side_effect=subprocess.TimeoutExpired('soffice',300)),mock.patch('document_layout.apply',lambda data,*_:(data,{'page_breaks':1},[])):
            code,result,_=self.run_it(None,str(self.root/'plan.docx'),'--document','paper','--output','word','--layout',str(layout))
        self.assertEqual(code,0);self.assertFalse(result['layout']['rendered']);self.assertTrue(Path(result['outputs']['word']).is_file())


if __name__=='__main__':unittest.main()
