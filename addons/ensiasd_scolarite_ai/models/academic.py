from odoo import api, fields, models
from odoo.exceptions import ValidationError


class EnsiasdFiliere(models.Model):
    _name = "ensiasd.filiere"
    _description = "Filière ENSIASD"
    _order = "code"

    code = fields.Char(string="Code", required=True)
    name = fields.Char(string="Intitulé de la filière", required=True)
    module_ids = fields.Many2many("ensiasd.module", "ensiasd_module_track_rel", "track_id", "module_id", string="Modules")
    student_ids = fields.One2many("ensiasd.student", "filiere_id", string="Étudiants")

    _sql_constraints = [
        ("code_unique", "unique(code)", "Le code de la filière doit être unique."),
    ]


class EnsiasdModule(models.Model):
    _name = "ensiasd.module"
    _description = "Module d'enseignement"
    _order = "code"

    code = fields.Char(string="Code Module", required=True)
    name = fields.Char(string="Intitulé", required=True)
    filiere_ids = fields.Many2many("ensiasd.filiere", "ensiasd_module_track_rel", "module_id", "track_id",
                                   string="Filières", required=True)
    coefficient = fields.Integer(string="Coefficient", default=3)
    semester = fields.Selection(
        [("S1", "S1"), ("S2", "S2"), ("S3", "S3"), ("S4", "S4"), ("S5", "S5"), ("S6", "S6")],
        string="Semestre",
        default="S3",
    )
    professor_ids = fields.Many2many("ensiasd.professor", string="Professeurs")
    material_ids = fields.One2many("ensiasd.course.material", "module_id", string="Supports & Résumés IA")

    _sql_constraints = [
        ("code_unique", "unique(code)", "Le code du module doit être unique."),
    ]


class EnsiasdStudent(models.Model):
    _name = "ensiasd.student"
    _description = "Étudiant ENSIASD"
    _order = "cne"

    cne = fields.Char(string="CNE", required=True)
    name = fields.Char(string="Nom complet", required=True)
    email = fields.Char(string="Email")
    phone = fields.Char(string="Téléphone")
    birth_date = fields.Date(string="Date de naissance")
    filiere_id = fields.Many2one("ensiasd.filiere", string="Filière", required=True)
    partner_id = fields.Many2one("res.partner", string="Contact Odoo", ondelete="set null")
    user_id = fields.Many2one("res.users", string="Compte Utilisateur", ondelete="set null")
    grade_ids = fields.One2many("ensiasd.grade", "student_id", string="Notes")

    _sql_constraints = [
        ("cne_unique", "unique(cne)", "Le CNE de l'étudiant doit être unique."),
    ]


class EnsiasdProfessor(models.Model):
    _name = "ensiasd.professor"
    _description = "Professeur ENSIASD"
    _order = "code"

    code = fields.Char(string="ID Professeur", required=True)
    name = fields.Char(string="Nom complet", required=True)
    email = fields.Char(string="Email")
    phone = fields.Char(string="Téléphone")
    partner_id = fields.Many2one("res.partner", string="Contact Odoo", ondelete="set null")
    employee_id = fields.Many2one("hr.employee", string="Fiche Employé Odoo", ondelete="set null")
    user_id = fields.Many2one("res.users", string="Compte Utilisateur", ondelete="set null")
    module_ids = fields.Many2many("ensiasd.module", string="Modules enseignés")

    _sql_constraints = [
        ("code_unique", "unique(code)", "L'identifiant professeur doit être unique."),
    ]


class EnsiasdSchedule(models.Model):
    _name = "ensiasd.schedule"
    _description = "Emploi du temps"
    _order = "day_of_week, start_time"

    professor_id = fields.Many2one("ensiasd.professor", string="Professeur", required=True)
    module_id = fields.Many2one("ensiasd.module", string="Module", required=True)
    filiere_id = fields.Many2one("ensiasd.filiere", string="Filière", required=True)
    day_of_week = fields.Selection(
        [
            ("lundi", "Lundi"),
            ("mardi", "Mardi"),
            ("mercredi", "Mercredi"),
            ("jeudi", "Jeudi"),
            ("vendredi", "Vendredi"),
            ("samedi", "Samedi"),
        ],
        string="Jour",
        required=True,
    )
    start_time = fields.Char(string="Heure début", required=True)
    end_time = fields.Char(string="Heure fin", required=True)
    room = fields.Char(string="Salle", required=True)


class EnsiasdExam(models.Model):
    _name = "ensiasd.exam"
    _description = "Contrôle / Examen"
    _order = "exam_date, start_time"

    name = fields.Char(string="Libellé", required=True)
    exam_type = fields.Selection(
        [("controle", "Contrôle Continu"), ("examen", "Examen Final")],
        string="Type",
        required=True,
    )
    module_id = fields.Many2one("ensiasd.module", string="Module", required=True)
    filiere_id = fields.Many2one("ensiasd.filiere", string="Filière", required=True)
    exam_date = fields.Date(string="Date", required=True)
    start_time = fields.Char(string="Heure début", required=True)
    end_time = fields.Char(string="Heure fin", required=True)
    room = fields.Char(string="Salle", required=True)
    proctor_ids = fields.Many2many("ensiasd.professor", string="Surveillants")
    calendar_event_id = fields.Many2one("calendar.event", string="Événement Calendrier", ondelete="set null")


class EnsiasdGrade(models.Model):
    _name = "ensiasd.grade"
    _description = "Note étudiant"
    _order = "student_id, module_id"

    student_id = fields.Many2one("ensiasd.student", string="Étudiant", required=True, ondelete="cascade")
    module_id = fields.Many2one("ensiasd.module", string="Module", required=True, ondelete="cascade")
    filiere_id = fields.Many2one(related="student_id.filiere_id", string="Filière", store=True)
    note_cc = fields.Float(string="Note CC (40%)", digits=(4, 2))
    note_examen = fields.Float(string="Note Examen (60%)", digits=(4, 2))
    note_finale = fields.Float(string="Note Finale", compute="_compute_note_finale", store=True, digits=(4, 2))
    status = fields.Selection(
        [("valide", "Validé"), ("rattrapage", "Rattrapage")],
        string="Décision",
        compute="_compute_note_finale",
        store=True,
    )

    _sql_constraints = [
        ("student_module_unique", "unique(student_id, module_id)", "Une seule note par étudiant et par module."),
    ]

    @api.constrains("student_id", "module_id")
    def _check_enrolment(self):
        for grade in self:
            if grade.student_id.filiere_id not in grade.module_id.filiere_ids:
                raise ValidationError("Ce module ne fait pas partie de la filière de l’étudiant.")
            if not self.env.user.has_group("ensiasd_scolarite_ai.group_ensiasd_admin"):
                if self.env.user not in grade.module_id.professor_ids.user_id:
                    raise ValidationError("Seul un enseignant affecté au module peut saisir ses notes.")

    @api.constrains("note_cc", "note_examen")
    def _check_grades_range(self):
        for rec in self:
            if not (0.0 <= rec.note_cc <= 20.0) or not (0.0 <= rec.note_examen <= 20.0):
                raise ValidationError("Les notes doivent être comprises entre 0 et 20.")

    @api.depends("note_cc", "note_examen")
    def _compute_note_finale(self):
        for rec in self:
            rec.note_finale = round(0.4 * rec.note_cc + 0.6 * rec.note_examen, 2)
            rec.status = "valide" if rec.note_finale >= 10.0 else "rattrapage"
