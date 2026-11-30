"""Live checks against Wikipedia and MediathekViewWeb: the sources are reachable and still parse.

These tests need network access and break when a source changes its format, so they are
not part of any automatic run. Start them with: python -m unittest discover -s tests -t .
"""
import unittest

from resources.lib import infocache, mediathek, structure


class LiveSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seasons = infocache.fetch()
        cls.episodes = mediathek.fetch()

    def test_wikipedia_lists_seasons_and_episodes(self):
        self.assertGreaterEqual(len(self.seasons), 7)
        for season in self.seasons:
            self.assertTrue(season["episodes"])
            for ep in season["episodes"]:
                self.assertTrue(ep["title"])
                self.assertGreater(ep["kika_nr"], 0)

    def test_mediathek_lists_episodes_with_video_urls(self):
        self.assertGreaterEqual(len(self.episodes), 50)
        shaun = [e for e in self.episodes if e["is_shaun_topic"]]
        self.assertGreaterEqual(len(shaun), 50)
        for ep in shaun:
            self.assertTrue(structure.pick_url(ep["sources"], "medium"), ep["title"])

    def test_structure_matches_episodes_to_seasons(self):
        data = structure.build({"seasons": self.seasons}, {"episodes": self.episodes})
        available = [e for s in data["seasons"] for e in s["episodes"] if e["available"]]
        self.assertGreaterEqual(len(available), 50)


if __name__ == "__main__":
    unittest.main()
