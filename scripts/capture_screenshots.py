"""Captures d'écran de l'instance Odoo pour le rapport (Selenium + Edge headless).

Prérequis : Odoo démarré (docker compose up -d), données importées et
scripts/demo_ai_summary.py exécuté (comptes professeur/étudiant + supports de cours).

Usage :
    python scripts/capture_screenshots.py --url http://localhost:8069
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "captures"
sys.path.insert(0, str(ROOT / "scripts"))
from demo_ai_summary import DEMO_PROF, DEMO_STUDENT, demo_password, Odoo  # noqa: E402

A = "ensiasd_scolarite_ai."


def new_driver() -> webdriver.Edge:
    opts = webdriver.EdgeOptions()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--lang=fr-FR")
    return webdriver.Edge(options=opts)


def login(drv, url: str, user: str, pwd: str) -> None:
    drv.get(f"{url}/web/login?db=ensiasd_erp")
    drv.find_element(By.ID, "login").send_keys(user)
    drv.find_element(By.ID, "password").send_keys(pwd)
    drv.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
    WebDriverWait(drv, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, ".o_main_navbar")))


def shot(drv, url: str, path: str, name: str, ready: str = ".o_content", before=None) -> None:
    drv.get(f"{url}/web#{path}")
    WebDriverWait(drv, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, ready)))
    time.sleep(1.5)
    if before:
        before(drv)
        time.sleep(1.5)
    drv.save_screenshot(str(OUT / name))
    print("capture :", name)


def calendar_to_exam_week(drv) -> None:
    """Afficher tous les calendriers et reculer jusqu'à la semaine des contrôles (semaine 46, nov. 2026)."""
    drv.execute_script("""
        let el = document.querySelector('.o_onboarding_step');
        if (el) {
            while (el.parentElement && !el.parentElement.querySelector('.fc, .o_calendar_renderer')) el = el.parentElement;
            el.remove();
        }""")
    box = drv.find_elements(By.CSS_SELECTOR, ".o_calendar_filter_item[data-value=all] input")
    if box and not box[0].is_selected():
        box[0].click()
        time.sleep(1.5)
    for _ in range(12):
        header = drv.find_element(By.CSS_SELECTOR, ".o_calendar_view").text
        if "Week 46" in header or "Semaine 46" in header:
            return
        drv.find_element(By.CSS_SELECTOR, ".o_calendar_button_prev").click()
        time.sleep(1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8069")
    a = ap.parse_args()
    def support(account, code):
        client = Odoo(a.url, "ensiasd_erp", account["login"], demo_password(account))
        return client("ensiasd.course.material", "search", [("module_id.code", "=", code)])[0]
    prof_id = support(DEMO_PROF, "MOD-01")
    student_id = support(DEMO_STUDENT, "MOD-05")
    OUT.mkdir(parents=True, exist_ok=True)

    # Administration
    d = new_driver()
    try:
        login(d, a.url, "admin", "admin")
        shot(d, a.url, f"action={A}action_ensiasd_students", "01_admin_etudiants.png", ".o_list_view")
        shot(d, a.url, f"action={A}action_ensiasd_professors", "02_admin_professeurs.png", ".o_list_view, .o_kanban_view")
        shot(d, a.url, "action=hr.open_view_employee_list_my", "03_admin_employes_hr.png", ".o_kanban_view, .o_list_view")
        shot(d, a.url, f"action={A}action_ensiasd_exams", "04_admin_controles_examens.png", ".o_list_view")
        shot(d, a.url, "action=calendar.action_calendar_event", "05_admin_calendrier.png", ".o_calendar_view",
             before=calendar_to_exam_week)
        shot(d, a.url, f"action={A}action_ensiasd_grades", "06_admin_notes.png", ".o_list_view")
        shot(d, a.url, f"action={A}action_ensiasd_schedules", "07_admin_emplois_du_temps.png", ".o_list_view")
    finally:
        d.quit()

    # Professeur : support de cours + résumé IA + chatter
    d = new_driver()
    try:
        login(d, a.url, DEMO_PROF["login"], demo_password(DEMO_PROF))
        shot(d, a.url, f"action={A}action_ensiasd_materials", "08_prof_supports.png", ".o_list_view, .o_kanban_view")
        shot(d, a.url, f"model=ensiasd.course.material&id={prof_id}&view_type=form", "09_prof_resume_ia_formulaire.png", ".o_form_view")
    finally:
        d.quit()

    # Étudiant : ne voit que les résumés publiés
    d = new_driver()
    try:
        login(d, a.url, DEMO_STUDENT["login"], demo_password(DEMO_STUDENT))
        shot(d, a.url, f"action={A}action_ensiasd_materials", "10_etudiant_resumes_publies.png", ".o_list_view, .o_kanban_view")
        shot(d, a.url, f"model=ensiasd.course.material&id={student_id}&view_type=form", "11_etudiant_resume_detail.png", ".o_form_view")
        shot(d, a.url, f"action={A}action_ensiasd_grades", "12_etudiant_ses_notes.png", ".o_list_view")
    finally:
        d.quit()


if __name__ == "__main__":
    main()
