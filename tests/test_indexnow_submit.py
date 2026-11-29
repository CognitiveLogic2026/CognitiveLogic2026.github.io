import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("indexnow_submit", ROOT / "scripts/indexnow-submit.py")
indexnow = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(indexnow)


class IndexNowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.urls = indexnow.current_sitemap_urls(ROOT / "sitemap.xml", ROOT)

    def test_key_and_public_key_file(self):
        self.assertRegex(indexnow.KEY, re.compile(r"^[A-Za-z0-9-]{8,128}$"))
        self.assertEqual((ROOT / f"{indexnow.KEY}.txt").read_text(), indexnow.KEY + "\n")

    def test_strategic_sitemap_excluded_page(self):
        mapped, fallback = indexnow.map_files(
            ["resources/research-notes/index.html"],
            ROOT,
            self.urls,
        )
        self.assertFalse(fallback)
        self.assertEqual(len(mapped), 0)

    def test_current_file_mappings(self):
        paths = [
            "index.html", "qen/index.html", "framework.html", "academia/index.html",
            "resources/index.html",
            "case-studies/index.html",
            "manifesto-verita-verificabile/index.html",
        ]
        mapped, fallback = indexnow.map_files(paths, ROOT, self.urls)
        self.assertFalse(fallback)
        self.assertEqual(len(mapped), len(paths))
        self.assertIn("https://cognitivelogic.it/", mapped)
        self.assertIn("https://cognitivelogic.it/manifesto-verita-verificabile/", mapped)

    def test_migrated_editorial_pages_are_excluded(self):
        paths = [
            'brief/index.html',
            'brief/ai-data-center-boom-evidence/index.html',
            'brief/dal-dato-alla-decisione/index.html',
            'brief/manifesto-del-linguaggio/index.html',
            'brief/numero-zero/index.html',
            'international-watch/index.html',
            'international-watch/agente-ia-data-breach-aepd/index.html',
            'international-watch/agentic-coding-trends-anthropic/index.html',
            'international-watch/agricoltura-circolare-istat-53-7-claim-verificabile/index.html',
            'international-watch/ai-act-en-18286-sistema-evidenze/index.html',
            'international-watch/ai-decision-rights-verifiable-evidence/index.html',
            'international-watch/audit-volontario-frontier-ai-white-house-accord/index.html',
            'international-watch/bolkestein-spiagge-corte-ue-gare/index.html',
            'international-watch/caio-cto-responsabilita-governance-ai/index.html',
            'international-watch/california-ai-kill-switch-verifiable-governance/index.html',
            'international-watch/california-ai-kill-switch-verifiable-governance/en/index.html',
            'international-watch/concessioni-balneari-2027-prima-del-bando/index.html',
            'international-watch/concessioni-balneari-anci-standard-evidenze/index.html',
            'international-watch/concessioni-balneari-consiglio-stato-6539-2026/index.html',
            'international-watch/data-center-ai-europa-energia-territorio-sovranita/index.html',
            'international-watch/data-center-italia-rete-elettrica-capacita-reale/index.html',
            'international-watch/distributed-ai-agent-incidents-governance/index.html',
            'international-watch/eu-ai-act-article-50-transparency-guidelines/index.html',
            'international-watch/europe-ai-readiness-observatory-2026/index.html',
            'international-watch/frontier-ai-governance-demis-hassabis/index.html',
            'international-watch/hormuz-aperto-cosa-sappiamo/index.html',
            'international-watch/hti-5-health-ai-evidence/index.html',
            'international-watch/ico-foundation-model-salvaguardie-evidenze/index.html',
            'international-watch/indennizzo-concessionario-uscente-perizia-asseverata/index.html',
            'international-watch/iw-001-iran-stretto-hormuz/index.html',
            'international-watch/iw-002-data-center-ai-europa/index.html',
            'international-watch/iw-003-bolkestein-concessioni-balneari/index.html',
            'international-watch/nist-agent-identity-mandato-evidenze/index.html',
            'international-watch/openai-disclosure-disallineamento-governance/index.html',
            'international-watch/rimini-27-concessioni-38-domande/index.html',
            'international-watch/uk-ai-safety-autonomia-evidenze/index.html',
            'resources/documents/bolkestein-egea-benchmark/index.html',
            'resources/documents/concessioni-balneari-criteri-agcm/index.html',
            'resources/documents/osservatorio-bolkestein/index.html',
        ]
        mapped, fallback = indexnow.map_files(paths, ROOT, self.urls)
        self.assertEqual(mapped, [])
        self.assertFalse(fallback)

    def test_retired_coste360_pages_are_excluded(self):
        paths = [
            "coste360.html",
            "case-studies/coste360/index.html",
            "resources/documents/coste360-ea-001/index.html",
        ]
        mapped, fallback = indexnow.map_files(paths, ROOT, self.urls)
        self.assertEqual(mapped, [])
        self.assertFalse(fallback)
        self.assertFalse(any("coste360" in url for url in self.urls))

    def test_legacy_noindex_and_404_excluded(self):
        mapped, fallback = indexnow.map_files(
            ["case-studies.html", "privacy.html", "404.html", "services.html"], ROOT, self.urls
        )
        self.assertFalse(fallback)
        self.assertEqual(mapped, [])
        self.assertNotIn("https://cognitivelogic.it/privacy.html", self.urls)

    def test_external_and_noncanonical_urls_rejected(self):
        for url in (
            "https://example.com/", "http://cognitivelogic.it/",
            "https://www.cognitivelogic.it/", "https://cognitivelogic.it/x?draft=1",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                indexnow.validate_url(url)

    def test_public_asset_does_not_trigger_sitemap_fallback(self):
        mapped, fallback = indexnow.map_files(["css/style.css"], ROOT, self.urls)
        self.assertEqual(mapped, [])
        self.assertFalse(fallback)

    def test_internal_and_runtime_changes_are_ignored(self):
        mapped, fallback = indexnow.map_files(
            ["tests/test_api.py", "main.py", "qen-sovereign/runtime.js", "source_retrieval.py"],
            ROOT, self.urls,
        )
        self.assertEqual(mapped, [])
        self.assertFalse(fallback)

    def test_hidden_and_unsafe_paths_are_ignored(self):
        mapped, fallback = indexnow.map_files(
            [".github/workflows/indexnow.yml", "../index.html", "/index.html"], ROOT, self.urls
        )
        self.assertEqual(mapped, [])
        self.assertFalse(fallback)

    def test_payload_is_valid_json_and_bounded(self):
        payload = indexnow.build_payload(self.urls[:2])
        decoded = json.loads(json.dumps(payload))
        self.assertEqual(decoded["keyLocation"], indexnow.KEY_LOCATION)
        self.assertLessEqual(len(decoded["urlList"]), indexnow.MAX_BATCH_SIZE)


if __name__ == "__main__":
    unittest.main()
