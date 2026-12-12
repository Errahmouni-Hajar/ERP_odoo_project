# Projet de fin de module ERP : Système de gestion de l'ENSIASD Taroudant

**Établissement :** ENSIASD Taroudant  
**Module :** ERP / Progiciels de Gestion Intégrés  
**Trinôme :** Hajar Errahmouni, Youssef Ait Jilali, Youness Elalaoui  
**Modalité :** Trinôme — Durée : 15 jours  
**Encadrante :** Pr. Basma Saad  
**Dépôt code source :** https://github.com/drewcanflyy/erp-odoo

---

## 1. Cadrage et analyse des besoins

### 1.1 Contexte et objectifs
L'ENSIASD Taroudant gère actuellement sa scolarité à l'aide de 7 fichiers Excel dispersés (étudiants, professeurs, modules/filières, emplois du temps, contrôles, examens et notes). Cette organisation engendre des doublons, des erreurs de saisie, un manque de traçabilité et l'absence de portail unifié.  
L'objectif est de déployer **Odoo 17 Community** pour centraliser la scolarité et d'y intégrer un **module personnalisé de résumé de cours par Intelligence Artificielle**.

### 1.2 Acteurs du système
| Acteur | Rôle principal |
|---|---|
| **Administration / Scolarité** | Paramétrage des filières, modules, emplois du temps, examens, import des données, gestion des comptes. |
| **Professeur** | Consultation des emplois du temps et surveillances, saisie des notes, dépôt des supports de cours et génération/publication des résumés IA. |
| **Étudiant** | Consultation de l'emploi du temps, calendrier des examens, notes personnelles et résumés de cours générés par IA. |

### 1.3 Limites de l'existant (fichiers Excel)
- **Dispersion et redondance** : mêmes étudiants/professeurs dupliqués dans plusieurs classeurs.
- **Absence de contrôle d'intégrité** : formats de dates (`DD/MM/YYYY`, `YYYY.MM.DD`), téléphones (`06...`, `+212...`, `N/A`), notes hors bornes (`23.5/20`) ou décimales avec virgule (`14,5`).
- **Sécurité inexistante** : pas de droits d'accès par rôle ni d'historique des modifications.
- **Aucun service pédagogique intelligent** pour aider les étudiants à réviser.

### 1.4 Besoins fonctionnels et non fonctionnels
- **Fonctionnels** : gestion des référentiels (filières, modules, étudiants, professeurs), planification (horaires, contrôles, examens), calcul automatique des notes (`0.4 * CC + 0.6 * Examen`), dépôt de supports et résumé IA consultable.
- **Non fonctionnels** : conteneurisation Docker, contrôle d'accès RBAC (3 groupes Odoo), traçabilité (Chatter `mail.thread`), résilience hors-ligne du module IA (fallback extractif).

---

## 2. Conception de la solution

