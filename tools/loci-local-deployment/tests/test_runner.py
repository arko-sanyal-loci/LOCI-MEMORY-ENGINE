import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("runner", Path(__file__).parents[1] / "scripts/run_local.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def test_intel_discrete_selected_over_integrated(self):
        listing = "  Vulkan0: Intel(R) Graphics (ARL) (100 MiB)\n  Vulkan1: Intel(R) Graphics (BMG G31) (32000 MiB)"
        self.assertEqual(runner.select_device(listing, "intel"), "Vulkan1")

    def test_missing_and_ambiguous_gpu_rejected(self):
        for listing in ("Vulkan0: Intel(R) Graphics (ARL)", "Vulkan0: Intel(R) Graphics (BMG G31)\nVulkan1: Intel(R) Graphics (BMG G31)"):
            with self.assertRaises(ValueError):
                runner.select_device(listing, "intel")

    def test_wrong_device_or_partial_offload_rejected(self):
        for log in ("using device Vulkan0 (Intel(R) Graphics (ARL))\noffloaded 29/29 layers to GPU",
                    "using device Vulkan1 (Intel(R) Graphics (BMG G31))\noffloaded 28/29 layers to GPU"):
            with self.assertRaises(ValueError):
                runner.verify_placement(log, "Vulkan1", "intel")

    def test_full_expected_placement_accepted(self):
        runner.verify_placement("using device Vulkan1 (Intel(R) Graphics (BMG G31))\noffloaded 29/29 layers to GPU", "Vulkan1", "intel")

    def test_prompt_symlink_and_oversize_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "prompt"
            path.write_text("hello")
            link = Path(d) / "link"
            link.symlink_to(path)
            with self.assertRaises(OSError):
                runner.read_prompt(link)
            path.write_bytes(b"x" * 4097)
            with self.assertRaises(ValueError):
                runner.read_prompt(path)

    def test_empty_prompt_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "empty"
            path.touch()
            with self.assertRaises(ValueError):
                runner.read_prompt(path)


if __name__ == "__main__":
    unittest.main()
