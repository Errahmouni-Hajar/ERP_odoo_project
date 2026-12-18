import pymupdf as f, pathlib
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parents[1])
root=Path('docs')
logo='addons/ensiasd_scolarite_ai/static/description/ensiasd.png'
repo='https://github.com/Errahmouni-Hajar/ERP_odoo_project'
doc=f.open()
N='#142D47'; T='#007B76'; W='#ffffff'; L='#E7F4F2'
def box(x,y,w,h,c):
 p.draw_rect((x,y,x+w,y+h),color=None,fill=f.utils.getColor('white') if c==W else tuple(v/255 for v in bytes.fromhex(c[1:])))
def txt(x,y,w,h,s,z=11,c=N,b=False,face='sans-serif'):
 r=p.insert_htmlbox((x,y,x+w,y+h),s,css=f'*{{font-family:{face};font-size:{z}pt;color:{c};line-height:1.32;font-weight:{"bold" if b else "normal"}}}',scale_low=0.7)
 if r[1]<.94:print(len(doc),s[:30],r)
def page(k,title):
 global p,y
 p=doc.new_page(width=595,height=842)
 box(0,0,595,7,T)
 p.insert_image((44,23,142,47),filename=logo)
 txt(162,29,385,22,'TAROUDANT      /      ODOO 17      •      '+k.upper(),9,T,True)
 txt(42,66,514,54,title,24,N,True)
 box(44,788,507,1,'#CBDEDF')
 txt(43,800,450,19,'UNIVERSITÉ IBN ZOHR     /     PROJET DE FIN DE MODULE ERP                                      2026 – 2027',8,T,True)
 txt(521,797,35,23,'%02d'%len(doc),11,N,True)
 y=127
def para(s):
 global y
 r=p.insert_htmlbox((43,y,552,785),s,css='*{font-family:serif;font-size:12.2pt;line-height:1.39;color:#20374b}',scale_low=1)
 assert r[0]>=0,(len(doc),y)
 y=785-r[0]+11
def head(s):
 global y
 txt(43,y,510,29,s,14,T,True);y+=30
def table(widths,rows,h=41):
 global y
 for i,row in enumerate(rows.split('|')):
  box(44,y,507,28 if not i else h,N if not i else ('#EDF3F6' if i%2 else '#F7F9FA'))
  x=49
  for j,s in enumerate(row.split('~')):
   txt(x,y+(5 if not i else 6),widths[j]-9,21 if not i else h-8,s,9.5 if not i else 10,W if not i else N,j==0 or not i)
   x+=widths[j]
  y+=28 if not i else h
 y+=16
def note(s):
 global y
 box(44,y,507,74,L);box(44,y,3,74,T);txt(57,y+9,482,57,s,10.6,N);y+=88
def end():
 print(len(doc),round(y));assert y<812
p=doc.new_page(width=595,height=842)
box(0,0,595,842,N);box(0,0,595,10,'#41C6B3')
txt(46,49,500,35,'UNIVERSITÉ IBN ZOHR    /    ENSIASD TAROUDANT',13,W,True)
txt(46,83,495,55,'École Nationale Supérieure de l’Intelligence Artificielle et Sciences des Données',11,W)
p.insert_image((46,127,211,168),filename=logo)
txt(46,193,490,30,'PROJET DE FIN DE MODULE    /    ERP',12,'#6AE1CE',True)
txt(43,240,520,160,'La gestion de la scolarité<br>avec Odoo 17',34,W,True)
txt(46,383,485,85,'Migration de sept classeurs Excel et intégration d’un module de résumé de cours assisté par intelligence artificielle',17,W,False,'serif')
box(47,535,500,1,T)
for x,a,b in [(46,'RÉALISÉ PAR','Hajar Errahmouni<br>Youssef Ait Jilali<br>Youness Elalaoui'),(330,'ENCADRANTE','Pr. Basma Saad')]:
 txt(x,562,210,22,a,10,'#6AE1CE',True);txt(x,593,215,100,b,14,W)
