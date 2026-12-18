<!-- contenu d'aide d'enough. Une section `## <id>` par bulle (?).
     Modifiez librement : `name:`/`path:` ouvrent la section ; les corps
     `### what`, `### how`, `### ideas` peuvent contenir du HTML en ligne.
     Quatre tokens d'expansion, tous résolus côté client pour que rien
     ici ne dérive de ce qui est réellement installé :
       {{skills-list}} {{roles-list}} {{paradigms-list}}
         → l'ensemble installé en direct (voir /api/help/defaults)
       {{convert-formats}}
         → le tableau des types de fichiers convertibles, avec la
           disponibilité du moteur sur cette machine (voir
           /api/convert/formats). Ne listez jamais d'extensions de
           fichier à la main dans le texte d'aide ; utilisez le token. -->

## wikisink
name: wikisink
path: ~/enough/wikisink/

### what
votre copie locale et hors ligne (d'une tranche) de wikipédia anglais — une seule archive Kiwix ZIM lue sur place, jamais extraite, si bien que le gestionnaire de fichiers ne montre que les articles que vous enregistrez explicitement. le bouton 🚰 ouvre un lecteur façon navigateur avec recherche plein texte, liens croisés, un dé à article aléatoire, une pastille de discussion readvisor, des commentaires, et un unique <strong>bouton enregistrer</strong> dont le menu propose deux destinations (le <code>wiki/</code> de ce projet, ou le volume global <code>~/enough/canon/wiki/</code> partagé entre les projets). vos readvisors peuvent chercher et lire toute l'archive via leurs outils wiki.

### how
le premier clic sur 🚰 lance l'assistant de configuration : choisissez une taille (top 1 M d'articles sans images ≈ 16 Go par défaut ; anglais complet ≈ 49 Go ; options plus petites aussi), choisissez un dossier de stockage (les disques externes conviennent), confirmez, et laissez tourner le téléchargement reprenable — pause, quitter, reprendre à tout moment. vous pouvez garder <em>plusieurs installations</em> à différents endroits (par exemple l'archive complète sur un disque externe plus une petite sur le disque interne) et basculer entre elles dans la liste des installations ⚙ ; si un disque est débranché, son installation s'affiche simplement comme inaccessible jusqu'à son retour. une fois installé, demandez à votre readvisor en chef de lancer un <strong>wikisink</strong> pour rafraîchir vos articles enregistrés/commentés (« surveillés ») depuis wikipédia en direct et obtenir un rapport : changements sur les articles surveillés, pics d'édition, articles qui montent ou descendent en popularité, et suppressions suspectes. le bouton 🛡 sur n'importe quel article est la <em>dérogation de suppression</em> : garder votre copie locale pour toujours, exclue des mises à jour. ⚙ ouvre le gestionnaire d'installations, y compris le remplacement de l'archive de base quand un instantané plus récent sort. inutile d'aller le chercher : quand une nouvelle version de votre variante existe, une petite pastille apparaît dans la barre d'outils du lecteur (<code>nouvel instantané : date · taille</code>) — cliquez dessus, confirmez la taille, et la même mise à niveau sur place s'exécute, téléchargeant d'abord et substituant seulement une fois terminé. la vérification a lieu au plus une fois par jour, ne bloque jamais le lecteur, et reste silencieuse quand vous êtes hors ligne.

### ideas
- enregistrez les articles dont un projet dépend dans son dossier <code>wiki/</code> — des copies à fidélité complète qui se rouvrent dans le lecteur, chacune avec un manifeste d'attribution CC BY-SA intégré.
- commentez les affirmations qui vous laissent sceptique, puis lancez un wikisink plus tard — les commentaires survivent aux mises à jour d'article (repositionnés ou orphelins, jamais perdus) et les articles commentés sont surveillés automatiquement.
- quand un rapport wikisink signale une suppression suspecte (supprimé pour « notoriété » plutôt que pour qualité — le cas classique), ouvrez l'article et appuyez sur 🛡 avant le prochain remplacement de l'archive de base.

## project-wiki
name: wiki/
path: wiki/

### what
des articles wikipédia enregistrés dans ce projet depuis le navigateur wikisink (le bouton enregistrer → « ce projet »). chaque enregistrement est un dossier : <code>article.html</code> (l'article exactement comme l'archive l'avait — cliquez dessus pour le lire dans la visionneuse wikisink, fidélité complète, infobox comprise) plus <code>_manifest.md</code> (url source, licence CC BY-SA, date de récupération, origine).

### how
créé automatiquement lors de votre premier enregistrement au niveau du projet — aucune configuration. les passes de mise à jour wikisink traitent tout ce qui est ici comme <em>surveillé</em> : rafraîchi depuis wikipédia en direct et signalé dans le rapport. réenregistrer un article écrase le dossier avec la copie la plus fraîche ; pour en retirer un, survolez son dossier dans l'arborescence un instant et cliquez sur le 🗑 qui apparaît. les copies enregistrées ne sont pas faites pour être modifiées à la main — elles se désynchroniseraient de l'archive. (l'autre choix du bouton enregistrer sauvegarde plutôt dans le volume global <code>~/enough/canon/wiki/</code>, partagé entre tous les projets.)

### ideas
- les articles enregistrés s'ouvrent dans le lecteur même quand le disque de l'archive est débranché — ce sont vos copies hors-ligne-de-l'hors-ligne.
- vos readvisors lisent les articles via leurs outils wiki (extraction de texte propre), ils peuvent donc s'appuyer aussi bien sur les articles enregistrés que sur ceux de l'archive.
- le texte de wikipédia est en CC BY-SA : si une partie d'un article finit dans quelque chose que vous publiez, le manifeste contient tout ce qu'il faut pour l'attribution.

## wiki-comments
name: commentaires
path: ~/enough/wikisink/comments/

### what
des commentaires façon google docs sur les articles wikipédia — surlignez du texte et appuyez sur 💬, ou utilisez le 💬 de la barre d'outils pour épingler un commentaire à un paragraphe. les fils supportent les réponses et la résolution/réouverture. les commentaires s'attachent à l'<em>article</em>, pas à un fichier enregistré, donc ils suivent l'article qu'il soit enregistré, simplement consulté, mis à jour, ou même supprimé de wikipédia en direct.

### how
sélectionnez du texte dans le lecteur wikisink → commentaire 💬. l'ancrage se dégrade en douceur quand les articles changent : correspondance exacte du texte d'abord ; si le texte cité a été retiré par une édition, le commentaire se repositionne sur son paragraphe (marqué « repositionné ») ; si le paragraphe a lui aussi disparu, il survit comme « orphelin » dans le panneau. rien n'est jamais supprimé automatiquement. commenter un article l'ajoute à l'ensemble surveillé pour les mises à jour wikisink.

### ideas
- commentez les statistiques ou affirmations susceptibles de changer — après une passe wikisink, les commentaires repositionnés sont un signal que cet endroit précis a été édité.
- interrogez votre readvisor en chef sur un passage surligné via le 🤖 du popup de sélection — le passage est cité automatiquement dans la discussion.

## paradigm-active
name: paradigme
path: rness/active-paradigm

### what
les cadres de raisonnement dans lesquels vos readvisors travaillent actuellement. un paradigme est toujours actif, et jusqu'à trois peuvent l'être ensemble ; cliquez sur ● pour en activer ou en désactiver un. un paradigme seul est chargé en entier dans le prompt système à chaque tour ; deux ou trois ensemble apportent un texte écrit pour cette combinaison (un métaparadigme) ou, quand personne n'en a écrit, un texte qu'enough compose à partir du début de chacun, et la liste le signale. votre readvisor en chef voit aussi un bref catalogue des autres paradigmes disponibles afin de pouvoir suggérer (ou faire) un changement quand le travail en tirerait profit.

### how
cliquez sur ● à côté d'un paradigme pour l'activer ou le désactiver pour ce projet. un quatrième est refusé tant que vous n'en désactivez pas un, et le dernier actif le reste tant que vous n'en activez pas un autre. l'ensemble est enregistré dans <code>rness/active-paradigm</code>, un nom par ligne ; un changement fait par votre readvisor en chef passe aussi par l'écriture de ce fichier, et prend effet au tour suivant. certains paradigmes ont des facettes, des parties qui ne valent que tant qu'une compétence est active : la note sous la liste nomme la facette retenue. ajoutez de nouveaux paradigmes en déposant un fichier markdown dans <code>~/enough/defaults/paradigms/</code> (ou dans le <code>rness/paradigms/</code> de votre projet pour des paradigmes locaux). un bloc de frontmatter YAML en tête — <code>name:</code> et <code>description:</code> — indique à vos readvisors à quoi sert le paradigme.

### ideas
- Paradigmes disponibles dans ce projet : {{paradigms-list}}
- écrivez un paradigme pour chaque mode de travail distinct (recherche vs. écriture, exploration vs. exécution) et passez de l'un à l'autre au fil de la journée.
- une description de paradigme répond essentiellement à « quand devrais-je m'en servir » — écrivez-la pour votre readvisor en chef, puisque c'est le signal qu'il lit pour recommander un changement.

## requests
name: requêtes/
path: rness/requests/

### what
des conteneurs persistants de tâches et sous-tâches. chaque requête est un fichier markdown qui capture l'objectif de votre demande, le raisonnement de votre readvisor en chef jusque-là, et un bloc Continuation pour que le travail puisse reprendre après une remise à zéro du contexte — c'est l'unité d'effort de longue durée dans enough. elles aident aussi à poursuivre le travail si vous atteignez une limite de fenêtre de contexte. les requêtes terminées vivent aux côtés des actives dans <code>rness/requests/done/</code>.

### how
de nouvelles requêtes apparaissent automatiquement dans <code>rness/requests/</code> au fil de votre travail avec votre readvisor en chef — cliquez sur n'importe quel fichier dans l'arborescence du projet pour le voir dans le panneau de fichier. de là, vous pouvez <em>marquer comme terminé</em> (le fichier se déplace vers <code>rness/requests/done/</code>) ou <em>personnaliser</em>. pour démarrer une requête manuellement, déposez un fichier markdown dans <code>rness/requests/</code> avec un bref objectif en tête.

### ideas
- traitez une requête comme un projet de longue haleine — décomposez une intention vague en une requête et laissez votre readvisor en chef l'étoffer sur plusieurs sessions.
- parcourez <code>rness/requests/done/</code> comme un journal de ce que vous avez réellement accompli — c'est l'enregistrement le plus honnête de ce que vous et votre readvisor en chef avez réellement livré.
- aux points de contrôle de remise à zéro automatique du contexte, votre readvisor en chef écrit un bloc Continuation dans la requête active — lisez-le avant de reprendre si vous voulez réorienter les choses.

## skills
name: compétences
path: rness/skills/

### what
des interrupteurs par projet pour les compétences — des unités de capacité ciblée liées par symlink depuis <code>~/enough/defaults/skills/</code>. les compétences actives ajoutent du vocabulaire, des recettes, ou des comportements que vos readvisors iront chercher en conversation. les compétences fournies avec enough sont <em>de confiance</em> et s'activent instantanément ; tout ce qui se trouve ailleurs dans <code>rness/skills/</code> — téléchargé, offert, ou écrit pour vous par votre propre readvisor en chef — est <em>non vérifié</em> tant que ça n'a pas été lu, et la première fois que vous l'activez, enough l'audite avant qu'un seul mot n'atteigne vos readvisors.

### how
cliquez sur ● / ○ pour activer ou désactiver une compétence pour ce projet. vous pouvez ajouter des compétences locales au projet dans <code>rness/skills/</code> — les états des compétences sont enregistrés par projet. pour installer de nouvelles compétences globalement, déposez un dossier dans <code>~/enough/defaults/skills/</code> ; elle apparaît dans tous les projets (désactivée par défaut). modifiez une compétence globale à la source et le changement se propage partout où elle est liée par symlink. une compétence non vérifiée affiche une petite marque à côté de son nom qui progresse de <em>non vérifié</em> → <em>audit en cours…</em> → <em>audité</em> ; si l'audit trouve quelque chose, la ligne affiche <em>signalé</em>, la compétence reste désactivée, et vous obtenez deux boutons — <em>lire le rapport</em> (ouvre le rapport complet) et <em>activer quand même</em> (demande confirmation, puis enregistre la décision comme étant la vôtre). les rapports atterrissent dans <code>rness/io/output/analyzer/audits/&lt;skill&gt;/</code>. modifiez ensuite les fichiers d'une compétence et elle est relue à la prochaine activation.

### ideas
- Compétences disponibles dans ce projet : {{skills-list}}
- construisez des compétences globales ou locales au projet pour capturer votre style maison ou les conventions de votre domaine.
- désactivez tout pour une « conversation pure » — parfois le modèle a plus d'espace pour des éclairs de lucidité émergents sans aucun échafaudage.
- demandez à votre readvisor en chef d'<em>auditer</em> une compétence avant de l'activer (le quatrième mode d'analyzer) — le même rapport que l'audit au premier usage écrit, juste selon votre propre calendrier.

## roles
name: readvisors
path: rness/readvisors/

### what
les autres lecteurs de la pièce. un readvisor est un dossier contenant AGENT.md (qui il est) et MOTIVATION.md (ce qui lui importe) — une seule forme, des intertitres fixes, pour que chaque readvisor fonctionne de la même manière malgré sa voix et ses manies. activés ici, ils sont fondus dans la voix unique de votre readvisor en chef dans la conversation ordinaire ; dans une composure de type conseil, chacun parle séparément, sous son propre nom.

### how
cliquez sur ● / ○ pour en activer ou en désactiver un pour ce projet. l'infobulle de chaque ligne indique son origine : ceux <em>livrés</em> viennent avec enough (<code>defaults/readvisors/</code>) et n'ont pas de bouton de suppression ; ceux <em>globaux</em> sont les vôtres, vivent dans <code>~/enough/readvisors/</code> et apparaissent dans tous les projets de cette machine ; ceux <em>du projet</em> n'appartiennent qu'à ce dossier (<code>rness/readvisors/&lt;name&gt;/</code>). le × sur une ligne globale ou de projet la supprime, après confirmation. la compétence <em>readvisory</em> vous interroge et en écrit un nouveau.

### ideas
- Readvisors disponibles dans ce projet : {{roles-list}}
- construisez un « canard en plastique » qui pose des questions socratiques au lieu de répondre.
- utilisez les fichiers de votre base de connaissances avec le paradigme <em>workflow-design</em> pour façonner un expert du domaine (juridique, design, rédaction).
- activez-en deux qui ne sont pas d'accord, puis tenez un conseil et laissez-les en débattre sur le canevas.

## rness
name: rness/
path: rness/

### what
le système externalisé du projet. rness/ est l'endroit où vivent la config, les instructions, les fichiers de connaissance et les journaux d'historique de chaque projet — tout ce que vos readvisors utilisent pour ce projet. il se trouve à la racine du projet pour que vous puissiez le modifier directement avec n'importe quel gestionnaire de fichiers ou éditeur ; l'interface d'enough affiche aussi son contenu dans la barre latérale.

### how
certains contenus sont des liens symboliques vers <code>~/enough/defaults/</code> et se mettent à jour de façon centralisée. pour diverger sur un projet, ouvrez un fichier et cliquez sur <em>personnaliser</em> — il devient une copie locale au projet. ajoutez librement de nouveaux fichiers via la conversation ou le gestionnaire de fichiers de votre système ; vos readvisors verront tout fichier ajouté localement dès le tour suivant.

### ideas
- apprenez à connaître les composants qui font tourner votre flux de travail enough et modifiez-les comme bon vous semble.
- traitez-le comme une documentation vivante — qu'aurait besoin de savoir un nouveau coéquipier, ou un nouveau readvisor ?
- élaguez périodiquement les connaissances obsolètes pour que vos readvisors ne citent pas des décisions caduques.

## agent-md
name: AGENT.md
path: rness/AGENT.md

### what
qui est votre readvisor en chef et comment il opère ici : ses instructions de travail pour ce projet, utilisées à chaque tour aux côtés de MOTIVATION.md. tout ce qui s'y trouve façonne la manière dont il parle, ce qu'il fait, et ce qu'il évite.

### how
cliquez sur le fichier pour le consulter ; appuyez sur <em>personnaliser</em> pour créer une copie locale au projet et la modifier. ou ouvrez <code>rness/AGENT.md</code> dans n'importe quel éditeur — les changements enregistrés prennent effet au message suivant.

### ideas
- ajoutez des garde-fous propres au projet (par ex. « toujours revérifier l'orthographe et l'exactitude avant de finaliser une modification »).
- listez les conventions de nommage de votre projet pour que votre readvisor en chef n'ait pas à deviner (ou à hallucinnover).
- codifiez le style de collaboration que vous voulez — laconique, exploratoire, déférent, direct.

## motivation-md
name: MOTIVATION.md
path: rness/MOTIVATION.md

### what
le « pourquoi » de votre readvisor en chef pour ce projet — valeurs, priorités, et objectifs au-delà de la simple liste de tâches. utilisé aux côtés d'AGENT.md à chaque tour.

### how
comme pour AGENT.md — cliquez pour prévisualiser, personnalisez pour obtenir une copie locale au projet, ou modifiez le fichier directement.

### ideas
- explicitez les compromis qui comptent pour vous : l'exactitude plutôt que la vitesse, la concision plutôt que l'exhaustivité, etc.
- nommez, dans vos propres mots, l'expérience utilisateur que le projet vise.
- décrivez à quoi ressemble « terminé » — votre readvisor en chef calibrera là-dessus son sens de la progression.

## paradigms
name: paradigmes/
path: rness/paradigms/

### what
l'ensemble complet des cadres de raisonnement disponibles dans ce projet. chaque paradigme est un fichier markdown avec un bloc de frontmatter YAML (<code>name</code> + <code>description</code>) et un corps décrivant comment aborder le travail — heuristiques, critères de décision, quand demander plutôt qu'agir. un est toujours actif et jusqu'à trois peuvent l'être ensemble ; deux ou trois ensemble apportent un métaparadigme, un texte écrit pour cette combinaison, quand il y en a un (voir la section <strong>paradigme</strong> en haut de la barre latérale pour les activer et les désactiver).

### how
lié par symlink depuis <code>~/enough/defaults/paradigms/</code>. modifiez-le globalement pour changer le comportement dans tous les projets ; cliquez sur <em>personnaliser</em> sur n'importe quel fichier pour le forker rien que pour ce projet. de nouveaux paradigmes peuvent être ajoutés simplement en déposant un fichier markdown dans le dossier des défauts — donnez-lui un <code>name:</code> et une <code>description:</code> en frontmatter pour que votre readvisor en chef sache quand le recommander.

### ideas
- Paradigmes disponibles dans ce projet : {{paradigms-list}}
- écrivez un paradigme pour chaque mode de travail distinct (recherche vs. écriture, exploration vs. exécution) et passez de l'un à l'autre au fil de la journée.
- une description de paradigme répond essentiellement à « quand devrais-je m'en servir » — écrivez-la pour votre readvisor en chef, puisque c'est le signal qu'il lit pour recommander un changement.

## policies
name: politiques/
path: rness/policies/

### what
des règles strictes que vos readvisors doivent suivre — quels outils utiliser, quels fichiers ils peuvent lire ou écrire, comment formater les requêtes, comment gérer la pression sur la fenêtre de contexte, et quels chemins sont sur liste blanche.

### how
lié par symlink depuis <code>~/enough/defaults/policies/</code>. modifiez-le globalement pour mettre à jour les règles de tous les projets, ou personnalisez par projet. les listes blanches en particulier sont ce qu'on ajuste le plus souvent, car les chemins locaux comme les url web doivent y être explicitement listés.

### ideas
- resserrez la liste blanche de lecture/écriture quand vous travaillez avec des secrets ou du code sensible.
- ajoutez une politique pour la gestion des scripts longs ou des processus en arrière-plan.
- définissez votre propre format de point de contrôle si le bloc Continuation par défaut ne convient pas.

## knowledge
name: connaissances/
path: rness/knowledge/

### what
des connaissances propres au projet qui n'ont pas leur place dans <code>rness/io/</code> ou <code>~/enough/infoworld/</code> : contient toujours <code>project-profile.md</code> (des notes vivantes que votre readvisor en chef tient sur ce projet — vos préférences et votre style de travail tels qu'observés ici, les personnes / fichiers récurrents, les conventions adoptées) et <code>session-logs/</code> (le prompt et la réponse de chaque tour, enregistrés en markdown).

### how
<code>project-profile.md</code> est injecté dans le prompt système à chaque tour — vous et votre readvisor en chef pouvez tous deux le modifier. les journaux de session sont en ajout seul. ajoutez de nouveaux sous-dossiers pour toute mémoire locale au projet que vous voulez voir consultée par vos readvisors.

### ideas
- tenez un sous-dossier glossaire pour le jargon propre au projet.
- laissez votre readvisor en chef écrire un fichier « leçons apprises » au fil de vos itérations communes.
- archivez périodiquement les anciens journaux de session pour que les recherches de vos readvisors restent rapides.

## io
name: io/
path: rness/io/

### what
un espace au niveau du projet pour les fichiers que vos readvisors lisent (<code>input/</code>) ou dans lesquels ils écrivent (<code>output/</code>). utile quand vous voulez qu'un fichier soit traité sans polluer la racine du projet.

### how
déposez des fichiers dans <code>rness/io/input/</code> et vos readvisors les verront. tout ce qu'ils génèrent atterrit dans <code>rness/io/output/</code> — passez en revue et déplacez ce que vous voulez garder, puis videz le reste. les documents comptent aussi : un fichier word ou un pdf déposé ici s'ouvre comme un jumeau markdown et se lit comme n'importe quel autre fichier, pour vous comme pour eux.

### ideas
- déposez un CSV ou une transcription dans <code>input/</code> et demandez à votre readvisor en chef de résumer.
- déposez le pdf que quelqu'un vous a envoyé par mail dans <code>input/</code>, cliquez dessus, et lisez-le en markdown — l'original reste exactement tel qu'il est arrivé.
- rassemblez plusieurs brouillons dans <code>output/</code> et choisissez le meilleur (ou demandez au modèle de les évaluer les uns contre les autres).
- videz les deux périodiquement — vos readvisors n'ont pas besoin du brouillon d'hier dans leur contexte.

## infoworld
name: canon
path: ~/enough/canon/

### what
le dépôt de fichiers global à la machine, partagé entre tous les projets enough. (ceci remplace l'ancienne bibliothèque <code>infoworld/</code> — au premier lancement de cette version, vos dossiers <code>personal/</code>, <code>public/</code> et <code>wiki/</code> ont été déplacés ici, chacun devenant un volume.) un <em>volume</em> est un dossier de premier niveau dans le dépôt : soit du texte brut que vous voulez garder pour toujours, soit une « réplique mise en cache » ingérée depuis un chemin local, un site web, ou un ensemble d'articles wikipédia. le dépôt est caché de l'arborescence de chaque projet et géré via le mode canon + les outils canon de vos readvisors.

### how
ouvrez le mode canon (le bouton canon de la barre supérieure) pour une vue à deux volets : votre projet d'un côté, les volumes de l'autre. glissez un fichier d'un côté à l'autre pour le copier, shift-glissez pour le déplacer ; la barre d'ingestion compose une requête à votre readvisor en chef pour aller chercher un chemin/site/sujet wiki. ou demandez simplement dans le panneau — vos readvisors peuvent lister, créer, et ingérer dans les volumes (soumis à l'interrupteur broker « canon tools »). chaque volume porte un catalogue <code>canon.cosm</code> généré automatiquement à partir de son contenu (lecture seule — il se régénère depuis les fichiers) et des métadonnées cachées ; vous ne modifiez jamais ça directement.

### ideas
- ingérez un site de documentation sur une faible profondeur pour que vos readvisors puissent s'appuyer dessus entièrement hors ligne.
- gardez un volume <code>personal</code> de matériel de référence interrogeable depuis n'importe quel projet.
- enregistrez les articles wikipédia dont vous dépendez dans le volume global <code>wiki</code> — partagé partout, pas lié à un seul projet.

## mode-system
name: mode lecture / édition
path: the file viewer

### what
cliquer sur un fichier l'ouvre dans un <strong>mode lecture/édition</strong> unifié à deux faces — une face lecture (l'œil) et une face édition (le crayon). il vit soit comme un mini panneau latéral à côté de la discussion, soit déployé en plein cadre ; utilisez le bouton mini↔plein pour basculer. les modifications sont protégées contre la perte, vous ne perdrez donc pas de changements non enregistrés en naviguant ailleurs par accident. les fichiers qu'enough n'affiche pas nativement s'ouvrent quand même : un fichier word, pdf, présentation ou classeur s'ouvre comme son <em>jumeau</em> markdown (voir la bulle <em>document converti</em> sur une telle ligne), et une image s'ouvre dans une visionneuse simple avec des tailles ajustée et 1:1.

### how
cliquez une fois sur un fichier dans l'arborescence pour l'ouvrir dans le mini panneau ; déployez-le en plein cadre quand vous voulez plus de place. basculez entre les faces lecture (l'œil) et édition (le crayon) avec les boutons dédiés dans l'habillage lecture/édition. chaque mode ouvert affiche un indicateur carré en haut à droite (le plus récent à gauche) avec un petit ruban croix-rouge pour le fermer — les modes <em>s'empilent</em>, donc en fermer un révèle le mode en dessous exactement comme vous l'aviez laissé. cliquez sur un indicateur enseveli pour ramener ce mode au premier plan ; appuyez sur <code>esc</code> pour fermer le mode le plus au-dessus. le même motif indicateur + ruban couvre chaque mode plein cadre : wikisink, girraph, merirmaid, canon, la visionneuse cosm, le dictionnaire, et la <strong>visionneuse de documents</strong>, où vous lisez ce centre d'aide et la spécification MacroCOSM (c'est le petit bouton <strong>aide</strong>, en haut à droite de la fenêtre ui, qui l'ouvre).

### ideas
- gardez un fichier ouvert dans le mini panneau pendant que vous discutez — référence et conversation côte à côte.
- passez en plein cadre pour les documents longs ou pour éditer, revenez en mini quand vous avez juste besoin d'un coup d'œil.

## converted-file
name: document converti
path: the original, plus its markdown twin

### what
un document qu'enough n'affiche pas nativement — un fichier word, un pdf, une présentation, un classeur — montré comme <em>une seule</em> ligne qui s'ouvre en markdown. cliquez dessus et vous obtenez son <strong>jumeau</strong> : une copie markdown écrite à côté de l'original (<code>memo.docx</code> → <code>memo.docx.md</code>) qui se lit, se surligne et se modifie comme n'importe quel autre fichier markdown. le jumeau, les images éventuelles extraites du document (<code>memo.docx.assets/</code>) et un petit manifeste caché sont repliés dans cette ligne unique, si bien que l'arborescence reste aussi nette que votre dossier l'est dans finder. le badge au bord droit de la ligne indique où en sont les choses : discret veut dire que le jumeau correspond à l'original ; un badge en couleur avec un point veut dire soit que vous avez modifié le jumeau (et pouvez exporter ces changements en retour), soit que l'original a changé hors d'enough — et rouge veut dire les deux, le seul cas où enough vous pose la question. un badge creux veut dire « pas encore converti », ou, pour les pdf, que l'extra pdf n'est pas installé.

### how
cliquez une fois. la première fois que vous ouvrez chaque <em>type</em> de document, une courte modale explique ce qui va se passer ; après ça, ça s'ouvre simplement. modifiez le jumeau comme n'importe quel fichier, puis utilisez <strong>exporter</strong> dans l'habillage du document : par défaut, ça écrit une copie datée à côté de l'original (<code>memo-2026-08-19-1042.docx</code>), et « écraser l'original » est un bouton radio juste en dessous, avec une annulation proposée ensuite. la même modale porte <em>garder l'original synchronisé</em> — chaque enregistrement du jumeau réécrit l'original pour vous — proposé seulement pour les formats qui peuvent être réécrits. si l'original a changé sous vos pieds (modifié dans word, réexporté depuis quelque part), enough le remarque à l'ouverture ou à l'enregistrement et demande quel côté l'emporte : garder votre jumeau, exporter par-dessus l'original, ou reconvertir depuis l'original — et le jumeau qu'il remplace est mis de côté pour annulation dans tous les cas. <strong>les originaux ne sont jamais réécrits sauf si vous le demandez</strong>, et chaque écrasement laisse une annulation possible.

### ideas
- ce qu'enough peut ouvrir de cette façon, et ce qu'il peut réécrire : {{convert-formats}}
- demandez à votre readvisor en chef de lire un document par son nom — <code>read_file</code> sur <code>report.pdf</code> lui donne le jumeau, en en convertissant un d'abord s'il n'y en a pas encore.
- lire des pdf, présentations powerpoint et classeurs excel nécessite l'<strong>extra pdf</strong> (⚙ fenêtre ui → extras) : environ 250 Mo à télécharger, environ 1 Go installé, plus environ 0,7 Go de modèles de document dans <code>~/enough/weights/docling/</code>. <em>écrire</em> des pdf à partir de markdown fonctionne sur toute installation, sans extra.

## merirmaid
name: merirmaid
path: *.merirmaid

### what
la variante enough d'un diagramme <a href="https://mermaid.js.org/" target="_blank" rel="noopener">Mermaid</a> : une source de diagramme en texte brut avec un petit en-tête, rendue en direct sous forme d'image dans le navigateur (organigrammes, diagrammes de séquence, machines à états, diagrammes ER — tout ce que Mermaid prend en charge). deux sortes : un diagramme <em>wip</em> que vous pouvez retoucher, et un <em>mirror</em> qui reflète une structure existante (comme le contenu d'un volume) et reste en lecture seule.

### how
demandez à votre readvisor en chef de dessiner ou réviser un diagramme — il écrit la source <code>.merirmaid</code> ; ouvrir le fichier le rend. dans un diagramme wip, vous pouvez cliquer sur le texte d'un nœud pour modifier l'étiquette sur place (avec un compteur de caractères en direct) ; les changements structurels passent par votre readvisor en chef via la pastille de discussion. les nœuds peuvent pointer vers d'autres diagrammes ou documents — cliquez dessus pour les suivre, avec un fil d'ariane pour revenir en arrière. un diagramme cassé affiche l'erreur plus la source brute, jamais un panneau vide. les diagrammes mirror affichent un badge « mirror » au lieu de poignées de modification.

### ideas
- demandez à votre readvisor en chef de diagrammer un processus ou une architecture sur lesquels vous réfléchissez, puis affinez-le en conversation.
- reliez un ensemble de diagrammes entre eux avec des nœuds cliquables pour construire une carte navigable.
- associez-le aux girraphs : un girraph pour l'argument, un merirmaid pour le flux.

## canon
name: canon
path: ~/enough/canon/

### what
le dépôt global à la machine des <em>volumes</em> — des dossiers de premier niveau contenant du texte que vous voulez garder pour toujours, ou des répliques mises en cache ingérées depuis un chemin local, un site web, ou des articles wikipédia. partagé entre tous les projets et caché des arborescences de projet. c'est là que vit désormais l'ancienne bibliothèque <code>infoworld</code>.

### how
ouvrez le mode canon depuis la barre supérieure pour la vue à deux volets (projet ↔ volumes) : glissez pour copier un fichier entre les deux, shift-glissez pour déplacer, et utilisez la barre d'ingestion pour demander à votre readvisor en chef de tirer une source dans un volume — ou, sans agent, pour voir la source et ses limites dans une simple confirmation et lancer l'ingestion vous-même. ou dites-le simplement dans le panneau — vos readvisors peuvent lister, créer, et ingérer dans les volumes quand l'interrupteur broker « canon tools » est activé (les ingestions d'url respectent aussi vos interrupteurs fetch_url). chaque volume tient un catalogue généré automatiquement de son contenu (<code>canon.cosm</code>, lecture seule) et des métadonnées cachées auxquelles vous ne touchez pas. double-cliquez ce catalogue — ou un holotype, ou tout autre fichier <code>.cosm</code> — pour le parcourir dans la visionneuse cosm ; le bouton <strong>catalogue du projet</strong> fait de même pour celui de ce projet (<code>rness/canon.cosm</code>). un texte qui a une fabula porte un petit badge de jumeau teinté.

### ideas
- ingérez un site de documentation ou un dossier de notes pour que vos readvisors puissent y travailler hors ligne.
- déplacez un artefact terminé dans un volume pour le sortir du projet de travail tout en le gardant accessible partout.
- cliquez sur le petit bouton diagramme de la tuile d'un volume pour voir sa forme d'un coup d'œil dans la visionneuse merirmaid.

## cosm-viewer
name: visionneuse cosm
path: *.cosm

### what
la vue structurée de tout volume <code>.cosm</code> — le catalogue d'un volume canon, un holotype Comprise, la fabula d'un texte, un fabulac, un arbre de produit autonome. le rail à gauche montre le catalogue (son nom, la langue dans laquelle il est écrit, son adresse), ses modules et les types qu'ils contiennent, avec le nombre d'éléments de chacun, et les vérifications ; la colonne voisine montre une carte par élément : son identifiant, son type et son statut, son nom et son résumé, puis chaque autre champ. un identifiant qui désigne un autre élément est un lien, et une question ouverte est marquée d'un <strong>?</strong> cerclé.

### how
double-cliquez un catalogue, un holotype ou n'importe quel fichier <code>.cosm</code> dans canon, ou cliquez une ligne <code>.cosm</code> dans l'arborescence. cliquez un module ou un type dans le rail pour y aller, et un identifiant lié pour sauter à cet élément — une pastille « retour » vous ramène. <strong>lentille</strong> dessine le volume en diagramme dans merirmaid ; shift-cliquez un nœud et choisissez <strong>afficher l'élément</strong> pour revenir à sa carte. <strong>ouvrir le texte brut</strong> montre le fichier lui-même en texte brut, <strong>à propos de ce format</strong> ouvre la spécification à la section sur la langue de ce volume, ⌘F cherche des mots dans les cartes, et le bouton de taille ancre la visionneuse sur le côté.

### ideas
- ouvrez le catalogue de ce projet avec le bouton <strong>catalogue du projet</strong> de canon pour voir d'un coup d'œil chaque fichier, ses jumeaux et ses atems.
- un gros holotype montre d'abord quarante cartes par type ; <strong>tout afficher</strong> apporte le reste.
- les vérifications sont celles, génériques, de MacroCOSM ; les règles propres d'un holotype relèvent de Comprise, et le rail dit combien il leur en laisse.

## docs
name: visionneuse de documents
path: docs/HELP_CENTER.md · docs/MACROCOSM_OES.md · docs/THYM.md · docs/ASCRIBE.md · docs/COMPRISE_OES.md

### what
là où se lisent les cinq documents d'enough : ce <strong>centre d'aide</strong>, dans la langue de votre interface, et les quatre spécifications OES telles que cosmoes.org les publie : la <strong>spécification MacroCOSM OES</strong>, la grammaire commune dans laquelle est écrit chaque fichier <code>.cosm</code> ; <strong>Thym</strong>, le petit langage dans lequel sont écrits les programmes d'enough, avec son compilateur et son moteur d'exécution ; <strong>Ascribe</strong>, le MiniCOSM du holograph, une personne décrite assez bien pour qu'aucun nom ne soit nécessaire ; et <strong>Comprise OES</strong>, une entreprise telle que Comprise la décrit. les quatre spécifications sont en anglais, et enough les garde à jour depuis cosmoes.org : au lancement, il demande une fois leur manifeste et ne récupère qu'un texte qui a changé (une préférence de cette fenêtre le désactive). chacun se lit à trois densités : <strong>fabula</strong>, chacune de ses parties sous forme de carte ; <strong>short</strong>, le document à lire, tel qu'il a été écrit ; et <strong>atem</strong>, le tout en plan, une ligne par partie. un mot que le document définit est un lien discret vers sa carte, et la marge d'une section dit combien de fois le reste du document y renvoie et combien d'exemples elle contient — cliquez dessus pour la carte de la section. une carte s'ouvre sur sa ligne et sa place dans le document, puis dit le reste : d'où viennent ses mots, de quoi elle est faite, les vérifications qui la concernent, les lentilles qui la dessinent, ses exemples, et chaque endroit qui la cite.

### how
ouvrez le centre d'aide depuis <strong>aide</strong>, en haut de la fenêtre ui, et les spécifications depuis <strong>MacroCOSM</strong> juste à côté, un petit menu des quatre : MacroCOSM OES, Thym, Ascribe et Comprise OES. la spécification MacroCOSM s'ouvre aussi depuis <strong>à propos de ce format</strong> dans la visionneuse cosm, qui tombe sur la bonne section. les trois boutons de la barre d'outils changent de densité (les flèches passent de l'un à l'autre), et la visionneuse retient votre choix pour chaque document. en <strong>short</strong>, <strong>sommaire</strong> liste les sections, un numéro de section dans le texte est un lien, ⌘F cherche, et un saut laisse derrière lui une pastille « retour à l'endroit où vous étiez ». en <strong>atem</strong>, cliquez sur une ligne pour lire cette section ; ⌘F n'y cherche que dans les noms et les lignes. en <strong>fabula</strong>, le <strong>plan</strong>, à côté des cartes, tourne les pages de section, réduit les cartes à certains types d'élément ou à un seul MiniCOSM, et liste les vérifications ; le fil d'Ariane d'une carte vous mène à sa place dans le short et la pastille de retour vous y ramène, <strong>graphe autour de ceci</strong> dessine l'élément et ses voisins dans merirmaid (maj-clic sur un nœud pour <strong>afficher l'élément</strong>), et ⌘F cherche dans les cartes de la page. la carte d'un exemple est vivante : son bloc est lu comme un volume à part entière, dit s'il passe les vérifications, et s'ouvre dans une lentille ou dans la visionneuse cosm. le bouton de taille ancre la visionneuse à côté de votre travail.

### ideas
- dans le centre d'aide, essayez d'abord <strong>atem</strong> : tout le manuel en quelques écrans, une ligne par section.
- dans la spécification, commencez par la section 2, le modèle sur une page, et gardez-la ancrée à côté d'un holotype dans la visionneuse cosm pendant que vous apprenez à en lire un.
- le badge d'une spécification donne son édition ; survolez-le pour voir si le texte vient de cosmoes.org, et quand il a été révisé, ou s'il s'agit de la copie qu'enough embarque.
- en <strong>fabula</strong>, les bulles d'aide sont des cartes, elles aussi : chaque (?) de l'app, avec les parties du centre d'aide qu'il désigne.
- dans la spécification, ouvrez un type depuis la liste de référence d'<strong>atem</strong> : sa carte montre ses champs, les listes fermées qu'ils utilisent et le manifeste qui le déclare.

## canon-chip
name: puce canon
path: notes.md → notes.md.fabulan.cosm

### what
le petit groupe dans l'en-tête d'un texte, à côté de la puce de conversion, qui dit si ce texte a une <strong>fabula</strong>, son jumeau : un fichier <code>.cosm</code> écrit à côté (<code>notes.md</code> → <code>notes.md.fabulan.cosm</code>) qui démonte le texte — les mots sur lesquels il s'appuie, les personnes et les choses qu'il nomme, les affirmations qu'il avance et ce qui les fonde, les événements qu'il raconte. le badge du jumeau est teinté quand il y a un jumeau, creux quand il n'y en a pas, et porte un point quand le texte a changé depuis l'écriture de son jumeau. rien n'est décompilé tout seul — seulement quand vous le demandez.

### how
<strong>jumeau</strong> retourne le lecteur vers le jumeau, à la même taille, à la place du texte : les cartes de la visionneuse cosm, avec <strong>retour au texte</strong> pour revenir, <strong>compiler un short</strong> pour réécrire le jumeau en <em>short</em> — une nouvelle implication markdown du jumeau, à côté du texte, <code>notes.short-2026-10-23-1042.md</code>, comme l'auteur l'a raconté ou par poids (le petit ▾ choisit ; le jumeau garde la liste de tous les shorts tirés de lui) — <strong>lentille</strong> pour un diagramme et <strong>ouvrir le texte brut</strong> pour le fichier lui-même. s'il n'y a pas encore de jumeau, le bouton décompile d'abord et se retourne une fois fini. le bouton <strong>atem</strong> vous donne le texte entier en une ligne (voir la carte atem). <strong>décompiler</strong> crée le jumeau, <strong>rafraîchir le jumeau</strong> le refait ; les deux ouvrent d'abord une petite carte : prose ou vers (enough en suggère un ; le choix vous appartient) et où tourne le modèle, et elle dit quand le jumeau est déjà à jour. le travail s'affiche dans un toast que vous pouvez annuler. avec un modèle, cela prend un moment, et un message envoyé entre-temps attend son tour ; sans modèle, vous obtenez un échafaudage étiqueté — les mots et les noms, pas encore d'affirmations — et, l'interrupteur sur sans agent, l'étiquette dit <em>sans agent</em>.

### ideas
- décompilez une fois un long chapitre, puis lisez les affirmations du jumeau comme la liste de ce que le chapitre soutient vraiment.
- <strong>atem</strong> et <strong>décompiler</strong> se trouvent aussi dans le menu shift-clic de canon et le menu option-clic de l'arborescence, et <strong>atem</strong> dans le menu des nœuds de merirmaid pour un nœud qui désigne un texte.
- un jumeau ouvert en texte brut est du texte simple que vous pouvez lire et modifier ; la visionneuse cosm le vérifie pour vous.

## fabula-card
name: décompiler… / le fabulac
path: notes.md → notes.md.fabulan.cosm · tool/ → tool.fabulac.cosm

### what
la carte qui précède une décompilation, et la carte du <strong>fabulac</strong> d'un dossier. sur un texte, elle demande deux choses : le lire comme de la <strong>prose</strong> (un <code>fabulan</code>) ou comme des <strong>vers</strong> (un <code>fabulap</code>) — enough en suggère un d'après l'allure du texte, et le choix vous appartient — et où tourne le modèle. elle liste le jumeau que le texte a déjà de chaque sorte, dit quand l'un est à jour, et quand un jumeau porte encore son ancien nom (<code>notes.md.cosm</code>), elle dit que le décompiler à nouveau écrit le nouveau nom et supprime l'ancien fichier. sur un dossier de python, elle montre la construction de son fabulac, <code>tool.fabulac.cosm</code>, en cinq étapes : relevé et historique par règles, puis lecture, pliage et questions, qui demandent un modèle.

### how
<strong>décompiler</strong> ou <strong>rafraîchir le jumeau</strong> l'ouvre sur un texte ; <strong>construire son fabulac…</strong> dans le menu option-clic d'un dossier, ou <strong>construire et compiler…</strong> sur un fabulac dans le visualiseur cosm, l'ouvre sur un dossier. <strong>où tourne le modèle</strong> est <em>ici</em>, le modèle de cette machine, sauf si vous choisissez le cloud pour cette seule tâche, ce qui n'est proposé que lorsque le cloud est ouvert ; une construction dans le cloud peut prendre un plafond d'appels au modèle par étape. la construction montre son étape, les fichiers lus et les appels faits ; <strong>annuler</strong> garde chaque étape arrivée, et <strong>reprendre</strong> repart de là où elle s'est arrêtée tant que le dossier n'a pas changé. sans modèle, une construction pose l'<em>esquisse</em>, relevé et historique, et dit ce qui attend. <strong>compiler</strong> produit ce qu'implique le fabulac : <strong>en code</strong>, un <em>cshort</em>, ou un <em>catem</em> à la profondeur line, overview ou manual ; ce qu'il a produit est listé dessous, chacun avec <strong>ouvrir</strong>.

### ideas
- construisez une fois le fabulac d'un petit outil, puis lisez son catem à la profondeur overview avant de lire son code.
- sans agent, une construction pose quand même l'esquisse : les fichiers, leurs interfaces, l'historique et la licence.
- un cshort est un texte à lire : enough ne l'exécute jamais.
- la section 12.4 du centre d'aide présente la carte de décompilation et les jumeaux qu'elle écrit ; la section 12.7, le fabulac d'un dossier, étape par étape.

## cshort
name: cshort / catem
path: tool.cshort-2026-11-05-1412/ · tool.catem-2026-11-05-1415.md

### what
ce en quoi un fabulac se compile, lu ici. un <strong>cshort</strong> est un dossier de code source écrit à partir du seul fabulac, fichier par fichier, avec <code>CSHORT.md</code> qui dit de quel élément vient chaque fichier, la ligne de pied qui dit comment il a été fait, et la licence de la source. un <strong>catem</strong> est du markdown qui dit ce qu'un utilisateur peut faire avec le programme, à une profondeur : <code>line</code>, <code>overview</code> ou <code>manual</code>.

### how
ouvrez-en un depuis la liste de la carte du fabulac, depuis une notification quand une compilation arrive, ou depuis le menu option-clic du dossier du cshort ou du fichier du catem. les fichiers d'un cshort sont à gauche ; cliquez-en un pour le lire en texte brut. rien ici ne l'exécute, ne l'ouvre dans un terminal ni ne le télécharge pour l'exécuter : enough n'exécute jamais un cshort. échap ferme le visualiseur.

### ideas
- lisez d'abord <code>CSHORT.md</code> : il dit de quelle partie du fabulac chaque fichier a été écrit.
- posez un cshort à côté de l'original et comparez : ce qui manque au fabulac manque au cshort.
- la section 12.8 du centre d'aide dit ce que sont un cshort et un catem, et pourquoi enough n'exécute jamais un cshort.

## fabulac-author
name: votre fabulac
path: tally.fabulac.cosm → tally/

### what
la carte d'un fabulac <strong>que vous avez rédigé</strong> : le plan d'un programme que vous écrivez dans enough, chaque élément un axiome avec vos mots. un <strong>outil</strong> est une commande que l'on tape, une <strong>bibliothèque</strong> des fonctions qu'un autre programme appelle, un <strong>service</strong> sert sur un port (mis en service sur votre oui, sur cette seule machine). la carte montre l'entretien étape par étape — à quoi il sert, ses entrées, ce dont il a besoin, ce qu'il laisse de côté, ses cas, ce qui reste ouvert — et la ou les deux questions qu'il pose maintenant. vous pouvez y ajouter une exigence, une décision, un cas ou une interface avec vos propres mots, et le vérifier. <strong>impliquer</strong> écrit le programme, le dossier <code>tally/</code> à côté : un modèle écrit chaque source, et les tests sont écrits à partir de ses cas, par des règles.

### how
<strong>commencer un fabulac ici…</strong> dans le menu option-clic d'un dossier ouvre la face pour commencer : ce que c'est, son nom, et comment commencer — à partir d'un modèle de départ (tout de suite), d'un brief que vous avez écrit, ou de rien (l'entretien demande). sur un fabulac que vous avez rédigé, <strong>impliquer et exécuter…</strong> ouvre cette carte, dans la visionneuse cosm ou le menu ; sur son dossier, le menu propose <strong>impliquer à nouveau…</strong>, <strong>tester et exécuter…</strong> et <strong>ce qui a bougé…</strong>, jamais « construire son fabulac… ». répondez aux questions montrées et <strong>envoyez ces réponses</strong> ; <strong>continuer</strong> les intègre et pose l'étape suivante. le given et l'expect d'un cas écrits sous forme de données deviennent un test. après l'implication, la carte liste chaque fichier qui a bougé ou a été modifié à la main ; un fichier modifié à la main attend votre choix : <strong>l'écraser</strong>, <strong>le garder</strong> (une décision enregistrée, jusqu'à ce que vous <strong>le libériez</strong>), ou <strong>le reprendre</strong> dans le fabulac. une <strong>tête</strong> nomme plusieurs fabulacs comme les parties d'un même programme.

### ideas
- commencez à partir du modèle de départ d'outil, changez ses cas pour qu'ils disent votre programme, puis impliquez : les tests viennent de vos cas.
- vérifiez avant d'impliquer : la vérification liste les exigences qu'aucun cas ne montre encore.
- le manuel des développeurs, dans la visionneuse de documents, dit chaque étape à chaque porte : la page, la ligne de commande et le client.

## fabulac-run
name: le tester et l'exécuter dans le bac à sable
path: tally/ · tally/tests/test_cases.py

### what
là où enough exécute l'implication d'un fabulac que vous avez rédigé : ses tests, et son outil avec les arguments que vous donnez. il exécute une copie du dossier, sans réseau et avec la seule bibliothèque standard de Python ; il n'écrit que dans son propre dossier, et son temps, sa sortie et son disque sont limités. sous macOS, il ne limite pas la mémoire et ne promet rien à son sujet ; sous Linux, il lui faut bubblewrap. après chaque exécution, la carte montre ce que le bac à sable a promis pour elle et ce qu'il n'a pas promis, et dit clairement quand il ne l'a pas tenue.

### how
<strong>exécuter ses tests</strong> exécute les tests écrits à partir de ses cas ; pour un outil, donnez <strong>ses arguments</strong>, les <strong>fichiers confiés</strong> (chacun entre comme une copie en lecture seule) et, s'il en lit une, <strong>son entrée</strong>, puis <strong>l'exécuter</strong>. <strong>arrêter</strong> met fin à une exécution aussitôt. la sortie est montrée telle qu'elle a été gardée, seulement le début quand elle est longue. les tests d'un service s'exécutent aussi ; l'exécuter répond, avec les mots d'enough, par la phrase qui demande votre oui, et le oui se donne pour l'instant en ligne de commande (<code>python -m enough.fabulac run greet --yes</code>). une bibliothèque n'a pas d'outil à exécuter ; exécutez ses tests. rien ici n'exécute un cshort, le code d'un programme que vous n'avez pas rédigé : il se lit, et ne s'exécute jamais.

### ideas
- exécutez les tests après chaque implication : les cas sont le juge.
- confiez un petit fichier à vous et exécutez l'outil dessus avant de lui en confier un gros.
- les promesses du bac à sable sont listées sous chaque résultat : ouvrez la liste pour voir ce qui a tenu.

## fabulac-transconception
name: transconception
path: vulture.fabulac.cosm → vulture.cshort-go-…/

### what
la carte d'un fabulac gardé pour la <strong>transconception</strong> : un programme porté dans un autre langage à travers son fabulac, en lecture seule. elle montre ses deux <strong>seuils</strong>, <strong>prêt à garder</strong> et <strong>prêt à impliquer</strong> dans chaque langage cible, avec chaque vérification qui tient ou non, et pourquoi ; ses <strong>décisions</strong>, ce qui doit rester tel quel, peut différer ou peut changer, et les questions encore ouvertes à leur sujet ; son <strong>fondement</strong>, chaque appui sur lequel le programme compte dans son langage, avec l'endroit où le texte du langage le dit ; ses <strong>cibles</strong>, chaque langage pesé sur douze points, dont trois sont des seuils, avec le verdict, les conditions et les lacunes ; et ses <strong>cshorts</strong>, chacun avec sa cible, impliqué <em>à part</em> de la source ou <em>à côté</em>, son plan de fichiers et sa preuve.

### how
<strong>construire et compiler…</strong> sur le fabulac l'ouvre. <strong>y répondre…</strong> sous ses décisions ouvre les questions, auxquelles on répond comme à toute question ; une question sautée garde le seuil fermé. sous son fondement, chaque citation ouvre la section dans le lecteur de documents, depuis la <strong>bibliothèque des langages</strong> : quand le texte n'est pas sur cette machine, elle dit <em>en cours de récupération</em> pendant qu'il arrive de cosmoes.org, et <em>pas à bord</em> quand il ne peut pas, un avertissement, jamais une réussite. un cshort, dans tout langage, se lit : <strong>lire</strong> et <strong>son plan de fichiers</strong> l'ouvrent, et rien ici ne le construit ni ne l'exécute.

### ideas
- lisez d'abord les seuils : une vérification qui ne tient pas dit quel élément et pourquoi.
- ouvrez une citation avant de décider d'un appui : les mots du langage lui-même y sont.
- un cshort sans preuve n'est pas encore jugé : c'est le juge extérieur qui l'exécute, jamais enough.

## dialectic-card
name: les questions
path: notes.md.fabulan.cosm → notes.md.fabulan.answers-2026-11-05-1200.cosm

### what
ce qu’un volume demande à une personne : ce que sa source ne pouvait pas dire, chaque fois une <strong>question</strong> sur un endroit précis, d’un seul genre (des mots, un choix, oui ou non, un nombre, une date, un élément, les lignes qui le montrent), posée à quelqu’un : l’auteur, un connaisseur de l’œuvre, les gens qui l’ont fait, quiconque sait. la carte en montre une ou deux à la fois, vérifie une réponse pendant que vous tapez, et garde ce que vous dites dans une <strong>session</strong> que vous envoyez en entier. la session d’un jumeau est écrite à côté de lui, dans un fichier de réponses ; le volume lui-même ne change que lorsque les réponses sont <strong>intégrées</strong>.

### how
<strong>questions</strong> dans la barre d’outils de la visionneuse cosm l’ouvre, avec le nombre de questions ouvertes ; la carte fabula et la notification d’une décompilation ou d’une construction qui a apporté des questions l’ouvrent aussi. répondez, ou dites <strong>je ne sais pas</strong> (c’est aussi une réponse : l’endroit reste ouvert, dans vos mots), <strong>je préfère ne pas le dire</strong> (gardé comme un fait) ou <strong>passer pour l’instant</strong>. <strong>garder celles-ci, et les suivantes</strong> avance ; <strong>envoyer la session</strong> les consigne toutes et dit, question par question, ce qui a été consigné, passé ou refusé, une réponse refusée revenant avec ce que vous aviez tapé. <strong>intégrer les réponses</strong> les verse dans le volume, avec le modèle d’ici sauf si vous choisissez le cloud pour cette seule tâche ; ce qui attend qu’un modèle relise son élément est listé, et une question qu’une vérification a soulevée contre une réponse passe en premier. <strong>redemander</strong> rouvre une question intégrée ou déclinée ; un volume qui n’en a pas peut <strong>poser les questions</strong>, selon les règles.

### ideas
- « je ne sais pas, mais la responsable du support le saurait » est une bonne réponse : le champ reste ouvert avec ces mots, pour que la personne suivante soit interrogée.
- répondez à deux, envoyez, intégrez : une courte session reste une session.
- la section 13.7 du centre d’aide dit tout : les parties d’une question, les sessions, l’intégration et les questions redemandées.

## holograph
name: les questions d’un holograph
path: self/ → self/D/questions.cosm

### what
un <strong>holograph</strong> (Ascribe) décrit une personne sans nom, et se remplit en vous interrogeant sur vous-même. ses questions sont pour le <strong>titulaire seul</strong> ; ce que vous dites est consigné dans son propre module D, dans vos mots, et n’en sort jamais. une réponse qui ressemble à des données personnelles (une adresse e-mail, un numéro de téléphone, une date de naissance, une adresse postale, le nom d’une personne) est refusée, avec des mots qui disent pourquoi, et rien n’en est écrit. une lecture de votre propre texte propose des <em>candidats</em>, chacun demandé <strong>oui</strong>, <strong>en partie</strong> ou <strong>non</strong>. aucune ligne de modèle n’est proposée : rien d’un holograph ne part vers un modèle du cloud.

### how
ouvrez-la avec <strong>questions</strong> dans la visionneuse cosm, sur le holograph ; la part la plus mince du soi est interrogée d’abord, et un holograph est intégré tout de suite, selon les règles. <strong>l’isograph…</strong> en fait la projection publique par un programme à vous qui prend le holograph seul : genres, mots FEED, paliers et décennies, chacun marqué stated, et aucun nom, aucun de vos mots, rien de la dialectique. la publication est consignée dans le holograph avant que l’isograph ne soit écrit à côté, un par époque.

### ideas
- décrivez les gens par ce qu’ils sont pour vous (« un pilote du port à la retraite »), ou par un pseudonyme que vous déclarez dans le catalogue.
- dites <strong>en partie</strong> à un candidat presque juste, puis dites-le à votre façon.
- la section 13.8 du centre d’aide présente les règles d’Ascribe, les candidats et l’isograph.

## allograph
name: l’allograph
path: self/ → self.allograph-<run>.json

### what
un <strong>allograph</strong> (Ascribe) est votre compte rendu public de ce que vous pouvez faire pour les autres, fait à partir de votre holograph selon les règles : chaque expérience, compétence et compréhension que vous avez rendue publique, par le mot FEED de sa forme, un palier de sa force et la décennie du quand, chacune <em>déclarée par vous</em>. rien d’autre du holograph n’y entre, et aucun nom. il est fait ici et n’est envoyé nulle part tant que vous ne l’<strong>inscrivez</strong> pas à l’Allograph Registry, que sert Comprise Connect.

### how
choisissez un programme à vous dont l’unique entrée est le holograph et qui finit par <code>give project h as allograph</code>, puis <strong>faire l’allograph</strong>. pour l’inscrire, <strong>se connecter…</strong> à Connect (un code que vous approuvez dans votre navigateur), donnez un nom d’utilisateur et, si vous voulez, un dangler, puis <strong>l’inscrire</strong>. l’inscription d’une personne peut recevoir des preuves de faceplace, accepter des attestations et répondre d’agents ; <strong>chercher quelqu’un</strong> ne demande aucun compte.

### ideas
- refaites-le quand votre holograph change : la carte dit quand celui qui est inscrit n’est plus à jour.
- des preuves actives sur deux faceplaces font de votre inscription un Allograph+.
- <strong>par nom ou étiquette</strong> trouve une inscription par son nom d’utilisateur, ou la seule inscription qu’une #étiquette désigne ; <strong>l’ouvrir</strong> montre sa fiche.
- connecté, <strong>toutes les preuves de votre inscription</strong> les liste une à une, actives, absentes ou expirées, avec leur adresse et le jour du contrôle ; <strong>retirer…</strong> demande avant d’en abandonner une.
- la section 13.9 du centre d’aide présente l’allograph et le registre.

## atem-card
name: carte atem
path: (the atem of a text or a passage)

### what
un <strong>atem</strong> est la réduction la plus serrée, juste, complète et en langage simple d'un texte ou d'un passage. la carte met <em>la ligne</em> en grand — une phrase de quinze à vingt-cinq mots qui dit ce que dit le tout — puis trois parties brèves : <strong>point focal</strong>, ce qui se passe et ce vers quoi l'auteur vous oriente ; <strong>poussée</strong>, ce que l'auteur veut que vous reteniez ; <strong>traction</strong>, ce que vous devriez vraiment en retenir, hypothèses cachées et dépendances nommées. là où poussée et traction divergent se trouve souvent ce que la carte a de plus utile. laissez le pointeur sur une étiquette pour voir sa définition. quand le modèle dit comment les affirmations sont connues, une bande montre les six postures avec leurs nombres.

### how
demandez-en un avec <strong>atem</strong> dans la puce canon ou un menu de fichier (le texte entier — son atem est gardé dans la fabula du texte), ou sélectionnez un passage et faites un clic droit : <strong>atem de la sélection</strong> est là dans le lecteur, l'éditeur, un article wikisink, le centre d'aide, la spécification et une page de texte de composure. pendant la lecture, la carte le dit et propose d'annuler. <strong>copier</strong> copie la ligne (⇧-clic copie les quatre parties), <strong>épingler au jumeau</strong> garde l'atem d'un passage dans le jumeau du texte avec sa place, et <strong>ouvrir le jumeau</strong> montre le jumeau où est allé l'atem du texte entier. sans modèle, la carte montre un échafaudage : la ligne et le point focal viennent des premières phrases du texte, poussée et traction restent des questions ouvertes.

### ideas
- lisez l'atem d'un brouillon avant de l'envoyer. si la ligne n'est pas ce que vous vouliez dire, le brouillon non plus.
- épinglez les atems des passages clés d'un long texte et vous aurez une colonne vertébrale pour réviser.
- comparez poussée et traction dans l'argument de quelqu'un d'autre : l'écart entre les deux est l'endroit où objecter.

## footnotes
name: notes de bas de page
path: (inside your markdown files)

### what
de vraies notes de bas de page pour les textes en cours. écrivez <code>[^1]</code> dans la prose et mettez <code>[^1]: la note elle-même</code> en bas du fichier — en vue de lecture, chaque note apparaît comme une petite carte dans la marge, alignée avec son marqueur. les cartes se modifient sur place : retournez-en une pour l'éditer, enregistrez ou annulez, terminé. le fichier sur le disque reste du markdown simple et portable.

### how
dans l'éditeur, tapez <code>[^]</code> et ça devient automatiquement le numéro de note suivant, ou utilisez le bouton insérer-une-note de la barre d'outils à l'emplacement du curseur. insérez une nouvelle note entre deux existantes et tout ce qui suit se renumérote tout seul, définitions comprises. les notes nommées comme <code>[^aside]</code> sont laissées exactement telles que vous les avez écrites. un marqueur sans définition affiche encore une carte vide — tapez dedans et l'enregistrement écrit la définition pour vous.

### ideas
- rédigez avec des marqueurs <code>[^]</code> rapides et remplissez les corps plus tard depuis les cartes en marge.
- la numérotation des notes reste propre quel que soit l'ordre dans lequel vous écrivez — la pagination s'appuie là-dessus, si bien qu'un texte à la « prose achevée » n'a besoin d'aucune passe de nettoyage.

## paginate
name: paginer
path: (next to the markdown it came from)

### what
transforme un texte achevé en un pdf proprement composé — de vraies pages, des chapitres qui repartent à neuf, des notes de bas de page réconciliées où vous les voulez (sur la page, à la fin de chaque chapitre, ou rassemblées dans une section de notes finale). le markdown reste l'original modifiable ; le pdf est un instantané daté à côté, par ex. <code>book-2026-08-23.pdf</code>.

### how
ouvrez un fichier markdown en vue de lecture et appuyez sur le bouton paginer dans la barre d'outils. choisissez une taille de page (letter, a4, format poche… ou personnalisée), portrait ou paysage, une des polices fournies, une marge, et en option des numéros de page et des en-têtes courants (votre texte, ou le nom du chapitre). 2 par page met deux pages par feuille ; livret les entrelace pour qu'une impression recto verso se plie en un livre agrafable. « apporter le pdf dans enough » ajoute une vue page par page avec un défilement aux flèches et le plein écran. chaque pdf exporté transporte secrètement son propre markdown source, si bien qu'en réimporter un dans un projet restaure le texte — notes de bas de page comprises — à l'identique.

### ideas
- relisez un brouillon au format poche avec des notes en fin de chapitre avant de décider de la forme finale.
- imprimez un livret pour un texte court : mise en page livret, demi-letter, agrafez le résultat.
- envoyez le pdf à quelqu'un ; s'il revient un jour sans l'original, le réimporter récupère le markdown parfaitement.

## composure
name: composure
path: rness/io/composure/

### what
le canevas qui est toujours là, derrière tout le reste — la couche de base de la fenêtre, pas un mode qu'on ouvre et qu'on quitte. une <strong>composure</strong> est un fichier <code>.comp</code> : des boîtes de texte (les <em>modules</em>) et de l'encre à main levée sur un plan de travail sans bord que vous faites glisser et que vous zoomez. elle s'ouvre dans n'importe quel navigateur comme une page ordinaire, sans aucun enough installé, parce que le fichier lui-même est du html tout simple.

### how
la barre d'outils court en haut : le titre (pour le renommer, tapez dedans puis cliquez ailleurs), le sélecteur lecture/édition, les outils, annuler/rétablir, le groupe de zoom, la recherche, le panneau des commentaires et le menu des composures. faites glisser à deux doigts, avec la barre d'espace enfoncée ou avec le bouton du milieu ; zoomez par pincement, ⌘-molette, ⌘+ / ⌘− / ⌘0, ou « ajuster ». il n'y a pas de bouton enregistrer — tout s'écrit au fil de l'eau, et une composure que vous ouvrez sans jamais y toucher n'écrit aucun fichier. dézoomez assez loin et chaque module se replie sur sa <em>face</em> : son titre, aussi grand que la boîte le permet, le corps en faux-texte — soixante cartes se lisent alors comme soixante titres.

### ideas
- gardez un plan par projet : la carte que vous regardez avant de vous mettre à écrire.
- un module <code>.comp</code> qui pointe vers un autre <code>.comp</code> transforme un plan en descente par paliers : un clic échange le canevas sous vos pieds.
- sélectionnez un passage dans un module et il part avec votre prochain message à votre readvisor, encadré et étiqueté.

## composure-modules
name: modules
path: (inside a .comp file)

### what
les boîtes posées sur une composure. un module <strong>texte</strong>, c'est de l'écriture — titres, listes, listes à cocher, citations, liens, surlignages — avec autant de pages que vous voulez à l'intérieur. les cinq autres pointent vers quelque chose : un <strong>fichier</strong> de ce projet, un article <strong>wikisink</strong>, un <strong>lien vers le web</strong>, une <strong>page web</strong> en cache, ou une <strong>image</strong>. un module qui pointe affiche un aperçu en direct pendant que vous lisez, et un clic ouvre la vraie chose.

### how
le bouton d'ajout de module ouvre une courte liste des six types. quand un module est sélectionné en mode édition, l'inspecteur apparaît à côté : pastille de fond, taille du texte, pages, premier plan/arrière-plan, le champ propre au type (un sélecteur de fichier, une recherche d'article, une adresse), et un bouton de commentaire. glissez pour déplacer, glissez une poignée pour redimensionner, les flèches pour décaler finement (maj pour un pas plus grand), suppr pour retirer — avec un avertissement d'abord s'il y a du texte dedans, et ⌘Z pour revenir en arrière. un texte qui déborde de sa boîte vous propose une nouvelle page plutôt que de grandir en silence.

### ideas
- donnez un titre à un module et il garde son nom quand vous dézoomez au-delà de la taille de lecture.
- les pastilles <code>encre</code> et <code>transparent</code> servent à la structure — une carte sombre pour une ligne de titre, une transparente pour une étiquette qui n'est pas une carte du tout.
- pointez un module vers un fichier que vous rouvrez sans arrêt ; le plan devient un bureau avec les bons papiers déjà posés dessus.

## composure-tools
name: outils
path: (the composure toolbar)

### what
quatre outils, et ils n'existent que pendant l'édition : le <strong>pointeur</strong> (V) sélectionne, déplace, redimensionne et trace un rectangle de sélection ; le <strong>texte</strong> (T) place le curseur dans un module ; le <strong>crayon</strong> (P) dessine ; la <strong>gomme</strong> (E) efface. l'encre, ce sont des polylignes à main levée posées sur le plan de travail, sous les modules : une note peut donc traverser trois cartes et une flèche en relier deux.

### how
avec le crayon, dessinez, tout simplement — le trait est lissé et simplifié quand vous relâchez. maintenez <strong>maj</strong> pendant que vous glissez et vous obtenez un segment droit terminé par une pointe de flèche. la gomme est un cercle qui garde la même taille à l'écran quel que soit le zoom ; la faire passer sur un trait retire la partie sous le cercle et laisse les deux bouts comme deux traits séparés, et ⌘Z remet le trait d'un seul tenant. attrapez un trait avec le pointeur en cliquant juste à côté — l'inspecteur propose alors les cinq couleurs d'encre, et suppr le retire. les traits s'amincissent plus lentement que le dessin ne rétrécit : un croquis vu de loin se lit encore comme un croquis.

### ideas
- entourez les trois cartes qui vont ensemble avant de décider comment s'appelle le groupe.
- tracez des flèches en maj+glisser entre les modules pour montrer ce qui suit quoi, puis déplacez les modules ; la flèche reste là où vous l'avez tracée, ce qui est en général la réponse honnête.
- dessinez en rouge sur un plan que vous relisez, et effacez les marques une fois que vous vous en êtes occupé.

## journal
name: journal
path: rness/io/composure/

### what
un form de composure pour tenir un registre daté. un module, une entrée par page. ouvrir un journal vous pose sur la page d'<em>aujourd'hui</em>, curseur déjà dedans — et cette page n'existe qu'en mémoire jusqu'à ce que vous tapiez quelque chose, donc ouvrir le journal puis se raviser ne laisse rien derrière.

### how
écrivez. l'entrée s'enregistre au fil de l'eau, et si vous partez sans la classer, le journal rouvre sur ce même brouillon inachevé. quand l'entrée est finie, appuyez sur <strong>classer cette entrée</strong> : la page est estampillée de la date et devient définitivement en lecture seule — enough refusera de la modifier ensuite, et le curseur n'y entrera plus. classer vous fait passer à une page neuve pour la fois suivante. refeuilleter les entrées classées ne risque rien : tourner une page où vous n'avez pas écrit n'enregistre rien du tout. vous pouvez toujours commenter un texte classé, et c'est bien tout l'intérêt de le classer.

### ideas
- classez à la fin d'une séance de travail plutôt qu'à la fin d'une journée ; la date est un fait, pas une échéance.
- commentez une vieille entrée classée quand elle s'avère avoir été fausse — le registre reste, et la seconde pensée s'assied à côté.
- demandez à votre readvisor de lire le journal quand vous voulez un résumé de là où un long travail est réellement passé.

## scaffold
name: scaffold
path: rness/io/composure/

### what
un form de composure où vous écrivez vous-même chaque mot. un <strong>scaffold</strong> est une page, une présentation ou un document disposé en cadres, chacun une page ou une diapositive, qui contiennent des <em>plecholders</em> : des boîtes qui montrent un plec entre crochets (ce que cette partie doit faire passer) et une longueur visée, avec un champ libre pour votre texte. le readvisor construit le scaffold à partir d'un plectrum et change un plec, une cible ou la mise en page quand vous le lui demandez. il n'écrit jamais dans le champ d'un plecholder.

### how
ces boutons n'apparaissent que lorsqu'un scaffold est ouvert. l'<strong>œil</strong> le lit comme la chose finie, sans les crochets. le <strong>cadenas</strong> verrouille le scaffold entier : ensuite plus rien n'y change, et le déverrouiller crée la version suivante dans un nouveau fichier et laisse celle-ci telle quelle. une fois verrouillé, <strong>vérifier</strong> lit l'orthographe, la grammaire et les affirmations. chaque constat se pose sur sa boîte avec une correction proposée que vous acceptez ou refusez, et une affirmation invérifiable est marquée comme telle, jamais comme validée. le dernier bouton dit ce que devient le scaffold (une page, une présentation ou un document) et l'exporte dans les formats de cette chose. le compte à côté dit combien de boîtes sont écrites. sélectionnez une boîte et l'inspecteur donne son nom, son plec, sa cible, ce qui y va et ce qu'elle est dans la chose finie. une boîte ne se déplace et ne se redimensionne qu'à l'intérieur de son cadre. chaque changement, ce que devient le scaffold compris, s'annule avec ⌘Z.

### ideas
- marquez une boîte comme écrite quand vous en avez fini ; le compte vous dit ce qui reste.
- interrogez le readvisor sur une seule boîte depuis son menu contextuel : il répond dans le chat et laisse vos mots tranquilles.
- exportez une présentation en PPTX pour l'habiller ailleurs, et en PDF pour la copie finie.

## readvisor-panel
name: panneau readvisor
path: (the right-hand panel)

### what
la conversation, dans une colonne à elle, à côté de ce sur quoi vous travaillez. votre <strong>readvisor en chef</strong> est nommé en haut, avec les autres readvisors que vous avez activés listés à côté de lui — en conversation ordinaire, ils répondent d'une seule voix, nourrie de toutes ces perspectives.

### how
⌘/ l'ouvre et le ferme ; ⇧⌘/ lui donne toute la fenêtre et ⌘/ le ramène. il se tient à côté du canevas ou à côté de n'importe quel mode ouvert : vous n'avez donc jamais à fermer ce que vous lisez pour poser une question dessus. sélectionnez du texte — dans un document, dans un article wikisink, dans un module de composure — et une pastille apparaît au-dessus de la zone de message, montrant exactement ce qui va être joint ; × la retire. quand un tour se termine alors que le panneau est fermé, un point apparaît sur son bouton dans la barre du haut.

### ideas
- laissez-le ancré pendant que vous écrivez et posez vos questions en passant ; c'est un collègue au bureau d'à côté, pas une fenêtre qu'on ouvre.
- joignez une sélection plutôt que de la décrire — les mots exacts traversent, encadrés, avec leur provenance.
- donnez-lui toute la fenêtre quand vous voulez lire une longue réponse correctement, puis remettez-le en colonne pour agir dessus.

## council
name: conseil
path: (a composure whose form is council)

### what
plusieurs readvisors et vous, en train de réfléchir à une seule chose chacun son tour, par écrit, sur le canevas. un conseil est une composure ordinaire, avec le brief en haut et une carte par intervention en dessous, teintée selon qui parle et coiffée d'un nom et d'un numéro de tour. les interventions appartiennent au moteur : vous pouvez les déplacer, les restyler, dessiner par-dessus et les commenter, mais pas les réécrire.

### how
remplissez le brief — entrée, paramètres, contraintes, sortie souhaitée — cochez qui est dans la salle, donnez à qui vous voulez une <em>charge</em> d'une ligne s'il est là pour quelque chose de précis (« garde la continuité », « défend le lecteur »), fixez les tours max, et appuyez sur convoquer. ensuite, pilotez : <em>tour suivant</em> prend une intervention, <em>faire un tour</em> fait le tour complet de la table, <em>aller jusqu'au bout</em> va jusqu'au plafond de tours, <em>mettre en pause</em> l'arrête, <em>conclure</em> demande la décision au chef. la zone de saisie en bas est à vous : ce que vous dites prend le créneau suivant sans coûter son tour à personne, et <code>/pal</code> tapé là envoie une seule question distillée au modèle cloud et en rapporte la réponse sous forme d'intervention. conclure écrit ce que le conseil a décidé dans la forme que vous avez choisie — une carte surlignée, un fichier markdown au chemin de votre choix, ou toute une nouvelle composure de cartes à côté de celle-ci — et exporte la transcription vers <code>rness/knowledge/councils/</code>. un conseil conclu peut être <em>reconvoqué</em> : un nouveau conseil avec la même assemblée, les mêmes charges et ce que celui-ci a décidé comme point de départ.

### ideas
- confiez la thèse inverse à un readvisor et voyez si elle survit au contact des autres.
- une charge est le moyen le moins cher d'empêcher trois readvisors de dire la même chose de trois façons.
- réglez la sortie sur un document quand la décision doit quitter le canevas sous forme de fichier citable, ou sur une composure quand ce que vous voulez est la forme de la décision plutôt que ses paragraphes.
- dites quelque chose vous-même dès qu'un conseil se met à tourner en rond ; une interjection coûte moins cher qu'un tour de plus.
- reconvoquez plutôt que de tout recommencer quand la réponse était juste mais pas finie.

## chief-readvisor
name: readvisor en chef
path: (the name on every reply)

### what
le seul readvisor à qui vous parlez en permanence. il a un nom — Ed d'origine — et ce nom signe chaque réponse de la conversation, coiffe le panneau readvisor, et parle en premier dans un conseil. le nom est global : un seul par machine, rangé à côté de votre thème et de votre langue d'interface plutôt qu'à l'intérieur d'un projet.

### how
appuyez sur le bouton de renommage à côté du × dans cet en-tête, tapez un nouveau nom et enregistrez. de 1 à 24 caractères : lettres et chiffres, plus l'espace, le trait d'union, l'apostrophe et le point, dans l'écriture que vous voulez. toutes les surfaces qui affichent le nom se mettent à jour immédiatement, sans rechargement. un conseil qui a déjà parlé garde le nom dont ses interventions ont été signées — les interventions sont attribuées par nom, et un renommage en cours de route se lirait comme deux personnes différentes.

### ideas
- choisissez quelque chose que vous diriez à voix haute ; vous allez le lire toute la journée.
- renommez avant de convoquer un conseil, pas pendant.

## pal
name: pal
path: (the OPRO-API model slot)

### what
une seule question, envoyée dehors, à découvert. un <strong>pal</strong>, c'est le modèle cloud que vous avez déjà configuré dans l'emplacement OPRO-API, joint une fois, à la main, depuis un tour par ailleurs entièrement local. il n'y a pas de réglage pal, pas de compte pal et pas de second interrupteur : si l'emplacement cloud marche, un pal marche, et s'il ne marche pas, l'explication habituelle du broker est toute l'histoire. taper <code>/pal</code> est le consentement — il n'y a pas d'étape de confirmation, parce qu'une étape de confirmation qui apparaît à chaque fois est un bouton que les gens apprennent à cliquer. ce qui la remplace, c'est que l'invite qui quitte cette machine vous est montrée mot pour mot, avant la réponse, à chaque fois, en direct et après un rechargement.

### how
commencez un message par <code>/pal</code> et le reste est la demande : <code>/pal quel est l'état de l'art de la reconnaissance vocale sur l'appareil ?</code>. tapez <code>/</code> comme premier caractère et une ligne d'indice apparaît au-dessus de la zone de saisie, nommant le modèle qui serait joint ; tab ou un clic la complète, et quand l'emplacement cloud est fermé, la ligne se grise et dit pourquoi. votre readvisor y réfléchit alors ici d'abord — ses propres connaissances, les fichiers de ce projet, les outils wiki — détermine ce qu'il ne peut vraiment pas trancher en local, envoie <strong>une seule</strong> invite affinée, et vous répond de sa propre voix en disant quelles parties viennent du pal. un appel par message <code>/pal</code>. la même commande marche dans la zone de saisie d'un conseil, où le chef distille le brief et toute la transcription en une invite ; la réponse atterrit comme une intervention grise dont la première ligne replie ce qui a été envoyé.

### ideas
- mettez <code>:online</code> à la fin de l'id du modèle dans les réglages OpenRouter — <code>anthropic/claude-sonnet-4.5:online</code> — et votre pal répond avec le web sous les yeux. ça facture un supplément par recherche, et c'est le remède pour un modèle figé à sa date de coupure d'entraînement.
- gardez-le pour ce qu'un modèle local ne peut pas avoir : l'actualité de cette semaine, une bibliothèque sortie le mois dernier, un deuxième avis sur un jugement que vous avez déjà rendu.
- lisez la bulle sortante avant de lire la réponse. c'est le seul endroit qui montre exactement ce qui est parti, et il est là exprès.

## agentmode
name: sans agent
path: ~/enough/config/ui.json → agent_free

### what
un seul interrupteur pour toute la machine. <strong>agent libre</strong>, c'est enough tel qu'il a toujours marché : un modèle tourne, votre readvisor lit à côté de vous, les conseils siègent, compétences et paradigmes façonnent les réponses. <strong>sans agent</strong>, plus d'IA du tout — aucun modèle ne démarre, et tout ce qui en a besoin s'efface : le panneau readvisor et son bouton, la puce de sélection, « demander à votre readvisor », la brève présentation, les paradigmes, readvisors et compétences de la barre latérale, les conseils et <code>/pal</code>. ce qui reste, c'est à vous de le travailler à la main : composure, le dictionnaire, wikisink, canon, la conversion, la pagination, girraph et merirmaid, la visionneuse cosm, et la visionneuse de documents, avec cette aide dedans.

### how
faites-le glisser dans la fenêtre ui, à côté de la langue, ou dans la fenêtre des modèles, où c'est le même interrupteur. l'étiquette passe d'une expression à l'autre quand il bouge : <em>agent libre</em> quand il est désactivé, <em>sans agent</em> quand il est activé, et le badge de la barre du haut affiche <em>sans agent</em> aussi longtemps qu'il l'est. l'activer arrête le modèle aussitôt ; le désactiver le relance de la manière habituelle, et la fenêtre des modèles montre son chargement. tant qu'il est activé, vous pouvez encore installer et supprimer des modèles, mais pas passer à l'un d'eux. la barre d'ingestion de canon vous fait confirmer la source, la profondeur et les limites, puis va chercher d'elle-même, et décompiler, atem et compiler marchent toujours — par règles, étiquetés sans agent. le choix est gardé dans <code>~/enough/config/ui.json</code>, et chaque projet s'ouvre comme vous l'avez laissé.

### ideas
- activez-le quand la machine a besoin de sa mémoire pour autre chose : un projet s'ouvre en quelques secondes, sans modèle de 5 à 17 Go à charger.
- écrivez un premier jet sans agent, puis repassez sur agent libre et demandez à votre readvisor ce qu'il en pense.
- en avion, ou partout où vous préférez que rien ne tourne en arrière-plan, sans agent est le réglage honnête.

## thym
name: lancer avec…
path: *.thym → a plan, a run, a trace

### what
<strong>thym</strong> est la petite langue dans laquelle s'écrivent les programmes d'enough. un <strong>programme</strong> est un fichier <code>.thym</code> qui dit, étape par étape, quoi faire d'un texte — le démonter en sa fabula, mesurer comment il est écrit, l'emballer — et pourquoi. chaque étape nomme un mouvement ; une étape qui interroge le modèle porte un losange plein, et sa réponse est vérifiée au regard du contrat du mouvement avant que rien ne soit gardé. un programme est aussi un document : ouvrez un fichier <code>.thym</code> et vous le lisez aux trois densités — son pourquoi et ses étapes en une ligne chacun (atem), tel qu'il a été écrit (short), ou en cartes, avec les contrats de chaque étape suspendus dessous (fabula).

### how
<strong>lancer avec…</strong> se trouve dans les menus option-clic et maj-clic d'un texte, sur la carte d'un fichier canon et sur celle d'un programme. choisissez un programme — ceux de ce projet d'abord, puis ceux de canon, puis ceux livrés avec enough ; un programme qui ne compile pas est grisé, avec la raison — et son <strong>plan</strong> s'affiche avant que rien ne tourne : combien de nœuds, combien interrogent un modèle, et s'il tient sur cette machine. <strong>lancer</strong> le démarre ; la carte le suit nœud par nœud et vous pouvez annuler. quand il aboutit, sa <strong>trace</strong> s'ouvre dans la visionneuse cosm, une carte par nœud avec chaque vérification et son verdict, et ce qu'il a fait se trouve à côté du texte dans l'arborescence (<code>notes.package.cosm</code> et <code>notes.thym/</code> pour un paquet). sans agent, seuls les programmes dont aucune étape n'interroge de modèle sont proposés, et une ligne dit combien ont été écartés.

### ideas
- lisez le plan d'un programme avant de le lancer sur un long texte : la ligne de coût dit combien de fois le modèle sera interrogé.
- un programme qui ne demande rien tourne en un instant, sans agent ou pas : <code>words</code>, <code>count</code> et <code>cut</code> n'ont jamais besoin de modèle.
- une exécution refusée n'est pas une exécution cassée : sa trace dit quelle étape l'a arrêtée et pourquoi, et rien de ce qu'elle préparait n'a été gardé.
- la section 13.4 du centre d'aide dit tout : les programmes fournis avec enough, la trace, et les dix échelles.

## package
name: paquet
path: *.package.cosm · *.thym/

### what
un <strong>paquet</strong> est un texte qui quitte la maison avec ce qui le décrit : le texte exactement tel qu'il a été écrit, sa fabula (son jumeau), le morph de l'auteur quand il y en a un — la façon dont le texte s'écarte, sur dix échelles, de l'implication la plus simple de la même fabula — et son contexte. il existe sous deux formes côte à côte : un fichier, <code>notes.package.cosm</code>, qui voyage, et un dossier, <code>notes.thym/</code>, à ouvrir fichier par fichier. son catalogue liste chaque fichier avec son empreinte, nomme le programme et l'exécution qui l'ont fait, et ne nomme jamais l'auteur, sauf si le texte le fait.

### how
ouvrez l'une ou l'autre forme et la visionneuse cosm montre la carte du paquet : ce qu'il contient (chaque fichier est un lien, dans la forme dossier), ce qui l'a fait et quand, <strong>ouvrir le texte</strong>, et <strong>lire à travers…</strong>, qui redit le texte dans un morph de votre choix — celui du paquet, pour le lire à la manière de l'auteur, l'un des vôtres, ou le morph nul. le texte à l'intérieur n'est jamais touché. <code>publish-story</code>, l'un des programmes livrés avec enough, pose un paquet à côté de tout texte sur lequel vous le lancez. <strong>empaqueter…</strong>, sur un texte dont la fabula est à jour, en fait un selon des règles, sans rien demander au modèle, et peut aussi le sceller, avec une clé qu'on vous montre une seule fois et qui n'est gardée nulle part ; <strong>déballer…</strong>, sur n'importe quelle forme d'un paquet, vérifie d'abord chaque empreinte, réécrit le texte et son jumeau à côté, et demande la clé quand le paquet est scellé.

### ideas
- envoyez le fichier unique : tout ce qu'il faut à un lecteur pour le lire à sa manière est dedans.
- ouvrez <code>morph.cosm</code> dans la forme dossier pour voir les dix échelles de l'auteur, avec les phrases qui ont fait bouger chacune.
- les empreintes sont là pour qu'un lecteur puisse s'assurer que le texte est bien celui qui a été emballé.
- la section 12.6 du centre d'aide dit ce que contient un paquet, comment un paquet scellé garde sa clé, et ce que le déballage vérifie d'abord.

## reading
name: lecture
path: *.read-*-YYYY-MM-DD-HHMM.md

### what
une <strong>lecture</strong> est le texte de quelqu'un d'autre redit à travers un morph, une implication de sa fabula — le vôtre, celui de l'auteur, ou le morph nul — sur votre machine, dans un nouveau fichier à côté du texte. elle est étiquetée deux fois : <code>read_through:</code> en tête, et une ligne de pied de page à la fin : <em>a reading of notes.md through plain-letter, made here on … ; the text stands unchanged</em>. le bandeau sous l'en-tête du lecteur affiche cette étiquette tant que la lecture est ouverte, dans l'une ou l'autre face et à l'une ou l'autre taille, et il ne peut pas être fermé : une lecture ne se fait jamais passer pour le texte.

### how
demandez-en une avec <strong>lire à travers…</strong> sur un paquet, ou sur un texte qui a une fabula ; choisissez un morph, et la lecture s'ouvre une fois écrite, sous le nom <code>notes.read-plain-letter-2026-11-01-1042.md</code> (avec <code>-2</code>, <code>-3</code> quand il en existe déjà une de cette minute). une lecture a besoin d'un modèle — <code>read</code> n'a pas de remplaçant par règles — alors, sans agent, la carte le dit et ne lit rien. la lecture d'une lecture est refusée : une lecture lit une fabula, et une lecture est une implication d'une fabula.

### ideas
- lisez un rapport dense à travers le morph nul pour voir exactement ce qu'il affirme, une affirmation par phrase.
- lisez une lettre à travers votre propre morph pour entendre comment vous l'auriez dite, puis revenez à l'original.
- gardez les lectures : chacune nomme son morph et son jour, si bien que vous pouvez poser côte à côte les lectures d'un même texte.
- la section 12.6 du centre d'aide parle des lectures et de leur étiquette ; la section 13.4, des morphs à travers lesquels elles sont redites.

## thym-editor
name: un programme pendant que vous l’écrivez
path: *.thym in the editor

### what
ouvrez un fichier <code>.thym</code> dans l’éditeur, et une bande sous la barre d’outils dit, chaque fois que vous marquez une pause, ce que le <strong>compilateur</strong> en fait : <em>il compile</em>, ou la ligne qu’il refuse, la vérification qui l’a refusée et les mots du compilateur lui-même, qui nomment l’instruction et, quand on la connaît, la correction. elle dit aussi quelle grammaire la première ligne demande — <code>thym 0</code> ou <code>thym 1</code>, et ce qu’un programme en <code>thym 0</code> doit dire pour employer un mot de <code>thym 1</code> — et, dès qu’il compile, ce que le programme prend, ce qu’il donne et combien de ses étapes interrogent un modèle. vérifier ne fait que lire : rien ne tourne et aucun modèle n’est interrogé.

### how
<kbd>F8</kbd> met le curseur sur la ligne que nomme le compilateur, la ligne entière sélectionnée ; <kbd>shift</kbd>+<kbd>F8</kbd> revient. <strong>les mouvements…</strong> ouvre Thym sous la main, où <strong>l’insérer</strong> écrit un appel au curseur. <strong>planifier et lancer…</strong> ouvre lancer avec… sur ce programme : un plan et une exécution lisent le fichier tel qu’enregistré, enregistrez donc d’abord pour planifier ce que vous voyez. un programme livré n’est jamais modifié là où il est : copiez-le dans le projet (depuis sa page, ou depuis les programmes pour commencer) et modifiez la copie.

### ideas
- écrivez d’abord la ligne de version : <code>thym 1</code> ouvre les dossiers, les boucles qui collectent, <code>keeps</code>, <code>depth</code> et plusieurs sorties.
- laissez un refus à l’écran et lisez-le en entier : il dit quelle instruction, et le plus souvent quoi écrire à la place.
- gardez un programme petit et planifiez-le sur une vraie entrée avant de lui confier une longue exécution.
- la section 13.6 du centre d’aide présente la bande et Thym sous la main ; la section 13.5, ce qu’ouvre `thym 1`.

## thym-moves
name: Thym sous la main
path: the moves, and the programs to start from

### what
<strong>les mouvements</strong> sont toutes les étapes qu’un programme peut appeler, d’après les déclarations que lit le compilateur : chacun avec sa signature (ce qu’il prend, ses mots comme <code>as</code>, <code>with</code>, <code>to</code>, et ce qu’il donne), s’il interroge un modèle, les vérifications que tient son contrat, son échafaudage pour une exécution par règles, le format qui le déclare, et si seul <code>thym 1</code> le voit. ils sont groupés par ce format et se cherchent par n’importe lequel de leurs mots. <strong>des programmes pour commencer</strong> sont ceux livrés avec enough, chacun avec sa ligne <code>why:</code>.

### how
tapez dans la recherche pour resserrer la liste ; <kbd>↓</kbd> passe de la recherche au bouton du premier mouvement. avec un programme ouvert dans l’éditeur, <strong>l’insérer</strong> écrit un appel du mouvement au curseur et sélectionne son premier opérande pour que vous le renommiez. <strong>le lire</strong> ouvre un programme livré comme un document ; <strong>copier dans ce projet pour le modifier</strong> écrit une copie qui est à vous dans <code>programs/</code> et l’ouvre dans l’éditeur, et le fichier livré reste tel quel.

### ideas
- cherchez le nom d’une vérification pour trouver les mouvements qui la tiennent.
- passez à <code>thym 0</code> pour voir ce qu’un programme plus ancien peut appeler.
- partez du programme livré le plus proche de ce que vous voulez, et modifiez une copie.
- la section 13.6 du centre d’aide présente les mouvements et les programmes pour commencer.

## stp-mode
name: le mode Solution To Problem
path: probability-manager + girraph-merirmaid

### what
la ligne sous les readvisors et les compétences qui dit où en est Solution To Problem. le mode est activé quand le readvisor <strong>probability-manager</strong> et la compétence <strong>girraph-merirmaid</strong> sont tous deux activés ; votre readvisor reçoit alors les outils qui changent un problème, et le panneau d'une carte gagne la barre <strong>Carte · Options · Chances</strong>.

### how
activez les deux dans la barre latérale ; avec un seul, la ligne demande l'autre. le mode demande une fenêtre de contexte de 16k tokens ou plus : avec une plus petite, la ligne le dit, et un message que vous envoyez n'est pas passé au modèle.

### ideas
- mode désactivé, une carte avec un problème à côté montre quand même ses trois étapes, en lecture seule.
- la section 22.1 du centre d'aide parle des deux interrupteurs et de la fenêtre de 16k.

## stp-steps
name: Carte · Options · Chances
path: plan.girraph → plan.stp.cosm

### what
les trois étapes de Solution To Problem, avec l'<strong>Étape</strong> du problème à côté. <strong>Carte</strong> est l'arbre du girraph, avec une ligne qui dit si vous l'avez confirmé. <strong>Options</strong> met côte à côte les chemins à travers la carte ; la première est toujours <strong>Tel quel</strong>. <strong>Chances</strong> tient ce qui entre (seuils, estimations, liens, chiffres connus) à côté de ce qui sort (l'exécution, la décision, la solution).

### how
cliquez sur une étape pour y aller. d'abord <strong>Confirmer la carte</strong> : aucune option n'est écrite avant. un <code>.stp.cosm</code> ouvert depuis l'arbre ouvre sa carte à Chances.

### ideas
- mode désactivé, les étapes sont en lecture seule : tout est là pour être regardé.
- la section 22.2 du centre d'aide parle des trois étapes.

## stp-estimates
name: Estimations
path: plan.stp.cosm

### what
vos plages, une ligne pour chaque quantité incertaine : <strong>bas · milieu · haut</strong>, lus comme 1 sur 10 en dessous, la moitié, 1 sur 10 au-dessus. la marque d'une ligne est <strong>donnée</strong>, un chiffre qui est le vôtre, ou <strong>supposée</strong>, un chiffre que votre readvisor a proposé. une estimation ajustée sur des données montre le bas, le milieu et le haut que l'exécution utilise, et sur combien de valeurs elle est ajustée ; une estimation observée dit d'où viennent ses données à la place d'une marque.

### how
<strong>Donner</strong> écrit une plage, <strong>Changer</strong> en change une, et <strong>Accepter</strong> fait d'un chiffre supposé le vôtre. une plage enregistrée à la place de données les remplace, et le panneau demande d'abord.

### ideas
- une estimation peut ne valoir que sous une option : elle dit laquelle.
- la section 22.3 du centre d'aide parle des seuils, des estimations, des liens et des chiffres connus.

## stp-run
name: Exécuter
path: plan.stp.cosm

### what
<strong>Exécuter</strong> fait passer chaque option par les mêmes essais, et dit ce que c'était : les essais, la date, combien d'estimations étaient supposées. la grille met les options face aux seuils, chaque case étant la <strong>chance</strong> de passer le seuil. une option ouverte montre sa plage et, sous <strong>ce qui le fait le plus bouger</strong>, ce qui la fait le plus varier ; <strong>à demander ensuite</strong> nomme les estimations dont les réponses changeraient le plus souvent l'option en tête.

### how
appuyez sur <strong>Exécuter</strong>, ou sur <strong>Relancer</strong> quand le panneau dit que l'exécution n'est plus à jour. une option ajoutée après une exécution dit <strong>Pas encore exécutée</strong> jusqu'à ce qu'elle passe.

### ideas
- le même fichier, exécuté de nouveau, donne les mêmes chiffres.
- la section 22.4 du centre d'aide parle de l'exécution.

## stp-decision
name: Décision · Solution
path: plan.stp.cosm

### what
la décision vous appartient : le panneau ne choisit jamais. une décision consignée dit ce que vous avez choisi, face à quelles options, pourquoi, et ce qui la changerait. <strong>Arrêter</strong> fait de son option la <strong>Solution</strong> du problème.

### how
<strong>Consigner une décision</strong> ouvre son formulaire ; un nombre écrit en chiffres sous <strong>Parce que</strong> doit être l'un de ceux que l'exécution montre. <strong>Arrêter</strong> demande encore une fois, et une décision arrêtée ne l'est jamais une seconde fois.

### ideas
- écrivez ce qui la changerait : c'est ce qu'il faut surveiller.
- la section 22.5 du centre d'aide parle de la décision et de l'arrêt.

## fabulaw
name: une fabulaw
path: *.fabulaw.cosm

### what
le haut qu'une fabulaw reçoit dans la visionneuse cosm, dessiné par règle, sans modèle : les limites, l'horloge et les comptes de la continuité ; ses lacunes, les ouvertes d'abord ; ses conflits, les non réglés d'abord ; ce qui s'applique à une partie, par rang, avec sa loi résiduelle en dernier ; et les rangs dans l'ordre. <strong>afficher le livre de règles</strong> montre le livre de règles tel qu'enough le compile à partir du fichier, en lecture seule.

### how
choisissez une partie, et cochez les lieux et les moments auxquels la restreindre, pour voir chaque loi qui s'applique à elle. le livre de règles est celui de cette partie quand une est choisie, et le livre entier quand aucune ne l'est. tout ce qui est nommé mène à sa carte.

### ideas
- un livre de règles est une lecture de la loi, pas un conseil juridique, et le dit dans sa première ligne.
- la section 12.12 du centre d'aide parle de la fabulaw et de son livre de règles.
