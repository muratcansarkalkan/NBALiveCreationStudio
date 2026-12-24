import unittest
from nba_live_studio import tuning


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.player=dict(POSITION=0, AGE=18, YEARSEXP=0, OVERALLRTG=82)
        self.cash=dict(game='05', position_factors={'C':100},
                       age_factor_by_experience=[[100]*20],
                       rating_percentage_by_experience=[[50]*20],
                       salary_limits_by_experience=[dict(minimum=100,maximum=1100)],
                       term_weights_by_age_and_rating_group=[[0]*6+[10,20,70]])

    def sample(self, *draws):
        return tuning.generated_expectation(self.cash,self.player,draws)

    def test_2005_exact_boundary_and_rare_six(self):
        self.assertEqual(self.sample(10,0,0),dict(years=1,total_salary_units=570))
        self.assertEqual(self.sample(11,99,0,1,2,3,4,0),dict(years=6,total_salary_units=3480))
        self.assertEqual(self.sample(31,50,*([4]*7))['years'],7)

    def test_later_boundaries_and_short_weight_row(self):
        for game in ('07','08'):
            self.cash['game']=game
            self.assertEqual(self.sample(10,0,0,0,0),dict(years=3,total_salary_units=1767))
            self.cash['term_weights_by_age_and_rating_group'][0][6:]=[45,40,10]
            self.assertEqual(self.sample(99,99,*([4]*5))['total_salary_units'],3065)
            self.assertEqual(tuning.expectation_ranges(self.cash,self.player)[5],(1500,2945,3065))
            self.cash['term_weights_by_age_and_rating_group'][0][6:]=[10,20,70]

    def test_minimum_and_incomplete_draws(self):
        for game in ('05','06','07','08'):
            self.cash['game']=game
            self.cash['rating_percentage_by_experience'][0][16]=50
            with self.assertRaises(ValueError):self.sample(10,20)
            self.cash['rating_percentage_by_experience'][0][16]=0
            self.assertEqual(self.sample(),dict(years=1,total_salary_units=100))
