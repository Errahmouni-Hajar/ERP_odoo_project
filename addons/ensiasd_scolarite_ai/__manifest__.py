{
    "name": "ENSIASD Scolarité & Résumé IA",
    "version": "17.0.1.0.0",
    "category": "Education",
    "summary": "Gestion centralisée de la scolarité ENSIASD Taroudant avec résumé de cours par IA",
    "description": """
Module Odoo personnalisé pour l'ENSIASD Taroudant :
- Gestion des filières, modules, étudiants et professeurs
- Intégration avec Contacts (res.partner), Employés (hr.employee) et Calendrier (calendar.event)
- Emplois du temps, contrôles, examens et notes (CC + Examen -> Note finale)
- Dépôt de supports de cours par les professeurs et génération automatique de résumés par IA
    """,
    "author": "Trinôme ENSIASD Taroudant",
    "license": "LGPL-3",
    "depends": ["base", "contacts", "hr", "calendar", "mail"],
    "data": [
        "security/ensiasd_security.xml",
        "security/ir.model.access.csv",
        "views/ensiasd_views.xml",
        "views/ensiasd_menus.xml",
    ],
    "installable": True,
    "application": True,
}
