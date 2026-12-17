import unittest
from gkif.evaluation import score
from gkif.common import Invalid


def claim(predicate='USES', passage='p1'):
    return {'passage_id':passage,'subject':'A','subject_kind':'asset','predicate':predicate,
            'object':'B','object_kind':'part','polarity':'positive','modality':'asserted','qualifiers':{}}


def evaluate(gold, claims):
    return score(gold, {'snapshot':gold['snapshot'],'schema_id':gold['schema_id'],'claims':claims})


class EvaluationTests(unittest.TestCase):
    def gold(self, claims, complete=True, unrepresentable=0):
        return {'snapshot':'frozen-fixture','schema_id':'frozen-vocabulary',
                'units':[{'passage_id':'p1','complete':complete,'claims':claims,
                          'unrepresentable_claims':unrepresentable,'annotator':'fixture-author'}]}

    def test_exact_metrics_and_unknown_schema_coverage(self):
        g=self.gold([claim()],unrepresentable=1)
        result=evaluate(g,[claim(),claim(),claim('OWNS')])
        self.assertEqual((result['true_positive'],result['false_positive'],result['false_negative']),(1,1,0))
        self.assertEqual(result['precision'],.5)
        self.assertEqual(result['schema_representability'],.5)

    def test_unlabelled_empty_unit_is_not_a_negative(self):
        result=evaluate(self.gold([],complete=False),[claim()])
        self.assertIsNone(result['precision']);self.assertIsNone(result['recall'])
        self.assertEqual(result['excluded_predictions'],1)

    def test_missed_gold_and_negation_mismatch(self):
        wrong=claim();wrong['polarity']='negative'
        result=evaluate(self.gold([claim()]),[wrong])
        self.assertEqual(result['false_positive'],1);self.assertEqual(result['false_negative'],1)

    def test_gold_unit_cannot_borrow_another_passage(self):
        with self.assertRaises(Invalid):evaluate(self.gold([claim(passage='p2')]),[])


if __name__=='__main__':unittest.main()
