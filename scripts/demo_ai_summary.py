"""Scénario de recette du module IA (dépôt prof -> résumé IA -> consultation étudiant).

1. Crée (ou réutilise) un compte Professeur et un compte Étudiant de démonstration.
2. Le professeur dépose 3 supports de cours (data/courses/*.txt), génère le résumé IA
   via le bouton Odoo `action_generate_ai_summary`, puis publie 2 supports sur 3.
3. L'étudiant vérifie qu'il ne voit que les supports publiés et uniquement ses notes.
4. Évalue la qualité des résumés (taux de compression, couverture des notions clés)
   et écrit les résultats dans docs/evaluation_resumes_ia.json.

Usage :
    python scripts/demo_ai_summary.py --url http://localhost:8069 --db ensiasd_erp
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import xmlrpc.client
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSES_DIR = ROOT / "data" / "courses"
OUT_JSON = ROOT / "docs" / "evaluation_resumes_ia.json"

# Comptes de démonstration. Les mots de passe ne sont pas versionnés : ils sont lus
# dans les variables d'environnement ou dans le fichier .env local (voir .env.example).
DEMO_PROF = {"login": "prof.elamrani", "password_env": "ENSIASD_PROF_PASSWORD", "prof_code": "PROF-01"}
TEACHERS = {
    "MOD-01": DEMO_PROF,
    "MOD-05": {"login": "prof.chraibi", "password_env": "ENSIASD_NLP_PASSWORD", "prof_code": "PROF-03"},
    "MOD-06": {"login": "prof.tazi", "password_env": "ENSIASD_SICS_PASSWORD", "prof_code": "PROF-04"},
}
DEMO_STUDENT = {"login": "etud.mansouri", "password_env": "ENSIASD_STUDENT_PASSWORD", "cne": "D13100137"}


def _load_dotenv() -> None:
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def demo_password(account: dict) -> str:
    """Mot de passe d'un compte de démo, lu dans l'environnement (ou .env)."""
    _load_dotenv()
    value = os.environ.get(account["password_env"], "").strip()
    if not value:
        raise SystemExit(
            f"Variable {account['password_env']} absente : copiez .env.example en .env et renseignez-la."
        )
    return value

# Supports : fichier, code module, titre, publier ?, notions clés attendues dans un bon résumé
COURSES = [
    ("MOD-01_ERP_introduction.txt", "MOD-01", "Chapitre 1 : Introduction aux systèmes ERP", True,
     ["base de données unique", "modules", "odoo", "migration", "conduite du changement"]),
    ("MOD-05_NLP_tokenisation.txt", "MOD-05", "Chapitre 2 : Prétraitement du texte et représentations vectorielles", True,
     ["tokenisation", "lemmatisation", "tf-idf", "plongements", "transformers", "extractif"]),
    ("MOD-06_Crypto_symetrique.txt", "MOD-06", "Chapitre 3 : Cryptographie symétrique et asymétrique", False,
     ["aes", "rsa", "gcm", "sha-256", "tls", "signature"]),
]


class Odoo:
    def __init__(self, url: str, db: str, login: str, password: str) -> None:
        self.db, self.password = db, password
        self.uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, login, password, {})
        if not self.uid:
            raise RuntimeError(f"Authentification impossible pour {login}")
        self.obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)

    def __call__(self, model, method, *args, **kw):
        return self.obj.execute_kw(self.db, self.uid, self.password, model, method, list(args), kw)


def xmlid(admin: Odoo, full: str) -> int:
    module, name = full.split(".")
    rec = admin("ir.model.data", "search_read", [("module", "=", module), ("name", "=", name)], fields=["res_id"])
    return rec[0]["res_id"]


def ensure_user(admin: Odoo, login: str, password: str, name: str, email: str, group_xmlid: str) -> int:
    groups = [xmlid(admin, "base.group_user"), xmlid(admin, group_xmlid)]
    vals = {"tz": "Africa/Casablanca", "name": name, "login": login, "email": email, "password": password, "groups_id": [(6, 0, groups)]}
    ids = admin("res.users", "search", [("login", "=", login)])
    if ids:
        admin("res.users", "write", ids, vals)
        return ids[0]
    return admin("res.users", "create", vals)


def evaluate(source: str, summary: str, keywords: list[str]) -> dict:
    src_words = len(re.findall(r"\w+", source))
    sum_words = len(re.findall(r"\w+", summary))
    low = summary.lower()
    found = [k for k in keywords if k in low]
    body = low.split("à retenir :")[0]
    found_body = [k for k in keywords if k in body]
    return {
        "mots_source": src_words,
        "mots_resume": sum_words,
        "taux_compression_pct": round(100 * sum_words / src_words, 1),
        "notions_cles_attendues": len(keywords),
        "notions_cles_retrouvees": len(found),
        "couverture_pct": round(100 * len(found) / len(keywords), 1),
        "couverture_hors_a_retenir_pct": round(100 * len(found_body) / len(keywords), 1),
        "notions_manquantes": [k for k in keywords if k not in found],
        "contient_a_retenir": "retenir" in low,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8069")
    ap.add_argument("--db", default="ensiasd_erp")
    ap.add_argument("--admin-user", default="admin")
    ap.add_argument("--admin-password", default="admin")
    a = ap.parse_args()

    admin = Odoo(a.url, a.db, a.admin_user, a.admin_password)

    for account in [*TEACHERS.values(), DEMO_STUDENT]:
        demo_password(account)
    # 1. Comptes Professeur / Étudiant reliés aux fiches métier
    prof = admin("ensiasd.professor", "search_read", [("code", "=", DEMO_PROF["prof_code"])], fields=["name", "email"])[0]
    stud = admin("ensiasd.student", "search_read", [("cne", "=", DEMO_STUDENT["cne"])], fields=["name", "email"])[0]
    prof_uid = ensure_user(admin, DEMO_PROF["login"], demo_password(DEMO_PROF), prof["name"], prof["email"] or "",
                           "ensiasd_scolarite_ai.group_ensiasd_professor")
    stud_uid = ensure_user(admin, DEMO_STUDENT["login"], demo_password(DEMO_STUDENT), stud["name"], stud["email"] or "",
                           "ensiasd_scolarite_ai.group_ensiasd_student")
    admin("ensiasd.professor", "write", [prof["id"]], {"user_id": prof_uid})
    admin("ensiasd.student", "write", [stud["id"]], {"user_id": stud_uid})
    print(f"Comptes : professeur={DEMO_PROF['login']} (uid {prof_uid}), étudiant={DEMO_STUDENT['login']} (uid {stud_uid})")

    # 2. Le professeur dépose les supports et génère les résumés
    published_ids = set()
    results = []
    for fname, mod_code, title, publish, keywords in COURSES:
        teacher = TEACHERS[mod_code]
        prof = admin("ensiasd.professor", "search_read", [("code", "=", teacher["prof_code"])], fields=["name", "email"])[0]
        if teacher != DEMO_PROF:
            uid = ensure_user(admin, teacher["login"], demo_password(teacher), prof["name"], prof["email"],
                              "ensiasd_scolarite_ai.group_ensiasd_professor")
            admin("ensiasd.professor", "write", [prof["id"]], {"user_id": uid})
        p = Odoo(a.url, a.db, teacher["login"], demo_password(teacher))
        raw = (COURSES_DIR / fname).read_bytes()
        mod_id = p("ensiasd.module", "search", [("code", "=", mod_code)])[0]
        vals = {
            "name": title,
            "module_id": mod_id,
            "professor_id": prof["id"],
            "attachment_file": base64.b64encode(raw).decode(),
            "attachment_filename": fname,
        }
        existing = p("ensiasd.course.material", "search", [("name", "=", title)])
        if existing:
            mat_id = existing[0]
            p("ensiasd.course.material", "write", [mat_id], {**vals, "state": "draft"})
        else:
            mat_id = p("ensiasd.course.material", "create", vals)
        p("ensiasd.course.material", "action_generate_ai_summary", [mat_id])
        if publish:
            published_ids.add(mat_id)
            p("ensiasd.course.material", "action_publish_summary", [mat_id])
        rec = p("ensiasd.course.material", "read", [mat_id], fields=["ai_summary", "ai_model_used", "state"])[0]
        ev = evaluate(raw.decode("utf-8"), rec["ai_summary"], keywords)
        results.append({"support": title, "module": mod_code, "statut": rec["state"],
                        "modele": rec["ai_model_used"], "resume": rec["ai_summary"], **ev})
        print(f"- {mod_code} [{rec['state']}] {rec['ai_model_used']} : compression {ev['taux_compression_pct']}%,"
              f" couverture {ev['couverture_pct']}% / hors 'À retenir' {ev['couverture_hors_a_retenir_pct']}% (manque : {', '.join(ev['notions_manquantes']) or 'rien'})")

    # 3. Contrôle des droits côté étudiant
    s = Odoo(a.url, a.db, DEMO_STUDENT["login"], demo_password(DEMO_STUDENT))
    visible = s("ensiasd.course.material", "search_read", [], fields=["name", "state"])
    assert {row["id"] for row in visible} == published_ids, visible
    own_grades = s("ensiasd.grade", "search_count", [])
    all_grades = admin("ensiasd.grade", "search_count", [])
    checks = {
        "supports_visibles_etudiant": [v["name"] for v in visible],
        "etudiant_voit_uniquement_publies": all(v["state"] == "published" for v in visible) and len(visible) == 2,
        "notes_visibles_etudiant": own_grades,
        "notes_totales": all_grades,
    }
    try:
        s("ensiasd.course.material", "write", [visible[0]["id"]], {"name": visible[0]["name"]})
        checks["etudiant_peut_modifier"] = True
    except xmlrpc.client.Fault:
        checks["etudiant_peut_modifier"] = False
    assert not checks["etudiant_peut_modifier"] and checks["etudiant_voit_uniquement_publies"]
    assert own_grades == admin("ensiasd.grade", "search_count", [("student_id", "=", stud["id"])]) > 0
    print("Contrôles étudiant :", json.dumps(checks, ensure_ascii=False))

    OUT_JSON.write_text(json.dumps({"resumes": results, "controles_droits": checks}, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print(f"Résultats écrits dans {OUT_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
