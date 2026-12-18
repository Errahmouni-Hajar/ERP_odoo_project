# Système de Gestion ERP de l'ENSIASD Taroudant (Odoo 17 + IA)

[**Lire le rapport final • 25 pages**](docs/Rapport_Projet_ERP_ENSIASD.pdf) · [Captures Odoo](docs/rapport_captures) · [Installation](docs/installation) · [Résultats de la recette](docs/CONFORMITE.md)

Hajar Errahmouni, Youssef Ait Jilali et Youness Elalaoui — Encadrement : Pr. Basma SAAD.

Le jeu de démonstration réunit 36 étudiants, 10 enseignants, 16 modules et 3 filières (MGSI, SDIA et SICS). Le logo est une création du projet. Les affectations et plannings sont fictifs.

Solution complète pour le projet de fin de module ERP : remplacement des 7 fichiers Excel dispersés par **Odoo 17** avec un module personnalisé de **résumé de cours par IA**.

## Structure du projet
- `data/raw/` : 7 fichiers Excel bruts réalistes contenant du bruit volontaire (`scripts/generate_raw_excel.py`).
- `migration/` : Pipeline ETL de nettoyage + rapport qualité (`clean_and_prepare.py`) et import XML-RPC vers Odoo (`import_to_odoo.py`).
- `addons/ensiasd_scolarite_ai/` : Module Odoo 17 personnalisé (modèles académiques, sécurité RBAC Admin/Professeur/Étudiant, intégration `contacts`/`hr`/`calendar`/`mail`, et résumé IA Gemini/OpenAI/TextRank local).
- `docker-compose.yml` & `config/odoo.conf` : Déploiement Odoo 17 (`odoo:17.0-20260817`) + PostgreSQL 15 (`postgres:15-alpine`).
- `data/courses/` : 3 supports de cours utilisés pour la recette et l'évaluation du résumé IA.
- `scripts/demo_ai_summary.py` : recette IA de bout en bout (comptes Prof/Étudiant de démo, dépôt, résumé, publication, contrôle des droits) → `docs/evaluation_resumes_ia.json`.
- `scripts/capture_screenshots.py` : captures d'écran Odoo (Selenium + Edge headless) → `docs/captures/`.
- `tests/test_project.py` : Suite de tests automatisés.
- `docs/Rapport_Projet_ERP_ENSIASD.pdf` : Rapport complet du projet (source LaTeX dans `docs/Rapport_Projet_ERP_ENSIASD.tex`).

## Validation et captures

Voir [la grille de conformité et la recette](docs/CONFORMITE.md) pour la mise à niveau, les résultats et les écrans documentés.
Les captures et rapports historiques ne reflètent pas cette révision. Le scénario de démo utilise trois enseignants et un étudiant.

## Commandes rapides

```powershell
python -m pip install -r requirements.txt

# 1. Générer les 7 fichiers Excel bruités
python scripts\generate_raw_excel.py

# 2. Nettoyer les données et générer le rapport de contrôle qualité
python migration\clean_and_prepare.py

# 3. Lancer les tests automatisés
python -m unittest discover -s tests -v

# 4. Démarrer Odoo 17 + PostgreSQL (nécessite Docker Desktop lancé)
docker compose up -d db

# 5. Créer la base 'ensiasd_erp' et installer le module
docker compose run --rm odoo odoo -d ensiasd_erp -i ensiasd_scolarite_ai --without-demo=all --stop-after-init
docker compose up -d odoo
# Attendre que http://localhost:8069 réponde.

# 6. Importer les données nettoyées dans Odoo
python migration\import_to_odoo.py --url http://localhost:8069 --db ensiasd_erp --user admin --password admin

# 7. Choisir quatre mots de passe locaux avant de lancer la démonstration.
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
python scripts/demo_ai_summary.py
Get-Content -Raw -Encoding utf8 tests/recette_odoo.py | docker compose exec -T odoo odoo shell -d ensiasd_erp --no-http --log-level=error
```

## Reproduire le PDF

Les 19 captures de la plateforme et les 5 captures Windows sont incluses. Depuis la racine du dépôt, lancer `tectonic docs/Rapport_Projet_ERP_ENSIASD.tex` ou compiler cette [source LaTeX](docs/Rapport_Projet_ERP_ENSIASD.tex) avec XeLaTeX depuis le dossier docs. Les anciens générateurs Python et les autres versions Markdown et LaTeX sont historiques.

## Utilisation locale

Ouvrir http://localhost:8069 avec la base ensiasd_erp. Les comptes de démonstration sont prof.elamrani, prof.chraibi, prof.tazi et etud.mansouri. Ne pas publier le fichier .env. Les identifiants par défaut sont réservés au développement sur un poste isolé.
