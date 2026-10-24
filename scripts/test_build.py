"""Regression checks for portability and unsafe/invalid input handling."""
import json
from pathlib import Path
import tempfile
import unittest
from build_course import normalize,build,SKILL


class BuildTests(unittest.TestCase):
    def base(self):
        return {'title':'示例课','slides':[{'type':'cover','title':'封面'},{'type':'closing','title':'谢谢'}]}

    def test_default_identity_and_variable_page_count(self):
        data=self.base()
        data['slides'][1:1]=[{'type':'points','title':f'任务{i}','items':['一个动作']} for i in range(7)]
        value=normalize(data,Path.cwd())
        self.assertEqual(len(value['slides']),9)
        self.assertEqual(value['instructor'],'一宏老师')
        self.assertIn('/*__DATA__*/', (SKILL/'assets/template/index.html').read_text(encoding='utf-8'))

    def test_text_cannot_end_json_script(self):
        data=self.base();data['slides'][0]['title']='</script><script>alert(1)</script> /*__JS__*/'
        html=build(normalize(data,Path.cwd()),SKILL/'assets/template')
        body=html.split('<script id="course-data" type="application/json">',1)[1].split('</script>',1)[0]
        self.assertEqual(json.loads(body)['slides'][0]['title'],data['slides'][0]['title'])
        self.assertNotIn('<script>',body)

    def test_image_is_portable(self):
        import base64
        png='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aWZ0AAAAASUVORK5CYII='
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'case.png').write_bytes(base64.b64decode(png))
            data=self.base();data['media']={'case':'case.png'};data['slides'][0]['image']='@case'
            value=normalize(data,p)
            self.assertTrue(value['slides'][0]['image'].startswith('data:image/png;base64,'))
            self.assertNotIn(str(p),json.dumps(value))

    def test_invalid_denominator_and_answer_are_rejected(self):
        for slide in [
          {'type':'chart','title':'比例','definition':'说明','rows':[{'label':'A','numerator':1,'denominator':0}]},
          {'type':'quiz','title':'问题','options':['甲','乙'],'answer':2,'explanation':'说明'}
        ]:
            data=self.base();data['slides'].insert(1,slide)
            with self.assertRaises(ValueError):normalize(data,Path.cwd())


if __name__=='__main__':unittest.main()
