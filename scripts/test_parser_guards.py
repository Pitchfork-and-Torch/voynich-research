#!/usr/bin/env python3
"""Parser guards for IVTFF readers (no corpus download required)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from line_position_null import analyse, page_permutation, read_loci


class TestReadLociGuards(unittest.TestCase):
    def test_orphan_continuation_does_not_crash(self) -> None:
        raw = "# comment\n/orphaned continuation with no locus yet\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.txt"
            path.write_text(raw, encoding="latin-1")
            loci = read_loci(str(path))
        self.assertEqual(loci, [])

    def test_continuation_appends_to_prior_locus(self) -> None:
        # IVTFF `/` lines are mid-word wraps: append without inserting a break.
        raw = (
            "<f1r>      <! $Q=A $L=A>\n"
            "<f1r.1,@P0>       alpha.be\n"
            "/ta.delta\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ok.txt"
            path.write_text(raw, encoding="latin-1")
            loci = read_loci(str(path))
        self.assertEqual(len(loci), 1)
        self.assertEqual(loci[0]["tokens"], ["alpha", "beta", "delta"])



class TestPagePermutationGuards(unittest.TestCase):
    def test_empty_l_does_not_divide_by_zero(self) -> None:
        import numpy as np

        rng = np.random.default_rng(0)
        out = page_permutation([], {}, lambda t: t.startswith("qo"), 50, rng)
        self.assertEqual(out["n_L"], 0)
        self.assertIsNone(out["obs_rate"])
        self.assertEqual(out.get("error"), "empty_L")


class TestAnalyseEmptyGuards(unittest.TestCase):
    def test_comment_only_file_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.txt"
            path.write_text("# comment\n", encoding="latin-1")
            res = analyse(str(path))
        self.assertEqual(res["sanity"]["P_tokens"], 0)
        self.assertEqual(res["sanity"]["L_tokens"], 0)
        self.assertIsNone(res["length_matched"]["qo"]["L_obs_rate"])
        self.assertIsNone(res["page_matched"]["expectations"]["qo"]["L_obs_rate"])
        self.assertEqual(res["permutation"]["qo"]["vs_line_initial_P"]["error"], "empty_L")

    def test_labels_without_paragraph_text_do_not_crash(self) -> None:
        raw = "<f1r>      <! $L=A>\n<f1r.1,@Lp>       keerodal\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "labels.txt"
            path.write_text(raw, encoding="latin-1")
            res = analyse(str(path))
        self.assertEqual(res["sanity"]["P_tokens"], 0)
        self.assertEqual(res["sanity"]["L_tokens"], 1)
        self.assertEqual(res["length_matched"]["qo"]["L_obs_rate"], 0.0)
        self.assertIsNone(res["page_matched"]["expectations"]["ok"]["L_obs_rate"])

    def test_small_page_still_scores_label_rate(self) -> None:
        import line_position_null as mod

        raw = (
            "<f1r>      <! $L=A>\n"
            "<f1r.1,@P0>       qoalpha.okbeta\n"
            "<f1r.2,@Lp>       oklabel\n"
        )
        old = mod.N_PERM
        mod.N_PERM = 20
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "both.txt"
                path.write_text(raw, encoding="latin-1")
                res = analyse(str(path))
        finally:
            mod.N_PERM = old
        self.assertEqual(res["sanity"]["P_tokens"], 2)
        self.assertEqual(res["sanity"]["L_tokens"], 1)
        self.assertEqual(res["corpus"]["L"]["ok"]["rate"], 1.0)
        self.assertEqual(res["page_matched"]["expectations"]["ok"]["L_obs_rate"], 1.0)
        self.assertEqual(res["length_matched"]["ok"]["L_obs_rate"], 1.0)
        self.assertNotIn("error", res["permutation"]["ok"]["vs_line_initial_P"])


if __name__ == "__main__":
    unittest.main()
