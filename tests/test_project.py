"""Automated test & validation suite for ENSIASD Taroudant ERP project."""

from __future__ import annotations

import ast
import csv
import importlib.util
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


class TestEnsiasdERP(unittest.TestCase):
    def test_01_cleaned_datasets_meet_minimum_requirements(self):
        clean_dir = BASE_DIR / "data" / "cleaned"
        with open(clean_dir / "01_etudiants.csv", encoding="utf-8") as f:
            students = list(csv.DictReader(f))
        with open(clean_dir / "02_professeurs.csv", encoding="utf-8") as f:
            profs = list(csv.DictReader(f))
        with open(clean_dir / "03_modules_filieres.csv", encoding="utf-8") as f:
            mods = list(csv.DictReader(f))

        self.assertGreaterEqual(len(students), 30)
        self.assertGreaterEqual(len(profs), 8)
        unique_mods = {m["Code_Module"] for m in mods}
        unique_fils = {m["Code_Filiere"] for m in mods}
        self.assertGreaterEqual(len(unique_mods), 10)
        self.assertEqual(unique_fils, {"SDIA", "SICS", "MGSI"})

        # Ensure no duplicate CNEs remain
        cnes = [s["CNE"] for s in students]
        self.assertEqual(len(cnes), len(set(cnes)))

    def test_02_grades_are_within_valid_range(self):
        with open(BASE_DIR / "data" / "cleaned" / "07_notes.csv", encoding="utf-8") as f:
            notes = list(csv.DictReader(f))
        self.assertGreater(len(notes), 100)
        for n in notes:
            cc = float(n["Note_CC"])
            ex = float(n["Note_Examen"])
            fn = float(n["Note_Finale"])
            self.assertTrue(0 <= cc <= 20)
            self.assertTrue(0 <= ex <= 20)
            self.assertAlmostEqual(fn, round(0.4 * cc + 0.6 * ex, 2), places=2)

    def test_03_odoo_xml_files_are_well_formed(self):
        xml_files = [
            BASE_DIR / "addons" / "ensiasd_scolarite_ai" / "security" / "ensiasd_security.xml",
            BASE_DIR / "addons" / "ensiasd_scolarite_ai" / "views" / "ensiasd_views.xml",
            BASE_DIR / "addons" / "ensiasd_scolarite_ai" / "views" / "ensiasd_menus.xml",
        ]
        for xf in xml_files:
            ET.parse(xf)

    def test_04_odoo_python_syntax_valid(self):
        py_files = list((BASE_DIR / "addons" / "ensiasd_scolarite_ai").rglob("*.py"))
        self.assertGreaterEqual(len(py_files), 4)
        for pf in py_files:
            ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))

    def test_05_ai_extractive_summarizer_works(self):
        # Load pure-python helper functions without requiring odoo runtime
        src = (BASE_DIR / "addons" / "ensiasd_scolarite_ai" / "models" / "course_material.py").read_text(encoding="utf-8")
        # Extract only up to summarize_course_text to test without odoo package
        snippet = src.split("class EnsiasdCourseMaterial")[0]
        # Remove odoo imports for standalone unit test
        lines = [ln for ln in snippet.splitlines() if not ln.startswith("from odoo")]
        ns: dict = {}
        exec("\n".join(lines), ns)

        sample_course = (
            "Un système ERP (Enterprise Resource Planning) centralise les processus métier d'une organisation. "
            "Dans le cadre d'un établissement universitaire comme l'ENSIASD Taroudant, l'ERP remplace les fichiers Excel dispersés. "
            "Odoo est un ERP modulaire open-source écrit en Python utilisant PostgreSQL comme base de données. "
            "Les modules standards incluent Contacts, Employés et Calendrier pour la gestion des acteurs et des plannings. "
            "La migration des données nécessite une phase de nettoyage, de dédoublonnage et de validation qualité. "
            "Enfin, l'intégration d'un modèle d'intelligence artificielle permet de générer automatiquement des résumés de cours."
        )
        summary, model_used = ns["summarize_course_text"](sample_course, "Systèmes ERP", "Chapitre 1")
        self.assertTrue(len(summary) > 50)
        self.assertIn("•", summary)
        self.assertTrue(bool(model_used))

    def test_quality_accounting(self):
        import json
        from migration.import_to_odoo import load_csv
        stats = json.loads((BASE_DIR / "data/cleaned/quality_report.json").read_text(encoding="utf8"))["stats"]
        for name, counts in stats.items():
            with self.subTest(name=name):
                self.assertTrue((BASE_DIR / "data/raw" / (name + ".xlsx")).exists())
                self.assertEqual(len(load_csv(name + ".csv")), counts["kept"])
                rejected = [r for r in load_csv("rejected_rows.csv") if r["source"] == name + ".xlsx"]
                self.assertEqual(counts["total_raw"], counts["kept"] + len(rejected))
                self.assertEqual(len(rejected), counts["rejected"] + counts["duplicates_removed"])
                fixes = [r for r in load_csv("corrected_rows.csv") if r["source"] == name + ".xlsx"]
                self.assertEqual(counts["corrected"], len(fixes))

    def test_planning(self):
        from itertools import combinations
        from migration.import_to_odoo import load_csv
        catalog = {(r["Code_Module"], r["Code_Filiere"]) for r in load_csv("03_modules_filieres.csv")}
        teachers = {r["ID_Prof"]: r["Modules_Enseignes"].split(", ") for r in load_csv("02_professeurs.csv")}
        for name in ["04_horaires_enseignement", "05_calendrier_controles", "06_calendrier_examens"]:
            rows = load_csv(name + ".csv")
            self.assertEqual(catalog, {(r["Code_Module"], r["Filiere"]) for r in rows})
            for r in rows:
                self.assertLess(r["Heure_Debut"], r["Heure_Fin"])
                if "Jour" in r:
                    self.assertIn(r["Code_Module"], teachers[r["ID_Prof"]])
                    r["people"] = {r["ID_Prof"]}
                else:
                    r["people"] = set(r["Surveillants"].split(", "))
                    self.assertTrue(r["people"] and r["people"] <= teachers.keys())
            for a, b in combinations(rows, 2):
                if a.get("Date", a.get("Jour")) != b.get("Date", b.get("Jour")):
                    continue
                if a["Heure_Debut"] < b["Heure_Fin"] and b["Heure_Debut"] < a["Heure_Fin"]:
                    self.assertNotEqual(a["Filiere"], b["Filiere"])
                    self.assertNotEqual(a["Salle"], b["Salle"])
                    self.assertFalse(a["people"] & b["people"])

    def test_06_import_dry_run(self):
        from migration.import_to_odoo import OdooClient, run_import

        client = OdooClient("http://localhost:8069", "ensiasd_erp", "admin", "admin", dry_run=True)
        counts = run_import(client)
        self.assertEqual(counts["filieres"], 3)
        self.assertGreaterEqual(counts["modules"], 10)
        self.assertGreaterEqual(counts["professeurs"], 8)
        self.assertGreaterEqual(counts["etudiants"], 30)


if __name__ == "__main__":
    unittest.main(verbosity=2)