txt(46,759,507,40,'ANNÉE UNIVERSITAIRE  2026 – 2027                                     DURÉE  15 JOURS',10,W,True)
txt(46,689,507,30,repo,11,'#6AE1CE',True)
p.insert_link(dict(kind=f.LINK_URI,uri=repo,**{'from':f.Rect(45,685,530,719)}))
page('Synthèse','Résumé et plan du rapport')
para('Comment remplacer sept fichiers de scolarité par une base commune sans perdre les liens entre étudiants, enseignements et résultats ? Le trinôme a construit un prototype sur Odoo 17 Community pour trois filières de l’ENSIASD Taroudant. Les données ont été générées pour le projet et comportent des anomalies volontaires.')
para('Sur 267 lignes brutes, le traitement en conserve 254. Les 36 étudiants et les 10 professeurs sont rattachés à des contacts. La vérification des 130 notes retrouve chaque résultat. La gestion des modules partagés permet de représenter 18 affectations à partir de 16 modules.')
para('Sur trois cours, le moteur local réduit la longueur totale de 45,8 %. Il conserve 16 des 17 notions recherchées, ou 12 sans les rubriques de synthèse. Le professeur peut donc utiliser cette première sélection pour préparer une fiche de révision, puis la corriger avant diffusion.')
head('Parcours de lecture')
toc=[(3,'Cadrage et critères de réussite'),(4,'Architecture et modèle de données'),(6,'Migration, rapprochement et contrôle des notes'),(9,'Droits d’accès et confidentialité'),(10,'Génération et évaluation des résumés'),(12,'Tests et recette fonctionnelle'),(13,'Parcours illustrés dans Odoo'),(21,'Installation et exploitation'),(24,'Accompagnement et répartition du travail'),(25,'Conclusion et références')]
table([438,69],'Partie~Page|'+ '|'.join(t+'~'+str(n) for n,t in toc),28)
end()
page('01   /   Cadrage','Du classeur à la fiche unique')
head('Le problème de départ')
para('Dans le scénario étudié, la scolarité tient séparément les listes des étudiants et des professeurs, le catalogue des modules, les horaires, les contrôles, les examens et les notes. Une correction de filière dans la liste des inscrits peut laisser des notes rattachées à une ancienne version de cette liste.')
para('La solution proposée identifie chaque étudiant par son code national de l’étudiant (CNE). Le même identifiant sert à vérifier les résultats avant import, puis à retrouver la fiche Odoo à laquelle la note doit être liée.')
head('Besoins et critères de recette')
table([102,188,217],'Acteur~Opération attendue~Preuve recherchée|Scolarité~Importer les sept fichiers et expliquer les écarts.~Rapprocher chaque ligne avec un enregistrement conservé, rejeté ou dédoublonné.|Professeur~Saisir des notes et préparer une fiche de révision.~Recalculer la moyenne et vérifier que le brouillon reste invisible au compte étudiant.|Étudiant~Consulter ses résultats et les ressources publiées.~Comparer les identifiants visibles avec sa fiche et tester le refus de modification.',66)
head('Périmètre de la démonstration')
para('Le périmètre réunit SDIA (Sciences des données, Big Data et intelligence artificielle), SICS (Sécurité IT et confiance numérique) et MGSI (Management et gouvernance des systèmes d’information). La confidentialité des notes, la traçabilité des imports et la reprise après incident guident la conception.')
note('Les chiffres décrivent un jeu synthétique. Ils permettent de vérifier le fonctionnement du prototype, sans mesurer l’effectif réel de l’école ni la réussite de ses étudiants.')
end()
page('02   /   Conception','Architecture de la solution')
para('Odoo 17 Community fournit les comptes, les vues et les objets de gestion courants. Le module ensiasd_scolarite_ai ajoute les règles pédagogiques. Cette séparation permet de réutiliser le calendrier et les fiches de contact sans développer une seconde application.')
head('Deux chemins vers la même base')
table([119,205,183],'Entrée~Traitement~Destination|Fichiers Excel~Python lit les classeurs, contrôle les clés et produit les CSV.~Le client XML-RPC transmet les lignes valides à Odoo.|Navigateur~Les utilisateurs ouvrent les vues Odoo sur le port 8069.~Les modèles Python appliquent les règles métier.|Couche Odoo~L’ORM traduit les opérations sur les objets en écritures en base.~PostgreSQL 15 conserve les enregistrements.',59)
head('Réutilisation des applications standard')
para('La migration associe les personnes à des contacts (res.partner) et les enseignants à des employés (hr.employee). Pour les contrôles et les examens, elle crée ou retrouve des événements dans calendar.event. Le fil de discussion de la fiche, appelé Chatter, enregistre la génération puis la publication du résumé.')
head('Persistance et dépendances')
para('Docker Compose définit les services db et odoo. Deux volumes distincts conservent la base et les fichiers Odoo. Les répertoires addons et config sont montés depuis le dépôt. Une sauvegarde exploitable doit donc réunir la base, les fichiers associés et la version du module.')
note('Le script alimente le calendrier lors de l’import. Une modification ultérieure dans une vue ne prouve pas que l’autre vue sera actualisée. Ce comportement doit être testé séparément.')
end()
page('02   /   Conception','Modèle de données et relations')
para('Le module définit huit objets métier. Dans le tableau, chaque nom technique est précédé dans le code du préfixe ensiasd. Les relations remplacent les rapprochements manuels par nom ou par intitulé.')
table([119,177,211],'Objet~Identification~Relation ou contrainte|filiere~Code unique, intitulé~Regroupe plusieurs étudiants et modules.|module~Code unique, coefficient et semestre~Plusieurs filières par module et plusieurs modules par filière.|student~CNE unique, coordonnées et date de naissance~Lien vers la filière, le contact et le compte utilisateur.|professor~Code professeur unique~Lien vers les modules, le contact et la fiche employé.|schedule~Jour, horaire et salle~Associe un enseignant, une filière et un module.|exam~Type et date de l’épreuve~Réunit module, filière, surveillants et événement du calendrier.|grade~Couple étudiant et module unique~Stocke les deux notes et calcule le résultat et le statut.|course.material~Titre, fichier ou texte, état~Relie le professeur au module et conserve résumé, moteur et date.',44)
head('Exemple de parcours relationnel')
para('À partir d’une note, Odoo remonte à l’étudiant puis à son compte. La règle de lecture compare ce compte à la session ouverte. À partir d’un support, Odoo déduit les filières du module. Cette seconde relation explique pourquoi un module partagé demande un traitement particulier.')
note('La clé étudiant–module empêche une seconde note pour le même couple. Pour conserver plusieurs années ou sessions, il faudrait ajouter ces dimensions à la clé avant une nouvelle campagne.')
end()

