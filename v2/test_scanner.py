import unittest
from datetime import datetime, timezone, timedelta
from scanner import scan
class TestScanner(unittest.TestCase):
    def test_cycle(self):
        now=datetime.now(timezone.utc)
        base=dict(fee_pct=0,fee_fixed=0,min_in=0,max_in=1000000,minutes=5,source='synthetic test',timestamp=now.isoformat(),expires_at=(now+timedelta(hours=1)).isoformat(),confirmed=True,available=True,trusted=True,legal=True,channel='cash')
        a=dict(base,id='a',provider='A',src='AMD',dst='USD',rate='0.0025')
        b=dict(base,id='b',provider='B',src='USD',dst='AMD',rate='408')
        self.assertEqual(scan([a,b],'AMD',200000,now)['confirmed'][0]['profit'],4000)
        b['confirmed']=False
        self.assertFalse(scan([a,b],'AMD',200000,now)['confirmed'])
        b['confirmed']=True
        b['fee_fixed']=3000
        self.assertFalse(scan([a,b],'AMD',200000,now)['confirmed'])
if __name__=='__main__': unittest.main()
