"""Generate the 7 realistic noisy Excel files for ENSIASD Taroudant ERP migration.

Datasets produced in data/raw/:
1. 01_etudiants.xlsx (>= 30 students, with duplicates, missing values, inconsistent formats)
2. 02_professeurs.xlsx (>= 8 professors)
3. 03_modules_filieres.xlsx (>= 10 modules, 2 filieres)
4. 04_horaires_enseignement.xlsx (professors' weekly teaching schedule)
5. 05_calendrier_controles.xlsx (continuous assessment schedule + proctors)
6. 06_calendrier_examens.xlsx (final exam schedule + proctors)
7. 07_notes.xlsx (continuous assessment, exam, and final grades per student)
"""

from __future__ import annotations

import os
import random
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def save_wb(filename: str, headers: list[str], rows: list[list]) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill

    for row in rows:
        ws.append(row)

    for col in ws.columns:
        max_len = max((len(str(c.value)) if c.value is not None else 0) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 40)

    out_path = RAW_DIR / filename
    wb.save(out_path)
    return out_path


FILIERES = [
    ("MGSI", "Management et Gouvernance des Systèmes d’Information"),
    ("SDIA", "Sciences des Données, Big Data & Intelligence Artificielle"),
    ("SICS", "Sécurité IT et Confiance Numérique"),
]

MODULES = [
    ("MOD-01", "Systèmes ERP & Progiciels de Gestion", "SDIA;MGSI", 4, "S3"),
    ("MOD-02", "Machine Learning Avancé", "SDIA", 5, "S3"),
    ("MOD-03", "Big Data & Architecture Distribuée", "SDIA", 4, "S3"),
    ("MOD-04", "Deep Learning & Vision par Ordinateur", "SDIA", 4, "S4"),
    ("MOD-05", "Traitement Automatique du Langage (NLP)", "SDIA", 3, "S4"),
    ("MOD-06", "Cryptographie Appliquée", "SICS", 5, "S3"),
    ("MOD-07", "Sécurité des Réseaux & Pare-feux", "SICS", 4, "S3"),
    ("MOD-08", "Audit & Pentesting", "SICS", 4, "S4"),
    ("MOD-09", "Gouvernance, Risque et Conformité (GRC)", "SICS", 3, "S4"),
    ("MOD-10", "Cloud Security & DevSecOps", "SICS", 4, "S4"),
    ("MOD-11", "Bases de Données Avancées & NoSQL", "SDIA;SICS", 3, "S3"),
]

PROFESSORS = [
    ("PROF-01", "El Amrani", "Karim", "k.elamrani@ensiasd.ac.ma", "+212 6 61 12 34 56", "MOD-01, MOD-03"),
    ("PROF-02", "Bennani", "Salma", "s.bennani@ensiasd.ac.ma", "0662234567", "MOD-02, MOD-04"),
    ("PROF-03", "Chraibi", "Youssef", "y.chraibi@ensiasd.ac.ma", "06-63-34-45-56", "MOD-05, MOD-11"),
    ("PROF-04", "Tazi", "Nadia", "n.tazi@ensiasd.ac.ma", "+212664455667", "MOD-06, MOD-09"),
    ("PROF-05", "Idrissi", "Omar", "o.idrissi@ensiasd.ac.ma", "06 65 56 67 78", "MOD-07, MOD-10"),
    ("PROF-06", "Fassi", "Mouna", "m.fassi@ensiasd.ac.ma", "0666-677889", "MOD-08"),
    ("PROF-07", "Ouazzani", "Rachid", "r.ouazzani@ensiasd.ac.ma", "+212 667 78 89 90", "MOD-01, MOD-11"),
    ("PROF-08", "Alaoui", "Hind", "h.alaoui@ensiasd.ac.ma", "0668899001", "MOD-02, MOD-05"),
    ("PROF-09", "Kettani", "Tariq", "t.kettani@ensiasd.ac.ma", "0669900112", "MOD-06, MOD-07"),
]

