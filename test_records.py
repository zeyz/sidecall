import unittest
from records import result,capture
class History(unittest.TestCase):
    def test_scoring(self):
        e=dict(id='1',status={'type':dict(name='STATUS_FINAL',completed=True)},competitions=[{'competitors':[dict(team=dict(displayName=n),score=str(s)) for n,s in [('A',100),('B',97)]]}])
        c=dict(id='1',teams=['A','B'],kind='Spread',line='-3',name='A',start=20,sources=[['site','url','Jane Doe']])
        rows=[]
        capture(rows,[c],10)
        capture(rows,[dict(c,line='-4')],11)
        capture(rows,[dict(c,id='2')],21)
        self.assertEqual(len(rows),1)
        self.assertEqual(result(rows[0],e),'P')
        for k,line,team,expected in [('Spread','-3.5','A','L'),('Spread','+3.5','B','W'),('Total','Over 197.5','','L'),('Total','Under 197.5','','W'),('Winner','','B','L')]:
            self.assertEqual(result(dict(c,kind=k,line=line,name=team),e),expected)
        e['status']['type']['completed']=False
        self.assertIsNone(result(c,e))
        e['status']['type']['name']='STATUS_POSTPONED'
        self.assertEqual(result(c,e),'V')