page('03   /   Migration','Bilan des sept classeurs')
para('Le script clean_and_prepare.py lit les classeurs avec openpyxl. Il harmonise notamment les numéros de téléphone, les courriels, les dates et les heures. Les contrôles d’unicité et de référence interviennent avant la production des fichiers CSV destinés à Odoo.')
table([138,70,83,76,63,77],'Source~Brutes~Gardées~Corrigées~Rejets~Doublons|Étudiants~39~36~33~1~2|Professeurs~11~10~7~0~1|Modules et filières~20~18~0~1~1|Horaires~24~24~2~0~0|Contrôles~18~18~2~0~0|Examens~18~18~2~0~0|Notes~137~130~1~6~1|Total~267~254~47~8~5',31)
head('Comment lire les compteurs')
para('Le taux de conservation atteint 254 / 267, soit 95,1 %. Les 47 lignes corrigées sont déjà comprises dans les lignes conservées. Les ajouter une seconde fois fausserait le bilan. Les 13 lignes isolées se répartissent entre huit rejets et cinq doublons.')
head('Une erreur peut toucher plusieurs fichiers')
para('Dans le classeur des étudiants, la ligne 26 ne précise aucune filière valide. Son rejet entraîne celui des quatre notes associées, lignes 98 à 101. Deux autres notes sont écartées : un contrôle à 23,5 sur 20 et un examen sans valeur. Une note absente ne devient donc pas un zéro.')
note('Pour reprendre ce lot, corriger d’abord la fiche étudiante à partir d’une source validée, puis retraiter les quatre notes liées. Le fichier rejected_rows.csv indique la source, la ligne et le motif.')
end()
page('03   /   Migration','Des lignes CSV aux objets Odoo')
head('Ordre de chargement')
para('Le client XML-RPC crée les filières et les modules avant les objets qui les utilisent. Il mémorise les identifiants Odoo associés aux codes des fichiers. Il peut ensuite rattacher les étudiants et professeurs, charger les créneaux et les épreuves, puis résoudre chaque couple étudiant–module pour importer les notes.')
head('Pourquoi 18 affectations donnent 16 modules')
table([108,205,194],'Filière~Enseignements~Partage|SDIA~MOD-01 à MOD-05 et MOD-11~ERP avec MGSI et bases de données avec SICS.|SICS~MOD-06 à MOD-11~MOD-11 reste une fiche commune.|MGSI~MOD-01 et MOD-12 à MOD-16~L’ERP est assuré en MGSI par Pr. Basma SAAD.',53)
para('Le catalogue regroupe les lignes par code de module et conserve toutes les filières associées. Les deux modules partagés ont chacun deux affectations. Pour distinguer leurs épreuves, la recherche utilise le module, le type d’évaluation et la filière.')
head('Le cas MGSI')
para('Le programme de démonstration complète le cours ERP par la gouvernance des SI, la gestion de projets, l’audit, la business intelligence et la conduite du changement. Les trois membres du trinôme sont inscrits avec des identifiants fictifs. Aucune note ne leur a été attribuée.')
head('Relance après interruption')
para('La méthode search_or_create recherche une fiche puis la met à jour ou la crée. La qualité du résultat dépend du critère de recherche. Avant une reprise réelle, rejouer deux fois le même lot sur une copie et comparer les identifiants, les volumes et les liens, notamment ceux des épreuves.')
end()
page('03   /   Migration','Vérification des résultats scolaires')
para('Le modèle grade accepte deux composantes comprises entre 0 et 20. Il pondère le contrôle continu (CC) à 40 % et l’examen à 60 %, puis arrondit le résultat à deux décimales. À partir de 10 sur 20, le statut devient « Validé ». En dessous, il devient « Rattrapage ».')
head('Exemple tiré du module MOD-01')
note('Contrôle continu : 12,44 / 20      •      Examen : 18,97 / 20<br>0,40 × 12,44 + 0,60 × 18,97 = 16,358. Après arrondi, la fiche affiche 16,36 / 20. Le résultat est validé.')
head('Recalcul indépendant des lignes du fichier 07_notes.csv')
table([118,95,94,105,95],'Filière~Lignes~Validées~Rattrapage~Écarts|SDIA~70~68~2~0|SICS~60~57~3~0|Ensemble~130~125~5~0',37)
para('Pour chaque ligne, nous avons converti les deux notes en nombres, appliqué la formule du modèle et comparé le résultat arrondi à la colonne Note_Finale. Les 130 valeurs coïncident. Le classement ci-dessus utilise le seuil du code sur les résultats recalculés.')
head('Interprétation et limites')
para('L’unité observée est le couple étudiant–module. Les cinq résultats sous le seuil ne correspondent donc pas nécessairement à cinq personnes distinctes. Le contrôle vérifie la cohérence du fichier et de la formule. Il ne démontre pas que toutes les inscriptions attendues ont une note.')
para('Pour contrôler l’exhaustivité, la scolarité devra comparer les couples attendus selon les inscriptions avec les couples importés et documenter les absences, dispenses et reports.')
end()
page('04   /   Accès','Qui peut lire ou modifier une fiche ?')
para('Les autorisations du fichier ir.model.access.csv portent sur les opérations permises par modèle. Les règles de ensiasd_security.xml déterminent ensuite les enregistrements concernés. Il faut vérifier les deux niveaux avec un compte distinct pour chaque rôle.')
table([106,193,208],'Profil~Notes~Supports|Étudiant~Lecture de ses seules notes par correspondance entre la fiche et le compte connecté.~Lecture des résumés publiés pour une filière à laquelle il appartient.|Professeur~Saisie et correction dans les modules enseignés. La suppression est exclue.~Gestion de ses supports pour les modules attribués. Un collègue ne peut pas les modifier.|Administration~Accès aux résultats de toutes les filières et gestion des référentiels.~Accès aux trois fiches, y compris au résumé en attente de publication.',73)
head('Vérification avec des comptes distincts')
para('Le compte étudiant SDIA accède à trois notes sur 130. Une tentative d’écriture est refusée. La recette publie temporairement un support SICS et vérifie que le compte SDIA ne voit toujours que ses deux supports. La transaction est ensuite annulée.')
para('Le test enseignant compare les notes accessibles aux affectations du professeur. Une modification autorisée fait évoluer la décision au seuil de 10. Les essais hors module et au-dessus de 20 sont refusés. La modification du support d’un collègue échoue également.')
note('La règle de saisie repose sur le module enseigné. Si deux enseignants du même module doivent être séparés par groupe ou par filière, une affectation plus fine sera nécessaire avant le déploiement réel.')
end()
page('05   /   Résumés','Du support à la publication')
table([110,397],'Étape~Traitement dans course_material.py|1   Dépôt~Le professeur renseigne le titre, le module et le contenu. Si du texte est saisi, il est prioritaire sur le fichier PDF ou TXT.|2   Extraction~Le bouton de génération refuse une source de moins de 30 caractères. Pour un PDF numérisé sans texte exploitable, fournir une transcription.|3   Génération~Le moteur reçoit les 18 000 premiers caractères. Le résultat, le moteur et la date sont enregistrés. La fiche passe à « Résumé généré ».|4   Relecture~L’enseignant vérifie définitions, formules et exceptions. La publication exige un résumé renseigné. La qualité de la relecture reste une responsabilité humaine.|5   Diffusion~Le bouton de publication rend la fiche visible selon les règles d’accès. Une nouvelle génération replace la fiche dans l’état intermédiaire.',63)
head('Choix du moteur')
para('Le code essaie Gemini si sa clé est configurée, puis une API compatible OpenAI si elle est disponible. À défaut de résultat exploitable, le traitement local sélectionne des phrases du cours. Les trois essais présentés ici utilisent ce dernier mode.')
head('Sélection locale')
para('TextRank relie les phrases par similarité cosinus sur les mots significatifs. Le score combine centralité (45 %), fréquence (55 %) et bonus de position et de vocabulaire. Ce choix évite une clé externe et garde les cours sur le serveur local en mode hors ligne.')
note('Pour un support long, vérifier la fin du document séparément. Un chapitre situé au-delà des 18 000 caractères peut manquer même lorsque toutes les étapes de génération réussissent.')
end()
page('05   /   Résumés','Que mesurent les scores obtenus ?')
para('Le fichier evaluation_resumes_ia.json donne les longueurs et les notions recherchées pour chaque cours. La part conservée divise le nombre de mots du résumé par celui de la source. La couverture mesure la présence des notions attendues. Les deux indicateurs répondent à des questions différentes.')
table([127,69,73,83,75,80],'Cours~Source~Résumé~Part gardée~Notions~Hors bilan|ERP~330~202~61,2 %~5 / 5~5 / 5|Langage (NLP)~292~144~49,3 %~5 / 6~4 / 6|Cryptographie~277~141~50,9 %~6 / 6~3 / 6|Total~899~487~54,2 %~16 / 17~12 / 17',34)
head('Couverture sans la rubrique « À retenir »')
for label,val in [('ERP',1),('NLP',4/6),('Cryptographie',.5)]:
 txt(43,y,120,23,label,11,N,True);box(167,y+5,305,10,L);box(167,y+5,305*val,10,T);txt(483,y,68,23,('%.1f %%'%(100*val)).replace('.',','),10,N,True);y+=29