FIRST_NAMES = [
    "Souhail", "Amina", "Yassine", "Kenza", "Mehdi", "Salma", "Hamza", "Imane",
    "Othmane", "Zineb", "Anas", "Chaimae", "Walid", "Hajar", "Saad", "Nour",
    "Ayoub", "Ghita", "Zakaria", "Meryem", "Rayan", "Douae", "Taha", "Lina",
    "Badr", "Sofia", "Adil", "Ines", "Ilyas", "Wissal", "Nabil", "Sara",
    "Marouane", "Rania",
]
LAST_NAMES = [
    "Benali", "Mansouri", "El Khatib", "Berrada", "Lahlou", "Sefrioui", "Zniber",
    "Boukhari", "Hassani", "Kadiri", "Moussaoui", "Rais", "Benslimane", "Jilali",
    "Tounsi", "Belkacem", "Chakir", "Ziani", "Ait Ali", "Oukili",
]


def generate_students() -> list[list]:
    rows = []
    for i in range(1, 35):  # 34 clean-ish base students -> + duplicates = 36 rows
        cne = f"D13{100000 + i * 137}"
        nom = LAST_NAMES[i % len(LAST_NAMES)]
        prenom = FIRST_NAMES[i % len(FIRST_NAMES)]
        filiere = "SDIA" if i <= 18 else "SICS"
        email = f"{prenom.lower()}.{nom.lower().replace(' ', '')}@etu.ensiasd.ac.ma"
        tel = f"06{random.randint(10000000, 99999999)}"
        date_naiss = f"{random.randint(2002, 2004)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"

        # Inject realistic noise
        if i == 3:
            nom = nom.upper() + "  "  # trailing spaces & uppercase
            tel = f"+212 6 {tel[2:4]} {tel[4:6]} {tel[6:8]} {tel[8:10]}"
        elif i == 7:
            email = ""  # missing email
        elif i == 11:
            date_naiss = "15/03/2003"  # DD/MM/YYYY instead of YYYY-MM-DD
            filiere = "sdia "  # lowercase + trailing space
        elif i == 15:
            tel = "N/A"  # invalid phone
        elif i == 21:
            email = email.replace("@", "AT")  # malformed email
        elif i == 25:
            filiere = ""  # missing filiere -> should be flagged/rejected or inferred
        elif i == 29:
            date_naiss = "2003.08.22"  # dot-separated date

        rows.append([cne, nom, prenom, email, tel, date_naiss, filiere])

    # Inject 2 duplicate rows (exact or near-duplicate CNE)
    rows.append(list(rows[4]))  # exact duplicate of student 5
    dup = list(rows[12])
    dup[3] = dup[3].upper()
    rows.append(dup)  # near-duplicate of student 13
    rows.extend([
        ["MGSI-001", "Errahmouni", "Hajar", "mgsi001@example.invalid", "", "", "MGSI"],
        ["MGSI-002", "Ait Jilali", "Youssef", "mgsi002@example.invalid", "", "", "MGSI"],
        ["MGSI-003", "Elalaoui", "Youness", "mgsi003@example.invalid", "", "", "MGSI"],
    ])
    return rows


# Catalogue de démonstration MGSI : code, titre, coefficient, semestre, enseignant, jour.
MGSI_COURSES = [
    ("MOD-12", "Gouvernance et stratégie des systèmes d’information", 4, "S3", "PROF-04", "Mercredi"),
    ("MOD-13", "Gestion de projets informatiques", 4, "S3", "PROF-07", "Mardi"),
    ("MOD-14", "Audit et contrôle interne des systèmes d’information", 3, "S4", "PROF-06", "Jeudi"),
    ("MOD-15", "Business intelligence et tableaux de bord", 4, "S4", "PROF-08", "Vendredi"),
    ("MOD-16", "Transformation numérique et conduite du changement", 3, "S4", "PROF-07", "Lundi"),
]


