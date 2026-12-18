"""Import cleaned ENSIASD datasets into Odoo via XML-RPC.

Maps cleaned CSV records from data/cleaned/ into:
- Standard Odoo modules: res.partner (Contacts), hr.employee (Employés), calendar.event (Calendrier)
- Custom module: ensiasd.filiere, ensiasd.module, ensiasd.student, ensiasd.professor,
  ensiasd.schedule, ensiasd.exam, ensiasd.grade

Usage:
    python migration/import_to_odoo.py --url http://localhost:8069 --db ensiasd_erp --user admin --password admin
    python migration/import_to_odoo.py --dry-run
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import csv
import xmlrpc.client
from pathlib import Path
from typing import Any

CLEAN_DIR = Path(__file__).resolve().parent.parent / "data" / "cleaned"


def load_csv(filename: str) -> list[dict[str, str]]:
    with open(CLEAN_DIR / filename, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def utc_time(day, hour):
    local = datetime.fromisoformat(f"{day}T{hour}").replace(tzinfo=ZoneInfo("Africa/Casablanca"))
    return local.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


class OdooClient:
    def __init__(self, url: str, db: str, username: str, password: str, dry_run: bool = False) -> None:
        self.dry_run = dry_run
        self.db = db
        self.password = password
        self.uid = 1
        if not dry_run:
            common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
            self.uid = common.authenticate(db, username, password, {})
            if not self.uid:
                raise RuntimeError("Echec d'authentification XML-RPC sur Odoo.")
            self.models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
        self._dry_counter = 1000

    def search_or_create(self, model: str, domain: list[Any], vals: dict[str, Any]) -> int:
        if self.dry_run:
            self._dry_counter += 1
            return self._dry_counter
        ids = self.models.execute_kw(self.db, self.uid, self.password, model, "search", [domain], {"limit": 1})
        if ids:
            self.models.execute_kw(self.db, self.uid, self.password, model, "write", [ids, vals])
            return ids[0]
        return self.models.execute_kw(self.db, self.uid, self.password, model, "create", [vals])


def run_import(client: OdooClient) -> dict[str, int]:
    counts: dict[str, int] = {}

    # 1. Filieres & Modules
    mods_rows = load_csv("03_modules_filieres.csv")
    filiere_ids: dict[str, int] = {}
    module_ids: dict[str, int] = {}
    for r in mods_rows:
        fc = r["Code_Filiere"]
        if fc not in filiere_ids:
            filiere_ids[fc] = client.search_or_create(
                "ensiasd.filiere", [("code", "=", fc)], {"code": fc, "name": r["Nom_Filiere"]}
            )
    for r in mods_rows:
        mc = r["Code_Module"]
        tracks = [filiere_ids[row["Code_Filiere"]] for row in mods_rows if row["Code_Module"] == mc]
        if mc not in module_ids:
            module_ids[mc] = client.search_or_create(
                "ensiasd.module",
                [("code", "=", mc)],
                {
                    "code": mc,
                    "name": r["Nom_Module"],
                    "filiere_ids": [(6, 0, tracks)],
                    "coefficient": int(r["Coefficient"]),
                    "semester": r["Semestre"],
                },
            )
    counts["filieres"] = len(filiere_ids)
    counts["modules"] = len(module_ids)

    # 2. Professeurs -> res.partner + hr.employee + ensiasd.professor
    prof_rows = load_csv("02_professeurs.csv")
    prof_ids: dict[str, int] = {}
    for r in prof_rows:
        full_name = f"Pr. {r['Prenom']} {r['Nom']}"
        partner_id = client.search_or_create(
            "res.partner",
            [("email", "=", r["Email"])],
            {"name": full_name, "email": r["Email"], "phone": r["Telephone"], "is_company": False},
        )
        emp_id = client.search_or_create(
            "hr.employee",
            [("work_email", "=", r["Email"])],
            {"name": full_name, "work_email": r["Email"], "work_phone": r["Telephone"]},
        )
        mod_rel_ids = [module_ids[m.strip()] for m in r["Modules_Enseignes"].split(",") if m.strip() in module_ids]
        prof_ids[r["ID_Prof"]] = client.search_or_create(
            "ensiasd.professor",
            [("code", "=", r["ID_Prof"])],
            {
                "code": r["ID_Prof"],
                "name": full_name,
                "email": r["Email"],
                "phone": r["Telephone"],
                "partner_id": partner_id,
                "employee_id": emp_id,
                "module_ids": [(6, 0, mod_rel_ids)],
            },
        )
    counts["professeurs"] = len(prof_ids)

    # 3. Etudiants -> res.partner + ensiasd.student
    stu_rows = load_csv("01_etudiants.csv")
    student_ids: dict[str, int] = {}
    for r in stu_rows:
        full_name = f"{r['Prenom']} {r['Nom']}"
        partner_id = client.search_or_create(
            "res.partner",
            [("email", "=", r["Email"])],
            {"name": full_name, "email": r["Email"], "phone": r["Telephone"], "is_company": False},
        )
        student_ids[r["CNE"]] = client.search_or_create(
            "ensiasd.student",
            [("cne", "=", r["CNE"])],
            {
                "cne": r["CNE"],
                "name": full_name,
                "email": r["Email"],
                "phone": r["Telephone"],
                "birth_date": r["Date_Naissance"] or False,
                "filiere_id": filiere_ids.get(r["Filiere"], False),
                "partner_id": partner_id,
            },
        )
    counts["etudiants"] = len(student_ids)

    # 4. Horaires d'enseignement -> ensiasd.schedule
    hor_rows = load_csv("04_horaires_enseignement.csv")
    hor_count = 0
    for r in hor_rows:
        client.search_or_create(
            "ensiasd.schedule",
            [
                ("professor_id", "=", prof_ids.get(r["ID_Prof"], False)),
                ("module_id", "=", module_ids.get(r["Code_Module"], False)),
                ("filiere_id", "=", filiere_ids[r["Filiere"]]),
                ("day_of_week", "=", r["Jour"].lower()),
                ("start_time", "=", r["Heure_Debut"]),
            ],
            {
                "professor_id": prof_ids.get(r["ID_Prof"], False),
                "module_id": module_ids.get(r["Code_Module"], False),
                "filiere_id": filiere_ids.get(r["Filiere"], False),
                "day_of_week": r["Jour"].lower(),
                "start_time": r["Heure_Debut"],
                "end_time": r["Heure_Fin"],
                "room": r["Salle"],
            },
        )
        hor_count += 1
    counts["horaires"] = hor_count

    # 5 & 6. Controles & Examens -> calendar.event + ensiasd.exam
    exam_count = 0
    for fname, exam_type in [("05_calendrier_controles.csv", "controle"), ("06_calendrier_examens.csv", "examen")]:
        for r in load_csv(fname):
            start_dt = utc_time(r["Date"], r["Heure_Debut"])
            stop_dt = utc_time(r["Date"], r["Heure_Fin"])
            title = f"[{exam_type.upper()}] {r['Code_Module']} - {r['Nom_Module']} ({r['Filiere']})"
            cal_id = client.search_or_create(
                "calendar.event",
                [("name", "=", title)],
                {"name": title, "start": start_dt, "stop": stop_dt, "location": r["Salle"]},
            )
            proctor_ids = [prof_ids[p.strip()] for p in r["Surveillants"].split(",") if p.strip() in prof_ids]
            client.search_or_create(
                "ensiasd.exam",
                [("module_id", "=", module_ids.get(r["Code_Module"], False)), ("exam_type", "=", exam_type),
                 ("filiere_id", "=", filiere_ids[r["Filiere"]])],
                {
                    "name": title,
                    "exam_type": exam_type,
                    "module_id": module_ids.get(r["Code_Module"], False),
                    "filiere_id": filiere_ids.get(r["Filiere"], False),
                    "exam_date": r["Date"],
                    "start_time": r["Heure_Debut"],
                    "end_time": r["Heure_Fin"],
                    "room": r["Salle"],
                    "proctor_ids": [(6, 0, proctor_ids)],
                    "calendar_event_id": cal_id,
                },
            )
            exam_count += 1
    counts["controles_examens"] = exam_count

    # 7. Notes -> ensiasd.grade
    grade_count = 0
    for r in load_csv("07_notes.csv"):
        stu_id = student_ids.get(r["CNE"])
        mod_id = module_ids.get(r["Code_Module"])
        if not stu_id or not mod_id:
            raise ValueError(f"Référence de note inconnue : {r}")
        client.search_or_create(
            "ensiasd.grade",
            [("student_id", "=", stu_id), ("module_id", "=", mod_id)],
            {
                "student_id": stu_id,
                "module_id": mod_id,
                "note_cc": float(r["Note_CC"]),
                "note_examen": float(r["Note_Examen"]),
            },
        )
        grade_count += 1
    counts["notes"] = grade_count
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Import cleaned CSVs into Odoo.")
    parser.add_argument("--url", default="http://localhost:8069")
    parser.add_argument("--db", default="ensiasd_erp")
    parser.add_argument("--user", default="admin")
    parser.add_argument("--password", default="admin")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    client = OdooClient(args.url, args.db, args.user, args.password, dry_run=args.dry_run)
    counts = run_import(client)
    mode = "DRY-RUN" if args.dry_run else "LIVE"
    print(f"[{mode}] Import summary: {counts}")


if __name__ == "__main__":
    main()