y+=9
para('Le résumé du cours de traitement du langage omet le terme « extractif ». Sur les trois cours, la réduction atteint 412 mots. Sans les rubriques finales, quatre notions supplémentaires disparaissent du comptage, dont trois en cryptographie.')
head('Portée de l’évaluation')
para('La présence d’un mot clé ne garantit ni la justesse de sa définition ni la compréhension du lecteur. Les trois textes courts ne permettent pas de comparer les moteurs externes. Pour étendre l’essai, faire annoter des cours inédits par deux professeurs et relever les omissions, contresens et temps de relecture.')
note('Lecture du tableau : les deux colonnes de longueur sont en mots. « Hors bilan » exclut la rubrique « À retenir » du comptage des notions. Le total agrège les effectifs des trois cours.')
end()
page('06   /   Validation','Tests et recette fonctionnelle')
head('Huit tests Python réussis')
para('La suite couvre les seuils d’effectifs, les notes, la structure XML, la syntaxe Python, le résumeur local, la simulation de migration, la réconciliation des fichiers et les conflits de planning. La recette Odoo complète ces tests sur la base ensiasd_erp.')
head('Résultats sur la plateforme')
table([49,172,286],'Réf.~Scénario~Résultat observé|R1~Charger les interfaces~Listes et formulaires des huit modèles accessibles aux trois profils selon leurs droits.|R2~Rapprocher les objets~36 étudiants, 10 professeurs, 3 filières, 16 modules et 18 affectations.|R3~Vérifier les liens~36 contacts étudiants, 10 contacts enseignants et 10 fiches employé liées.|R4~Examiner le planning~24 créneaux et 36 événements. Deux surveillants par épreuve, sans chevauchement entre épreuves.|R5~Recalculer les notes~130 résultats concordants. Refus de la note 21.|R6~Remplacer un support~Retour au brouillon, publication bloquée avant la génération et lecture du PDF réussie.|R7~Ouvrir la session étudiante~Deux résumés et trois notes. Écriture refusée.|R8~Changer d’enseignant~Modification du cours d’un collègue refusée.',45)
head('Reproduire les contrôles')
para('Le fichier tests/recette_odoo.py exécute les essais avec les comptes de démonstration dans le shell Odoo. Une annulation finale restaure les données après les essais d’écriture. Les captures suivantes montrent les états conservés.')
end()
def fig(key,top,h,caption,frac=1):
    if isinstance(key,int):
        file=Path(f'docs/installation/{key}.png')
    else:
        file=next(Path('docs/rapport_captures').glob(key+'_*.png'))
    # Afficher le haut des listes longues, sans modifier les fichiers originaux.
    with f.open(file) as img:
        with f.open('pdf',img.convert_to_pdf()) as src:
            rect=src[0].rect
            rect.y1*=frac
            p.show_pdf_page(f.Rect(44,top,551,top+h),src,0,clip=rect)
    txt(43,top+h+6,510,46,caption,10.3)

