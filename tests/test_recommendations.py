"""Related venues must share topics and preserve source evidence."""

import unittest
import gzip
import json
import tempfile
import sqlite3
from pathlib import Path
from unittest.mock import patch

import catalogue
import recommendations
import server
from scripts.refresh_fees import prices
from scripts.prepare_search import build_peer_tables


class RecommendationTests(unittest.TestCase):
    def test_cached_recommendations_do_not_share_mutable_response_rows(self):
        rows, _ = recommendations.recommend(88900)
        expected = rows[0]["recommendation_reason"]
        rows[0]["recommendation_reason"] = "response mutation"
        again, _ = recommendations.recommend(88900)
        self.assertEqual(again[0]["recommendation_reason"], expected)

    def peer_database(self, rows, data):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        with sqlite3.connect(folder / "journals.sqlite3") as connection:
            connection.execute("CREATE TABLE journals (id INTEGER PRIMARY KEY)")
            connection.executemany("INSERT INTO journals VALUES (?)", ((key,) for key in rows))
            build_peer_tables(connection, list(rows.values()), data.get("vocabulary", {}),
                              data.get("peers", {}), data.get("metrics", {}))
        return folder

    def test_stale_search_index_is_rejected_instead_of_silently_using_old_metadata(self):
        catalogue.snapshot.cache_clear()
        try:
            with tempfile.TemporaryDirectory() as folder, patch.object(catalogue, "DATA", Path(folder)):
                path = Path(folder)
                (path / "search.json.gz").write_bytes(gzip.compress(json.dumps({"version":1,"sources":{"catalogue":"old","topics":"ok"}}).encode()))
                (path / "manifest.json").write_text(json.dumps({"files":{"catalogue":{"sha256":"new"},"topics":{"sha256":"ok"}}}))
                with self.assertRaises(ValueError):
                    catalogue.snapshot("search")
        finally:
            catalogue.snapshot.cache_clear()

    def test_combustion_query_retains_its_domain_when_pdf_also_matches_other_fields(self):
        rows, _ = server.search_prepared("ml, pasr, pdf")
        self.assertTrue(rows)
        self.assertTrue(all("pasr" in row["profile_keywords"] for row in rows))
        self.assertIn(91703, {row["jufo_id"] for row in rows})
    def test_fee_prices_validate_currency_amount_and_conflicts(self):
        self.assertEqual(prices({"apc_prices":[{"price":0,"currency":"EUR"},{"price":False,"currency":"USD"},
                                               {"price":-1,"currency":"GBP"},{"price":3,"currency":"bad"}]}),
                         [{"currency":"EUR","amount":0}])
        self.assertEqual(prices({"apc_prices":[{"price":1,"currency":"EUR"},{"price":2,"currency":"EUR"}]}), [])
        self.assertEqual(prices({"apc_paid":{"value":20}}), [])

    def test_list_prices_and_aalto_support_remain_separate(self):
        row = catalogue.hydrate(catalogue.search_titles("AECS")[0])[0]
        server.add_publishing_models([row])
        self.assertIn({"currency":"EUR","amount":1790}, row["apc"]["prices"])
        self.assertNotIn("agreement", row)
        self.assertEqual(row["apc"]["snapshot_date"], "2026-10-14")
    def test_shipped_aecs_peers_include_thematically_close_journals_across_levels(self):
        rows, notice = recommendations.recommend(88900)
        self.assertIsNone(notice)
        ids = [row["jufo_id"] for row in rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 14)
        self.assertTrue({53760, 53762, 53763, 65455} <= set(ids[:6]))
        self.assertTrue({88900, 60428}.isdisjoint(ids))
        self.assertEqual({row["level"] for row in rows if row["level"] is not None}, {1, 2, 3})
        self.assertGreater(ids.index(53760), ids.index(53762))
        self.assertNotIn(65559, ids)  # Progress in Energy and Combustion Science
        for row in rows:
            self.assertTrue(row["is_active"])
            self.assertTrue(row["recommendation_reason"])

    def test_shipped_nature_results_distinguish_flagship_and_megajournal_peers(self):
        nature, _ = recommendations.recommend(63759)
        reports, _ = recommendations.recommend(71431)
        self.assertEqual([row["jufo_id"] for row in nature], [66851])  # Science
        reports_ids = [row["jufo_id"] for row in reports]
        self.assertIn(65163, reports_ids[:6])  # PLOS ONE
        self.assertTrue({63759, 63766}.isdisjoint(reports_ids))  # Nature, Nature Communications

    def test_missing_standing_is_not_a_zero_or_a_peer_promise(self):
        rows = {1: {"jufo_id": 1, "level": None, "is_active": True}}
        with patch.object(catalogue, "DATA", self.peer_database(rows, {})):
            self.assertEqual(recommendations.recommend(1)[0], [])
            with self.assertRaises(KeyError):
                recommendations.recommend(2)

    def test_peer_ranking_balances_topics_citedness_field_ranks_and_explicit_jufo_zero(self):
        rows = {key: {"jufo_id": key, "level": level, "is_active": key != 7}
                for key, level in enumerate((1, 1, 3, None, 1, 1, 1, 2, 0, 1, 1, 1, 1, 1), start=1)}
        peers = {key: {"t": 1} for key in rows}
        peers.update({5: {"u": 1}, 11: {"t": 0.5, "u": 0.5}, 14: {"t": 0.1, "u": 0.9}})
        ranks = {key: (2, 30) for key in rows if key != 12}
        ranks.update({6: (4, 80), 10: (2, 45)})
        data = {
            "metrics": {str(key): {"score": 30 if key == 13 else 4,
                                   "fields": [{"id": "f", "quartile": quartile, "rank": rank, "total": 100}]}
                        for key, (quartile, rank) in ranks.items()},
            "peers": peers,
            "vocabulary": {"t": ["Shared topic"], "u": ["Unrelated topic"]},
        }
        database = self.peer_database(rows, data)
        with patch.object(catalogue, "DATA", database):
            peers, notice = recommendations.recommend(1)
            self.assertIsNone(notice)
            self.assertEqual([row["jufo_id"] for row in peers], [2, 3, 4, 8, 10, 9, 6, 11, 12])
            self.assertIsNone(peers[2]["level"])
            self.assertTrue(recommendations.recommend(12)[0])

            with sqlite3.connect(database / "journals.sqlite3") as connection:
                indexed = list(recommendations.peer_records(connection, 1, {"t": 1}))
                self.assertNotIn(5, [row[0] for row in indexed])
                connection.execute("DROP TABLE peer_postings")
            recommendations.cached_peers.cache_clear()
            self.assertEqual(recommendations.recommend(1), (peers, notice))

    def test_peer_lookup_does_not_load_search_or_profile_snapshots(self):
        with patch.object(catalogue, "snapshot", side_effect=AssertionError("No bulk parsing on peer lookup")):
            self.assertEqual(len(recommendations.recommend(60428)[0]), 24)

    def test_recommendation_route_returns_filterable_results_past_the_first_twelve(self):
        handler = server.Handler.__new__(server.Handler)
        handler.path = "/api/recommend?id=60428"
        with patch.object(handler, "send_json") as response:
            handler.do_GET()
        status, data = response.call_args.args
        self.assertEqual(status, 200)
        rows = data["results"]
        self.assertEqual(len(rows), 24)
        self.assertFalse(any(row.get("level") in (2, 3) for row in rows[:12]))
        self.assertIn(58655, {row["jufo_id"] for row in rows[12:] if row.get("level") == 2})

    def test_research_keywords_discover_alternatives_beyond_default_neighbors(self):
        handler = server.Handler.__new__(server.Handler)
        handler.path = "/api/recommend?id=88900&keywords=CFD%2C+ML%2C+turbulence"
        with patch.object(handler, "send_json") as response:
            handler.do_GET()
        status, data = response.call_args.args
        self.assertEqual(status, 200)
        rows = {row["jufo_id"]: row for row in data["results"]}
        self.assertNotIn(88900, rows)
        self.assertIn("CFD", rows[53957]["profile_keywords"])

    def test_broad_keyword_keeps_aecs_alternatives_in_scope(self):
        handler = server.Handler.__new__(server.Handler)
        handler.path = "/api/recommend?id=88900&keywords=ML"
        with patch.object(handler, "send_json") as response:
            handler.do_GET()
        status, data = response.call_args.args
        self.assertEqual(status, 200)
        ids = {row["jufo_id"] for row in data["results"]}
        self.assertIn(91703, ids)  # Energy and AI
        self.assertTrue({54350, 81983}.isdisjoint(ids))  # Drug design and learning analytics

    def test_article_evidence_respects_reference_scope(self):
        handler = server.Handler.__new__(server.Handler)
        handler.path = "/api/recommend?id=88900&keywords=ML&mode=articles"
        items = [
            {"title": ["Machine learning example"], "container-title": [title], "ISSN": [issn], "DOI": doi}
            for title, issn, doi in (
                ("Engineering Applications of Computational Fluid Mechanics", "1997-003X", "10.1/example"),
                ("Current Computer-Aided Drug Design", "1573-4099", "10.2/example"),
                ("Applications in Energy and Combustion Science", "2666-352X", "10.3/example"),
            )
        ]
        with (patch.object(server, "download", return_value=json.dumps({"message": {"items": items}})),
              patch.object(handler, "send_json") as response):
            handler.do_GET()
        status, data = response.call_args.args
        self.assertEqual(status, 200)
        self.assertEqual([row["jufo_id"] for row in data["results"]], [70370])
        self.assertEqual(data["results"][0]["examples"][0]["doi"], "10.1/example")

    def test_combined_search_favors_explicit_combustion_and_flow_topics(self):
        rows, is_topic = server.search_prepared("ml, cfd, combustion")
        self.assertTrue(is_topic)
        first_six = {row["jufo_id"] for row in rows[:6]}
        self.assertTrue({77464, 53763, 88900} <= first_six)
        self.assertTrue(all("powder" not in row["title"].casefold() for row in rows[:6]))

    def test_runtime_search_uses_compiled_indices_and_loads_only_matching_details(self):
        catalogue.index.cache_clear()
        catalogue.topic_index.cache_clear()
        original = catalogue.snapshot
        def prepared_only(name):
            self.assertNotIn(name, {"catalogue", "topics"})
            return original(name)
        with patch.object(catalogue, "snapshot", side_effect=prepared_only):
            rows, _ = server.search_prepared("0045-7930")
            rows[0]["recommendation_reason"] = "Preserved evidence"
            result = catalogue.hydrate(rows)[0]
            self.assertEqual(result["recommendation_reason"], "Preserved evidence")
            self.assertIn("2026", result["level_history"])
            self.assertIn("license", result["external"])
            self.assertTrue(server.search_prepared("ml, sgs")[0])

    def test_probability_density_function_requires_fluid_or_combustion_context(self):
        self.assertEqual(server.keyword_topics("pdf"), {"pdf": "pdf"})
        topics = server.keyword_topics("ML, PaSR, PDF")
        self.assertEqual(topics["probability density function"], "PDF")

    def test_recommendation_route_rejects_bad_and_unknown_identifiers(self):
        handler = server.Handler.__new__(server.Handler)
        for query, expected in (("-1", 400), ("1 OR 1", 400), ("123456789", 400), ("99999999", 404),
                                ("99999999&keywords=CFD", 404), ("88900&keywords=" + "a" * 161, 400)):
            handler.path = "/api/recommend?id=" + query
            with patch.object(handler, "send_json") as response:
                handler.do_GET()
            self.assertEqual(response.call_args.args[0], expected)


if __name__ == "__main__":
    unittest.main()