### 2.1 Architecture technique
- **Couche présentation & métier** : Odoo 17 (Python 3, XML views, QWeb).
- **Couche données** : PostgreSQL 15 (image `postgres:15-alpine`).
- **Couche ETL & Migration** : Scripts Python (`openpyxl`, `csv`, `xmlrpc.client`).
- **Service IA** : Intégration directe dans le modèle `ensiasd.course.material` via API Gemini 2.0 Flash / OpenAI-compatible + moteur extractif local (méthode d'Edmundson) en fallback.
- **Déploiement** : `docker-compose.yml` (services `db` et `odoo`, image `odoo:17.0-20260817` figée pour garantir des déploiements reproductibles).

### 2.2 Modèle de données
Le module personnalisé `ensiasd_scolarite_ai` s'appuie sur 7 modèles métiers reliés aux modèles standards Odoo :
- `ensiasd.filiere` (`code`, `name`)
- `ensiasd.module` (`code`, `name`, `filiere_id`, `coefficient`, `semester`)
- `ensiasd.student` (`cne`, `name`, `email`, `phone`, `birth_date`, `filiere_id`, `partner_id -> res.partner`, `user_id -> res.users`)
- `ensiasd.professor` (`code`, `name`, `email`, `phone`, `partner_id -> res.partner`, `employee_id -> hr.employee`, `module_ids`)
- `ensiasd.schedule` (`professor_id`, `module_id`, `filiere_id`, `day_of_week`, `start_time`, `end_time`, `room`)
- `ensiasd.exam` (`name`, `exam_type`, `module_id`, `exam_date`, `room`, `proctor_ids`, `calendar_event_id -> calendar.event`)
- `ensiasd.grade` (`student_id`, `module_id`, `note_cc`, `note_examen`, `note_finale`, `status`)
- `ensiasd.course.material` (`name`, `module_id`, `professor_id`, `attachment_file`, `raw_text`, `ai_summary`, `ai_model_used`, `state`)

### 2.3 Rôles et droits d'accès
Définis dans `security/ensiasd_security.xml` et `security/ir.model.access.csv` :
- **Étudiant (`group_ensiasd_student`)** : lecture seule sur filières/modules/horaires/examens ; lecture restreinte par Record Rules à ses propres notes et aux supports au statut `published`.
- **Professeur (`group_ensiasd_professor`)** : hérite d'Étudiant + création/édition de ses propres supports de cours (`action_generate_ai_summary`, `action_publish_summary`) et saisie des notes.
- **Administration (`group_ensiasd_admin`)** : accès complet CRUD sur tous les modèles. Le compte `admin` y est rattaché à l'installation. Comme ce groupe hérite des groupes Professeur et Étudiant, deux règles `[(1, '=', 1)]` lui sont ajoutées sur les notes et les supports : Odoo combine en OU les règles de tous les groupes de l'utilisateur, sinon l'administration ne verrait que « ses » notes.

---

## 3. Paramétrage d'Odoo (Modules standards utilisés et justifiés)

Conformément au cahier des charges (au moins 3 modules standards), nous avons activé et intégré **4 modules standards Odoo** :
1. **Contacts (`contacts` / `res.partner`)** : centralise les coordonnées normalisées des étudiants et des professeurs dans l'annuaire unique Odoo.
2. **Employés (`hr` / `hr.employee`)** : gère les fiches RH des professeurs (poste, email professionnel, téléphone, rattachement administratif).
3. **Calendrier (`calendar` / `calendar.event`)** : synchronise automatiquement chaque contrôle continu et examen final dans l'agenda Odoo avec date, créneau horaire et salle.
4. **Messagerie & Suivi (`mail` / `mail.thread`)** : assure la traçabilité (Chatter) sur les supports de cours et notifie lors de la génération et publication des résumés IA.

---

## 4. Développement du module personnalisé (`ensiasd_scolarite_ai`)

### 4.1 Choix du modèle d'IA et justification
Nous avons retenu une **architecture hybride** :
- **Mode principal (API LLM)** : **Gemini 2.0 Flash** (ou API compatible OpenAI via variables d'environnement `GEMINI_API_KEY` / `OPENAI_API_KEY`), choisi pour sa rapidité, son coût très faible, sa fenêtre de contexte large adaptée aux supports PDF complets et la qualité de sa structuration en français.
- **Mode fallback local (hors-ligne)** : un résumeur **extractif inspiré de la méthode d'Edmundson**, exécuté localement sans dépendance réseau, garantissant le fonctionnement du bouton Odoo même sans clé API. Le score de chaque phrase combine :
- la **fréquence** des mots pleins du document (TF, normalisée par la longueur de la phrase) ;
- un **bonus terminologique** pour les termes techniques rares (acronymes comme AES ou TF-IDF, termes avec chiffres comme SHA-256) ;
- un **bonus de position** pour la première phrase de chaque paragraphe ;
- des **mots-indices** (« À retenir », « En résumé », « En conclusion ») qui forcent la sélection de la phrase de synthèse.

La sélection garde la meilleure phrase de **chaque paragraphe** (couverture de tout le cours), puis complète par score global ; les titres isolés sont écartés.

### 4.2 Méthode de résumé et intégration réelle dans Odoo
1. Le professeur crée une fiche `ensiasd.course.material`, sélectionne le module, dépose un fichier PDF/TXT (ou saisit le texte) et clique sur le bouton **"Générer Résumé IA"** (`action_generate_ai_summary`).
2. Le module extrait le texte brut (`pypdf` pour PDF, UTF-8 pour TXT), construit un prompt pédagogique structuré (Objectifs, Concepts clés, Points d'examen) et appelle le modèle IA.
3. Le résumé est enregistré dans `ai_summary` avec la traçabilité (`ai_model_used`, `summary_generated_at`), puis publié aux étudiants via **"Publier aux Étudiants"** (`action_publish_summary`).

### 4.3 Évaluation de la qualité sur des cours types et limites
Le scénario `scripts/demo_ai_summary.py` reproduit le parcours réel dans Odoo : un compte Professeur (Pr. Karim El Amrani) dépose 3 supports `.txt` (dossier `data/courses/`), clique sur « Générer Résumé IA » via l'action Odoo, puis publie 2 supports sur 3. Les résultats sont enregistrés dans `docs/evaluation_resumes_ia.json`.

**Protocole.** Pour chaque cours, nous avons listé à l'avance 5 à 6 notions clés qu'un bon résumé doit contenir, puis mesuré :
- le **taux de compression** (mots du résumé / mots du support) ;
- la **couverture** (part des notions clés présentes dans le résumé) ;
- la **couverture hors « À retenir »**, pour ne pas surestimer le moteur quand l'enseignant a déjà écrit une phrase de synthèse.

| Support (module) | Mots (source / résumé) | Compression | Couverture | Couverture hors « À retenir » |
|---|---:|---:|---:|---:|
| Ch. 1 Introduction aux ERP (MOD-01) | 330 / 202 | 61,2 % | 5/5 (100 %) | 100 % |
| Ch. 2 Prétraitement NLP (MOD-05) | 292 / 163 | 55,8 % | 6/6 (100 %) | 83,3 % |
| Ch. 3 Cryptographie (MOD-06) | 277 / 155 | 56,0 % | 6/6 (100 %) | 50,0 % |

**Comparaison avec la première version.** Le premier résumeur (TF moyen, 5 phrases fixes) n'obtenait que **16,7 %** de couverture sur les cours NLP et Cryptographie : il privilégiait les phrases de définition générale et ignorait les termes techniques (AES, RSA, GCM, TF-IDF). Le bonus terminologique et la sélection par paragraphe ont corrigé ce défaut.

![Figure 1 : Fiche support de cours côté professeur — boutons « Générer Résumé IA » / « Publier », modèle utilisé et résumé enregistré](captures/09_prof_resume_ia_formulaire.png)

**Limites constatées :**
- **Résumés encore longs** (56 à 61 % du texte) : le mode extractif garde une phrase par paragraphe, ce qui est trop pour un support de 8 paragraphes. Un LLM (Gemini/OpenAI) produit des résumés plus courts et reformulés, mais il n'a pas pu être évalué faute de clé d'API pendant les tests.
- **Dépendance à la structure du cours** : sur le cours de cryptographie, la moitié des notions clés ne figure que dans la phrase « À retenir ». Un support sans phrase de synthèse ni paragraphes donnera un résumé moins complet.
- **Pas de reformulation** : le mode extractif recopie des phrases ; il peut garder un pronom sans son antécédent (ex. « Elle repose sur… » dans le résumé de cryptographie).
- **PDF scannés** : un PDF purement image ne contient pas de texte extractible ; il faudrait ajouter un OCR (Tesseract).
- **Troncature à 18 000 caractères** pour maîtriser la latence des API, et risque d'hallucination en mode génératif, atténué par la relecture du professeur avant publication.
- **Évaluation limitée** : 3 cours et des notions clés choisies par l'équipe ; une évaluation plus solide demanderait un corpus plus large et une notation par des enseignants (ou un score ROUGE contre des résumés de référence).

---

## 5. Migration des données et contrôle qualité

### 5.1 Données brutes générées (`data/raw/`)
7 fichiers Excel ont été générés via `scripts/generate_raw_excel.py` : 36 lignes étudiants, 10 professeurs, 14 modules/filières, 17 horaires, 11 contrôles, 11 examens, 137 notes — incluant du bruit réaliste (doublons, espaces, formats de dates/téléphones hétérogènes, valeurs manquantes, note > 20, virgule décimale).

### 5.2 Résultats du pipeline ETL (`migration/clean_and_prepare.py`)
| Fichier | Lignes brutes | Conservées | Corrigées | Rejetées | Doublons supprimés |
|---|---:|---:|---:|---:|---:|
| `01_etudiants` | 36 | 33 | 33 | 1 | 2 |
| `02_professeurs` | 10 | 9 | 7 | 0 | 1 |
| `03_modules_filieres` | 14 | 12 | 0 | 1 | 1 |
| `04_horaires_enseignement` | 17 | 17 | 2 | 0 | 0 |
| `05_calendrier_controles` | 11 | 11 | 2 | 0 | 0 |
| `06_calendrier_examens` | 11 | 11 | 2 | 0 | 0 |
| `07_notes` | 137 | 130 | 1 | 6 | 1 |

**Total :** 13 anomalies isolées dans `data/cleaned/rejected_rows.csv` (doublons CNE/ID_Prof/Notes, filière manquante, note `23.5` > 20, note examen manquante).  
L'import vers Odoo via `migration/import_to_odoo.py` (XML-RPC) a été validé avec succès (`2 filières, 11 modules, 9 professeurs, 33 étudiants, 17 horaires, 22 contrôles/examens, 130 notes`).

---

## 6. Tests et recette

### 6.1 Tests automatisés
Une suite automatisée (`tests/test_project.py`) de **6 scénarios** a été exécutée et validée (6/6 OK) :
1. **Volumétrie et dédoublonnage** : au moins 30 étudiants, 8 professeurs, 10 modules et 2 filières ; 0 doublon CNE.
2. **Intégrité des notes** : toutes les notes entre 0 et 20, formule `0.4 * CC + 0.6 * Examen` vérifiée.
3. **Validité XML Odoo** : parsing sans erreur des vues, menus et règles de sécurité.
4. **Syntaxe Python du module** : validation AST de tous les fichiers du module `ensiasd_scolarite_ai`.
5. **Moteur de résumé IA** : génération vérifiée sur un support de cours type.
6. **Simulation d'import XML-RPC** : validation complète du mapping et de la séquence d'import.

### 6.2 Recette dans Odoo (scénarios de bout en bout)
Les scénarios suivants ont été exécutés sur l'instance Odoo 17 déployée par Docker (base `ensiasd_erp`) :

| # | Scénario | Résultat attendu | Résultat obtenu |
|---|---|---|---|
| R1 | Installation du module `ensiasd_scolarite_ai` sur une base vide | Module installé sans erreur | OK (état `installed`) |
| R2 | Import XML-RPC des données nettoyées | Toutes les lignes valides importées | OK : 2 filières, 11 modules, 9 professeurs, 33 étudiants, 17 horaires, 22 contrôles/examens, 130 notes |
| R3 | Création des fiches liées dans les modules standards | Professeurs dans Employés, épreuves dans Calendrier | OK : 9 fiches `hr.employee`, 22 `calendar.event`, 53 contacts |
| R4 | Professeur : dépôt d'un support + « Générer Résumé IA » | Résumé enregistré, statut « Résumé généré », message dans le Chatter | OK (3 supports) |
| R5 | Professeur : « Publier aux Étudiants » | Statut « Publié aux étudiants » | OK (2 supports publiés) |
| R6 | Étudiant : liste des supports | Uniquement les supports publiés | OK : 2 supports visibles sur 3 |
| R7 | Étudiant : liste des notes | Uniquement ses propres notes | OK : 3 notes visibles sur 130 |
| R8 | Étudiant : modification d'un résumé | Refusée | OK : accès refusé par Odoo |

**Anomalies détectées pendant la recette et corrigées :**
- Le compte `admin` n'appartenait pas au groupe Administration ENSIASD : l'import XML-RPC était refusé. Correction : rattachement du compte au groupe dans `ensiasd_security.xml`.
- L'administration héritait des règles Étudiant (notes limitées à « ses » notes) : ajout de règles d'accès complet pour le groupe Administration.
- Les boutons `action_generate_ai_summary` / `action_publish_summary` ne renvoyaient rien, ce qui faisait échouer leur appel par XML-RPC : ils renvoient désormais `True`.
- Le message du Chatter affichait les balises HTML en texte brut : utilisation de `Markup`.

### 6.3 Captures d'écran

![Figure 2 : Administration — liste des 33 étudiants importés](captures/01_admin_etudiants.png)

![Figure 3 : Module Employés — les professeurs créés comme fiches hr.employee](captures/03_admin_employes_hr.png)

![Figure 4 : Administration — contrôles et examens par filière et module](captures/04_admin_controles_examens.png)

![Figure 5 : Module Calendrier — semaine des contrôles continus (novembre 2026)](captures/05_admin_calendrier.png)

![Figure 6 : Administration — notes CC, examen, note finale calculée et décision](captures/06_admin_notes.png)

![Figure 7 : Administration — emplois du temps des professeurs](captures/07_admin_emplois_du_temps.png)

![Figure 8 : Professeur — ses supports de cours et leur statut](captures/08_prof_supports.png)

![Figure 9 : Étudiant — seuls les 2 résumés publiés sont visibles](captures/10_etudiant_resumes_publies.png)

![Figure 10 : Étudiant — consultation d'un résumé IA publié (lecture seule)](captures/11_etudiant_resume_detail.png)

![Figure 11 : Étudiant — accès limité à ses propres notes](captures/12_etudiant_ses_notes.png)

---

## 7. Déploiement et conduite du changement

### 7.1 Déploiement technique
L'environnement complet se lance avec Docker :
- `docker compose up -d` : démarre PostgreSQL 15 et Odoo 17 (port 8069) ;
- `docker compose run --rm odoo odoo -d ensiasd_erp -i ensiasd_scolarite_ai --without-demo=all --stop-after-init` : crée la base et installe le module ;
- `python migration/import_to_odoo.py --url http://localhost:8069 --db ensiasd_erp --user admin --password admin` : importe les données nettoyées ;
- `python scripts/demo_ai_summary.py` puis `python scripts/capture_screenshots.py` : rejouent la recette IA et régénèrent les captures.

Les versions des images Docker sont figées (`odoo:17.0-20260817`, `postgres:15-alpine`) pour que chaque membre de l'équipe et le serveur de production exécutent exactement la même version.

### 7.2 Plan de formation
- **Session 1 (2h) — Administration** : gestion des référentiels, exécution du script d'import, gestion des droits.
- **Session 2 (1h30) — Professeurs** : saisie des notes, dépôt de supports PDF et validation des résumés IA avant publication.
- **Session 3 (45min) — Étudiants** : prise en main du portail (consultation des notes, emplois du temps et résumés IA).

### 7.3 Gestion des résistances
- **Peur de la complexité** : interfaces Odoo épurées par rôle + guides visuels rapides.
- **Méfiance envers l'IA** : workflow en 2 temps (`Générer` puis `Publier`) laissant le contrôle final au professeur.
- **Attachement à Excel** : possibilité d'export CSV/Excel depuis toutes les vues liste Odoo.

---

## 8. Répartition du travail (Trinôme)

| Membre | Responsabilités principales |
|---|---|
| **Hajar Errahmouni** | Cadrage, modélisation des données, génération des 7 fichiers Excel bruités et pipeline ETL de nettoyage/contrôle qualité. |
| **Youssef Ait Jilali** | Paramétrage Odoo (Docker, Contacts, Employés, Calendrier), développement du module `ensiasd_scolarite_ai` (modèles, vues, sécurité RBAC). |
| **Youness Elalaoui** | Intégration du moteur de résumé IA, script d'import XML-RPC, suite de tests, conduite du changement et rédaction du rapport final. |