page('07   /   Interfaces','Connexion et catalogue')
fig('00',110,132,'<b>01</b>   Connexion à la base ENSIASD. Les droits dépendent du compte choisi.')
fig('01b',276,112,'<b>02</b>   Les trois filières regroupent chacune six enseignements.',.32)
fig('01',426,307,'<b>03</b>   Les modules partagés apparaissent une seule fois avec plusieurs étiquettes de filière.')
page('07   /   Administration','Contacts et fiches employé')
fig('02',112,265,'<b>04</b>   Contacts réunit les coordonnées de la communauté scolaire. Le total de cette vue inclut aussi les partenaires techniques et les comptes de démonstration.')
fig('03',445,265,'<b>05</b>   Employés regroupe les dix professeurs et le compte administratif. La fiche liée permet de retrouver un enseignant depuis le dossier pédagogique.')
page('07   /   Administration','Étudiants et professeurs')
fig('05',109,182,'<b>06</b>   Extrait des 36 inscriptions. La liste associe CNE, nom, filière et coordonnées.',.31)
fig('05b',335,118,'<b>07</b>   Le tri par CNE fait apparaître les trois membres du trinôme en MGSI. Les identifiants et les adresses de démonstration sont fictifs.')
fig('06',507,214,'<b>08</b>   Les dix enseignants et leurs modules. La fiche de Pr. Basma SAAD est associée au cours ERP.',.7)
page('07   /   Administration','Horaires et surveillance')
fig('07',109,274,'<b>09</b>   Extrait des 24 créneaux hebdomadaires. La scolarité peut rapprocher le jour, la salle et l’enseignant de chaque module.',.67)
fig('08',449,273,'<b>10</b>   Extrait des 18 contrôles et 18 examens. Le calendrier de chaque filière identifie deux surveillants par épreuve.',.46)
page('07   /   Administration','Calendrier et notes')
fig('04',108,282,'<b>11</b>   Contrôles de novembre 2026. Le calendrier affiche les heures locales après conversion depuis UTC. Les dates des examens figurent dans les fichiers de janvier et février 2027.')
fig('09',447,270,'<b>12</b>   La liste des notes présente les deux composantes, la moyenne calculée et la décision. Le rapprochement complet des 130 notes figure page 8.')
page('07   /   Professeur','Déposer un cours et le relire')
fig('10b',110,267,'<b>13</b>   Brouillon du cours ERP. Le professeur choisit le module, joint le fichier et lance la génération. Ce brouillon de démonstration a été abandonné après la capture.')
fig('11',440,276,'<b>14</b>   Exemple distinct en SICS. Le résumé est enregistré et reste en attente de publication. L’enseignant peut le relire et corriger les omissions.')
page('07   /   Publication','De la publication à la consultation')
fig('10',109,280,'<b>15</b>   La fiche ERP publiée conserve le fichier, le nom du moteur, la date et les messages de suivi. Le cours est commun à SDIA et MGSI.')
fig('12',451,111,'<b>16</b>   Administration. Les trois supports sont visibles, dont deux publiés et un en attente.',.37)
fig('13',613,107,'<b>17</b>   Étudiant SDIA. Les deux cours publiés de sa filière sont accessibles. Le support SICS ne figure pas dans cette liste.',.355)
page('07   /   Étudiant','Lire une synthèse et ses résultats')
fig('14',109,290,'<b>18</b>   Le compte étudiant peut consulter la synthèse ERP. Les boutons de génération et de publication sont réservés aux enseignants et à l’administration.')
fig('15',466,140,'<b>19</b>   Le relevé de démonstration comporte trois notes pour un seul étudiant.',.46)
y=655
note('La capture illustre les données présentées par Odoo. La recette complète ce contrôle visuel par une tentative d’écriture et une comparaison des identifiants avec ceux de la fiche étudiante.')
page('08   /   Installation','Préparer Docker sous Windows')
fig(1,113,216,'<b>20</b>   Installation de Docker Desktop via winget. La dernière ligne confirme la réussite.')
fig(2,370,116,'<b>21</b>   Versions vérifiées sur ce poste : Docker 29.1.2 et Compose 5.0.1.')
fig(3,531,192,'<b>22</b>   Le statut « Engine running » confirme que le moteur répond. La présence du client en ligne de commande ne suffit pas pour démarrer les conteneurs.')
page('08   /   Installation','Démarrer les services et la base')
fig(4,111,257,'<b>23</b>   Compose télécharge les images, crée les volumes et lance les deux services. La commande de contrôle affiche le port 8069 et les conteneurs actifs.')
fig(5,432,283,'<b>24</b>   Le journal présente le début de l’initialisation de la base et le chargement des modules. Les contrôles fonctionnels de la page 12 valident la suite du démarrage.')
page('08   /   Déploiement','Installation et exploitation locale')
para('Prérequis : Docker Desktop avec Compose opérationnel, Python et les fichiers du dépôt. Exécuter les blocs dans PowerShell à la racine du projet. Les CSV nettoyés sont déjà fournis. Utiliser une base dédiée à la démonstration.')
def code(s):
 global y
 h=16*(1+s.count('\n'))+17
 box(44,y,507,h,N);txt(53,y+6,490,h-8,s.replace('\n','<br>'),10,W,False,'monospace');y+=h+13
