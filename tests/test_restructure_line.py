"""The restructure paper line (odd/tasks/restructure-line.md, S1-S2, T1).

A new `manifest.LINES` entry, offered by `smith init --kind restructure`, whose
research-state folders are its own topology. Its section contracts, flow template
and skill come in T2 and T3; this file pins only the entry and its topology.
"""

from __future__ import annotations

import unittest

from papersmith.core import init as init_module, manifest

KIND = "restructure"


class RestructureLineEntryTests(unittest.TestCase):
    def test_the_line_is_offered_after_the_shipped_lines(self) -> None:
        self.assertIn(KIND, manifest.PAPER_KINDS)
        self.assertEqual(manifest.PAPER_KINDS[-1], KIND)
        self.assertEqual(manifest.DEFAULT_PAPER_KIND, "experimental")

    def test_the_entry_names_its_own_section_directory_and_flow(self) -> None:
        line = manifest.LINES[KIND]
        self.assertEqual(line.sections_dir, "sections-restructure/")
        self.assertEqual(line.only_prefixes, ("sections-restructure/", "skills/restructure/"))
        self.assertEqual(line.flow_template, "paper-flow-restructure.md.tpl")
        self.assertEqual(line.topology, KIND)
        self.assertEqual(line.shared_sections, ("sections/10-back-matter.md",))

    def test_its_topology_holds_the_rebuilt_tree_and_the_paper(self) -> None:
        topology = init_module.TOPOLOGIES[KIND]
        self.assertIn("restructure", topology.directories)
        self.assertIn("paper", topology.directories)
        self.assertIn("sota-pool", topology.directories)
        self.assertIn("restructure/.gitkeep", topology.gitkeeps)
        self.assertNotIn("experiments", topology.directories)


if __name__ == "__main__":
    unittest.main()
