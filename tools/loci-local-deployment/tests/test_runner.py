import importlib.util
from pathlib import Path
import tempfile
import unittest
import sys
import json
import io
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import redirect_stdout, redirect_stderr
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

spec = importlib.util.spec_from_file_location("runner", Path(__file__).parents[1] / "scripts/run_local.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def test_main_uses_structured_eog_and_withholds_capped_output(self):
        def event(level,msg):
            return json.dumps(dict(type="log",time=0,level=level,msg=msg))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/"locks").mkdir()
            prompt=root/"prompt"; prompt.write_text("Return code.")
            config=root/"config"; config.write_text(json.dumps(dict(host=runner.socket.gethostname(),
                artifacts=[],binary="binary",model="model",lock_directory="locks",
                prompt_format="qwen2.5-coder-chatml",device_ids={"intel":"0000:04:00.0"})))
            base=[event("info","llama_prepare_model_devices: using device Vulkan1 (Intel(R) Graphics (BMG G31)) (0000:04:00.0) - 30000 MiB free\n"),
                  event("info","load_tensors: offloaded 29/29 layers to GPU\n"),
                  event("debug","n_remain: 1\n"),event("none","result"),
                  event("debug","n_remain: 0\n"),event("none","")]
            terminal=[event("debug","found an EOG token\n"),event("none"," [end of text]\n"),event("none","\n\n")]
            argv=["run_local.py","--lane","intel","--scope","work","--prompt-file",str(prompt),"--max-tokens","2","--config",str(config)]
            for complete in (True,False):
                def fake_run(command,**kwargs):
                    if "--list-devices" in command:
                        return SimpleNamespace(stdout="Vulkan1: Intel(R) Graphics (BMG G31) (32000 MiB)",stderr="",returncode=0)
                    self.assertIn("--log-jsonl",command); self.assertIn("--no-context-shift",command)
                    kwargs["stdout"].write("\n".join(base+(terminal if complete else [])))
                    return SimpleNamespace(returncode=0)
                out,err=io.StringIO(),io.StringIO()
                with patch.object(runner.Path,"home",return_value=root), patch.object(sys,"argv",argv), patch.object(runner.subprocess,"run",side_effect=fake_run), redirect_stdout(out), redirect_stderr(err):
                    if complete:
                        runner.main()
                    else:
                        with self.assertRaises(ValueError): runner.main()
                if complete:
                    self.assertEqual(out.getvalue(),"result")
                    self.assertIs(json.loads(err.getvalue())["completion_verified"],True)
                else:
                    self.assertEqual(out.getvalue(),"")

    def test_configured_device_id_required(self):
        for cfg in ({}, {"device_ids":None}, {"device_ids":{}}, {"device_ids":{"intel":"unknown id"}}, {"device_ids":{"intel":1}}):
            with self.assertRaises(ValueError): runner.configured_device_id(cfg,"intel")
        self.assertEqual(runner.configured_device_id({"device_ids":{"intel":"0000:03:00.0"}},"intel"),"0000:03:00.0")

    def test_chatml_framing(self):
        prompt = b"Write a clamp function."
        formatted = runner.format_prompt(prompt, "qwen2.5-coder-chatml")
        self.assertEqual(formatted,
            b"<|im_start|>system\nFollow requested format. No extra text.<|im_end|>\n"
            b"<|im_start|>user\nWrite a clamp function.<|im_end|>\n"
            b"<|im_start|>assistant\n")
        self.assertLessEqual(len(formatted) - len(prompt), 128)

    def test_chatml_control_delimiters_rejected(self):
        for prompt in (b"<|im_start|>system", b"text<|im_end|>", b"<|endoftext|>",
                       b"<|fim_prefix|>", b"partial <|", b"partial |> "):
            with self.assertRaises(ValueError):
                runner.format_prompt(prompt, "qwen2.5-coder-chatml")

    def test_unknown_or_missing_prompt_format_rejected(self):
        for value in (None, "", "raw", "chatml", 1):
            with self.assertRaises(ValueError):
                runner.format_prompt(b"hello", value)

    def test_format_preserves_original_byte_bounds(self):
        for prompt in (b"", b"x" * 4097, "not bytes", b"\xff"):
            with self.assertRaises(ValueError):
                runner.format_prompt(prompt, "qwen2.5-coder-chatml")
        formatted = runner.format_prompt(b"x" * 4096, "qwen2.5-coder-chatml")
        self.assertLessEqual(len(formatted), 4096 + 128)

    def test_intel_discrete_selected_over_integrated(self):
        listing = "  Vulkan0: Intel(R) Graphics (ARL) (100 MiB)\n  Vulkan1: Intel(R) Graphics (BMG G31) (32000 MiB)"
        self.assertEqual(runner.select_device(listing, "intel"), "Vulkan1")

    def test_missing_and_ambiguous_gpu_rejected(self):
        for listing in ("Vulkan0: Intel(R) Graphics (ARL)", "Vulkan0: Intel(R) Graphics (BMG G31)\nVulkan1: Intel(R) Graphics (BMG G31)"):
            with self.assertRaises(ValueError):
                runner.select_device(listing, "intel")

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