head('1   Préparer Python et vérifier les fichiers')
code(r"""python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python migration\import_to_odoo.py --dry-run""")
head('2   Initialiser la base une seule fois')
code("""docker compose version
docker compose up -d db
docker compose exec db pg_isready -U odoo""")
para('Attendre que PostgreSQL accepte les connexions avant de poursuivre. Le caractère accent grave en fin de ligne prolonge la commande PowerShell.')
code(r"""docker compose run --rm odoo odoo -d ensiasd_erp `
  -i ensiasd_scolarite_ai --without-demo=all --stop-after-init
docker compose up -d odoo
docker compose logs --tail 40 odoo""")
head('3   Importer et contrôler')
para('Dès que http://localhost:8069 répond, exécuter la commande suivante avec les paramètres par défaut du projet local. Comparer ensuite les volumes à R2.')
code(r'python migration\import_to_odoo.py --db ensiasd_erp')
note('Relances : docker compose up -d. Arrêt : docker compose down. Éviter l’option -v qui supprime les volumes. Avant toute exposition réseau, remplacer les identifiants de démonstration et restreindre l’accès.')
end()
page('08   /   Déploiement','Accompagnement et responsabilités')
head('Répartition du travail sur quinze jours')
table([142,365],'Membre~Contributions du trinôme|Hajar Errahmouni~Cadrage, modèle de données, génération des sept fichiers Excel et développement du traitement de nettoyage.|Youssef Ait Jilali~Configuration Docker, intégration de Contacts, Employés et Calendrier, développement des vues et des droits d’accès.|Youness Elalaoui~Résumé de cours, import XML-RPC, tests unitaires, conduite du changement et mise en forme du rapport.',55)
head('Plan de formation proposé')
table([127,87,293],'Public~Durée~Exercice de validation|Scolarité~2 h~Importer un lot, retrouver un rejet, le corriger et vérifier le résultat après reprise.|Professeurs~1 h 30~Saisir une note, relire une synthèse et contrôler sa publication depuis un compte étudiant.|Étudiants~45 min~Retrouver son horaire, ses notes et un support publié, puis signaler une anomalie.',51)
head('Passage progressif au nouvel outil')
para('Sur un lot pilote des trois filières, la scolarité conserve une copie datée des classeurs et désigne un référent pour les écarts. Après rapprochement, elle annonce quelle source fait foi et clôt la double saisie. Les exports restent disponibles pour les contrôles ponctuels.')
note('Avant la bascule, restaurer une sauvegarde sur une base isolée et ouvrir une pièce jointe. En cas d’écart non résolu, suspendre les saisies, rétablir la dernière version validée et consigner les corrections à rejouer.')
end()
page('09   /   Bilan','Conclusion et références')
para('Le prototype regroupe les données de trois filières et permet de suivre une opération de bout en bout, du contrôle d’une ligne Excel à la consultation d’une note. La vérification des 130 calculs confirme la cohérence arithmétique du lot. Le cas de MOD-11 montre pourquoi il faut également contrôler les relations entre objets.')
para('Les fiches de révision réduisent le volume à lire sur les trois supports étudiés. La baisse de couverture observée sans la rubrique « À retenir » invite à vérifier les notions absentes avant publication. La décision de diffusion appartient au professeur.')
head('Conditions proposées avant un pilote réel')
table([130,377],'Priorité~Critère de décision|Données~Retrouver les deux affectations de MOD-11 et vérifier la stabilité des volumes après deux imports.|Accès~Tester deux comptes par rôle, documenter le périmètre de diffusion et valider la saisie des notes par enseignant.|Exploitation~Restaurer base et fichiers, remplacer les secrets par défaut et valider les conditions d’envoi des cours à une API externe.',51)
head('Sources et reproductibilité')
para('Le dépôt réunit les sept classeurs, le module, les scripts, les tests et les captures. Les cinq vues d’installation proviennent du poste Windows du trinôme. Les vues Odoo ont été capturées dans Opera sur la base locale.')
txt(43,y,510,26,'<a href="'+repo+'">'+repo+'</a>',11,T,True)
y+=32
base=repo+'/'
for label,path in [('Dépôt et instructions de lancement','README.md'),('Bilan de migration','data/cleaned/quality_report.md'),('Résultats des résumés et tests de droits','docs/evaluation_resumes_ia.json'),('Modèles pédagogiques','addons/ensiasd_scolarite_ai/models/academic.py'),('Génération des résumés','addons/ensiasd_scolarite_ai/models/course_material.py'),('Tests automatisés','tests/test_project.py')]:
 txt(43,y,510,21,'<a href="'+base+'blob/main/'+path+'">'+label+'   /   '+path.split('/')[-1]+'</a>',10,T);y+=21
end()
doc.set_toc([[1,'Synthèse',2]]+[[1,t,n] for n,t in toc])
doc.set_metadata(dict(title='La gestion de la scolarité avec Odoo 17 | ENSIASD Taroudant',author='Hajar Errahmouni, Youssef Ait Jilali, Youness Elalaoui'))
out=root/'Rapport_Projet_ERP_ENSIASD.pdf'
doc.save(out,garbage=4,deflate=True)
d=f.open(out)
print(out,len(d),out.stat().st_size)
assert len(d)==25
assert any(link.get("uri")==repo for link in d[0].get_links())
