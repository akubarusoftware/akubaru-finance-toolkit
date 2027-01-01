import unittest
import math
import akubaru_toolkit as p

class ReplayTests(unittest.TestCase):
    def test_buy_gap(self):
        r=p.outcome([(0,100,101),(1000,95,96)],'buy',98,105,0,0)
        self.assertEqual((r['outcome'],r['net']),('stop',-6))
    def test_sell_gap(self):
        r=p.outcome([(0,100,101),(1000,104,105)],'sell',103,95,0,0)
        self.assertEqual(r['net'],-5)
    def test_costs(self):
        self.assertEqual(p.outcome([(0,100,101),(1000,105,106)],'buy',98,105,.5,.25)['net'],3)
    def test_target_conservative(self):
        r=p.outcome([(0,100,101),(1000,110,111)],'buy',98,105,0,0)
        self.assertEqual(r['exit'],105)
    def test_close(self):
        self.assertEqual(p.outcome([(0,100,101),(1,101,102)],'buy',98,105,0,0)['outcome'],'close')
    def test_bad_quotes(self):
        for rows in [[(0,math.nan,101),(1,102,103)],[(1,100,101),(0,99,100)],[(0,101,100),(1,100,101)],[(0,100,101)]]:
            with self.subTest(rows=rows),self.assertRaises(ValueError): p.quotes(rows)
    def test_stop_already_crossed(self):
        with self.assertRaises(ValueError): p.outcome([(0,100,102),(1,103,104)],'buy',101,106,0,0)
    def test_bootstrap_reproducible(self):
        blocks=[[(0,100,101),(1000,101,102),(2000,102,103)],[(0,100,101),(1000,99,100),(2000,98,99)]]
        args=(blocks,(0,100,101),'buy',90,115,0,0)
        a=p.simulate(*args,draws=50,steps=4,seed=19)
        self.assertEqual(a,p.simulate(*args,draws=50,steps=4,seed=19))
        self.assertAlmostEqual(sum(a['probabilities'].values()),1)
        self.assertEqual(len(a['fan']),5)
    def test_irregular_sampling(self):
        with self.assertRaises(ValueError):
            p.simulate([[(0,100,101),(1,101,102)],[(0,100,101),(2,101,102)]],(0,100,101),'buy',95,110,0,0)
    def test_brier(self):
        self.assertEqual(p.brier({'target':1,'stop':0,'close':0},'target'),0)
        self.assertEqual(p.brier({'target':0,'stop':1,'close':0},'target'),2)
        with self.assertRaises(ValueError):p.brier({'target':1,'stop':1,'close':0},'target')

class RiskTests(unittest.TestCase):
    def setUp(self):
        self.q=dict(side='sell',entry=100,bid=99,ask=100,stop=104,target=90,lot=.01,lot_min=.01,lot_max=1,lot_step=.01,unit_value=100,roundtrip_cost=1,slippage=.1,trade_cap=10,daily_cap=20,used_risk=0,quote_age_seconds=1,session_open=True,verified=True,margin_required=5,free_margin=100,open_risk=0,entry_count=0,entry_limit=3,min_rr=1,duplicate=False)
    def test_pass_never_executes(self):
        r=p.risk(self.q);self.assertEqual(r['status'],'PASS_PAPER_ONLY');self.assertFalse(r['execution_allowed'])
    def test_limits(self):
        for change,reason in [({'trade_cap':5},'TRADE_CAP'),({'open_risk':19},'DAILY_RISK_CAP'),({'lot':.015},'LOT_STEP_OR_LIMIT'),({'quote_age_seconds':100},'STALE_QUOTE'),({'duplicate':True},'DUPLICATE_OR_UNKNOWN'),({'verified':False},'VERIFIED_REQUIRED'),({'session_open':False},'SESSION_OPEN_REQUIRED'),({'margin_required':100},'MARGIN'),({'entry_count':3},'ENTRY_LIMIT')]:
            with self.subTest(change=change):
                r=p.risk(dict(self.q,**change));self.assertEqual(r['status'],'BLOCK');self.assertIn(reason,r['reasons'])
    def test_invalid(self):
        for change in ({'lot':math.inf},{'entry_count':1.2},{'side':'x'},{'bid':101},{'lot':10**999}):
            with self.subTest(change=change):self.assertEqual(p.risk(dict(self.q,**change))['status'],'BLOCK')
    def test_crossed_at_entry(self):
        r=p.risk(dict(self.q,stop=99.5));self.assertIn('BARRIER_ALREADY_CROSSED',r['reasons'])

if __name__=='__main__': unittest.main()
