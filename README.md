<img src="addons/ensiasd_scolarite_ai/static/description/ensiasd.png" width="185" alt="ENSIASD">

# Gestion de la scolarité sous Odoo 17

**Hajar Errahmouni · Youssef Ait Jilali · Youness Elalaoui**<br>
ENSIASD Taroudant · Filière MGSI · Année universitaire 2026–2027<br>
Projet de fin de module ERP encadré par **Pr. Basma SAAD**

[**Lire le rapport final (PDF, 25 pages)**](docs/Rapport_Projet_ERP_ENSIASD.pdf) · [Source LaTeX](docs/Rapport_Projet_ERP_ENSIASD.tex) · [Recette fonctionnelle](docs/CONFORMITE.md)

## Présentation

Le projet centralise dans Odoo les inscriptions, les emplois du temps, les évaluations et les notes issus de sept classeurs Excel. Un enseignant peut déposer un support de cours, générer un résumé avec TextRank, le relire et le publier pour les étudiants concernés.

Le jeu de démonstration comprend 36 étudiants, 10 professeurs et 16 modules répartis entre MGSI, SDIA et SICS. Les affectations et les plannings sont fictifs.

## Contributions du trinôme

| Membre | Responsabilités |
|---|---|
| Hajar Errahmouni | Analyse des besoins, modélisation relationnelle, pilotage de la migration des sept classeurs et contrôle de cohérence des données |
| Youssef Ait Jilali | Déploiement Docker, intégration des applications Odoo, conception des vues et gestion des droits |
| Youness Elalaoui | Client XML-RPC, résumé automatique, tests unitaires, formation et mise en forme du rapport |

## Examiner les résultats

- [Bilan de migration](data/cleaned/quality_report.md) et [journal des corrections](data/cleaned/corrected_rows.csv)
- [Évaluation des résumés et contrôle des droits](docs/evaluation_resumes_ia.json)
- [19 captures Odoo](docs/rapport_captures) et [5 captures de déploiement](docs/installation)
- [Module de scolarité](addons/ensiasd_scolarite_ai) et [tests](tests)

## Installation locale sous Windows

Cloner le [dépôt du projet](https://github.com/Errahmouni-Hajar/ERP_odoo_project), ouvrir PowerShell à sa racine et démarrer Docker Desktop. Les commandes suivantes sont prévues pour une base de démonstration neuve. Les sept classeurs sont déjà fournis. Pour mettre à jour une base existante, consulter la [procédure de mise à niveau](docs/CONFORMITE.md).

```powershell
python -m pip install -r requirements.txt

# 1. Facultatif — régénérer les sept classeurs de démonstration
# python scripts\generate_raw_excel.py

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

Les 19 captures de la plateforme et les 5 captures Windows sont incluses. Depuis la racine du dépôt, lancer `tectonic docs/Rapport_Projet_ERP_ENSIASD.tex` ou compiler cette [source LaTeX](docs/Rapport_Projet_ERP_ENSIASD.tex) avec XeLaTeX depuis le dossier docs.

## Utilisation locale

Ouvrir http://localhost:8069 avec la base ensiasd_erp. Les comptes de démonstration sont prof.elamrani, prof.chraibi, prof.tazi et etud.mansouri. Ne pas publier le fichier .env. Les identifiants par défaut sont réservés au développement sur un poste isolé.
