import unittest, io, json
from unittest.mock import patch
import app

def wsgi_get(path):
    captured={}
    env={"REQUEST_METHOD":"GET","PATH_INFO":path,"CONTENT_LENGTH":"0","wsgi.input":io.BytesIO(b""),"REMOTE_ADDR":"test"}
    body=b"".join(app.app(env,lambda status,headers:captured.update(status=status,headers=headers)))
    return captured["status"],json.loads(body)

class MatchingTests(unittest.TestCase):
    def test_exact_fixture_selected(self):
        data=[{'id':12,'home':{'name':'Inter'},'away':{'name':'Juventus'}}, {'id':13,'home':{'name':'Milan'},'away':{'name':'Roma'}}]
        m,n=app.pick_match(data,'Inter','Juventus')
        self.assertEqual(m['id'],12); self.assertEqual(n,1)

    def test_team_aliases_match_provider_names(self):
        data=[{'id':3,'home':{'name':'Inter'},'away':{'name':'Juventus'}}]
        m,n=app.pick_match(data,'Internazionale','Juve')
        self.assertEqual(m['id'],3); self.assertEqual(n,1)

    def test_real_public_fixture_shape_maritimo_braga(self):
        data=[{'id':5070001,'home':{'name':'Marítimo'},'away':{'name':'Braga'},'tournament':{'name':'Liga Portugal'}}]
        m,n=app.pick_match(data,'Maritimo','Braga')
        self.assertEqual(m['id'],5070001); self.assertEqual(n,1)
        links=[('/partite/primeira-liga/2026-2027/maritimo-braga','Maritimo Braga')]
        found,count=app.dg_fixture(links,'Marítimo','Braga')
        self.assertIsNotNone(found); self.assertEqual(count,1)
        recent=[
            ('/partite/primeira-liga/estrela-amadora-maritimo','20/12 FT Conclusa Estrela da Amadora Gialli:1 1 Maritimo Gialli:2 1'),
            ('/partite/primeira-liga/maritimo-rio-ave','12/12 FT Conclusa Maritimo Gialli:5 1 Rio Ave Gialli:2 2'),
        ]
        form=app.parse_dg_form(recent,'Maritimo','2026-12-28')
        self.assertEqual(len(form),2)
        self.assertEqual(form[0]['score'],'1-1')
        self.assertEqual(form[0]['venue'],'T')

    def test_ambiguous_or_missing_fixture_rejected(self):
        data=[{'id':1,'home':{'name':'Inter'},'away':{'name':'Juventus'}},{'id':2,'home':{'name':'Inter'},'away':{'name':'Juventus'}}]
        m,n=app.pick_match(data,'Inter','Juventus')
        self.assertIsNone(m); self.assertEqual(n,2)
        self.assertEqual(app.pick_match(data,'Inter','Roma'),(None,0))

    def test_direttagoal_slug_requires_both_teams(self):
        links=[('/partite/serie-a/2026-2027/inter-juventus','Inter Juventus'),('/partite/serie-a/2026-2027/inter-milan','Inter Milan')]
        got,count=app.dg_fixture(links,'Inter','Juventus')
        self.assertEqual(got[0],'https://www.direttagoal.it/partite/serie-a/2026-2027/inter-juventus')
        self.assertEqual(count,1)
        self.assertEqual(app.dg_fixture(links,'Inter','Roma'),(None,0))

    def test_direttagoal_form_extracts_venue_score_and_date(self):
        links=[
            ('/partite/serie-a/inter-juventus','10/01 FT Conclusa Inter Gialli:2 2 Juventus Gialli:3 1'),
            ('/partite/serie-a/milan-inter','04/01 FT Conclusa Milan 1 Inter Gialli:1 0'),
            ('/partite/serie-a/inter-roma','18/01 In programma Inter – Roma –'),
        ]
        rows=app.parse_dg_form(links,'Inter','2027-01-20')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['score'],'2-1')
        self.assertEqual(rows[0]['venue'],'C')
        self.assertEqual(rows[0]['date'],'2027-01-10')
        self.assertEqual(rows[1]['venue'],'T')

class ApiTests(unittest.TestCase):
    def setUp(self):
        app._cache.clear(); app._rate.clear()

    def test_health_endpoint(self):
        status,data=wsgi_get('/api/health')
        self.assertTrue(status.startswith('200')); self.assertEqual(data['status'],'ok')

    def test_invalid_payload_rejected(self):
        data,status=app.analyze_payload({'home':'Inter','away':'Inter','date':'2027-01-20'},'test-invalid')
        self.assertEqual(status,400)

    @patch('app.fotmob_detail',return_value={'stats':[]})
    @patch('app.find_history',return_value=None)
    @patch('app.parse_dg_page')
    @patch('app.dg_day')
    @patch('app.fotmob_matches')
    def test_complete_response_when_both_sources_confirm_and_dg_form_exists(self,matches,day,page,history,detail):
        matches.return_value=[{'id':44,'home':{'name':'Inter'},'away':{'name':'Juventus'},'tournament':{'name':'Serie A'}}]
        day.return_value=[('/partite/serie-a/2026-2027/inter-juventus','Inter Juventus')]
        form_h=[{'date':'2027-01-10','opponent':'Roma','venue':'C','score':'2-0','shots':'','sot':''}]
        form_a=[{'date':'2027-01-11','opponent':'Milan','venue':'T','score':'0-1','shots':'','sot':''}]
        page.return_value={'home_form':form_h,'away_form':form_a,'competition':'Serie A','referee':'','round':'','url':'https://www.direttagoal.it/partite/serie-a/2026-2027/inter-juventus','page_text':''}
        data,status=app.analyze_payload({'home':'Inter','away':'Juventus','date':'2027-01-20'},'test-success')
        self.assertEqual(status,200,data)
        self.assertIn('Inter',data['fields']['Aname'])
        self.assertIn('Roma; C; 2-0',data['fields']['Am'])
        self.assertEqual(data['provider_status']['fotmob'],'partita e dettagli consultati')
        self.assertEqual(data['provider_status']['direttagoal'],'partita trovata')

    @patch('app.dg_day',side_effect=RuntimeError('offline'))
    @patch('app.fotmob_matches',return_value=[])
    def test_refuses_unconfirmed_match(self,matches,day):
        data,status=app.analyze_payload({'home':'Inter','away':'Juventus','date':'2027-01-20'},'test-unconfirmed')
        self.assertEqual(status,502)

if __name__=='__main__': unittest.main(verbosity=2)
