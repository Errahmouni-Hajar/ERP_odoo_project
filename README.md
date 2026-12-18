# Système de Gestion ERP de l'ENSIASD Taroudant (Odoo 17 + IA)

Solution complète pour le projet de fin de module ERP : remplacement des 7 fichiers Excel dispersés par **Odoo 17** avec un module personnalisé de **résumé de cours par IA**.

## Structure du projet
- `data/raw/` : 7 fichiers Excel bruts réalistes contenant du bruit volontaire (`scripts/generate_raw_excel.py`).
- `migration/` : Pipeline ETL de nettoyage + rapport qualité (`clean_and_prepare.py`) et import XML-RPC vers Odoo (`import_to_odoo.py`).
- `addons/ensiasd_scolarite_ai/` : Module Odoo 17 personnalisé (modèles académiques, sécurité RBAC Admin/Professeur/Étudiant, intégration `contacts`/`hr`/`calendar`/`mail`, et résumé IA Gemini/OpenAI/Extractif Local).
- `docker-compose.yml` & `config/odoo.conf` : Déploiement Odoo 17 (`odoo:17.0-20260817`) + PostgreSQL 15 (`postgres:15-alpine`).
- `data/courses/` : 3 supports de cours utilisés pour la recette et l'évaluation du résumé IA.
- `scripts/demo_ai_summary.py` : recette IA de bout en bout (comptes Prof/Étudiant de démo, dépôt, résumé, publication, contrôle des droits) → `docs/evaluation_resumes_ia.json`.
- `scripts/capture_screenshots.py` : captures d'écran Odoo (Selenium + Edge headless) → `docs/captures/`.
- `tests/test_project.py` : Suite de tests automatisés.
- `docs/Rapport_Projet_ERP_ENSIASD.pdf` : Rapport complet du projet (généré via `scripts/build_report_pdf.py`).

## Validation et captures

Voir [la grille de conformité et la recette](docs/CONFORMITE.md) pour la mise à niveau, les résultats et les écrans à fournir.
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

# 7. Recette du résumé IA + captures d'écran + rapport PDF
#    (copier .env.example en .env et choisir les mots de passe des comptes de démo)
python scripts\demo_ai_summary.py
python scripts\capture_screenshots.py
# Le générateur historique ne doit pas servir à la remise finale.
```

## Livrables
- **Rapport PDF** : `docs/Rapport_Projet_ERP_ENSIASD.pdf`
- **Source LaTeX** : `docs/rapport_erp_ensiasd.tex`
- **Interface Odoo locale** : `http://localhost:8069` (base `ensiasd_erp`)

