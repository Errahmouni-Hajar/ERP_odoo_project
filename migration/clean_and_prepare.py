"""ETL cleaning & quality-control pipeline for ENSIASD Taroudant Excel datasets.

Reads data/raw/*.xlsx, normalizes formats, deduplicates records, fixes recoverable
imperfections, quarantines unrecoverable rows, and outputs:
- data/cleaned/*.csv
- data/cleaned/rejected_rows.csv
- data/cleaned/quality_report.json
- data/cleaned/quality_report.md
"""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from openpyxl import load_workbook

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)


def read_xlsx(filename: str) -> tuple[list[str], list[dict[str, Any]]]:
    wb = load_workbook(RAW_DIR / filename, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    headers = [str(h).strip() for h in rows[0]]
    records = []
    for idx, row in enumerate(rows[1:], start=2):
        rec = {headers[i]: row[i] for i in range(len(headers))}
        rec["_row_num"] = idx
        records.append(rec)
    return headers, records


def clean_str(val: Any) -> str:
    if val is None:
        return ""
    return re.sub(r"\s+", " ", str(val)).strip()


def normalize_phone(val: Any) -> tuple[str, bool]:
    raw = clean_str(val)
    if not raw or raw.upper() in {"N/A", "NA", "NONE", "-"}:
        return "", bool(raw)
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("212") and len(digits) == 12:
        digits = "0" + digits[3:]
    if len(digits) == 10 and digits.startswith("0"):
        formatted = f"+212 {digits[1:2]} {digits[2:4]} {digits[4:6]} {digits[6:8]} {digits[8:10]}"
        return formatted, (formatted != raw)
    return "", True


def normalize_date(val: Any) -> tuple[str, bool]:
    raw = clean_str(val)
    if not raw:
        return "", False
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y.%m.%d", "%d-%m-%Y"):
        try:
            dt = datetime.strptime(raw, fmt)
            norm = dt.strftime("%Y-%m-%d")
            return norm, (norm != raw)
        except ValueError:
            continue
    return "", True


def normalize_time(val: Any) -> tuple[str, bool]:
    raw = clean_str(val).lower().replace("h", ":")
    m = re.match(r"^(\d{1,2}):(\d{2})$", raw)
    if m:
        norm = f"{int(m.group(1)):02d}:{m.group(2)}"
        return norm, (norm != clean_str(val))
    return "", True


def normalize_email(val: Any, fallback_name: str = "") -> tuple[str, bool]:
    raw = clean_str(val).lower()
    if "at" in raw and "@" not in raw:
        raw = raw.replace("at", "@", 1)
    if re.match(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$", raw):
        return raw, (raw != clean_str(val))
    if fallback_name:
        return fallback_name, True
    return "", bool(raw)


def parse_float(val: Any) -> tuple[float | None, bool]:
    if val is None or clean_str(val) == "":
        return None, False
    raw = clean_str(val).replace(",", ".")
    try:
        num = float(raw)
        return round(num, 2), ("," in clean_str(val))
    except ValueError:
        return None, True


def write_csv(filename: str, headers: list[str], rows: list[dict[str, Any]]) -> None:
    with open(CLEAN_DIR / filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in headers})


def main() -> None:
    stats: dict[str, dict[str, int]] = {}
    rejected: list[dict[str, Any]] = []

    def init_stat(name: str, total: int) -> None:
        stats[name] = {"total_raw": total, "kept": 0, "corrected": 0, "rejected": 0, "duplicates_removed": 0}

    corrections = []

    def trace(source, original, cleaned):
        changes = []
        for key, value in cleaned.items():
            raw = original[key]
            if raw == value or (raw is None and value == ""):
                continue
            changes.append(f"{key}: {raw if raw is not None else 'vide'} → {value if value != '' else 'vide'}")
        if changes:
            corrections.append({"source": source + ".xlsx", "row": original["_row_num"], "changes": " | ".join(changes)})

    # 1. Etudiants
    _, raw_students = read_xlsx("01_etudiants.xlsx")
    init_stat("01_etudiants", len(raw_students))
    seen_cne = set()
    clean_students = []
    for r in raw_students:
        cne = clean_str(r["CNE"]).upper()
        if cne in seen_cne:
            stats["01_etudiants"]["duplicates_removed"] += 1
            rejected.append({"source": "01_etudiants.xlsx", "row": r["_row_num"], "reason": f"Doublon CNE {cne}"})
            continue
        seen_cne.add(cne)

        nom = clean_str(r["Nom"]).title()
        prenom = clean_str(r["Prenom"]).title()

        filiere = clean_str(r["Filiere"]).upper()
        if filiere not in {"SDIA", "SICS", "MGSI"}:
            stats["01_etudiants"]["rejected"] += 1
            rejected.append({"source": "01_etudiants.xlsx", "row": r["_row_num"], "reason": f"Filiere manquante/invalide ({filiere}) pour {cne}"})
            continue

        fallback_email = f"{prenom.lower()}.{nom.lower().replace(' ', '')}@etu.ensiasd.ac.ma"
        email, _ = normalize_email(r["Email"], fallback_email)
        tel, _ = normalize_phone(r["Telephone"])
        dob, _ = normalize_date(r["Date_Naissance"])

        stats["01_etudiants"]["kept"] += 1
        clean_students.append({
            "CNE": cne, "Nom": nom, "Prenom": prenom, "Email": email,
            "Telephone": tel, "Date_Naissance": dob, "Filiere": filiere,
        })
        trace("01_etudiants", r, clean_students[-1])
    write_csv("01_etudiants.csv", ["CNE", "Nom", "Prenom", "Email", "Telephone", "Date_Naissance", "Filiere"], clean_students)

    # 2. Professeurs
    _, raw_profs = read_xlsx("02_professeurs.xlsx")
    init_stat("02_professeurs", len(raw_profs))
    seen_prof = set()
    clean_profs = []
    for r in raw_profs:
        pid = clean_str(r["ID_Prof"]).upper()
        if pid in seen_prof:
            stats["02_professeurs"]["duplicates_removed"] += 1
            rejected.append({"source": "02_professeurs.xlsx", "row": r["_row_num"], "reason": f"Doublon ID_Prof {pid}"})
            continue
        seen_prof.add(pid)
        nom = clean_str(r["Nom"])
        if not nom.isupper():
            nom = nom.title()
        prenom = clean_str(r["Prenom"]).title()
        email, _ = normalize_email(r["Email"])
        tel, _ = normalize_phone(r["Telephone"])
        mods = ", ".join(m.strip().upper() for m in clean_str(r["Modules_Enseignes"]).split(",") if m.strip())
        stats["02_professeurs"]["kept"] += 1
        clean_profs.append({
            "ID_Prof": pid, "Nom": nom, "Prenom": prenom,
            "Email": email, "Telephone": tel, "Modules_Enseignes": mods,
        })
        trace("02_professeurs", r, clean_profs[-1])
    write_csv("02_professeurs.csv", ["ID_Prof", "Nom", "Prenom", "Email", "Telephone", "Modules_Enseignes"], clean_profs)

    # 3. Modules et filieres
    _, raw_mods = read_xlsx("03_modules_filieres.xlsx")
    init_stat("03_modules_filieres", len(raw_mods))
    seen_mod_fil = set()
    clean_mods = []
    for r in raw_mods:
        code = clean_str(r["Code_Module"]).upper()
        nom = clean_str(r["Nom_Module"])
        fc = clean_str(r["Code_Filiere"]).upper()
        nf = clean_str(r["Nom_Filiere"])
        coef = r["Coefficient"]
        sem = clean_str(r["Semestre"]).upper()
        if not nom or coef is None:
            stats["03_modules_filieres"]["rejected"] += 1
            rejected.append({"source": "03_modules_filieres.xlsx", "row": r["_row_num"], "reason": f"Nom ou coefficient manquant pour {code}"})
            continue
        key = (code, fc)
        if key in seen_mod_fil:
            stats["03_modules_filieres"]["duplicates_removed"] += 1
            rejected.append({"source": "03_modules_filieres.xlsx", "row": r["_row_num"], "reason": f"Doublon module/filiere {key}"})
            continue
        seen_mod_fil.add(key)
        stats["03_modules_filieres"]["kept"] += 1
        clean_mods.append({
            "Code_Module": code, "Nom_Module": nom, "Code_Filiere": fc,
            "Nom_Filiere": nf, "Coefficient": int(coef), "Semestre": sem,
        })
        trace("03_modules_filieres", r, clean_mods[-1])
    write_csv("03_modules_filieres.csv", ["Code_Module", "Nom_Module", "Code_Filiere", "Nom_Filiere", "Coefficient", "Semestre"], clean_mods)

    # 4. Horaires
    _, raw_hor = read_xlsx("04_horaires_enseignement.xlsx")
    init_stat("04_horaires_enseignement", len(raw_hor))
    clean_hor = []
    for r in raw_hor:
        hd, _ = normalize_time(r["Heure_Debut"])
        hf, _ = normalize_time(r["Heure_Fin"])
        salle = clean_str(r["Salle"]) or "Salle A1"
        stats["04_horaires_enseignement"]["kept"] += 1
        clean_hor.append({
            "ID_Prof": clean_str(r["ID_Prof"]).upper(),
            "Nom_Prof": clean_str(r["Nom_Prof"]),
            "Code_Module": clean_str(r["Code_Module"]).upper(),
            "Filiere": clean_str(r["Filiere"]).upper(),
            "Jour": clean_str(r["Jour"]).title(),
            "Heure_Debut": hd, "Heure_Fin": hf, "Salle": salle,
        })
        trace("04_horaires_enseignement", r, clean_hor[-1])
    write_csv("04_horaires_enseignement.csv", ["ID_Prof", "Nom_Prof", "Code_Module", "Filiere", "Jour", "Heure_Debut", "Heure_Fin", "Salle"], clean_hor)

    # 5 & 6. Calendriers controles & examens
    for fname, key_name in [("05_calendrier_controles.xlsx", "05_calendrier_controles"), ("06_calendrier_examens.xlsx", "06_calendrier_examens")]:
        _, raw_cal = read_xlsx(fname)
        init_stat(key_name, len(raw_cal))
        clean_cal = []
        for r in raw_cal:
            dt, _ = normalize_date(r["Date"])
            hd, _ = normalize_time(r["Heure_Debut"])
            hf, _ = normalize_time(r["Heure_Fin"])
            # Allocation déterministe des surveillants libres du jeu de démonstration.
            occupied = {p.strip() for other in raw_cal if normalize_date(other["Date"])[0] == dt
                        and normalize_time(other["Heure_Debut"])[0] < hf
                        and normalize_time(other["Heure_Fin"])[0] > hd
                        for p in clean_str(other["Surveillants"]).split(",")}
            occupied.update(p.strip() for other in clean_cal if other["Date"] == dt
                            and other["Heure_Debut"] < hf and other["Heure_Fin"] > hd
                            for p in other["Surveillants"].split(","))
            surv = clean_str(r["Surveillants"]) or ", ".join(sorted(seen_prof - occupied)[:2])
            if not surv or not {p.strip() for p in surv.split(",")} <= seen_prof:
                raise ValueError(f"Surveillance à vérifier : {key_name} ligne {r['_row_num']}")
            stats[key_name]["kept"] += 1
            clean_cal.append({
                "Code_Module": clean_str(r["Code_Module"]).upper(),
                "Nom_Module": clean_str(r["Nom_Module"]),
                "Filiere": clean_str(r["Filiere"]).upper(),
                "Date": dt, "Heure_Debut": hd, "Heure_Fin": hf,
                "Salle": clean_str(r["Salle"]), "Surveillants": surv,
            })
            trace(key_name, r, clean_cal[-1])
        write_csv(f"{key_name}.csv", ["Code_Module", "Nom_Module", "Filiere", "Date", "Heure_Debut", "Heure_Fin", "Salle", "Surveillants"], clean_cal)

    # 7. Notes
    _, raw_notes = read_xlsx("07_notes.xlsx")
    init_stat("07_notes", len(raw_notes))
    seen_note = set()
    clean_notes = []
    valid_cnes = {s["CNE"]: s["Filiere"] for s in clean_students}
    for r in raw_notes:
        cne = clean_str(r["CNE"]).upper()
        mod = clean_str(r["Code_Module"]).upper()
        fil = clean_str(r["Filiere"]).upper()
        if cne not in valid_cnes:
            stats["07_notes"]["rejected"] += 1
            rejected.append({"source": "07_notes.xlsx", "row": r["_row_num"], "reason": f"CNE {cne} absent/rejeté"})
            continue
        if valid_cnes[cne] != fil or (mod, fil) not in seen_mod_fil:
            stats["07_notes"]["rejected"] += 1
            rejected.append({"source": "07_notes.xlsx", "row": r["_row_num"], "reason": "Incohérence étudiant/module/filière"})
            continue
        if (cne, mod) in seen_note:
            stats["07_notes"]["duplicates_removed"] += 1
            rejected.append({"source": "07_notes.xlsx", "row": r["_row_num"], "reason": f"Doublon note ({cne}, {mod})"})
            continue


        cc, _ = parse_float(r["Note_CC"])
        ex, _ = parse_float(r["Note_Examen"])
        if cc is None or ex is None or not (0 <= cc <= 20) or not (0 <= ex <= 20):
            stats["07_notes"]["rejected"] += 1
            rejected.append({"source": "07_notes.xlsx", "row": r["_row_num"], "reason": f"Note invalide ou manquante (CC={r['Note_CC']}, Ex={r['Note_Examen']})"})
            continue
        seen_note.add((cne, mod))
        final = round(0.4 * cc + 0.6 * ex, 2)
        stats["07_notes"]["kept"] += 1
        clean_notes.append({
            "CNE": cne, "Code_Module": mod, "Filiere": fil,
            "Note_CC": cc, "Note_Examen": ex, "Note_Finale": final,
        })
        trace("07_notes", r, clean_notes[-1])
    write_csv("07_notes.csv", ["CNE", "Code_Module", "Filiere", "Note_CC", "Note_Examen", "Note_Finale"], clean_notes)

    write_csv("corrected_rows.csv", ["source", "row", "changes"], corrections)
    for key, metrics in stats.items():
        metrics["corrected"] = sum(change["source"] == key + ".xlsx" for change in corrections)
    # Save rejected rows & quality reports
    write_csv("rejected_rows.csv", ["source", "row", "reason"], rejected)
    with open(CLEAN_DIR / "quality_report.json", "w", encoding="utf-8") as f:
        json.dump({"stats": stats, "rejected_count": len(rejected)}, f, indent=2, ensure_ascii=False)

    md_lines = [
        "# Rapport de Contrôle Qualité — Migration Excel -> Odoo",
        "",
        "| Fichier | Lignes brutes | Conservées | Corrigées | Rejetées | Doublons supprimés |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, s in stats.items():
        md_lines.append(
            f"| {name} | {s['total_raw']} | {s['kept']} | {s['corrected']} | {s['rejected']} | {s['duplicates_removed']} |"
        )
    md_lines.append("\nDétail des corrections par ligne dans `data/cleaned/corrected_rows.csv`.")
    md_lines.append(f"**Total lignes rejetées / doublons isolés :** {len(rejected)} (voir `data/cleaned/rejected_rows.csv`).")
    (CLEAN_DIR / "quality_report.md").write_text("\n".join(md_lines), encoding="utf-8")
    print("\n".join(md_lines))


if __name__ == "__main__":
    main()
