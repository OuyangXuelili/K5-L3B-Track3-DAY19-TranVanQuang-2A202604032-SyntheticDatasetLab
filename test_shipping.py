import unittest
from dataclasses import replace

from dataset import derive, run_seed
from shipping import Offer, Order, reference_actions, reset, step


class VerifierTests(unittest.TestCase):
    def setUp(self):
        self.order = Order(8, True, (Offer("A", 7, True, 10), Offer("B", 8, True, 20),
                                     Offer("C", 12, False, 14)))

    def test_exact_capacity_allowed_and_underweight_rejected(self):
        self.assertEqual(step(self.order, "B"), (True, "cheapest_feasible"))
        self.assertEqual(step(self.order, "A"), (False, "overweight"))

    def test_temperature_and_abstention(self):
        self.assertEqual(step(self.order, "C"), (False, "cold_storage_missing"))
        self.assertEqual(step(self.order, "X"), (False, "feasible_offer_exists"))
        self.assertEqual(step(replace(self.order, kg=20), "X"), (True, "no_offer_feasible"))

    def test_entire_answer_is_one_action(self):
        for candidate in ["A or B or C or X", "B\nA", "B since it is cheaper", "", None, "Ｂ"]:
            with self.subTest(candidate=candidate):
                self.assertEqual(step(self.order, candidate), (False, "invalid_action"))
        self.assertEqual(step(self.order, " B\n"), (True, "cheapest_feasible"))

    def test_ties_and_nonoptimal_choices(self):
        order = Order(4, False, (Offer("A", 5, True, 22), Offer("B", 4, False, 12),
                                 Offer("C", 6, True, 12)))
        self.assertEqual(reference_actions(order), {"B", "C"})
        for label in "BC":
            self.assertTrue(step(order, label)[0])
        self.assertEqual(step(order, "A"), (False, "not_cheapest"))

    def test_generated_orders_agree_with_reference(self):
        for seed in range(300):
            order = reset(seed)
            self.assertEqual(order, reset(seed))
            self.assertEqual({label for label in "ABCX" if step(order, label)[0]}, reference_actions(order))
            self.assertEqual(len(reference_actions(order)), 2 if seed % 4 == 2 else 1)


class DatasetTests(unittest.TestCase):
    def setUp(self):
        task = 102
        labels = sorted(reference_actions(reset(task)))
        actions = [labels[0], labels[0], labels[1], "X"]
        self.rows = []
        for trial, action in enumerate(actions):
            passed, reason = step(reset(task), action)
            self.rows.append(dict(task_seed=task, trial=trial, sample_seed=run_seed(task, trial),
                                  action=action, passed=passed, reason=reason))

    def test_dedup_only_identical_successes(self):
        kept, rejected, stats = derive(self.rows, 102, 1, 4)
        self.assertEqual([r["trial"] for r in kept], [0, 2])
        self.assertEqual([r["trial"] for r in rejected], [3])
        self.assertEqual(stats["passed"], 3)
        self.assertEqual(stats["duplicate_pass_removed"], 1)
        self.assertEqual(stats["task_mixed"], 1)

    def test_audit_rejects_missing_duplicate_or_forged_run(self):
        for bad in [self.rows[:-1], self.rows + [self.rows[0]],
                    [dict(self.rows[0], passed=False), *self.rows[1:]],
                    [dict(self.rows[0], reason="made_up"), *self.rows[1:]]]:
            with self.assertRaises(ValueError):
                derive(bad, 102, 1, 4)


if __name__ == "__main__":
    unittest.main()
