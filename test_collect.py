import unittest
from unittest.mock import patch
import collect as c
class Board(unittest.TestCase):
    def setUp(self):
        c.games=[dict(id='123',league='NBA',start=100,teams=[('Orlando Magic',{'magic','orlando','orlando magic'}),('Brooklyn Nets',{'brooklyn','nets'})])]
    def test_articles(self):
        url='https://pickdawgz.com/nba-picks/magic-vs-nets-prediction-12-18-2026-nba-picks-today/'
        with patch.object(c,'get',return_value="<h3>Peter Tran's Pick: Orlando -3.5</h3>"):
            row=c.article('PickDawgz',url)
        self.assertEqual(row[1:4],('Spread','Orlando Magic','-3.5'))
        self.assertEqual(len(c.aggregate([row,row])[0]['sources']),1)
        self.assertEqual(c.aggregate([row,(*row[:3],'-2.5',*row[4:])]),[])
    def test_filters(self):
        for bad in ['Nets to win first half','Nets +4.5 & over','Yesterday Magic ML','Magic team total','Orlando -110']:
            self.assertIsNone(c.match(c.games,'',bad))
        self.assertEqual(c.match(c.games,'','Magic ML')[1],'Winner')
        self.assertEqual(c.match(c.games,'Nets vs Magic','Over 220.5')[1],'Total')
        self.assertIsNone(c.match(c.games*2,'','Magic ML'))
