import sys
import unittest
from loci_engine.dependency_evidence import inspect_dependencies as inspect


class DependencyEvidenceTests(unittest.TestCase):
    def test_aliases_and_unused_declarations(self):
        r=inspect('import visual.core as v\nfrom audit.helpers import run','[project]\ndependencies=["Image.Engine>=2", "spare-lib"]',module_map={'visual':'image-engine','audit':'audit-bundle'})
        self.assertEqual(r['unconditional_undeclared'],['audit-bundle'])
        self.assertEqual(r['declared_not_observed_in_this_file'],['spare-lib'])
        self.assertEqual(r['declarations']['image-engine'][0]['specifier'],'>=2')
    def test_no_same_name_inference_and_explicit_local(self):
        r=inspect('import widget\nimport own\nfrom .helpers import go','[project]\ndependencies=["widget"]',module_map={},local_modules=['own'])
        self.assertEqual([i['status'] for i in r['imports']],['unmapped','asserted_local','relative_local'])
        self.assertEqual(r['unconditional_undeclared'],[])
    def test_conditional_deferred_and_markers_remain_unknown(self):
        r=inspect('if enabled:\n import seasonal\ndef f():\n import later\nimport marked','[project]\ndependencies=["marked-kit; sys_platform == \'win32\'"]',module_map={'seasonal':'season-kit','later':'later-kit','marked':'marked-kit'})
        self.assertEqual(r['unconditional_undeclared'],[])
        self.assertEqual(len(r['unknowns']),3)
    def test_stdlib_explicit_runtime_only(self):
        self.assertEqual(inspect('import json','',module_map={})['imports'][0]['status'],'unmapped')
        r=inspect('import json','',module_map={},stdlib_runtime=tuple(sys.version_info[:2]))
        self.assertEqual(r['imports'][0]['status'],'runtime_stdlib')
        with self.assertRaises(ValueError):inspect('import json','',module_map={},stdlib_runtime=(2,7))
    def test_dynamic_declarations_not_missing(self):
        r=inspect('import flux','[project]\ndynamic=["dependencies"]',module_map={'flux':'flux-kit'})
        self.assertEqual(r['imports'][0]['status'],'declaration_unknown')
        self.assertEqual(r['unconditional_undeclared'],[])
    def test_no_version_invention_or_pin_resolution(self):
        r=inspect('import marker','[project]\ndependencies=["mark-kit", "mark-kit==2", "mark-kit==3"]',module_map={'marker':'mark-kit'})
        self.assertEqual([x['specifier'] for x in r['declarations']['mark-kit']],['','==2','==3'])
        self.assertNotIn('version',r)
        self.assertTrue(any('conflicting pins' in s for s in r['limitations']))
    def test_reject_ambiguous_mapping_and_invalid_inputs(self):
        with self.assertRaises(ValueError):inspect('','',module_map={'own':'kit'},local_modules=['own'])
        with self.assertRaises(ValueError):inspect('','',module_map={'x':'kit>=2'})
        with self.assertRaises(SyntaxError):inspect('not python !','',module_map={})
