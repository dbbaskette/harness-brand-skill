"""The Harness Slides bundle's tools are found when a command starts without them on PATH (tool_path)."""
import os,subprocess,sys,tempfile,unittest
from pathlib import Path
SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import tool_path as T


def bundle(root):
    (root/'bin').mkdir(parents=True);(root/'vendor'/'python').mkdir(parents=True)
    (root/'bundle.json').write_text('{"name":"harness-slides-macos-bundle"}')
    for name in ('pdftoppm','pdftotext','gcloud'):
        tool=root/'bin'/name;tool.write_text('#!/bin/sh\nexit 0\n');tool.chmod(0o755)
    return root


class ToolPath(unittest.TestCase):
    def setUp(self):
        held=tempfile.TemporaryDirectory();self.addCleanup(held.cleanup);self.home=Path(held.name)

    def test_the_bundle_the_interpreter_came_from_is_found_wherever_it_is(self):
        made=bundle(self.home/'elsewhere'/'Bundle')
        self.assertEqual(T.with_bundle('/usr/bin:/bin',prefix=made/'vendor'/'python',home=self.home),f'/usr/bin:/bin:{made}/bin')

    def test_the_usual_place_is_found_for_another_python(self):
        made=bundle(self.home/T.USUAL)
        self.assertEqual(T.with_bundle('/usr/bin',prefix=Path('/usr'),home=self.home),f'/usr/bin:{made}/bin')

    def test_the_persons_own_tools_stay_first_and_nothing_is_added_twice(self):
        made=bundle(self.home/T.USUAL);once=T.with_bundle('/own/bin',prefix=made/'vendor'/'python',home=self.home)
        self.assertTrue(once.startswith('/own/bin:'))
        self.assertEqual(T.with_bundle(once,prefix=made/'vendor'/'python',home=self.home),once)

    def test_without_a_bundle_the_path_is_unchanged(self):
        self.assertEqual(T.with_bundle('/usr/bin',prefix=Path('/usr'),home=self.home),'/usr/bin')
        (self.home/T.USUAL/'bin').mkdir(parents=True)   # a folder of that name that is not the bundle
        self.assertEqual(T.with_bundle('/usr/bin',prefix=Path('/usr'),home=self.home),'/usr/bin')

    def test_a_shortcut_started_with_a_bare_path_finds_poppler_and_gcloud(self):
        made=bundle(self.home/T.USUAL);bare=self.home/'bare';bare.mkdir()   # /usr/bin may hold the machine's own gcloud
        for module in ('brand','render'):
            found=subprocess.run([sys.executable,'-B','-c',f'import sys,shutil;sys.path.insert(0,{str(SCRIPTS)!r});import {module}\nfor n in ("pdftoppm","pdftotext","gcloud"):print(shutil.which(n))'],
                                 env={'HOME':str(self.home),'PATH':str(bare)},capture_output=True,text=True)
            self.assertEqual(found.stdout.split('\n')[:3],[str(made/'bin'/n) for n in ('pdftoppm','pdftotext','gcloud')],found.stderr)


class Messages(unittest.TestCase):
    def test_missing_gcloud_is_said_in_a_sentence(self):
        import brand
        from unittest import mock
        with mock.patch.object(brand.subprocess,'run',side_effect=FileNotFoundError(2,'No such file','gcloud')):
            with self.assertRaisesRegex(brand.BrandError,'gcloud is not installed'):brand.Drive()

    def test_missing_poppler_does_not_send_anyone_to_pypi(self):
        self.assertIn('Harness Slides',T.NEED_POPPLER);self.assertNotIn('PyMuPDF',T.NEED_POPPLER)
        self.assertNotIn("missing.append('pdftoppm or PyMuPDF')",(SCRIPTS/'visual_review.py').read_text())


if __name__=='__main__':unittest.main()
