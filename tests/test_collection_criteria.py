import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import collection_criteria  # noqa: E402


class CollectionCriteriaDocTest(unittest.TestCase):
    def test_doc_matches_settings(self):
        expected = collection_criteria.build()
        current = collection_criteria.DOC_PATH.read_text(encoding="utf-8")
        self.assertEqual(
            current, expected,
            "수집 설정이 바뀌었습니다. python -m scripts.collection_criteria 로 docs/newsletter-collection.md를 갱신하세요.",
        )


if __name__ == "__main__":
    unittest.main()
