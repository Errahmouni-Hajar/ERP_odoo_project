# ENSIASD Taroudant — conformité à Projets.pdf

La révision locale 17.0.1.2.0 couvre les deux pages de l’énoncé. La recette porte sur la base de démonstration ensiasd_erp. Les résultats décrivent des données fictives. Le rapport et les captures historiques sont antérieurs à cette version.

## Cadrage et conception

Dans le scénario initial, sept classeurs contiennent des versions indépendantes des identités, modules et résultats. Une erreur de filière peut rompre le lien avec les notes. La scolarité centralise les référentiels et valide les rejets. Les professeurs déposent les cours et saisissent les notes de leurs modules. Les étudiants consultent leurs résultats et les publications de leur filière. Les exigences transversales retenues sont la confidentialité, la traçabilité, la reproductibilité et la conservation des fichiers.

Le navigateur accède à Odoo 17 sur le port 8069. Le module ensiasd_scolarite_ai utilise les modèles Python et les vues XML. PostgreSQL 15 stocke les enregistrements. Les fichiers joints sont conservés dans le volume Odoo. Contacts évite de ressaisir les coordonnées, Employés relie les enseignants au référentiel RH et Calendrier rend les épreuves consultables par date. Le fil de discussion enregistre la génération et la publication.

## Données, correspondances et recette

| Classeur | Clé et destination | Contrôle réalisé |
|---|---|---|
| 01 | CNE vers ensiasd.student et contact | 36 étudiants, minimum 30 |
| 02 | ID professeur vers ensiasd.professor, contact et employé | 10 enseignants, minimum 8 |
| 03 | Code module et code filière vers une relation plusieurs-à-plusieurs | 16 modules, 3 filières, 18 liens dont MOD-11 partagé entre SDIA et SICS et MOD-01 entre SDIA et MGSI |
| 04 | Enseignant, module, filière, jour et début vers ensiasd.schedule | 24 créneaux couvrant les 18 associations |
| 05 et 06 | Module, filière et type vers ensiasd.exam | 18 contrôles et 18 examens, deux surveillants par épreuve et 36 événements |
| 07 | CNE et module vers ensiasd.grade | 130 notes vérifiées, 40 % contrôle et 60 % examen, validation à partir de 10 |

Les classeurs 04 à 06 ont été régénérés pour couvrir le module commun et corriger les collisions. Le jeu fictif attribue la salle A1 au créneau sans salle et deux enseignants disponibles aux surveillances manquantes. Une reprise réelle nécessiterait la validation de la scolarité. Les horaires locaux sont convertis en UTC pour Calendrier. Le contrôle des collisions compare les créneaux hebdomadaires entre eux et les épreuves entre elles. Les horaires hebdomadaires n’ont pas de période de validité.

Les 267 lignes brutes donnent 254 lignes conservées, dont 47 corrigées, 8 rejets et 5 doublons. Les corrections figurent dans [le journal détaillé](../data/cleaned/corrected_rows.csv) et les motifs d’exclusion dans [les rejets](../data/cleaned/rejected_rows.csv). Les 254 lignes ne correspondent pas à 254 objets Odoo.

La filière MGSI (Management et Gouvernance des Systèmes d’Information) regroupe les trois membres du trinôme. Le programme de démonstration comprend six modules, dont cinq enseignements spécifiques (MOD-12 à MOD-16). Le module ERP est assuré dans cette filière par Pr. Basma SAAD. Les identifiants, courriels et créneaux sont fictifs. Aucune note personnelle n’a été générée.

## Résumés et droits

Le moteur local évite une clé payante et l’envoi des cours à un service externe. Le texte est limité aux 18 000 premiers caractères. Pour les supports longs, TextRank relie les phrases par similarité cosinus sur les mots significatifs. Le classement combine centralité normalisée (45 %), fréquence normalisée (55 %) et bonus de position et de vocabulaire. La sélection privilégie la diversité des paragraphes et conserve les phrases de synthèse. Les textes courts peuvent être repris intégralement. Le moteur extrait des phrases, sans générer de reformulation. Pour les PDF scannés, prévoir une transcription.

| Cours | Mots source puis résumé | Notions retrouvées | Hors rubrique finale | État |
|---|---:|---:|---:|---|
| ERP | 330 puis 202 | 5/5 | 5/5 | Publié |
| NLP | 292 puis 144 | 5/6 | 4/6 | Publié |
| Cryptographie | 277 puis 141 | 6/6 | 3/6 | Généré, non publié |

Le comptage lexical retrouve 16 notions sur 17 et 12 sur 17 sans la rubrique finale. Le mot « extractif » manque dans le deuxième résumé. Le corpus passe de 899 à 487 mots, soit une réduction de 45,8 %. La présence des termes ne mesure ni la fidélité complète ni la compréhension. Les API externes n’ont pas été testées. Voir [les sorties de la recette](evaluation_resumes_ia.json).

Les huit tests Python ont réussi. La recette Odoo a contrôlé les vues liste et formulaire des trois rôles, la saisie du professeur, le refus pour les autres modules, les bornes des notes, la lecture des trois notes personnelles et le refus d’écriture étudiant. Un essai transactionnel a publié le cours SICS et confirmé qu’il restait invisible au compte SDIA. Le remplacement d’une pièce jointe PDF a remis la fiche en brouillon avant régénération et republication. Les écritures de test ont été annulées. Les vues ont été chargées côté serveur. Les captures du rapport ont été renouvelées dans Opera avec le logo ENSIASD.

## Reproduire la recette

Sur une installation neuve, suivre le README. Pour une ancienne base de démonstration, sauvegarder PostgreSQL et le filestore, puis utiliser les commandes suivantes depuis la racine dans PowerShell. Le script de démonstration réinitialise les comptes et les trois supports fictifs. Préparer les quatre mots de passe dans .env sans les publier.

```powershell
python -m pip install -r requirements.txt
python migration/clean_and_prepare.py
python -m unittest discover -s tests -v
docker compose up -d db
docker compose stop odoo
docker compose run --rm --no-deps odoo odoo -d ensiasd_erp -u ensiasd_scolarite_ai --stop-after-init
docker compose start odoo
# Une fois la page de connexion disponible
python migration/import_to_odoo.py
python scripts/demo_ai_summary.py
Get-Content -Raw -Encoding utf8 tests/recette_odoo.py | docker compose exec -T odoo odoo shell -d ensiasd_erp --no-http --log-level=error
```

## Déploiement et conduite du changement

Limiter le prototype à la démonstration locale. Avant un pilote, remplacer les identifiants par défaut, limiter l’exposition réseau et tester la restauration conjointe de la base et du filestore. Geler une copie datée des classeurs et rapprocher les données. Si un écart persiste, différer la bascule et reprendre la copie validée.

Prévoir 2 h pour la scolarité sur les imports et les rejets, 1 h 30 pour les enseignants sur la saisie et la relecture, puis 45 min pour les étudiants sur la consultation. Les exports facilitent la transition depuis Excel. Un référent recueille les difficultés. La publication manuelle répond au risque de diffusion d’une synthèse erronée.

## Rapport et illustrations

Le [rapport final](Rapport_Projet_ERP_ENSIASD.pdf) comprend 25 pages. Les pages 13 à 20 rassemblent les [19 captures de la plateforme](rapport_captures). Les pages 21 et 22 regroupent les [5 captures Docker](installation). La page 24 détaille les contributions du trinôme et le plan de formation. Le dépôt est accessible depuis la couverture et la dernière page.
