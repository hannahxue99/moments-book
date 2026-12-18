"""Synthetic regression cases for the storyboard and the final cut."""
import unittest
from unittest.mock import patch
import checks, movie, board

def shot(**extra):
    return dict(dict(group='a',title='现场',duration=3),**extra)

class ReviewTests(unittest.TestCase):
    def test_caption_and_speaker(self):
        a=shot(photos=['p1'],line='听小禾说')
        b=shot(clip='v1',at=4)
        story=dict(identityTerms=['小禾'])
        self.assertEqual(len(checks.claims(story,[a,b])),2)
        a['confirmed']={'p1':{'小禾':dict(by='user',why='已指定照片')}}
        b['confirmed']={'v1':{'小禾':dict(by='guess',why='同一天',span=[4,7])}}
        self.assertEqual(len(checks.claims(story,[a,b])),1)
        b['confirmed']['v1']['小禾'].update(by='user',why='已指定发言片段',span=[4,6])
        self.assertTrue(checks.claims(story,[a,b]))
        b['confirmed']['v1']['小禾']['span']=[4,7]
        self.assertFalse(checks.claims(story,[a,b]))
        a['line']='现场发言'
        self.assertFalse(checks.claims({},[a,b]))

    def test_chapter_and_unknown_relative(self):
        a=shot(title='爸爸发言',clip='v1')
        b=shot(title='爸爸发言',clip='v2')
        self.assertEqual(len(checks.claims({},[a,b])),2)
        b['title']='现场分享'
        self.assertEqual(len(checks.claims({},[a,b])),1)

    def test_continuity(self):
        a=shot(clip='v1',photos=['p1','p2'],pairWhy='同一舞台')
        b=shot(clip='v1',at=7)
        self.assertEqual(movie.panel_plan([a,b])[1]['photos'],a['photos'])
        self.assertNotIn('photos',b)
        b['clip']='v2'
        self.assertFalse(movie.panel_plan([a,b])[1].get('photos'))
        a['panelRun']=b['panelRun']='stage'
        self.assertEqual(movie.panel_plan([a,b])[1]['photos'],a['photos'])
        b['group']='other'
        self.assertFalse(movie.panel_plan([a,b])[1].get('photos'))
        b.update(group='a',photos=['p3'])
        self.assertTrue(checks.transitions(movie.panel_plan([a,b])))
        b['panelChangeWhy']='转场'
        self.assertFalse(checks.transitions(movie.panel_plan([a,b])))

    def test_still_area(self):
        import runpy
        from pathlib import Path
        from PIL import Image
        with patch('pathlib.Path.read_text',return_value='{}'), patch('pathlib.Path.mkdir'):
            put=runpy.run_path(str(Path(__file__).with_name('render.py')))['put_support']
        for n in (1,2):
            for vw in (480,608,720,800,1000):
                for shape in ((600,400),(400,600),(400,400),(1600,320)):
                    bg=Image.new('RGB',(1920,1080))
                    w=(1920-vw)//2
                    put(bg,Image.new('RGB',shape,'white'),(22,18,w-44,1044),vw,n)
                    x,y,r,b=bg.getbbox()
                    self.assertTrue(0<=x<r<=w and 0<=y<b<=1080)
                    self.assertLessEqual(3*n*(r-x)*(b-y),1080*vw)
                    self.assertAlmostEqual((r-x)/(b-y),shape[0]/shape[1],delta=.1)

    def test_book_layout(self):
        from PIL import Image
        import album_page
        photos=[Image.new('RGB',s,'white') for s in [(800,600),(500,720)]]
        for style in album_page.palette:
            for vw in (608,720,1132,1180):
                for images in [photos[:1],photos[1:],photos]:
                    im,x,boxes=album_page.compose(images,vw,'同游',style)
                    self.assertEqual(im.size,(1920,1080))
                    self.assertEqual(x%2,0)
                    self.assertLessEqual(3*sum(w*h for _,_,w,h in boxes),vw*1080)
                    self.assertTrue(all(x+vw<a and a+w<1920 and y>0 and y+h<900 for a,y,w,h in boxes))
        with self.assertRaises(ValueError):album_page.compose(photos,608,'')
        with self.assertRaises(ValueError):album_page.compose(photos,608,'同游','unknown')

    def test_gray_sides(self):
        events=movie.panel_plan([shot(clip='v1'),shot(clip='v1')])
        with patch('checks.Path.write_text'),patch('checks.frame_at',side_effect=[bytes([220])*57600,bytes([110])*57600,bytes([220])*57600,bytes([110])*57600,bytes([110])*57600]):
            with self.assertRaises(ValueError):
                checks.check_output(events,{0:608,1:608},'mock')

    def test_standalone_empty(self):
        events=movie.panel_plan([shot(clip='v1')])
        with patch('checks.Path.write_text'),patch('checks.frame_at',return_value=bytes([90])*57600):
            with self.assertRaises(ValueError):
                checks.check_output(events,{0:608},'mock')

    def test_frame_pairs(self):
        a=shot(clip='v1',sideFrames=[.4,1.3])
        self.assertTrue(checks.transitions(movie.panel_plan([a,a])))
        b=shot(clip='v1',sideFrames=[3.1,4.4])
        es=movie.panel_plan([a,b])
        self.assertTrue(es[1]['panelSwap'])
        self.assertFalse(checks.transitions(es))

    def test_intentional_solo(self):
        events=movie.panel_plan([shot(clip='v1',sideFallbackWhy='双人近景，保留主体')])
        with patch('checks.Path.write_text'),patch('checks.frame_at',return_value=bytes(range(256))*225):
            checks.check_output(events,{0:608},'mock')

    def test_theme_break(self):
        story=dict(groups=[dict(id=k,why='虚构数据') for k in 'ab'],shots=[shot(photos=['p1']),shot(group='b',photos=['p2']),shot(photos=['p3'])])
        self.assertEqual(board.review(story)[1][0][0],3)
        story['shots'][2]['returnWhy']='有意呼应开头'
        self.assertFalse(board.review(story)[1])

if __name__=='__main__':unittest.main()
