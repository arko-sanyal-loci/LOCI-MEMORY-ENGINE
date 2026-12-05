from hashlib import sha256
import json
from pathlib import Path
import unittest

from loci_engine.offline_model_profiles import load_profiles


RAW = (Path(__file__).parents[1] / "docs" / "model-profiles-v1.json").read_bytes()


class OfflineModelProfilesTests(unittest.TestCase):
    def test_exact_pin_and_offline_names(self):
        p = load_profiles(RAW, sha256(RAW).hexdigest())
        self.assertEqual([p[i].name for i in ("canvas", "froge", "arc")],
                         ["Canvas", "Froge", "Arc"])
        with self.assertRaises(ValueError):
            load_profiles(RAW + b" ", sha256(RAW).hexdigest())

    def test_services_models_and_repos_have_distinct_namespaces(self):
        p = load_profiles(RAW, sha256(RAW).hexdigest())
        names = {profile.workspace_id(repo, model * 64, lane="small" if profile.key == "froge" else None)
                 for profile in p.values() for repo in ("repo-one", "repo-two") for model in "ab"}
        self.assertEqual(len(names), 12)
        self.assertNotEqual(p["froge"].workspace_id("repo", "a" * 64, lane="small"),
                            p["froge"].workspace_id("repo", "a" * 64, lane="coder"))
        with self.assertRaises(ValueError):
            p["canvas"].workspace_id("../private", "a" * 64)

    def test_self_granted_authority_rejected_even_with_matching_pin(self):
        p = json.loads(RAW)
        p["profiles"][0]["permissions"] = ["read-any-profile"]
        raw = json.dumps(p).encode()
        with self.assertRaises(ValueError):
            load_profiles(raw, sha256(raw).hexdigest())
        duplicate = b'{"schema":"billo-model-profiles-v1","schema":"bad","profiles":[]}'
        with self.assertRaises(ValueError):
            load_profiles(duplicate, sha256(duplicate).hexdigest())
