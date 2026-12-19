import sys, pathlib, unittest, copy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/'dsg-analytics/dashboard'))
import build_dashboard_v31 as dashboard
class DashboardTests(unittest.TestCase):
 def test_new_session_and_missing_values(self):
  root=pathlib.Path(__file__).resolve().parents[2]
  sessions=dashboard.core.read_csv(root/dashboard.core.SESSIONS_RELATIVE_PATH,required=True)
  a=dashboard.render_dashboard(dashboard.build_model(sessions,[],[]))
  new=copy.deepcopy(sessions[-1]);new.update(session_id='2099-01-01_2099-01-02',session_start='2099-01-01T22:00:00Z',duration_hours='2',integration_hours='1',rms_total_arcsec='')
  model=dashboard.build_model(sessions+[new],[],[]);b=dashboard.render_dashboard(model)
  self.assertIn('Gen 2099',b);self.assertIn('2099-01-01_2099-01-02',b);self.assertNotEqual(a.split('data-snapshot="')[1].split('"')[0],b.split('data-snapshot="')[1].split('"')[0]);self.assertIsNone(model.monthly[-1][-1])
 def test_sample_coverage(self):
  rows=[dict(completion_pct='0',rms_total_arcsec=''),dict(completion_pct='95',rms_total_arcsec='1.2'),{}]
  cards=dashboard.render_session_cards(dashboard.build_model(rows,[],[]))
  self.assertIn('Sessioni con dati: 2 su 3',cards)
  self.assertIn('Sessioni con dati: 1 su 3',cards)
  empty=dashboard.render_session_cards(dashboard.build_model([],[],[]))
  self.assertEqual(empty.count('Sessioni con dati: 0 su 0'),2)
 def test_single_session_month(self):
  model=dashboard.build_model([dict(session_start="2099-01-02T00:00:00Z",duration_hours="2",integration_hours="1.25")],[],[])
  view=dashboard.monthly_visual(model)
  self.assertIn('data-month-hours>1,25 h di integrazione',view)
  self.assertIn('data-month-count>1 sessione<',view)
  self.assertIn('aria-valuetext="62,5%"',view)
  self.assertNotIn('1 sessioni',view)
 def test_empty_and_zero(self):
  self.assertIn('Nessun mese',dashboard.monthly_visual(dashboard.build_model([],[],[])))
  self.assertIn('width:0.000%',dashboard.visual_bars([('Zero',0,''),('Missing',None,'')]))
if __name__=='__main__':unittest.main()