def generate_professors() -> list[list]:
    rows = [list(p) for p in PROFESSORS]
    for row in rows:
        for code, _, _, _, teacher, _ in MGSI_COURSES:
            if row[0] == teacher:
                row[5] += ", " + code
    # Inject noise
    rows[2][3] = "y.chraibi@ensiasd.ac.ma "  # trailing space
    rows[4][4] = ""  # missing phone
    rows.append(list(rows[0]))  # duplicate professor PROF-01
    rows.append(["PROF-10", "SAAD", "Basma", "prof10@example.invalid", "", "MOD-01"])
    return rows


def generate_modules_filieres() -> list[list]:
    rows = []
    filiere_map = dict(FILIERES)
    for code, nom, fil_codes, coef, sem in MODULES:
        for fc in fil_codes.split(";"):
            rows.append([code, nom, fc, filiere_map[fc], coef, sem])
    for code, title, coef, semester, _, _ in MGSI_COURSES:
        rows.append([code, title, "MGSI", filiere_map["MGSI"], coef, semester])
    # Inject noise: duplicate entry + inconsistent filiere case
    rows.append(["MOD-02", "Machine Learning Avancé", "sdia", filiere_map["SDIA"], 5, "S3"])
    rows.append(["MOD-99", "", "SICS", filiere_map["SICS"], None, "S4"])  # missing module name & coef
    return rows


def generate_horaires() -> list[list]:
    days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]
    slots = [("08:30", "10:30"), ("10:45", "12:45"), ("14:30", "16:30"), ("16:45", "18:45")]
    salles = ["Amphi A", "Salle B1", "Salle B2", "Labo IA-1", "Labo Sec-1"]
    rows = []
    idx = 0
    for prof_id, nom, prenom, _, _, mods in PROFESSORS:
        for mod in [m.strip() for m in mods.split(",")]:
            day = days[idx % len(days)]
            h_deb, h_fin = slots[idx % len(slots)]
            salle = salles[idx % len(salles)]
            filiere = "SDIA" if int(mod.split("-")[1]) <= 5 else "SICS"
            rows.append([prof_id, f"{nom} {prenom}", mod, filiere, day, h_deb, h_fin, salle])
            idx += 1
    rows.append(["PROF-03", "Chraibi Youssef", "MOD-11", "SDIA", "Samedi", "08:30", "10:30", "Salle B2"])
    rows.append(["PROF-10", "SAAD Basma", "MOD-01", "MGSI", "Lundi", "14:30", "16:30", "Salle A2"])
    names = {p[0]: f"{p[1]} {p[2]}" for p in PROFESSORS}
    for code, _, _, _, teacher, day in MGSI_COURSES:
        rows.append([teacher, names[teacher], code, "MGSI", day, "08:30", "10:30", "Salle A2"])
    # Inject noise: inconsistent time format and missing salle
    rows[1][5] = "10h45"
    rows[3][7] = ""
    return rows


