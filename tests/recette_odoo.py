"""Exécuter dans odoo shell sur la base de démonstration après demo_ai_summary.py."""
from base64 import b64encode
from io import BytesIO
from itertools import combinations
from odoo.exceptions import AccessError, ValidationError, UserError
from reportlab.pdfgen.canvas import Canvas
import pytz


def refuse(action):
    try:
        with env.cr.savepoint():
            action()
    except (AccessError, ValidationError, UserError):
        return
    raise AssertionError("Action interdite acceptée")


def check():
    def model(name):
        return env["ensiasd." + name]

    def user(login):
        found = env["res.users"].search([("login", "=", login)])
        return found.ensure_one()

    teacher = user("prof.elamrani")
    student = user("etud.mansouri")
    for account in (teacher, student, user("admin")):
        for name in ("student", "professor", "module", "filiere", "grade", "schedule", "exam", "course.material"):
            views = model(name).with_user(account).get_views([(False, "tree"), (False, "form")])["views"]
            assert views["tree"]["arch"] and views["form"]["arch"]
    print("OK : vues liste et formulaire pour les trois rôles")
    modules = model("module").search([])
    assert len(modules) == 16 and sum(len(m.filiere_ids) for m in modules) == 18
    assert len(modules.filtered(lambda m: m.code == "MOD-11").filiere_ids) == 2
    assert len(model("student").search([]).partner_id) == 36
    assert len(model("professor").search([]).employee_id) == 10
    assert len(model("professor").search([]).partner_id) == 10
    assert model("student").with_user(student).search_count([]) == 1
    mgsi = model("filiere").search([("code", "=", "MGSI")]).ensure_one()
    assert set(mgsi.student_ids.mapped("name")) == {"Hajar Errahmouni", "Youssef Ait Jilali", "Youness Elalaoui"}
    assert "Pr. Basma SAAD" in mgsi.module_ids.professor_ids.mapped("name")
    assert set(mgsi.module_ids.mapped("code")) == {"MOD-01", "MOD-12", "MOD-13", "MOD-14", "MOD-15", "MOD-16"}
    for course in mgsi.module_ids:
        domain = [("filiere_id", "=", mgsi.id), ("module_id", "=", course.id)]
        slot = model("schedule").search(domain).ensure_one()
        assert slot.professor_id in course.professor_ids
        assert sorted(model("exam").search(domain).mapped("exam_type")) == ["controle", "examen"]
    exams = model("exam").search([])
    assert len(exams) == len(exams.calendar_event_id) == 36
    assert model("schedule").search_count([]) == 24
    assert model("schedule").with_user(teacher).search_count([]) == 2
    assert model("exam").with_user(student).search_count([]) == 12
    zone = pytz.timezone("Africa/Casablanca")
    for exam in exams:
        assert len(exam.proctor_ids) == 2 and exam.filiere_id in exam.module_id.filiere_ids
        for dt, hour in [(exam.calendar_event_id.start, exam.start_time), (exam.calendar_event_id.stop, exam.end_time)]:
            local = pytz.utc.localize(dt).astimezone(zone)
            assert local.date() == exam.exam_date and local.strftime("%H:%M") == hour
    for a, b in combinations(exams, 2):
        if a.exam_date == b.exam_date and a.start_time < b.end_time and b.start_time < a.end_time:
            assert a.filiere_id != b.filiere_id and a.room != b.room and not (a.proctor_ids & b.proctor_ids)
    print("OK : contacts, employés, modules, planning, surveillants et événements")
    grades = model("grade").search([])
    assert len(grades) == 130
    assert all(g.note_finale == round(.4 * g.note_cc + .6 * g.note_examen, 2) for g in grades)
    own = model("grade").with_user(student).search([])
    assert len(own) == 3 and own.student_id.user_id == student
    refuse(lambda: own[:1].write({"note_cc": 15}))
    assigned = model("grade").with_user(teacher).search([])
    expected = grades.filtered(lambda g: teacher in g.module_id.professor_ids.user_id)
    assert assigned and set(assigned.ids) == set(expected.ids)
    grade = assigned[0]
    grade.write({"note_cc": 10, "note_examen": 10})
    assert grade.note_finale == 10 and grade.status == "valide"
    grade.write({"note_cc": 9})
    assert grade.status == "rattrapage"
    refuse(lambda: grade.write({"note_cc": 21}))
    refuse(lambda: (grades - expected)[0].with_user(teacher).write({"note_cc": 10}))
    print("OK : 130 notes, lecture, saisie, seuil et refus hors périmètre")
    materials = model("course.material")
    visible = materials.with_user(student).search([])
    assert len(visible) == 2 and all(r.state == "published" for r in visible)
    hidden = materials.search([("state", "=", "summarized")]).ensure_one()
    hidden.with_user(user("prof.tazi")).action_publish_summary()
    assert materials.with_user(student).search_count([]) == 2
    refuse(lambda: visible[0].write({"name": "Interdit"}))
    refuse(lambda: hidden.with_user(teacher).write({"name": "Interdit"}))
    rec = materials.with_user(teacher).search([]).ensure_one()
    pdf = BytesIO()
    canvas = Canvas(pdf)
    canvas.drawString(40, 690, "La migration des donnees commence par une analyse des fichiers Excel.")
    canvas.save()
    rec.write({"attachment_file": b64encode(pdf.getvalue()), "attachment_filename": "cours.pdf"})
    assert rec.state == "draft" and not rec.ai_summary
    refuse(rec.action_publish_summary)
    rec.action_generate_ai_summary()
    assert "migration" in rec.ai_summary.lower()
    rec.action_publish_summary()
    assert rec.with_user(student).read(["ai_summary"])[0]["ai_summary"] == rec.ai_summary
    print("OK : PDF, nouvelle version, publication et filtrage par filière")


try:
    check()
finally:
    env.cr.rollback()
