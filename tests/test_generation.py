import copy
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from generate_reports import validate_output
from report_store import REPORT_LABELS

class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.items=[dict(kind='day',start='2030-01-01',end='2030-01-01')]
        self.evidence={'a':{'date':'2030-01-01'},'b':{'date':'2030-01-01'},'old':{'date':'2029-12-31'}}
        sections={k:'先整理需要確認的事情，再用具體的方式表達想法。' for k in REPORT_LABELS}
        sections['幸運色']='灰藍色作為象徵，提醒自己清楚表達。'
        sections['幸運香氣']='茶香木質調，以茶葉與雪松作為沉穩表達的象徵。'
        self.value={'reports':[dict(kind='day',sections=sections,evidence_ids=['a','b'],date_notes=[])]}
    def test_valid(self):
        self.assertEqual(len(validate_output(self.value,self.items,self.evidence)),1)
    def test_sampling_time_leakage(self):
        self.value['reports'][0]['sections']['總體']='每天中午適合處理重要的事情並完成工作。'
        with self.assertRaises(ValueError):validate_output(self.value,self.items,self.evidence)
    def test_wrong_period_evidence(self):
        self.value['reports'][0]['evidence_ids']=['a','old']
        with self.assertRaises(ValueError):validate_output(self.value,self.items,self.evidence)
    def test_duplicate_period(self):
        self.value['reports'].append(copy.deepcopy(self.value['reports'][0]))
        with self.assertRaises(ValueError):validate_output(self.value,self.items,self.evidence)

    def test_fragrance_required_for_new_generation(self):
        del self.value['reports'][0]['sections']['幸運香氣']
        with self.assertRaises(ValueError):
            validate_output(self.value,self.items,self.evidence)

    def test_fragrance_must_be_symbolic(self):
        self.value['reports'][0]['sections']['幸運香氣']='茶香木質調，配合茶葉與雪松的香氣。'
        with self.assertRaises(ValueError):
            validate_output(self.value,self.items,self.evidence)

    def test_shared_card_length(self):
        self.value['reports'][0]['sections']['幸運香氣']='象徵'+'香氣'*55
        with self.assertRaises(ValueError):
            validate_output(self.value,self.items,self.evidence)