def generate_calendrier(kind: str) -> list[list]:
    rows = []
    base_day = 10 if kind == "controle" else 24
    salles = ["Amphi A", "Amphi B", "Salle B1", "Salle B2"]
    for idx, (code, nom, fil_codes, _, _) in enumerate(MODULES):
        fc = fil_codes.split(";")[0]
        day = base_day + (idx % 6)
        month = "11" if kind == "controle" else "01"
        year = "2026" if kind == "controle" else "2027"
        date_str = f"{year}-{month}-{day:02d}"
        if idx == 2:
            date_str = f"{day:02d}/{month}/{year}"  # noisy format
        h_deb = "09:00" if idx % 2 == 0 else "14:00"
        h_fin = "11:00" if idx % 2 == 0 else "16:00"
        surveillant1 = PROFESSORS[idx % len(PROFESSORS)][0]
        surveillant2 = PROFESSORS[(idx + 3) % len(PROFESSORS)][0]
        salle = salles[idx % len(salles)]
        rows.append([code, nom, fc, date_str, h_deb, h_fin, salle, f"{surveillant1}, {surveillant2}"])
    # MOD-11 is taught to both tracks. Keep the two sittings separate.
    rows.append([*rows[-1][:2], "SICS", rows[-1][3], "09:00", "11:00", "Salle B1", "PROF-02, PROF-05"])
    rows[-2][4:6] = ["14:00", "16:00"]
    rows[6][7] = "PROF-07, PROF-08"
    rows[7][7] = "PROF-08, PROF-09"
    rows[8][7] = "PROF-09, PROF-01"
    rows[9][7] = "PROF-01, PROF-02"
    rows.append(["MOD-01", MODULES[0][1], "MGSI", rows[0][3], "14:00", "16:00", "Salle A2", "PROF-10, PROF-03"])
    for index, (code, title, _, _, teacher, _) in enumerate(MGSI_COURSES):
        date = f"2026-11-{16 + index}" if kind == "controle" else f"2027-02-{1 + index:02d}"
        rows.append([code, title, "MGSI", date, "11:00", "12:30", "Salle A2", f"{teacher}, PROF-10"])
    # Inject missing proctor
    rows[4][7] = ""
    return rows


def generate_notes(students: list[list]) -> list[list]:
    rows = []
    seen_cne = set()
    for stu in students:
        cne = stu[0]
        # No simulated grades for the named project team.
        if cne.startswith("MGSI-") or cne in seen_cne:
            continue
        seen_cne.add(cne)
        fil = stu[6].strip().upper() if stu[6] else "SDIA"
        stu_mods = [m for m in MODULES if fil in m[2]]
        for mod in stu_mods[:4]:
            cc = round(random.uniform(9.0, 18.5), 2)
            ex = round(random.uniform(8.0, 19.0), 2)
            final = round(0.4 * cc + 0.6 * ex, 2)
            rows.append([cne, mod[0], fil, cc, ex, final])

    # Inject noise into notes
    if len(rows) > 10:
        rows[2][3] = 23.5  # invalid grade > 20
        rows[5][4] = None  # missing exam grade
        rows[8][3] = "14,5"  # comma decimal string
        rows.append(list(rows[0]))  # duplicate grade row
    return rows


def main() -> None:
    students = generate_students()
    profs = generate_professors()
    mods_fils = generate_modules_filieres()
    horaires = generate_horaires()
    controles = generate_calendrier("controle")
    examens = generate_calendrier("examen")
    notes = generate_notes(students)

    files = [
        ("01_etudiants.xlsx", ["CNE", "Nom", "Prenom", "Email", "Telephone", "Date_Naissance", "Filiere"], students),
        ("02_professeurs.xlsx", ["ID_Prof", "Nom", "Prenom", "Email", "Telephone", "Modules_Enseignes"], profs),
        ("03_modules_filieres.xlsx", ["Code_Module", "Nom_Module", "Code_Filiere", "Nom_Filiere", "Coefficient", "Semestre"], mods_fils),
        ("04_horaires_enseignement.xlsx", ["ID_Prof", "Nom_Prof", "Code_Module", "Filiere", "Jour", "Heure_Debut", "Heure_Fin", "Salle"], horaires),
        ("05_calendrier_controles.xlsx", ["Code_Module", "Nom_Module", "Filiere", "Date", "Heure_Debut", "Heure_Fin", "Salle", "Surveillants"], controles),
        ("06_calendrier_examens.xlsx", ["Code_Module", "Nom_Module", "Filiere", "Date", "Heure_Debut", "Heure_Fin", "Salle", "Surveillants"], examens),
        ("07_notes.xlsx", ["CNE", "Code_Module", "Filiere", "Note_CC", "Note_Examen", "Note_Finale"], notes),
    ]

    for fname, headers, rows in files:
        path = save_wb(fname, headers, rows)
        print(f"Generated {path.name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
