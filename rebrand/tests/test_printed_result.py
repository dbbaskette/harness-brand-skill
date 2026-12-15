"""What a run prints: a short result, or with --json the whole record that result.json holds."""
import contextlib,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest import mock
import slide_fixture as F
F.install()
import brand,brand_config


class Api:
    def __init__(self,*_):pass
    def metadata(self,_):return {'mimeType':'application/vnd.google-apps.presentation','name':'Garden plan','version':'1','modifiedTime':'x'}
    def export(self,*_):return self.data


class Printed(unittest.TestCase):
    def run_it(self,*options):
        p=F.deck()
        for n in range(4):
            s=F.titled(p,f'Bed {n} needs water early','Weekly rota');F.panel(s,(47,120,270,300),'E2E8F0');F.text(s,'Water the beds',(60,170,240,90),14)
        out=io.BytesIO();p.save(out);Api.data=out.getvalue()
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);where=Path(folder.name)/'run'
        printed=io.StringIO()
        with mock.patch.object(brand,'Drive',Api),mock.patch.dict(brand_config.ASSET_VERSION,{'sha256':'0'*64}),contextlib.redirect_stdout(printed),contextlib.redirect_stderr(io.StringIO()):
            code=brand.main(['A'*20,'--dry-run','--run-dir',str(where),*options])
        self.assertEqual(code,0,printed.getvalue())
        return json.loads(printed.getvalue()),json.loads((where/'result.json').read_text()),where

    def test_the_short_result_says_what_to_do_next_and_where_the_report_is(self):
        short,full,where=self.run_it()
        for key in ('status','name','next_action','warnings','preview_file'):self.assertEqual(short[key],full[key],key)
        self.assertEqual(short['visual_review'],'required')
        self.assertEqual(short['exceptions'],len(full['compliance']['exceptions']));self.assertGreater(short['exceptions'],0)
        self.assertEqual(Path(short['report']).resolve(),(where/'report.md').resolve());self.assertTrue(Path(short['report']).is_file())
        self.assertNotIn('compliance',short);self.assertLess(len(json.dumps(short)),len(json.dumps(full))/3)

    def test_json_prints_the_whole_record(self):
        printed,full,_=self.run_it('--json')
        self.assertEqual(printed,full);self.assertIn('compliance',printed)

    def test_a_review_is_summed_up_and_an_error_is_kept(self):
        from reporting import printed
        short=printed({'status':'review_incomplete','url':None,'error':'Look again.','report_files':{'markdown':'/r/report.md','json':'/r/result.json'},
                       'visual_review':{'status':'regression_found','issues':[{'page':1},{'page':2}],'images':{'1':'/r/1.png'}}})
        self.assertEqual(short,{'status':'review_incomplete','url':None,'error':'Look again.','visual_review':{'status':'regression_found','issues':2},'report':'/r/report.md'})

    def test_content_that_was_removed_is_counted(self):
        from reporting import printed
        gone=[{'slide':1,'kind':'footer','text':'Old name'},{'slide':2,'kind':'artwork','text':'bar'}]
        base={'status':'branded','report_files':{'markdown':'/r/report.md'}}
        self.assertEqual(printed({**base,'compliance':{'removed':gone}})['removed'],1)
        self.assertNotIn('removed',printed({**base,'compliance':{'removed':gone[1:]}}))


if __name__=='__main__':unittest.main()
