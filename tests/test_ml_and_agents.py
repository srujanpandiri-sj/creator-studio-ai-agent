import unittest

from core.agent import (
    run_context_retriever_agent,
    run_intent_classifier_agent,
    run_quality_decision_agent,
)
from core.ml_pipeline import analyze_request, clean_and_tokenize, get_evaluation_report


class MlAndMultiAgentTests(unittest.TestCase):
    def test_text_cleaning_removes_stopwords_and_punctuation(self):
        cleaned = clean_and_tokenize("Please write a 30s Instagram Reel script about focus!!")
        self.assertNotIn("please", cleaned["cleaned_tokens"])
        self.assertNotIn("about", cleaned["cleaned_tokens"])
        self.assertIn("reel", cleaned["cleaned_tokens"])
        self.assertIn("script", cleaned["cleaned_tokens"])

    def test_70_20_10_split_and_metrics(self):
        report = get_evaluation_report()
        counts = report["dataset"]["split_counts"]
        self.assertEqual(report["dataset"]["total_samples"], 250)
        self.assertEqual(counts["train"], 175)
        self.assertEqual(counts["validation"], 50)
        self.assertEqual(counts["test"], 25)
        cls_test = report["classification_metrics"]["test"]
        self.assertGreaterEqual(cls_test["accuracy"], 0.85)
        self.assertGreaterEqual(cls_test["f1_macro"], 0.85)
        self.assertGreaterEqual(cls_test["roc_auc_ovr_macro"], 0.90)
        reg_test = report["regression_metrics"]["test"]
        self.assertLess(reg_test["mae"], 1.0)
        self.assertLess(reg_test["rmse"], 1.2)

    def test_agent1_intent_and_agent4_quality_gate(self):
        intent, trace1 = run_intent_classifier_agent(
            "Write a 30s Instagram Reel script about morning discipline.",
            platform="Instagram",
            duration="30-45 sec",
        )
        self.assertEqual(trace1["step"], 1)
        self.assertEqual(intent["detected_intent"], "script_generation")
        self.assertGreater(intent["confidence"], 0.4)

        review, trace4 = run_quality_decision_agent(
            draft_text="# Hook\n0:00-0:04 Visual cue. Beat 1: Start early. CTA: Save this reel for tomorrow morning!",
            profile={"taboos": "clickbait"},
            intent_result=intent,
            mode="studio",
        )
        self.assertEqual(trace4["step"], 4)
        self.assertEqual(review["decision"], "AUTO_SAVE_LIBRARY")
        self.assertGreaterEqual(review["quality_score"], 80)

    def test_analyze_request_shapes(self):
        res = analyze_request("Plan a 5-day posting schedule for YouTube and Instagram")
        self.assertEqual(res["detected_intent"], "weekly_planning")
        self.assertEqual(len(res["normalized_features"]), 5)


if __name__ == "__main__":
    unittest.main()
