<!-- enough help content. One `## <id>` section per (?) bubble.
     Edit freely: `name:`/`path:` head the section; `### what`,
     `### how`, `### ideas` bodies may contain inline HTML.
     Four expansion tokens, all resolved client-side so nothing here
     drifts from what's actually installed:
       {{skills-list}} {{roles-list}} {{paradigms-list}}
         → the live installed set (see /api/help/defaults)
       {{convert-formats}}
         → the convertible-file-type table, with this machine's engine
           availability (see /api/convert/formats). Never hand-list
           file extensions in help text; use the token. -->

## wikisink
name: wikisink
path: ~/enough/wikisink/

### what
deine lokale, offline Kopie eines Ausschnitts der englischen Wikipedia — ein einzelnes Kiwix-ZIM-Archiv, an Ort und Stelle gelesen, nie entpackt, sodass der Dateimanager nur die Artikel zeigt, die du ausdrücklich speicherst. der 🚰-Button öffnet einen browserartigen Reader mit Volltextsuche, Querverweisen, einem Zufallsartikel-Würfel, einer Readvisor-Chat-Pille, Kommentaren und einem einzigen <strong>Speichern-Button</strong>, dessen Flyout zwei Ziele bietet (den <code>wiki/</code>-Ordner dieses Projekts, oder den globalen <code>~/enough/canon/wiki/</code>-Band, projektübergreifend geteilt). deine Readvisors können das ganze Archiv über ihre Wiki-Tools durchsuchen und lesen.

### how
der erste Klick auf 🚰 startet den Einrichtungsassistenten: eine Größe wählen (top-1M-Artikel ohne Bilder ≈ 16 GB ist die Vorgabe; komplettes Englisch ≈ 49 GB; auch kleinere Optionen), einen Speicherordner wählen (externe Laufwerke funktionieren), bestätigen, und den fortsetzbaren Download laufen lassen — jederzeit pausieren, beenden, fortsetzen. du kannst <em>mehrere Installationen</em> an verschiedenen Orten behalten (etwa das volle Archiv auf einem externen Laufwerk plus ein kleines auf der internen Platte) und in der ⚙-Installationsliste zwischen ihnen wechseln; ist ein Laufwerk getrennt, zeigt seine Installation einfach als nicht erreichbar, bis das Laufwerk zurückkommt. einmal installiert, bitte deinen Chef-Readvisor um einen <strong>wikisink</strong>-Lauf, um deine gespeicherten/kommentierten („beobachteten“) Artikel aus der echten Wikipedia zu aktualisieren und einen Bericht zu bekommen: Änderungen an beobachteten Artikeln, Bearbeitungsspitzen, Aufrufe-Gewinner &amp; -Verlierer und verdächtige Löschungen. der 🛡-Button an jedem Artikel ist der <em>Löschungs-Override</em>: deine lokale Kopie für immer behalten, von Updates ausgeschlossen. ⚙ öffnet den Installationsmanager, einschließlich Ersatz des Basisarchivs, wenn ein neuerer Snapshot erscheint. danach musst du nicht suchen: existiert ein neuerer Build deiner Variante, erscheint eine kleine Pille in der Reader-Werkzeugleiste (<code>neuerer Snapshot: Datum · Größe</code>) — klicken, Größe bestätigen, und dasselbe In-Place-Upgrade läuft, lädt erst herunter und tauscht erst ein, wenn es fertig ist. die Prüfung geschieht höchstens einmal am Tag, blockiert den Reader nie und bleibt still, wenn du offline bist.

### ideas
- speichere die Artikel, auf die sich ein Projekt stützt, in seinem <code>wiki/</code>-Ordner — Kopien in voller Wiedergabetreue, die wieder im Reader öffnen, jede mit eingebautem CC-BY-SA-Zuordnungsmanifest.
- kommentiere Behauptungen, an denen du zweifelst, und lass später einen wikisink-Lauf laufen — Kommentare überstehen Artikel-Updates (neu angeheftet oder verwaist, nie verloren), und kommentierte Artikel werden automatisch beobachtet.
- wenn ein wikisink-Bericht eine verdächtige Löschung meldet (gelöscht wegen „Relevanz“ statt Qualität — der klassische Fall), öffne den Artikel und drück 🛡, bevor das nächste Mal das Basisarchiv getauscht wird.

## project-wiki
name: wiki/
path: wiki/

### what
Wikipedia-Artikel, die aus dem wikisink-Browser in dieses Projekt gespeichert wurden (Speichern-Button → „dieses Projekt“). jeder gespeicherte Artikel ist ein Ordner: <code>article.html</code> (der Artikel genau so, wie ihn das Archiv hatte — anklicken, um ihn im wikisink-Viewer zu lesen, volle Wiedergabetreue, Infoboxen inklusive) plus <code>_manifest.md</code> (Quell-URL, CC-BY-SA-Lizenz, Abrufdatum, Herkunft).

### how
wird automatisch beim ersten projektweiten Speichern angelegt — keine Einrichtung nötig. wikisink-Update-Läufe behandeln alles hier als <em>beobachtet</em>: aus der echten Wikipedia aktualisiert und im Bericht erwähnt. erneutes Speichern eines Artikels überschreibt den Ordner mit der frischesten Kopie; zum Entfernen kurz mit der Maus über seinen Ordner im Baum bleiben und auf das erscheinende 🗑 klicken. gespeicherte Kopien sind nicht zum Von-Hand-Bearbeiten gedacht — sie würden aus dem Takt mit dem Archiv geraten. (die andere Wahl des Speichern-Buttons speichert stattdessen in den globalen <code>~/enough/canon/wiki/</code>-Band, geteilt über alle Projekte.)

### ideas
- gespeicherte Artikel öffnen im Reader auch dann, wenn das Laufwerk des Archivs abgesteckt ist — sie sind deine Offline-Offline-Kopien.
- deine Readvisors lesen Artikel über ihre Wiki-Tools (saubere Textextraktion), sodass sie sich sowohl auf gespeicherte als auch auf archivierte Artikel stützen können.
- Wikipedia-Text steht unter CC BY-SA: landet ein Teil eines Artikels in etwas, das du veröffentlichst, hat das Manifest alles, was du für die Zuordnung brauchst.

## wiki-comments
name: Kommentare
path: ~/enough/wikisink/comments/

### what
Kommentare im Stil von Google Docs auf Wikipedia-Artikeln — Text markieren und 💬 drücken, oder das 💬 in der Werkzeugleiste nutzen, um einen Kommentar an einem Absatz anzuheften. Threads unterstützen Antworten und Auflösen/Wiedereröffnen. Kommentare hängen am <em>Artikel</em>, nicht an einer gespeicherten Datei, sie folgen dem Artikel also, ob er gespeichert, nur durchgeblättert, aktualisiert oder sogar aus der echten Wikipedia gelöscht wird.

### how
Text im wikisink-Reader auswählen → 💬 kommentieren. die Verankerung degradiert sanft, wenn sich Artikel ändern: zuerst exakte Textübereinstimmung; wurde der zitierte Text wegbearbeitet, heftet sich der Kommentar neu an seinen Absatz („neu angeheftet“); ist auch der Absatz weg, überlebt er als „verwaist“ im Panel. nichts wird je automatisch gelöscht. das Kommentieren eines Artikels nimmt ihn in die beobachtete Menge für wikisink-Updates auf.

### ideas
- kommentiere Statistiken oder Behauptungen, die sich wahrscheinlich ändern — nach einem wikisink-Lauf sind neu angeheftete Kommentare ein Signal, dass genau diese Stelle bearbeitet wurde.
- frag deinen Chef-Readvisor über 🤖 im Auswahl-Popup nach einer markierten Passage — die Passage wird automatisch in den Chat zitiert.

## paradigm-active
name: Paradigma
path: rness/active-paradigm

### what
die Denkgerüste, in denen deine Readvisors gerade arbeiten. ein Paradigma ist immer aktiv, und bis zu drei können zusammen aktiv sein; auf ● klicken, um eines ein- oder auszuschalten. ein Paradigma allein wird bei jedem Zug vollständig in den System-Prompt geladen; zwei oder drei zusammen bringen einen Text mit, der für genau diese Kombination geschrieben wurde (ein Metaparadigma), oder, wo keiner geschrieben wurde, einen Text, den enough aus dem Anfang jedes Paradigmas zusammensetzt, und die Liste sagt das dazu. dein Chef-Readvisor sieht auch einen kurzen Katalog der anderen verfügbaren Paradigmen, damit er einen Wechsel vorschlagen (oder selbst vornehmen) kann, wenn die Arbeit davon profitieren würde.

### how
auf ● neben einem Paradigma klicken, um es für dieses Projekt ein- oder auszuschalten. ein viertes wird abgelehnt, bis du eines ausschaltest, und das letzte aktive bleibt an, bis du ein anderes einschaltest. die Auswahl wird in <code>rness/active-paradigm</code> festgehalten, ein Name pro Zeile; eine Änderung durch deinen Chef-Readvisor geschieht ebenfalls, indem er diese Datei schreibt, und wirkt ab dem nächsten Zug. manche Paradigmen haben Facetten, Teile, die nur gelten, solange ein Skill aktiv ist: der Hinweis unter der Liste nennt die Facette, die gerade mitläuft. neue Paradigmen hinzufügen, indem du eine Markdown-Datei in <code>~/enough/defaults/paradigms/</code> ablegst (oder in das <code>rness/paradigms/</code> deines Projekts für projektlokale). ein YAML-Frontmatter-Block oben — <code>name:</code> und <code>description:</code> — sagt deinen Readvisors, wofür das Paradigma da ist.

### ideas
- Paradigmen, die in diesem Projekt verfügbar sind: {{paradigms-list}}
- schreib ein Paradigma für eine bestimmte Arbeitsweise (Recherche vs. Schreiben, Erkundung vs. Umsetzung) und wechsle im Lauf des Tages zwischen ihnen.
- eine Paradigmen-Beschreibung ist im Kern „wann sollte ich das benutzen“ — schreib sie für deinen Chef-Readvisor, denn das ist das Signal, das er liest, um einen Wechsel zu empfehlen.

## requests
name: Anfragen/
path: rness/requests/

### what
dauerhafte Behälter für Aufgaben und Teilaufgaben. jede Anfrage ist eine Markdown-Datei, die das Ziel deiner Anfrage, die bisherige Argumentation deines Chef-Readvisors und einen Continuation-Block festhält, damit die Arbeit über Kontext-Resets hinweg fortgesetzt werden kann — das ist die Einheit für lang laufende Arbeit in enough. sie helfen auch dabei, weiterzuarbeiten, wenn du an ein Kontextfenster stößt. erledigte Anfragen liegen neben den aktiven in <code>rness/requests/done/</code>.

### how
neue Anfragen erscheinen automatisch in <code>rness/requests/</code>, während du und dein Chef-Readvisor arbeitet — auf eine Datei im Projektbaum klicken, um sie im Dateipanel anzuzeigen. von dort kannst du sie <em>als erledigt markieren</em> (die Datei wandert nach <code>rness/requests/done/</code>) oder <em>anpassen</em>. um eine Anfrage von Hand zu starten, eine Markdown-Datei mit kurzem Ziel oben in <code>rness/requests/</code> ablegen.

### ideas
- behandle eine Anfrage wie ein lang laufendes Projekt — zerlege eine vage Absicht in eine und lass deinen Chef-Readvisor sie über mehrere Sitzungen hinweg ausarbeiten.
- durchstöbere <code>rness/requests/done/</code> als Journal dessen, was du wirklich abgeschlossen hast — es ist das ehrlichste Protokoll dessen, was du und dein Chef-Readvisor wirklich geliefert habt.
- bei Auto-Reset-Checkpoints des Kontextfensters schreibt dein Chef-Readvisor einen Continuation-Block in die aktive Anfrage — lies ihn vor dem Fortsetzen, wenn du umlenken willst.

## skills
name: Skills
path: rness/skills/

### what
Schalter pro Projekt für Skills — Einheiten fokussierter Fähigkeiten, verlinkt aus <code>~/enough/defaults/skills/</code>. aktive Skills fügen Vokabular, Rezepte oder Verhaltensweisen hinzu, auf die deine Readvisors im Gespräch zurückgreifen. Skills, die enough mitliefert, sind <em>vertrauenswürdig</em> und schalten sofort um; alles andere unter <code>rness/skills/</code> — heruntergeladen, geschenkt oder von deinem eigenen Chef-Readvisor für dich geschrieben — ist <em>nicht vertrauenswürdig</em>, bis es gelesen wurde, und beim ersten Einschalten prüft enough es in einem Audit, bevor auch nur ein Wort davon deine Readvisors erreicht.

### how
auf ● / ○ klicken, um einen Skill für dieses Projekt ein- oder auszuschalten. du kannst projektlokale Skills zu <code>rness/skills/</code> hinzufügen — der Status wird pro Projekt gespeichert. um neue Skills global zu installieren, einen Ordner in <code>~/enough/defaults/skills/</code> ablegen; er erscheint dann in jedem Projekt (standardmäßig aus). bearbeite einen globalen Skill an der Quelle, und die Änderung verbreitet sich überall dort, wo er verlinkt ist. ein nicht vertrauenswürdiger Skill zeigt neben seinem Namen eine kleine Markierung, die von <em>ungeprüft</em> → <em>Audit läuft…</em> → <em>geprüft</em> wandert; findet das Audit etwas, liest die Zeile <em>markiert</em>, der Skill bleibt aus, und du bekommst zwei Buttons — <em>Bericht lesen</em> (öffnet den vollständigen Bericht) und <em>trotzdem aktivieren</em> (bestätigt und vermerkt die Entscheidung als deine). Berichte landen in <code>rness/io/output/analyzer/audits/&lt;skill&gt;/</code>. bearbeitest du die Dateien eines Skills danach, wird er beim nächsten Einschalten neu gelesen.

### ideas
- Skills, die in diesem Projekt verfügbar sind: {{skills-list}}
- baue globale oder projektlokale Skills, um deinen Hausstil oder Fachkonventionen einzufangen.
- schalte alles aus für „reines Gespräch“ — manchmal hat das Modell ohne jedes Gerüst mehr Luft für emergente Geistesblitze.
- bitte deinen Chef-Readvisor, einen Skill zu <em>prüfen</em>, bevor du ihn aktivierst (der vierte Modus von analyzer) — derselbe Bericht, den das Erstnutzungs-Audit schreibt, nur nach deinem Zeitplan.

## roles
name: Readvisors
path: rness/readvisors/

### what
die anderen Leser im Raum. ein Readvisor ist ein Ordner mit AGENT.md (wer er ist) und MOTIVATION.md (was ihm wichtig ist) — eine Form, feste Überschriften, damit jeder Readvisor trotz eigener Stimme und eigener Marotten gleich funktioniert. hier eingeschaltet, gehen sie im gewöhnlichen Gespräch in der einen Stimme deines Chef-Readvisors auf; in einer Composure vom Typ Rat spricht jeder einzeln, unter seinem eigenen Namen.

### how
klicke ● / ○, um einen für dieses Projekt ein- oder auszuschalten. der Tooltip jeder Zeile nennt ihre Herkunft: <em>mitgelieferte</em> kommen mit enough (<code>defaults/readvisors/</code>) und haben keinen Entfernen-Knopf; <em>globale</em> gehören dir, liegen in <code>~/enough/readvisors/</code> und tauchen in jedem Projekt dieser Maschine auf; <em>Projekt</em>-Readvisors gehören nur zu diesem Ordner (<code>rness/readvisors/&lt;name&gt;/</code>). das × auf einer globalen oder Projekt-Zeile löscht sie, nach einer Rückfrage. der <em>readvisory</em>-Skill befragt dich und schreibt einen neuen.

### ideas
- Readvisors in diesem Projekt: {{roles-list}}
- bau dir eine „Quietscheente“, die sokratische Fragen stellt, statt zu antworten.
- nutze die Dateien deiner Wissensbasis mit dem Paradigma <em>workflow-design</em>, um einen Fachexperten zu bauen (Recht, Design, Text).
- schalte zwei ein, die sich uneinig sind, halte dann einen Rat und lass sie es auf der Leinwand ausdiskutieren.

## rness
name: rness/
path: rness/

### what
das externalisierte System des Projekts. in rness/ liegen Konfiguration, Anweisungen, Wissensdateien und Verlaufsprotokolle jedes Projekts — alles, was deine Readvisors für dieses Projekt nutzen. es sitzt oben im Projekt, sodass du es direkt mit jedem Dateimanager oder Editor bearbeiten kannst; die enough-Oberfläche zeigt seinen Inhalt auch in der Seitenleiste.

### how
manche Inhalte sind Symlinks nach <code>~/enough/defaults/</code> und aktualisieren sich zentral. um für ein Projekt abzuweichen, eine Datei öffnen und auf <em>anpassen</em> klicken — sie wird zu einer projektlokalen Kopie. neue Dateien frei über Gespräche oder den Dateimanager deines Systems hinzufügen; deine Readvisors sehen lokal hinzugefügte Dateien beim nächsten Zug.

### ideas
- lerne die Bausteine kennen, die deinen enough-Workflow antreiben, und bearbeite sie, wo immer du willst.
- behandle es als lebendige Dokumentation — was müsste ein neues Teammitglied oder ein neuer Readvisor wissen?
- entrümple veraltetes Wissen regelmäßig, damit deine Readvisors keine überholten Entscheidungen zitieren.

## agent-md
name: AGENT.md
path: rness/AGENT.md

### what
wer dein Chef-Readvisor ist und wie er hier arbeitet: seine Arbeitsanweisungen für dieses Projekt, bei jedem Zug zusammen mit MOTIVATION.md verwendet. alles hier prägt, wie er spricht, was er tut und was er vermeidet.

### how
auf die Datei klicken, um sie anzusehen; <em>anpassen</em> drücken, um eine projektlokale Kopie abzuzweigen und zu bearbeiten. oder <code>rness/AGENT.md</code> in einem beliebigen Editor öffnen — gespeicherte Änderungen wirken ab der nächsten Nachricht.

### ideas
- füge projektspezifische Leitplanken hinzu (z. B. „vor dem Abschluss einer Bearbeitung immer Rechtschreibung und Fakten doppelt prüfen“).
- liste die Namenskonventionen deines Projekts auf, damit dein Chef-Readvisor nicht raten (oder halluzinnovieren) muss.
- kodiere den Zusammenarbeitsstil, den du willst — knapp, forschend, zurückhaltend, direkt.

## motivation-md
name: MOTIVATION.md
path: rness/MOTIVATION.md

### what
das „Warum“ deines Chef-Readvisors für dieses Projekt — Werte, Prioritäten und Ziele jenseits der reinen Aufgabenliste. wird bei jedem Zug zusammen mit AGENT.md verwendet.

### how
genau wie bei AGENT.md — anklicken zur Vorschau, anpassen für eine projektlokale Kopie, oder die Datei direkt bearbeiten.

### ideas
- benenne die Abwägungen, die dir wichtig sind: Korrektheit vor Tempo, Kürze vor Gründlichkeit, und so weiter.
- beschreib in deinen eigenen Worten, welches Nutzererlebnis das Projekt anstrebt.
- beschreib, wie sich „fertig“ anfühlt — dein Chef-Readvisor kalibriert sein Fortschrittsgefühl daran.

## paradigms
name: Paradigmen/
path: rness/paradigms/

### what
die vollständige Menge der in diesem Projekt verfügbaren Denkgerüste. jedes Paradigma ist eine Markdown-Datei mit einem YAML-Frontmatter-Block (<code>name</code> + <code>description</code>) und einem Textkörper, der beschreibt, wie an die Arbeit heranzugehen ist — Heuristiken, Entscheidungskriterien, wann man fragt statt handelt. eines ist immer aktiv, und bis zu drei können zusammen aktiv sein; zwei oder drei zusammen bringen ein Metaparadigma mit, einen für diese Kombination geschriebenen Text, wenn es einen gibt (zum Ein- und Ausschalten siehe den Abschnitt <strong>Paradigma</strong> oben in der Seitenleiste).

### how
verlinkt aus <code>~/enough/defaults/paradigms/</code>. global bearbeiten, um das Verhalten in jedem Projekt zu ändern; auf einer Datei auf <em>anpassen</em> klicken, um sie nur für dieses Projekt abzuzweigen. neue Paradigmen lassen sich einfach hinzufügen, indem man eine Markdown-Datei in den defaults-Ordner legt — gib ihr ein Frontmatter <code>name:</code> und <code>description:</code>, damit dein Chef-Readvisor weiß, wann er sie empfehlen soll.

### ideas
- Paradigmen, die in diesem Projekt verfügbar sind: {{paradigms-list}}
- schreib ein Paradigma für eine bestimmte Arbeitsweise (Recherche vs. Schreiben, Erkundung vs. Umsetzung) und wechsle im Lauf des Tages zwischen ihnen.
- eine Paradigmen-Beschreibung ist im Kern „wann sollte ich das benutzen“ — schreib sie für deinen Chef-Readvisor, denn das ist das Signal, das er liest, um einen Wechsel zu empfehlen.

## policies
name: Richtlinien/
path: rness/policies/

### what
feste Regeln, an die sich deine Readvisors halten müssen — welche Tools sie nutzen, welche Dateien sie lesen oder schreiben dürfen, wie sie Anfragen formatieren, wie sie mit Druck auf das Kontextfenster umgehen, und welche Pfade auf der Positivliste stehen.

### how
verlinkt aus <code>~/enough/defaults/policies/</code>. global bearbeiten, um die Regeln für jedes Projekt zu ändern, oder pro Projekt anpassen. vor allem die Positivlisten werden am häufigsten angepasst, da sowohl lokale Pfade als auch Web-URLs ausdrücklich gelistet sein müssen.

### ideas
- zieh die Lese-/Schreib-Positivliste enger, wenn du mit Geheimnissen oder sensiblem Code arbeitest.
- füge eine Richtlinie dafür hinzu, wie mit lang laufenden Skripten oder Hintergrundprozessen umzugehen ist.
- definiere dein eigenes Checkpoint-Format, falls der Standard-Continuation-Block nicht passt.

## knowledge
name: Wissen/
path: rness/knowledge/

### what
projektspezifisches Wissen, das nicht nach <code>rness/io/</code> oder <code>~/enough/infoworld/</code> gehört: enthält immer <code>project-profile.md</code> (lebendige Notizen, die dein Chef-Readvisor zu diesem Projekt führt — deine Vorlieben und dein hier beobachteter Arbeitsstil, wiederkehrende Personen/Dateien, übernommene Konventionen) und <code>session-logs/</code> (Prompt und Antwort jedes Zugs, als Markdown gespeichert).

### how
<code>project-profile.md</code> wird bei jedem Zug in den System-Prompt eingespeist — sowohl du als auch dein Chef-Readvisor könnt sie bearbeiten. Sitzungsprotokolle werden nur angehängt, nie überschrieben. füge neue Unterordner für jede projektlokale Erinnerung hinzu, die deine Readvisors zurate ziehen sollen.

### ideas
- führe einen Glossar-Unterordner für projektspezifischen Fachjargon.
- lass deinen Chef-Readvisor eine „Lessons Learned“-Datei schreiben, während ihr gemeinsam iteriert.
- archiviere alte Sitzungsprotokolle regelmäßig, damit die Suchen deiner Readvisors schnell bleiben.

## io
name: io/
path: rness/io/

### what
ein projektweiter Bereich für Dateien, aus denen deine Readvisors lesen (<code>input/</code>) oder in die sie schreiben (<code>output/</code>). nützlich, wenn eine Datei bearbeitet werden soll, ohne das Projekt-Wurzelverzeichnis zu verunreinigen.

### how
Dateien in <code>rness/io/input/</code> ablegen, und deine Readvisors sehen sie. alles, was sie erzeugen, landet in <code>rness/io/output/</code> — sichten, verschieben, was bleiben soll, den Rest löschen. auch Dokumente zählen: eine Word-Datei oder ein PDF, das hier abgelegt wird, öffnet als Markdown-Zwilling und liest sich wie jede andere Datei, für dich wie für sie.

### ideas
- lege ein CSV oder ein Transkript in <code>input/</code> ab und bitte deinen Chef-Readvisor um eine Zusammenfassung.
- lege das PDF, das dir jemand gemailt hat, in <code>input/</code>, klick es an und lies es als Markdown — das Original bleibt genau so, wie es ankam.
- sammle mehrere Entwurfs-Outputs in <code>output/</code> und wähl den besten aus (oder lass das Modell sie gegeneinander bewerten).
- leere beide regelmäßig — deine Readvisors brauchen die Fingerübungen von gestern nicht in ihrem Kontext.

## infoworld
name: canon
path: ~/enough/canon/

### what
der rechnerweite Dateispeicher, geteilt über jedes enough-Projekt. (das ersetzt die alte <code>infoworld/</code>-Bibliothek — beim ersten Start dieser Version wurden deine Ordner <code>personal/</code>, <code>public/</code> und <code>wiki/</code> hierher verschoben, jeder wurde ein Band.) ein <em>Band</em> ist ein Ordner oberster Ebene im Speicher: entweder Klartext, den du für immer behalten willst, oder eine „Cache-Kopie“, importiert aus einem lokalen Pfad, einer Website oder einer Reihe von Wikipedia-Artikeln. der Speicher ist im Dateibaum jedes Projekts verborgen und wird über den canon-Modus + die canon-Tools deiner Readvisors verwaltet.

### how
den canon-Modus öffnen (der canon-Button in der oberen Leiste) für eine zweigeteilte Ansicht: dein Projekt auf der einen Seite, die Bände auf der anderen. eine Datei rüberziehen, um sie zu kopieren, shift-ziehen, um sie zu verschieben; die Import-Leiste formuliert für deinen Chef-Readvisor eine Anfrage, um einen Pfad/eine Site/ein Wiki-Thema hereinzuholen. oder frag einfach im Panel — deine Readvisors können Bände auflisten, anlegen und befüllen (gesteuert durch den Broker-Schalter „canon tools“). jeder Band trägt einen automatisch erzeugten <code>canon.cosm</code>-Katalog seines Inhalts (nur lesbar — er erzeugt sich aus den Dateien neu) und verborgene Metadaten; die bearbeitest du nie direkt.

### ideas
- importiere eine Dokuseite in geringer Tiefe, damit sich deine Readvisors vollständig offline darauf stützen können.
- führe einen <code>personal</code>-Band mit Referenzmaterial, das aus jedem Projekt abfragbar ist.
- speichere Wikipedia-Artikel, auf die du dich verlässt, in den globalen <code>wiki</code>-Band — überall geteilt, an kein einzelnes Projekt gebunden.

## mode-system
name: Lese-/Bearbeitungsmodus
path: the file viewer

### what
ein Klick auf eine Datei öffnet sie im einheitlichen <strong>Lese-/Bearbeitungsmodus</strong> mit zwei Seiten — einer Leseseite (Auge) und einer Bearbeitungsseite (Stift). er lebt entweder als kleines Seitenpanel neben dem Chat oder ausgeklappt im Vollbild; zum Wechseln den Mini↔Voll-Umschalter nutzen. Bearbeitungen sind schmutz-gesichert, sodass du ungespeicherte Änderungen nicht aus Versehen durch Wegnavigieren verlierst. Dateien, die enough nicht nativ anzeigt, öffnen trotzdem: eine Word-Datei, ein PDF, eine Präsentation oder Arbeitsmappe öffnet als ihr Markdown-<em>Zwilling</em> (siehe die Hilfeblase <em>konvertiertes Dokument</em> bei jeder solchen Zeile), und ein Bild öffnet in einem schlichten Betrachter mit Einpassen- und 1:1-Größen.

### how
einfacher Klick auf eine Datei im Baum öffnet sie im Mini-Panel; ausklappen aufs Vollbild, wenn du Platz brauchst. zwischen der Lese- (Auge) und der Bearbeitungsseite (Stift) mit den eigenen Seiten-Umschalt-Buttons im Lese-/Bearbeitungs-Rahmen wechseln. jeder offene Modus zeigt oben rechts einen quadratischen Indikator (neuester links) mit einem kleinen rot-x-Band zum Schließen — Modi <em>stapeln</em> sich, das Schließen eines Modus legt also den darunterliegenden genau so frei, wie du ihn verlassen hast. auf einen vergrabenen Indikator klicken, um diesen Modus nach vorn zu holen; <code>esc</code> schließt den obersten Modus. dasselbe Muster aus Indikator + Band gilt für jeden Vollbild-Modus: wikisink, girraph, merirmaid, canon, den cosm-Betrachter, das Wörterbuch und den <strong>Dokumentbetrachter</strong>, in dem du dieses Hilfe-Center und die MacroCOSM-Spezifikation liest (der kleine <strong>Hilfe</strong>-Button oben rechts im UI-Fenster öffnet ihn).

### ideas
- halte eine Datei im Mini-Panel offen, während du chattest — Referenz und Gespräch Seite an Seite.
- geh für lange Dokumente oder beim Bearbeiten ins Vollbild, zurück zu Mini, wenn du nur kurz reinschauen willst.

## converted-file
name: konvertiertes Dokument
path: the original, plus its markdown twin

### what
ein Dokument, das enough nicht nativ anzeigt — eine Word-Datei, ein PDF, eine Präsentation, eine Arbeitsmappe — dargestellt als <em>eine</em> Zeile, die als Markdown öffnet. anklicken, und du bekommst seinen <strong>Zwilling</strong>: eine Markdown-Kopie neben dem Original (<code>memo.docx</code> → <code>memo.docx.md</code>), die sich wie jede andere Markdown-Datei liest, markieren und bearbeiten lässt. der Zwilling, alle aus dem Dokument gelösten Bilder (<code>memo.docx.assets/</code>) und ein kleines verborgenes Manifest sind in diese eine Zeile eingefaltet, sodass der Baum so aufgeräumt bleibt wie dein Ordner im Finder aussieht. das Abzeichen am rechten Rand der Zeile sagt, wie der Stand ist: still bedeutet, der Zwilling stimmt mit dem Original überein; ein leuchtendes Abzeichen mit Punkt bedeutet entweder, du hast den Zwilling bearbeitet (und kannst diese Änderungen zurückexportieren), oder das Original hat sich außerhalb von enough geändert — rot bedeutet beides, der einzige Fall, bei dem enough nachfragt. ein hohles Abzeichen bedeutet „noch nicht konvertiert“, oder bei PDFs, dass das PDF-Extra nicht installiert ist.

### how
einmal klicken. beim ersten Öffnen jedes Dokument-<em>Typs</em> erklärt ein kurzes Modal, was gleich passiert; danach öffnet es einfach. den Zwilling wie jede Datei bearbeiten, dann <strong>Export</strong> im Rahmen des Dokuments nutzen: die Vorgabe schreibt eine datierte Kopie neben das Original (<code>memo-2026-08-19-1042.docx</code>), und „das Original überschreiben“ ist ein Radio-Button darunter, mit einem Rückgängig-Angebot danach. dasselbe Modal trägt <em>das Original synchron halten</em> — jedes Speichern des Zwillings schreibt das Original für dich neu — nur für die Formate angeboten, die sich zurückschreiben lassen. hat sich das Original unter dir geändert (in Word bearbeitet, von irgendwoher neu exportiert), bemerkt enough das beim Öffnen oder Speichern und fragt, welche Seite gewinnt: deinen Zwilling behalten, über das Original exportieren, oder vom Original neu konvertieren — und der ersetzte Zwilling wird so oder so für Rückgängig aufbewahrt. <strong>Originale werden nie neu geschrieben, außer du verlangst es</strong>, und jedes Überschreiben hinterlässt ein Rückgängig.

### ideas
- was enough auf diese Weise öffnen kann, und was es zurückschreiben kann: {{convert-formats}}
- bitte deinen Chef-Readvisor, ein Dokument beim Namen zu lesen — <code>read_file</code> auf <code>report.pdf</code> gibt ihm den Zwilling, wobei nötigenfalls erst einer erzeugt wird.
- das Lesen von PDFs, PowerPoint-Präsentationen und Excel-Arbeitsmappen braucht das <strong>PDF-Extra</strong> (⚙ UI-Fenster → Extras): rund 250 MB Download, rund 1 GB installiert, dazu etwa 0,7 GB Dokumentmodelle in <code>~/enough/weights/docling/</code>. <em>Schreiben</em> von PDFs aus Markdown funktioniert bei jeder Installation, ganz ohne Extra.

## merirmaid
name: merirmaid
path: *.merirmaid

### what
enoughs Spielart eines <a href="https://mermaid.js.org/" target="_blank" rel="noopener">Mermaid</a>-Diagramms: Klartext-Diagrammquelle mit kleinem Header, live im Browser zu einem Bild gerendert (Flussdiagramme, Sequenzdiagramme, Zustandsautomaten, ER-Diagramme — alles, was Mermaid unterstützt). zwei Arten: ein <em>wip</em>-Diagramm, das du anpassen kannst, und ein <em>mirror</em>, das eine Struktur widerspiegelt (etwa den Inhalt eines Bandes) und nur lesbar ist.

### how
bitte deinen Chef-Readvisor, ein Diagramm zu zeichnen oder zu überarbeiten — er schreibt die <code>.merirmaid</code>-Quelle; das Öffnen der Datei rendert sie. in einem wip-Diagramm kannst du auf den Text eines Knotens klicken, um die Bezeichnung direkt zu bearbeiten (mit laufender Zeichenzählung); strukturelle Änderungen laufen über deinen Chef-Readvisor via Chat-Pille. Knoten können auf andere Diagramme oder Dokumente verlinken — anklicken zum Folgen, mit Breadcrumbs zum Zurückgehen. ein fehlerhaftes Diagramm zeigt den Fehler plus die Rohquelle, nie eine leere Fläche. Mirror-Diagramme zeigen ein „mirror“-Abzeichen statt Bearbeitungsgriffen.

### ideas
- lass deinen Chef-Readvisor einen Prozess oder eine Architektur diagrammieren, über die du gerade nachdenkst, und verfeinere es im Gespräch.
- verknüpfe mehrere Diagramme über klickbare Knoten zu einer navigierbaren Karte.
- kombiniere es mit girraphs: ein girraph für das Argument, ein merirmaid für den Ablauf.

## canon
name: canon
path: ~/enough/canon/

### what
der rechnerweite Speicher der <em>Bände</em> — Ordner oberster Ebene mit Text, den du für immer behalten willst, oder Cache-Kopien, importiert aus einem lokalen Pfad, einer Website oder Wikipedia-Artikeln. geteilt über jedes Projekt und im Dateibaum der Projekte verborgen. hier lebt jetzt die alte <code>infoworld</code>-Bibliothek.

### how
den canon-Modus über die obere Leiste öffnen für die zweigeteilte Ansicht (Projekt ↔ Bände): ziehen, um eine Datei zwischen ihnen zu kopieren, shift-ziehen zum Verschieben, und die Import-Leiste nutzen, um deinen Chef-Readvisor zu bitten, eine Quelle in einen Band zu holen — oder, solange agentenfrei an ist, um die Quelle und ihre Grenzen in einer schlichten Bestätigung zu sehen und den Import selbst auszuführen. oder sag es einfach im Panel — deine Readvisors können Bände auflisten, anlegen und befüllen, wenn der Broker-Schalter „canon tools“ an ist (URL-Importe respektieren auch deine fetch_url-Schalter). jeder Band führt einen automatisch erzeugten Katalog seines Inhalts (<code>canon.cosm</code>, nur lesbar) und verborgene Metadaten, die du nicht anfasst. doppelklicke diesen Katalog — oder einen Holotype oder jede andere <code>.cosm</code>-Datei —, um ihn im cosm-Betrachter durchzusehen; der Button <strong>Projektkatalog</strong> tut dasselbe für den Katalog dieses Projekts (<code>rness/canon.cosm</code>). ein Text mit Fabula trägt ein kleines getöntes Zwillingsabzeichen.

### ideas
- importiere eine Doku-Site oder einen Ordner voller Notizen, damit deine Readvisors offline damit arbeiten können.
- verschiebe ein fertiges Artefakt in einen Band, damit es aus dem laufenden Projekt raus ist, aber überall erreichbar bleibt.
- klick auf den kleinen Diagramm-Button auf der Kachel eines Bandes, um seine Form auf einen Blick im merirmaid-Betrachter zu sehen.

## cosm-viewer
name: cosm-Betrachter
path: *.cosm

### what
die strukturierte Ansicht jedes <code>.cosm</code>-Bandes — der Katalog eines canon-Bandes, ein Comprise-Holotype, die Fabula eines Textes, ein fabulac, ein eigenständiger Produktbaum. die Gliederungsleiste links zeigt den Katalog (seinen Namen, die Sprache, in der er geschrieben ist, seine Adresse), seine Module und Arten mit der Zahl ihrer Einträge und die Prüfungen; die Spalte daneben zeigt eine Karte pro Eintrag: ID, Art und Status, Name und Zusammenfassung, dann jedes weitere Feld. eine ID, die auf einen anderen Eintrag zeigt, ist ein Link, und eine offene Frage ist mit einem umrandeten <strong>?</strong> markiert.

### how
doppelklicke in canon einen Katalog, einen Holotype oder irgendeine <code>.cosm</code>-Datei, oder klick im Dateibaum auf eine <code>.cosm</code>-Zeile. klick in der Gliederungsleiste auf ein Modul oder eine Art, um dorthin zu gehen, und auf eine verlinkte ID, um zu diesem Eintrag zu springen — eine „zurück“-Pille bringt dich zurück. <strong>Linse</strong> zeichnet den Band als Diagramm in merirmaid; shift-klicke dort einen Knoten und wähle <strong>Eintrag zeigen</strong>, um zu seiner Karte zurückzukommen. <strong>als Rohtext öffnen</strong> zeigt die Datei selbst als reinen Text, <strong>über dieses Format</strong> öffnet die Spezifikation beim Abschnitt über die Sprache dieses Bandes, ⌘F findet Wörter in den Karten, und der Größen-Button dockt den Betrachter an die Seite.

### ideas
- öffne den Katalog dieses Projekts über den Button <strong>Projektkatalog</strong> in canon, um jede Datei, ihre Zwillinge und ihre atems auf einen Blick zu sehen.
- ein großer Holotype zeigt anfangs vierzig Karten pro Art; <strong>alle zeigen</strong> holt den Rest.
- die Prüfungen sind die allgemeinen von MacroCOSM; die eigenen Regeln eines Holotypes gehören zu Comprise, und die Gliederungsleiste sagt, wie viele sie ihnen überlässt.

## docs
name: Dokumentbetrachter
path: docs/HELP_CENTER.md · docs/MACROCOSM_OES.md · docs/THYM.md · docs/ASCRIBE.md · docs/COMPRISE_OES.md

### what
hier werden die fünf Dokumente von enough gelesen: dieses <strong>Hilfe-Center</strong>, in deiner UI-Sprache, und die vier OES-Spezifikationen, wie cosmoes.org sie veröffentlicht: die <strong>Spezifikation von MacroCOSM OES</strong>, die gemeinsame Grammatik, in der jede <code>.cosm</code>-Datei geschrieben ist; <strong>Thym</strong>, die kleine Sprache, in der die Programme von enough geschrieben sind, mit ihrem Compiler und ihrer Laufzeit; <strong>Ascribe</strong>, das MiniCOSM für das Holograph, einen Menschen, so gut beschrieben, dass es keinen Namen braucht; und <strong>Comprise OES</strong>, ein Unternehmen, wie Comprise es beschreibt. die vier Spezifikationen sind auf Englisch, und enough hält sie von cosmoes.org aktuell: beim Start fragt es einmal nach ihrem Manifest und holt nur einen Text, der sich geändert hat (eine Einstellung in diesem Fenster schaltet das ab). alle gibt es in drei Dichten: <strong>fabula</strong>, jeder Teil davon als Karte; <strong>short</strong>, das Dokument zum Lesen, so wie es geschrieben wurde; und <strong>atem</strong>, das Ganze als Gliederung aus Einzeilern. ein Wort, das das Dokument definiert, ist ein leiser Link zu seiner Karte, und der Rand eines Abschnitts sagt, wie oft der Rest des Dokuments auf ihn verweist und wie viele Beispiele er enthält — klick darauf für die Karte des Abschnitts. eine Karte beginnt mit ihrer einen Zeile und ihrer Stelle im Dokument und sagt dann den Rest: woher ihre Worte kommen, woraus sie besteht, welche Prüfungen sie berühren, welche Linsen sie zeichnen, ihre Beispiele und jede Stelle, die sie erwähnt.

### how
öffne das Hilfe-Center über <strong>Hilfe</strong> oben im UI-Fenster und die Spezifikationen über <strong>MacroCOSM</strong> daneben, ein kleines Menü mit allen vieren: MacroCOSM OES, Thym, Ascribe und Comprise OES. die MacroCOSM-Spezifikation öffnet sich auch über <strong>über dieses Format</strong> im cosm-Betrachter, das beim richtigen Abschnitt landet. die drei Buttons in der Werkzeugleiste wechseln die Dichte (die Pfeiltasten gehen zwischen ihnen hin und her), und der Betrachter merkt sich deine Wahl für jedes Dokument. bei <strong>short</strong> listet <strong>Inhalt</strong> die Abschnitte, eine Abschnittsnummer im Text ist ein Link, ⌘F sucht, und ein Sprung hinterlässt eine Pille „zurück, wo du warst“. bei <strong>atem</strong> klick auf irgendeine Zeile, um diesen Abschnitt zu lesen; ⌘F sucht dort nur in den Namen und den Einzeilern. bei <strong>fabula</strong> blättert die <strong>Gliederung</strong> neben den Karten zu einer Abschnittsseite, beschränkt die Karten auf einige Arten von Einträgen oder auf ein MiniCOSM und listet die Prüfungen; der Pfad über einer Karte führt dich zu ihrer Stelle im Short, und die Zurück-Pille bringt dich wieder her, <strong>Graph um diesen Eintrag</strong> zeichnet den Eintrag und seine Nachbarn in merirmaid (Shift-Klick auf einen Knoten für <strong>Eintrag zeigen</strong>), und ⌘F sucht in den Karten der Seite. die Karte eines Beispiels ist lebendig: sein Block wird als eigener Band gelesen, sagt, ob er die Prüfungen besteht, und öffnet sich in einer Linse oder im cosm-Betrachter. der Größen-Button dockt den Betrachter neben deine Arbeit.

### ideas
- im Hilfe-Center probier zuerst <strong>atem</strong>: das ganze Handbuch auf wenigen Bildschirmen, eine Zeile pro Abschnitt.
- in der Spezifikation fang mit Abschnitt 2 an, dem Modell auf einer Seite, und lass sie neben einem Holotype im cosm-Betrachter angedockt, während du lernst, einen zu lesen.
- das Abzeichen einer Spezifikation nennt ihre Ausgabe; fahr mit der Maus darüber, um zu sehen, ob der Text von cosmoes.org kam und wann er überarbeitet wurde, oder ob es die Kopie ist, die enough mitliefert.
- bei <strong>fabula</strong> sind auch die Hilfeblasen Karten: jedes (?) der App, mit den Teilen des Hilfe-Centers, auf die es verweist.
- in der Spezifikation öffne eine Art aus der Referenzliste von <strong>atem</strong>: ihre Karte zeigt ihre Felder, die geschlossenen Listen, die sie nutzen, und das Manifest, das sie deklariert.

## canon-chip
name: Canon-Chip
path: notes.md → notes.md.fabulan.cosm

### what
die kleine Gruppe im Kopf eines Textes, neben dem Konvertierungs-Chip, die sagt, ob dieser Text eine <strong>Fabula</strong> hat, seinen Zwilling: eine <code>.cosm</code>-Datei daneben (<code>notes.md</code> → <code>notes.md.fabulan.cosm</code>), die den Text zerlegt — in die Wörter, auf die er sich stützt, die Menschen und Dinge, die er nennt, die Aussagen, die er macht, und woher er sie weiß, und die Ereignisse, die er erzählt. das Zwillingsabzeichen ist getönt, wenn es einen Zwilling gibt, hohl, wenn nicht, und trägt einen Punkt, wenn sich der Text geändert hat, seit sein Zwilling geschrieben wurde. nichts wird von selbst dekompiliert — nur, wenn du darum bittest.

### how
<strong>Zwilling</strong> dreht die Leseansicht zum Zwilling um, in derselben Größe, anstelle des Textes: die Karten des cosm-Betrachters, mit <strong>zurück zum Text</strong> für den Rückweg, <strong>einen Short kompilieren</strong>, um den Zwilling als <em>Short</em> herauszuschreiben — eine neue Markdown-Folgerung aus dem Zwilling neben dem Text, <code>notes.short-2026-10-23-1042.md</code>, wie der Autor es erzählt hat oder nach Gewicht (das kleine ▾ wählt; der Zwilling merkt sich jeden Short, der aus ihm gefolgert wurde) — <strong>Linse</strong> für ein Diagramm und <strong>als Rohtext öffnen</strong> für die Datei selbst. gibt es noch keinen Zwilling, dekompiliert <strong>Zwilling</strong> erst und dreht um, sobald er fertig ist. der Button <strong>atem</strong> gibt dir den ganzen Text in einer Zeile (siehe die atem-Karte). <strong>dekompilieren</strong> legt den Zwilling an, <strong>Zwilling erneuern</strong> legt ihn neu an; beide öffnen zuerst eine kleine Karte: Prosa oder Vers (enough schlägt eines vor; die Wahl liegt bei dir) und wo das Modell läuft, und sie sagt, wenn der Zwilling schon aktuell ist. die Arbeit erscheint als Toast, den du abbrechen kannst. mit laufendem Modell dauert sie eine Weile, und eine Chat-Nachricht, die du solange sendest, wartet, bis sie dran ist; ohne Modell bekommst du ein beschriftetes Gerüst — die Wörter und die Namen, noch keine Aussagen —, und ist agentenfrei an, steht auf dem Etikett <em>agentenfrei</em>.

### ideas
- dekompiliere ein langes Kapitel einmal und lies dann die Aussagen des Zwillings als Checkliste dessen, was das Kapitel wirklich behauptet.
- <strong>atem</strong> und <strong>dekompilieren</strong> stehen auch im Shift-Klick-Menü von Canon und im Option-Klick-Menü des Dateibaums, und <strong>atem</strong> steht im Knotenmenü von merirmaid bei einem Knoten, der einen Text nennt.
- ein als Rohtext geöffneter Zwilling ist schlichter Text, den du lesen und bearbeiten kannst; der cosm-Betrachter prüft ihn für dich.

## fabula-card
name: dekompilieren … / das fabulac
path: notes.md → notes.md.fabulan.cosm · tool/ → tool.fabulac.cosm

### what
die Karte vor einer Dekompilierung, und die Karte des <strong>fabulac</strong> eines Ordners. bei einem Text fragt sie zweierlei: ob er als <strong>Prosa</strong> (ein <code>fabulan</code>) oder als <strong>Vers</strong> (ein <code>fabulap</code>) gelesen wird — enough schlägt eines vor, nach dem Aussehen des Textes, und die Wahl liegt bei dir — und wo das Modell läuft. sie listet den Zwilling, den der Text von jeder Sorte schon hat, sagt, wann einer aktuell ist, und wenn ein Zwilling noch seinen alten Namen trägt (<code>notes.md.cosm</code>), sagt sie, dass erneutes Dekompilieren den neuen Namen schreibt und die alte Datei entfernt. bei einem Ordner mit Python zeigt sie den Bau seines fabulac, <code>tool.fabulac.cosm</code>, in fünf Stufen: Bestandsaufnahme und Geschichte nach Regeln, dann Lesen, Falten und Fragen, die ein Modell brauchen.

### how
<strong>dekompilieren</strong> oder <strong>Zwilling erneuern</strong> öffnet sie bei einem Text; <strong>sein fabulac bauen …</strong> im Wahltaste-Klick-Menü eines Ordners oder <strong>bauen und kompilieren …</strong> bei einem fabulac im cosm-Betrachter öffnet sie bei einem Ordner. <strong>wo das Modell läuft</strong> ist <em>hier</em>, das Modell dieses Rechners, es sei denn, du wählst die Cloud für diesen einen Auftrag, was nur angeboten wird, solange die Cloud offen ist; ein Bau in der Cloud kann eine Obergrenze für die Modellaufrufe je Stufe bekommen. der Bau zeigt seine Stufe, die gelesenen Dateien und die gemachten Aufrufe; <strong>abbrechen</strong> behält jede gelandete Stufe, und <strong>wieder aufnehmen</strong> macht dort weiter, wo er stehen blieb, solange der Ordner unverändert ist. ohne Modell landet ein Bau den <em>Umriss</em>, Bestandsaufnahme und Geschichte, und sagt, was wartet. <strong>kompilieren</strong> macht, was aus dem fabulac folgt: <strong>als Code</strong> einen <em>cshort</em> oder einen <em>catem</em> in der Tiefe line, overview oder manual; was es gemacht hat, steht darunter, jeweils mit <strong>öffnen</strong>.

### ideas
- bau einmal das fabulac eines kleinen Werkzeugs und lies sein catem in der Tiefe overview, bevor du seinen Code liest.
- agentenfrei landet ein Bau trotzdem den Umriss: die Dateien, ihre Schnittstellen, die Geschichte und die Lizenz.
- ein cshort ist Text zum Lesen: enough führt ihn nie aus.
- Abschnitt 12.4 des Hilfe-Centers hat die Karte zum Dekompilieren und die Zwillinge, die sie schreibt; Abschnitt 12.7 hat das fabulac eines Ordners, Stufe für Stufe.

## cshort
name: cshort / catem
path: tool.cshort-2026-11-05-1412/ · tool.catem-2026-11-05-1415.md

### what
was ein fabulac kompiliert, hier gelesen. ein <strong>cshort</strong> ist ein Ordner mit Quelltext, allein aus dem fabulac geschrieben, Datei für Datei, mit <code>CSHORT.md</code>, das sagt, aus welchem Eintrag jede Datei stammt, der Fußzeile, die sagt, wie er gemacht wurde, und der Lizenz der Quelle. ein <strong>catem</strong> ist Markdown, das sagt, was jemand mit dem Programm tun kann, in einer Tiefe: <code>line</code>, <code>overview</code> oder <code>manual</code>.

### how
öffne einen aus der Liste der fabulac-Karte, aus einer Meldung, wenn eine Kompilierung landet, oder aus dem Wahltaste-Klick-Menü des cshort-Ordners oder der catem-Datei. die Dateien eines cshort stehen links; klick eine an, um sie als reinen Text zu lesen. nichts hier führt ihn aus, öffnet ihn in einem Terminal oder lädt ihn zum Ausführen herunter: enough führt einen cshort nie aus. esc schließt den Betrachter.

### ideas
- lies zuerst <code>CSHORT.md</code>: es sagt, aus welchem Teil des fabulac jede Datei geschrieben wurde.
- leg einen cshort neben das Original und vergleiche: was dem fabulac fehlte, fehlt dem cshort.
- Abschnitt 12.8 des Hilfe-Centers sagt, was ein cshort und ein catem sind und warum enough einen cshort nie ausführt.

## fabulac-author
name: dein fabulac
path: tally.fabulac.cosm → tally/

### what
die Karte eines fabulac, das <strong>du verfasst hast</strong>: der Plan eines Programms, das du in enough schreibst, jeder Eintrag ein Axiom in deinen Worten. ein <strong>Werkzeug</strong> ist ein Befehl, den jemand eintippt, eine <strong>Bibliothek</strong> sind Funktionen, die ein anderes Programm aufruft, ein <strong>Dienst</strong> dient auf einem Port (auf dein Ja hin bereitgestellt, allein auf dieser Maschine). die Karte zeigt das Interview Stufe für Stufe — wofür es ist, seine Zugänge, was es braucht, was es auslässt, seine Fälle, was noch offen ist — und die ein oder zwei Fragen, die es jetzt stellt. du kannst eine Anforderung, eine Entscheidung, einen Fall oder eine Schnittstelle in deinen eigenen Worten hinzufügen und es prüfen. <strong>folgern</strong> schreibt das Programm, den Ordner <code>tally/</code> daneben: ein Modell schreibt jede Quelldatei, und die Tests werden nach Regeln aus seinen Fällen geschrieben.

### how
<strong>hier ein fabulac beginnen …</strong> im Wahltaste-Klick-Menü eines Ordners öffnet die Seite zum Beginnen: was es ist, sein Name und wie es beginnt — aus einer Vorlage (sofort), aus einer Kurzbeschreibung, die du geschrieben hast, oder aus dem Nichts (das Interview fragt). bei einem fabulac, das du verfasst hast, öffnet <strong>folgern und ausführen …</strong> diese Karte, im cosm-Betrachter oder im Menü; bei seinem Ordner bietet das Menü <strong>erneut folgern …</strong>, <strong>testen und ausführen …</strong> und <strong>was sich bewegt hat …</strong>, nie „sein fabulac bauen …“. beantworte die gezeigten Fragen und <strong>sende diese Antworten</strong>; <strong>weiter</strong> arbeitet sie ein und fragt die nächste Stufe. given und expect eines Falls, als Daten geschrieben, werden zu einem Test. nach dem Folgern listet die Karte jede Datei, die sich bewegt hat oder von Hand geändert wurde; eine von Hand geänderte Datei wartet auf deine Wahl: <strong>überschreiben</strong>, <strong>behalten</strong> (eine festgehaltene Entscheidung, bis du sie <strong>freigibst</strong>) oder ins fabulac <strong>zurücknehmen</strong>. ein <strong>Kopf</strong> nennt mehrere fabulacs als die Teile eines Programms.

### ideas
- beginne mit der Werkzeug-Vorlage, ändere ihre Fälle so, dass sie dein Programm sagen, und folgere dann: die Tests kommen aus deinen Fällen.
- prüfe, bevor du folgerst: es listet die Anforderungen, die noch kein Fall zeigt.
- das Entwicklerhandbuch im Dokumentbetrachter sagt jeden Schritt an jeder Tür: die Seite, die Kommandozeile und der Client.

## fabulac-run
name: in der Sandbox testen und ausführen
path: tally/ · tally/tests/test_cases.py

### what
wo enough die Folgerung eines fabulac ausführt, das du verfasst hast: seine Tests, und sein Werkzeug mit den Argumenten, die du gibst. sie führt eine Kopie des Ordners aus, ohne Netzwerk und nur mit Pythons Standardbibliothek; sie schreibt nur in ihren eigenen Ordner, und Zeit, Ausgabe und Speicherplatz sind begrenzt. unter macOS begrenzt sie den Arbeitsspeicher nicht und verspricht dazu nichts; unter Linux braucht sie bubblewrap. nach jedem Lauf zeigt die Karte, was die Sandbox für diesen Lauf versprochen hat und was nicht, und sagt klar, wenn die Sandbox ihn nicht gehalten hat.

### how
<strong>seine Tests ausführen</strong> führt die aus seinen Fällen geschriebenen Tests aus; bei einem Werkzeug gib <strong>seine Argumente</strong>, die <strong>übergebenen Dateien</strong> (jede kommt als schreibgeschützte Kopie hinein) und, wenn es welche liest, <strong>seine Eingabe</strong> an, dann <strong>ausführen</strong>. <strong>anhalten</strong> beendet einen Lauf sofort. die Ausgabe wird gezeigt, wie sie behalten wurde, bei langer Ausgabe nur der erste Teil. auch die Tests eines Dienstes laufen; ihn auszuführen antwortet, in enoughs Worten, mit dem Satz, der um dein Ja bittet, und das Ja gibst du vorerst von der Kommandozeile (<code>python -m enough.fabulac run greet --yes</code>). eine Bibliothek hat kein Werkzeug zum Ausführen; führe ihre Tests aus. nichts hier führt einen cshort aus, den Code eines Programms, das du nicht verfasst hast: der wird gelesen, nie ausgeführt.

### ideas
- führe die Tests nach jedem Folgern aus: die Fälle sind der Richter.
- übergib eine kleine eigene Datei und führe das Werkzeug darauf aus, bevor du ihm eine große anvertraust.
- die Versprechen der Sandbox stehen unter jedem Ergebnis: öffne die Liste, um zu sehen, was gehalten hat.

## fabulac-transconception
name: Transconception
path: vulture.fabulac.cosm → vulture.cshort-go-…/

### what
die Karte eines fabulac, der für die <strong>Transconception</strong> bewahrt wird: ein Programm, durch seinen fabulac in eine andere Sprache getragen, nur zum Lesen. sie zeigt seine zwei <strong>Schwellen</strong>, <strong>bereit zum Bewahren</strong> und <strong>bereit zur Folgerung</strong> in jede Zielsprache, mit jeder Prüfung, die hält oder nicht, und warum; seine <strong>Entscheide</strong>, was so bleiben muss, abweichen oder sich ändern darf, und die Fragen dazu, die noch offen sind; seine <strong>Grundlage</strong>, jede Stütze, auf die sich das Programm in seiner Sprache verlässt, mit der Stelle, an der der Text der Sprache es sagt; seine <strong>Ziele</strong>, jede Sprache nach zwölf Punkten abgewogen, drei davon Schwellen, mit Urteil, Bedingungen und Lücken; und seine <strong>cshorts</strong>, jeder mit seinem Ziel, <em>getrennt</em> von der Quelle oder <em>daneben</em> gefolgert, seinem Aufriss und seinem Beleg.

### how
<strong>bauen und kompilieren …</strong> auf dem fabulac öffnet sie. <strong>beantworten …</strong> unter seinen Entscheiden öffnet die Fragen, beantwortet wie jede Frage; eine übersprungene hält die Schwelle geschlossen. unter seiner Grundlage öffnet jedes Zitat den Abschnitt im Dokumentbetrachter, aus der <strong>Sprachbibliothek</strong>: ist der Text nicht auf diesem Rechner, heißt es <em>wird geholt</em>, solange er von cosmoes.org kommt, und <em>nicht an Bord</em>, wenn er nicht kommen kann, eine Warnung, nie ein Bestehen. ein cshort, in jeder Sprache, wird gelesen: <strong>lesen</strong> und <strong>sein Aufriss</strong> öffnen ihn, und nichts hier baut ihn oder führt ihn aus.

### ideas
- lies zuerst die Schwellen: eine Prüfung, die nicht hält, nennt den Eintrag und den Grund.
- öffne ein Zitat, bevor du über eine Stütze entscheidest: dort stehen die Worte der Sprache selbst.
- ein cshort ohne Beleg ist noch nicht beurteilt: der äußere Richter führt ihn aus, nie enough.

## dialectic-card
name: die Fragen
path: notes.md.fabulan.cosm → notes.md.fabulan.answers-2026-11-05-1200.cosm

### what
was ein Band von einem Menschen wissen will: was seine Quelle nicht sagen konnte, jeweils eine <strong>Frage</strong> zu einer Stelle darin, von einer Art (Worte, eine Auswahl, ja oder nein, eine Zahl, ein Datum, ein Eintrag, die Zeilen, die es zeigen), gestellt an jemanden: den Autor, jemanden, der das Werk kennt, die Leute, die es gemacht haben, alle, die es wissen. die Karte zeigt eine oder zwei auf einmal, prüft eine Antwort, während du tippst, und hält, was du sagst, in einer <strong>Sitzung</strong> fest, die du als Ganzes abschickst. die Sitzung eines Zwillings wird als Antwortdatei neben ihn geschrieben; der Band selbst ändert sich erst, wenn die Antworten <strong>eingearbeitet</strong> sind.

### how
<strong>Fragen</strong> in der Werkzeugleiste des cosm-Betrachters öffnet sie, mit der Zahl der offenen; ebenso die fabula-Karte und die Meldung einer Dekompilierung oder eines Baus, der Fragen mitgebracht hat. antworte, oder sag <strong>ich weiß es nicht</strong> (auch eine Antwort: die Stelle bleibt offen, in deinen Worten), <strong>das sage ich lieber nicht</strong> (bleibt als Tatsache stehen) oder <strong>vorerst überspringen</strong>. <strong>diese behalten, und die nächsten</strong> geht weiter; <strong>die Sitzung abschicken</strong> hält alles fest und sagt Frage für Frage, was festgehalten, übersprungen oder abgelehnt wurde, und eine abgelehnte Antwort kommt mit dem zurück, was du getippt hast. <strong>die Antworten einarbeiten</strong> bringt sie in den Band, mit dem Modell hier, außer du wählst für diesen einen Auftrag die Cloud; was darauf wartet, dass ein Modell seinen Eintrag neu liest, wird aufgelistet, und eine Frage, die eine Prüfung gegen eine Antwort aufgeworfen hat, kommt als Nächstes. <strong>erneut fragen</strong> öffnet eine eingearbeitete oder abgelehnte Frage wieder; ein Band ohne Fragen kann <strong>die Fragen stellen</strong>, nach Regeln.

### ideas
- „ich weiß es nicht, aber die Support-Leitung wüsste es“ ist eine gute Antwort: das Feld bleibt in diesen Worten offen, damit die nächste Person gefragt wird.
- zwei beantworten, abschicken, einarbeiten: auch eine kurze Sitzung ist eine Sitzung.
- Abschnitt 13.7 des Hilfe-Centers hat das Ganze: die Teile einer Frage, Sitzungen, das Einarbeiten und das erneute Fragen.

## holograph
name: die Fragen eines holograph
path: self/ → self/D/questions.cosm

### what
ein <strong>holograph</strong> (Ascribe) beschreibt einen Menschen ohne Namen und wird gefüllt, indem du über dich selbst gefragt wirst. seine Fragen sind <strong>nur für den Inhaber</strong>; was du sagst, wird in seinem eigenen Modul D festgehalten, in deinen Worten, und verlässt es nie. eine Antwort, die wie persönliche Daten aussieht (eine E-Mail-Adresse, eine Telefonnummer, ein Geburtsdatum, eine Anschrift, der Name eines Menschen), wird abgelehnt, mit Worten, die sagen warum, und nichts davon wird geschrieben. eine Lektüre deines eigenen Textes schlägt <em>Kandidaten</em> vor, zu denen jeweils <strong>ja</strong>, <strong>teilweise</strong> oder <strong>nein</strong> gefragt wird. eine Zeile für das Modell gibt es hier nicht: nichts von einem holograph geht an ein Cloud-Modell.

### how
öffne sie mit <strong>Fragen</strong> im cosm-Betrachter auf dem holograph; der dünnste Teil des Selbst wird zuerst gefragt, und ein holograph wird sofort eingearbeitet, nach Regeln. <strong>der isograph …</strong> macht seine öffentliche Projektion mit einem Programm von dir, das den holograph allein nimmt: Arten, FEED-Wörter, Stufen und Jahrzehnte, jedes als stated markiert, und kein Name, keine Worte von dir, nichts aus der Dialektik. die Freigabe wird im holograph festgehalten, bevor der isograph daneben geschrieben wird, einer je Epoche.

### ideas
- beschreib Menschen über das, was sie für dich sind („ein Lotse im Ruhestand“), oder über ein Pseudonym, das du im Katalog erklärst.
- sag <strong>teilweise</strong> zu einem Kandidaten, der fast stimmt, und sag es dann auf deine Weise.
- Abschnitt 13.8 des Hilfe-Centers hat die Regeln von Ascribe, die Kandidaten und den isograph.

## allograph
name: der allograph
path: self/ → self.allograph-<run>.json

### what
ein <strong>allograph</strong> (Ascribe) ist deine öffentliche Darstellung dessen, was du für andere tun kannst, nach Regeln aus deinem holograph gemacht: jede Erfahrung, Fertigkeit und jedes Verständnis, das du öffentlich gemacht hast, über das FEED-Wort seiner Form, eine Stufe seiner Stärke und das Jahrzehnt von wann, jedes <em>von dir angegeben</em>. sonst kommt nichts aus dem holograph hinein, und kein Name. er wird hier gemacht und nirgendwohin gesendet, bis du ihn im Allograph Registry <strong>einträgst</strong>, das Comprise Connect betreibt.

### how
wähl ein Programm von dir, dessen einzige Eingabe der holograph ist und das mit <code>give project h as allograph</code> endet, dann <strong>den allograph machen</strong>. um ihn einzutragen, <strong>anmelden…</strong> bei Connect (ein Code, den du im Browser bestätigst), einen Benutzernamen und, wenn du magst, einen dangler angeben, und <strong>eintragen</strong>. der Eintrag eines Menschen kann faceplace-Nachweise aufnehmen, Bezeugungen annehmen und für Agenten einstehen; <strong>Menschen nachschlagen</strong> braucht kein Konto.

### ideas
- mach ihn neu, wenn sich dein holograph ändert: die Karte sagt, wann der eingetragene veraltet ist.
- gültige Nachweise auf zwei faceplaces machen deinen Eintrag zu einem Allograph+.
- <strong>nach Name oder Tag</strong> findet einen Eintrag über seinen Benutzernamen oder den einen, den ein #Tag benennt; <strong>öffnen</strong> zeigt, was das Register von ihm zeigt.
- angemeldet listet <strong>jeder Nachweis deines Eintrags</strong> alle einzeln auf, gültig, nicht gefunden oder erloschen, mit Adresse und dem Tag der Prüfung; <strong>entfernen…</strong> fragt, bevor es einen fallen lässt.
- Abschnitt 13.9 des Hilfezentrums beschreibt den allograph und das Register.

## atem-card
name: atem-Karte
path: (the atem of a text or a passage)

### what
ein <strong>atem</strong> ist die knappste faire, vollständige, schlichte Verdichtung eines Textes oder einer Passage. die Karte setzt <em>die Zeile</em> groß — einen Satz von fünfzehn bis fünfundzwanzig Wörtern, der sagt, was das Ganze sagt —, dann drei kurze Teile: <strong>Fokus</strong>, was geschieht und wohin der Autor dich schauen lässt; <strong>Schub</strong>, was der Autor dir mitgeben will; <strong>Zug</strong>, was du tatsächlich mitnehmen solltest, verborgene Annahmen und Abhängigkeiten beim Namen genannt. wo Schub und Zug auseinandergehen, steht meist das Nützlichste auf der Karte. lass den Zeiger auf einer Beschriftung ruhen, dann erscheint ihre Definition. sagt das Modell, woher die Aussagen ihr Wissen haben, zeigt ein Streifen die sechs Haltungen mit ihren Zahlen.

### how
bitte um eines mit <strong>atem</strong> im Canon-Chip oder in einem Dateimenü (der ganze Text — sein atem wird in der Fabula des Textes aufbewahrt), oder markiere eine Passage und klicke sie mit rechts an: <strong>atem der Auswahl</strong> gibt es auf der Leseseite und der Bearbeitungsseite, in einem wikisink-Artikel, im Hilfe-Center, in der Spezifikation und auf einer composure-Textseite. solange es liest, sagt die Karte das und bietet Abbrechen an. <strong>kopieren</strong> kopiert die Zeile (⇧-Klick kopiert alle vier Teile), <strong>an den Zwilling heften</strong> bewahrt das atem einer Passage samt ihrer Stelle im Zwilling des Textes auf, und <strong>Zwilling öffnen</strong> zeigt den Zwilling, in den ein atem des ganzen Textes geschrieben wurde. läuft kein Modell, zeigt die Karte ein Gerüst: Zeile und Fokus stammen aus den ersten Sätzen des Textes, Schub und Zug bleiben offene Fragen.

### ideas
- lies das atem eines Entwurfs, bevor du ihn abschickst. ist die Zeile nicht, was du gemeint hast, ist es der Entwurf auch nicht.
- hefte die atems der Schlüsselpassagen eines langen Stücks an, und du hast ein Rückgrat, an dem du überarbeiten kannst.
- vergleiche Schub und Zug im Argument eines anderen: in der Lücke dazwischen setzt dein Widerspruch an.

## footnotes
name: Fußnoten
path: (inside your markdown files)

### what
echte Fußnoten für Texte in Arbeit. <code>[^1]</code> im Fließtext schreiben und <code>[^1]: die Notiz selbst</code> unten in der Datei platzieren — in der Leseansicht erscheint jede Notiz als kleine Karte am Rand, an ihrer Markierung ausgerichtet. Karten sind direkt vor Ort bearbeitbar: umdrehen zum Bearbeiten, speichern oder abbrechen, fertig. die Datei auf der Festplatte bleibt schlichtes, portables Markdown.

### how
im Editor <code>[^]</code> tippen, und es wird automatisch zur nächsten Fußnotenzahl, oder den Fußnote-einfügen-Button der Werkzeugleiste an der Schreibmarke nutzen. eine neue Fußnote zwischen zwei bestehende setzen, und alles danach nummeriert sich selbst um, Definitionen inklusive. benannte Fußnoten wie <code>[^aside]</code> bleiben genau so, wie du sie geschrieben hast. eine Markierung ohne Definition zeigt eine leere Karte — hineinschreiben, und Speichern trägt die Definition für dich ein.

### ideas
- entwirf mit schnellen <code>[^]</code>-Markierungen und fülle die Texte später über die Randkarten.
- die Fußnotennummerierung bleibt sauber, egal in welcher Reihenfolge du schreibst — paginieren verlässt sich darauf, ein „textlich fertiger“ Text braucht also keinen Aufräumdurchgang.

## paginate
name: paginieren
path: (next to the markdown it came from)

### what
verwandelt einen fertigen Text in ein sauber gesetztes PDF — echte Seiten, Kapitel, die frisch beginnen, Fußnoten zusammengeführt, wo immer du sie willst (auf der Seite, am Ende jedes Kapitels, oder in einem abschließenden Fußnotenteil gesammelt). das Markdown bleibt das bearbeitbare Original; das PDF ist eine datierte Momentaufnahme daneben, z. B. <code>book-2026-08-23.pdf</code>.

### how
eine Markdown-Datei in der Leseansicht öffnen und den Paginieren-Button in der Werkzeugleiste drücken. eine Seitengröße wählen (Letter, A4, Taschenbuch … oder eigene), Hoch- oder Querformat, eine der mitgelieferten Schriften, einen Rand, und optional Seitenzahlen und lebende Kolumnentitel (dein Text oder der Kapitelname). 2-up setzt zwei Seiten pro Blatt; Booklet verschachtelt sie so, dass ein doppelseitiger Druck sich zu einem heftbaren Buch falzt. „PDF in enough holen“ fügt eine seitenweise Ansicht mit Pfeiltasten-Blättern und Vollbild hinzu. jedes exportierte PDF trägt heimlich sein eigenes Quell-Markdown mit sich, sodass der Reimport in ein Projekt den Text — Fußnoten inklusive — exakt wiederherstellt.

### ideas
- prüf einen Entwurf im Taschenbuchformat mit Anmerkungen am Kapitelende, bevor du dich für die endgültige Form entscheidest.
- druck ein Booklet eines kurzen Stücks: Booklet-Layout, halbes Letter-Format, das Ergebnis heften.
- schick jemandem das PDF; kommt es je ohne das Original zurück, stellt der Import das Markdown perfekt wieder her.

## composure
name: composure
path: rness/io/composure/

### what
die Leinwand, die immer hinter allem anderen liegt — die Grundschicht des Fensters, kein Modus, den du betrittst und wieder verlässt. eine <strong>Composure</strong> ist eine <code>.comp</code>-Datei: Kästen voller Geschriebenem (<em>Module</em>) und freihändige Tinte auf einer randlosen Fläche, über die du schiebst und zoomst. sie öffnet in jedem Browser als schlichte Seite, ganz ohne installiertes enough, weil die Datei selbst gewöhnliches HTML ist.

### how
die Werkzeugleiste läuft oben entlang: der Titel (umbenennen durch Hineintippen und Wegklicken), der Lese-/Bearbeiten-Schalter, die Werkzeuge, Rückgängig/Wiederherstellen, die Zoom-Gruppe, die Suche, das Kommentarpanel und das Composures-Menü. schieben mit zwei Fingern, mit gedrückter Leertaste oder der mittleren Maustaste; zoomen mit Pinch, ⌘-Scrollen, ⌘+ / ⌘− / ⌘0 oder „einpassen“. es gibt keinen Speichern-Button — alles wird geschrieben, während du arbeitest, und eine Composure, die du öffnest und nie anfasst, legt überhaupt keine Datei an. zoom weit genug heraus, und jedes Modul klappt auf seine <em>Schauseite</em> zusammen: sein Titel, so groß wie er passt, der Rumpf als Blindtext — sechzig Karten lesen sich dann als sechzig Titel.

### ideas
- halt eine Ebene je Projekt als die Karte, auf die du schaust, bevor du zu schreiben anfängst.
- ein <code>.comp</code>-Modul, das auf eine andere <code>.comp</code> zeigt, macht aus einer Ebene einen Einstieg in die Tiefe: ein Klick tauscht die Leinwand unter dir aus.
- markier eine Passage in einem Modul, und sie reitet mit deiner nächsten Nachricht an deinen Readvisor mit, eingerahmt und beschriftet.

## composure-modules
name: Module
path: (inside a .comp file)

### what
die Kästen auf einer Composure. ein <strong>Text</strong>-Modul ist Geschriebenes — Überschriften, Listen, Checklisten, Zitate, Links, Markierungen — mit so vielen Seiten darin, wie du willst. die anderen fünf zeigen auf etwas: auf eine <strong>Datei</strong> in diesem Projekt, einen <strong>wikisink</strong>-Artikel, einen <strong>Weblink</strong>, eine zwischengespeicherte <strong>Webseite</strong> oder ein <strong>Bild</strong>. ein zeigendes Modul zeigt beim Lesen eine lebende Vorschau, und ein Klick öffnet die Sache selbst.

### how
der Modul-hinzufügen-Button öffnet eine kurze Liste der sechs Arten. ist im Bearbeitungsmodus ein Modul ausgewählt, erscheint der Inspektor daneben: Hintergrundfarbe, Textgröße, Seiten, vor/zurück, das eigene Feld der jeweiligen Art (ein Dateiwähler, eine Artikelsuche, eine Adresse) und ein Kommentar-Button. ziehen zum Verschieben, an einem Griff ziehen zum Ändern der Größe, Pfeiltasten zum Anstupsen (mit Umschalt größere Schritte), Entfernen zum Löschen — mit Warnung vorweg, wenn Geschriebenes darin steht, und ⌘Z, um es zurückzuholen. Text, der über seinen Kasten hinauswächst, bietet dir eine neue Seite an, statt still weiterzuwachsen.

### ideas
- gib einem Modul einen Titel, und es behält seinen Namen, wenn du unter die Lesegröße hinauszoomst.
- die Farben <code>Tinte</code> und <code>klar</code> sind für Struktur — eine dunkle Karte für eine Überschriftenreihe, eine klare für eine Beschriftung, die gar keine Karte sein soll.
- lass ein Modul auf eine Datei zeigen, die du immer wieder öffnest; die Ebene wird zum Schreibtisch, auf dem die richtigen Papiere schon liegen.

## composure-tools
name: Werkzeuge
path: (the composure toolbar)

### what
vier Werkzeuge, und es gibt sie nur, solange du bearbeitest: der <strong>Zeiger</strong> (V) wählt aus, verschiebt, ändert Größen und zieht Auswahlrahmen auf; <strong>Text</strong> (T) setzt den Cursor in ein Modul; der <strong>Stift</strong> (P) zeichnet; der <strong>Radierer</strong> (E) wischt weg. Tinte sind freihändige Linienzüge, die auf der Fläche liegen, unter den Modulen — eine Notiz kann also über drei Karten laufen und ein Pfeil zwei verbinden.

### how
mit dem Stift zeichnest du einfach drauflos — die Linie wird geglättet und vereinfacht, sobald du loslässt. hältst du beim Ziehen <strong>Umschalt</strong>, bekommst du ein gerades Stück mit einer Pfeilspitze am Ende. der Radierer ist ein Kreis, der auf dem Bildschirm immer gleich groß bleibt, wie weit du auch herauszoomst; ziehst du ihn durch eine Linie, verschwindet das Stück unter dem Kreis und die beiden Enden bleiben als getrennte Striche zurück — ⌘Z setzt die Linie wieder in einem Stück zusammen. einen Strich hebst du mit dem Zeiger auf, indem du in seine Nähe klickst; der Inspektor bietet dann die fünf Tintenfarben, und Entfernen löscht ihn. Linien werden langsamer dünn, als die Zeichnung schrumpft, damit eine herausgezoomte Skizze immer noch als Skizze lesbar bleibt.

### ideas
- kringel die drei Karten ein, die zusammengehören, bevor du entscheidest, wie die Gruppe heißt.
- zieh mit Umschalt Pfeile zwischen die Module, um zu zeigen, was worauf folgt, und verschieb die Module dann; der Pfeil bleibt, wo du ihn gezogen hast, was meistens die ehrlichere Antwort ist.
- zeichne rot über eine Ebene, die du durchsiehst, und radier die Marken weg, wenn du sie erledigt hast.

## journal
name: Journal
path: rness/io/composure/

### what
ein Composure-Form zum Führen eines datierten Protokolls. ein Modul, ein Eintrag je Seite. öffnest du ein Journal, landest du auf der <em>heutigen</em> Seite, mit dem Cursor schon darin — und diese Seite steht nur im Arbeitsspeicher, bis du etwas schreibst, das Journal zu öffnen und es sich dann anders zu überlegen hinterlässt also nichts.

### how
schreib. der Eintrag speichert sich selbst, während du tippst, und gehst du, ohne ihn abzulegen, öffnet das Journal beim nächsten Mal wieder denselben unfertigen Entwurf. ist der Eintrag fertig, drück <strong>diesen Eintrag ablegen</strong>: die Seite wird mit dem Datum gestempelt und dauerhaft schreibgeschützt — enough weigert sich danach, sie zu ändern, und der Cursor geht nicht mehr hinein. das Ablegen bringt dich weiter auf eine frische Seite fürs nächste Mal. durch abgelegte Einträge zurückzublättern ist gefahrlos: eine Seite umzublättern, in die du nichts geschrieben hast, speichert überhaupt nichts. kommentieren kannst du abgelegten Text weiterhin — genau dafür legt man ihn ab.

### ideas
- leg am Ende einer Arbeitssitzung ab, nicht am Ende eines Tages; das Datum ist eine Tatsache, keine Frist.
- kommentier einen alten abgelegten Eintrag, wenn sich herausstellt, dass er falsch war — das Protokoll bleibt stehen, und der zweite Gedanke steht daneben.
- bitte deinen Readvisor, das Journal zu lesen, wenn du wissen willst, wohin eine lange Arbeit tatsächlich gegangen ist.

## scaffold
name: Scaffold
path: rness/io/composure/

### what
eine Composure-Form, in der du jedes Wort selbst schreibst. ein <strong>Scaffold</strong> ist eine Seite, ein Foliensatz oder ein Dokument, angelegt als Rahmen, jeder eine Seite oder eine Folie, die <em>Plecholder</em> halten: Kästen, die einen Plec in Klammern zeigen (was dieser Teil vermitteln muss) und eine Ziellänge, mit einem freien Feld für deinen Text. der Readvisor baut das Scaffold aus einem Plectrum und ändert einen Plec, ein Ziel oder das Layout, wenn du ihn bittest. in das Feld eines Plecholders schreibt er nie.

### how
diese Knöpfe erscheinen nur, solange ein Scaffold offen ist. das <strong>Auge</strong> liest es als das fertige Ding, ohne die Klammern. das <strong>Schloss</strong> sperrt das ganze Scaffold: danach ändert sich nichts mehr darin, und das Entsperren legt die nächste Version als neue Datei an und lässt diese Datei, wie sie ist. ist es gesperrt, liest <strong>prüfen</strong> Rechtschreibung, Grammatik und Behauptungen. jeder Befund sitzt an seinem Kasten, mit einer vorgeschlagenen Korrektur, die du annimmst oder ablehnst, und eine Behauptung, die nicht prüfbar ist, wird so markiert, nie als bestanden. der letzte Knopf sagt, was aus dem Scaffold wird (eine Seite, ein Foliensatz oder ein Dokument), und exportiert es in den Formaten dieses Dings. die Zahl daneben sagt, wie viele Kästen geschrieben sind. wähl einen Kasten, und der Inspektor zeigt seinen Namen, den Plec, das Ziel, was hineinkommt und was er im fertigen Ding ist. ein Kasten lässt sich nur innerhalb seines Rahmens verschieben und in der Größe ändern. jede Änderung, auch die an dem, was daraus wird, lässt sich mit ⌘Z rückgängig machen.

### ideas
- markier einen Kasten als geschrieben, wenn du mit ihm fertig bist; die Zahl sagt dir, was noch fehlt.
- frag den Readvisor über sein Kontextmenü nach einem einzelnen Kasten: er antwortet im Chat und lässt deine Wörter in Ruhe.
- exportier einen Foliensatz als PPTX, um ihn anderswo zu gestalten, und als PDF für die fertige Fassung.

## readvisor-panel
name: Readvisor-Panel
path: (the right-hand panel)

### what
das Gespräch, in einer eigenen Spalte neben dem, woran du gerade arbeitest. dein <strong>Chef-Readvisor</strong> steht namentlich oben, daneben alle anderen Readvisors, die du eingeschaltet hast — im gewöhnlichen Gespräch antworten sie als eine Stimme, die aus all diesen Blickwinkeln schöpft.

### how
⌘/ öffnet und schließt es; ⇧⌘/ gibt ihm das ganze Fenster, und ⌘/ holt es zurück. es sitzt neben der Leinwand oder neben jedem offenen Modus, du musst also nie schließen, was du gerade liest, um danach zu fragen. markier Text — in einem Dokument, in einem wikisink-Artikel, in einem Composure-Modul — und über dem Nachrichtenfeld erscheint ein Chip, der genau zeigt, was gleich mitgeht; das × wirft ihn weg. endet ein Zug, während das Panel geschlossen ist, erscheint ein Punkt auf seinem Button in der oberen Leiste.

### ideas
- lass es angedockt, während du schreibst, und frag nebenbei; es ist ein Kollege am Nachbartisch, kein Fenster, das du öffnest.
- häng eine Auswahl an, statt sie zu beschreiben — die genauen Worte gehen hinüber, eingerahmt, mit der Angabe, woher sie stammen.
- gib ihm das ganze Fenster, wenn du eine lange Antwort in Ruhe lesen willst, und dock es danach wieder an, um damit zu arbeiten.

## council
name: Rat
path: (a composure whose form is council)

### what
mehrere Readvisors und du, die reihum über eine Sache nachdenken, schriftlich, auf der Leinwand. ein Rat ist eine gewöhnliche Composure mit dem Auftrag oben und einer Karte je Beitrag darunter, je Sprecher eingefärbt und mit Namen und Zugnummer überschrieben. die Beiträge gehören dem Rat: du kannst sie verschieben, umfärben, übertuschen und kommentieren, aber nicht umschreiben.

### how
füll den Auftrag des Rates aus — Eingabe, Parameter, Einschränkungen, gewünschtes Ergebnis —, hak ab, wer im Raum ist, gib jedem einen einzeiligen eigenen <em>Auftrag</em>, wenn er für etwas Bestimmtes hier ist („hütet die Kontinuität“, „vertritt die Leserin“), setz die maximale Rundenzahl und drück einberufen. dann treib ihn an: <em>nächster Zug</em> nimmt einen Beitrag, <em>eine Runde laufen lassen</em> geht einmal herum, <em>bis zum Ende laufen lassen</em> läuft bis zur Rundengrenze, <em>anhalten</em> stoppt ihn, <em>abschließen</em> bittet den Chef um die Entscheidung. das Eingabefeld unten gehört dir: was du sagst, nimmt den nächsten Platz, ohne jemandem seinen Zug zu kosten, und ein dort getipptes <code>/pal</code> schickt eine einzige destillierte Frage hinaus zum Cloud-Modell und bringt die Antwort als Beitrag zurück. der Abschluss schreibt, was der Rat entschieden hat, in der Form, die du gewählt hast — als hervorgehobene Karte, als Markdown-Datei an einem Pfad deiner Wahl oder als ganze neue Composure aus Karten neben dieser — und exportiert das Protokoll nach <code>rness/knowledge/councils/</code>. ein abgeschlossener Rat lässt sich <em>erneut einberufen</em>: ein neuer Rat mit demselben Raum, denselben Aufträgen und dem, was dieser entschieden hat, als Ausgangspunkt.

### ideas
- gib einem Readvisor den Gegenentwurf und finde heraus, ob er den Kontakt mit den anderen übersteht.
- ein Auftrag ist der billigste Weg, um zu verhindern, dass drei Readvisors dasselbe auf drei Arten sagen.
- setz das Ergebnis auf ein Dokument, wenn die Entscheidung die Leinwand als zitierbare Datei verlassen soll, und auf eine Composure, wenn du die Gestalt der Entscheidung willst statt ihrer Absätze.
- sag selbst etwas, sobald ein Rat anfängt, im Kreis zu gehen; ein Einwurf ist billiger als noch eine Runde.
- beruf erneut ein, statt neu anzufangen, wenn die Antwort richtig war, aber noch nicht fertig.

## chief-readvisor
name: Chef-Readvisor
path: (the name on every reply)

### what
der eine Readvisor, mit dem du immer sprichst. er hat einen Namen — ab Werk Ed —, und dieser Name zeichnet jede Antwort im Gespräch, steht oben im Readvisor-Panel und spricht als Erster in einem Rat. der Name ist global: einer je Rechner, neben deinem Thema und deiner Oberflächensprache aufbewahrt statt in irgendeinem einzelnen Projekt.

### how
drück den Umbenennen-Button neben dem × in dieser Kopfzeile, tipp einen neuen Namen und speichere. 1 bis 24 Zeichen: Buchstaben und Ziffern, dazu Leerzeichen, Bindestrich, Apostroph und Punkt, in welcher Schrift du willst. jede Stelle, die den Namen zeigt, zieht sofort nach, ohne Neuladen. ein Rat, der schon gesprochen hat, behält den Namen, mit dem seine Beiträge gezeichnet sind — Beiträge werden namentlich zugeordnet, und eine Umbenennung mittendrin läse sich wie zwei verschiedene Personen.

### ideas
- nimm etwas, das du auch laut sagen würdest; du wirst es den ganzen Tag lesen.
- benenn um, bevor du einen Rat einberufst, nicht währenddessen.

## pal
name: pal
path: (the OPRO-API model slot)

### what
eine Frage, hinausgeschickt, offen sichtbar. ein <strong>pal</strong> ist das Cloud-Modell, das du im OPRO-API-Slot ohnehin schon eingerichtet hast, einmal erreicht, von Hand, aus einem Zug heraus, der sonst vollständig lokal ist. es gibt keine pal-Einstellung, kein pal-Konto und keinen zweiten Schalter: funktioniert der Cloud-Slot, funktioniert ein pal, und wenn nicht, ist die übliche Erklärung des Brokers die ganze Geschichte. <code>/pal</code> zu tippen <em>ist</em> die Zustimmung — es gibt keinen Bestätigungsschritt, denn ein Bestätigungsschritt, der jedes Mal erscheint, ist ein Knopf, den man zu klicken lernt. an seine Stelle tritt, dass dir der Prompt, der diesen Rechner verlässt, Wort für Wort gezeigt wird, vor der Antwort, jedes Mal, live und nach einem Neuladen.

### how
beginn eine Nachricht mit <code>/pal</code>, und der Rest davon ist die Frage: <code>/pal was ist der Stand der Technik bei Spracherkennung auf dem Gerät?</code>. tipp <code>/</code> als erstes Zeichen, und über dem Eingabefeld erscheint eine Hinweiszeile, die das Modell nennt, das erreicht würde; Tab oder ein Klick vervollständigt es, und wenn der Cloud-Slot zu ist, gräut sich die Zeile aus und sagt, warum. dein Readvisor denkt die Sache dann erst hier durch — sein eigenes Wissen, die Dateien in diesem Projekt, die Wiki-Werkzeuge —, arbeitet heraus, was er lokal wirklich nicht klären kann, schickt <strong>einen</strong> verfeinerten Prompt und antwortet dir mit seiner eigenen Stimme und sagt dabei, welche Teile vom pal kamen. ein Aufruf je <code>/pal</code>-Nachricht. derselbe Befehl funktioniert im Eingabefeld eines Rats, wo der Chef den Auftrag und das ganze Protokoll zum Prompt destilliert; die Antwort landet als grauer Beitrag, dessen erste Zeile wegfaltet, was hinausgegangen ist.

### ideas
- häng <code>:online</code> ans Ende der Modell-ID in den OpenRouter-Einstellungen — <code>anthropic/claude-sonnet-4.5:online</code> — und dein pal antwortet mit dem Web vor sich. das kostet extra je Suche, und es ist die Abhilfe für ein Modell, das auf seinem Trainingsstand eingefroren ist.
- heb es für das auf, was ein lokales Modell nicht haben kann: die Nachrichten dieser Woche, eine letzten Monat veröffentlichte Bibliothek, eine zweite Meinung zu einer Ermessensfrage, die du schon entschieden hast.
- lies die ausgehende Blase, bevor du die Antwort liest. sie ist der einzige Ort, der genau zeigt, was hinausgegangen ist, und sie ist mit Absicht da.

## agentmode
name: agentenfrei
path: ~/enough/config/ui.json → agent_free

### what
ein Schalter für den ganzen Rechner. <strong>freier Agent</strong> ist, wie enough schon immer gearbeitet hat: ein Modell läuft, dein Readvisor liest neben dir mit, Räte tagen, Skills und Paradigmen prägen die Antworten. <strong>agentenfrei</strong> heißt gar keine KI — kein Modell startet, und alles, was eines braucht, tritt beiseite: das Readvisor-Panel und sein Schalter, der Auswahl-Chip, „deinen Readvisor fragen“, die kurze Einführung, die Paradigmen, Readvisors und Skills in der Seitenleiste, Räte und <code>/pal</code>. was bleibt, gehört dir, um von Hand damit zu arbeiten: composure, das Wörterbuch, wikisink, canon, Konvertieren, Paginieren, girraph und merirmaid, der cosm-Betrachter und der Dokumentbetrachter mit dieser Hilfe darin.

### how
schieb ihn im UI-Fenster, neben der Sprache, oder im Modell-Fenster, wo es derselbe Schalter ist. die Beschriftung wechselt mit: <em>freier Agent</em>, wenn er aus ist, <em>agentenfrei</em>, wenn er an ist, und das Abzeichen in der oberen Leiste sagt <em>agentenfrei</em>, solange er an ist. einschalten hält das Modell sofort an; ausschalten startet es wieder auf dem gewohnten Weg, und das Modell-Fenster zeigt, wie es lädt. solange er an ist, kannst du Modelle weiter installieren und löschen, aber zu keinem wechseln. die Import-Leiste von canon lässt dich Quelle, Tiefe und Grenzen bestätigen und holt dann selbst, und dekompilieren, atem und kompilieren gehen weiterhin — nach Regeln, als agentenfrei beschriftet. die Wahl steht in <code>~/enough/config/ui.json</code>, und jedes Projekt öffnet sich so, wie du es verlassen hast.

### ideas
- schalt ihn ein, wenn der Rechner seinen Arbeitsspeicher für etwas anderes braucht: ein Projekt öffnet sich in Sekunden, ohne ein 5–17-GB-Modell zu laden.
- schreib einen ersten Entwurf agentenfrei, dann schieb den Schalter zurück und frag deinen Readvisor, was er davon hält.
- im Flugzeug oder überall, wo lieber nichts im Hintergrund laufen soll, ist agentenfrei die ehrliche Einstellung.

## thym
name: ausführen mit…
path: *.thym → a plan, a run, a trace

### what
<strong>thym</strong> ist die kleine Sprache, in der die Programme von enough geschrieben sind. ein <strong>Programm</strong> ist eine <code>.thym</code>-Datei, die Schritt für Schritt sagt, was mit einem Text geschehen soll — ihn in seine Fabula zerlegen, messen, wie er geschrieben ist, ihn verpacken — und warum. jeder Schritt nennt einen Handgriff; ein Schritt, der das Modell fragt, trägt eine gefüllte Raute, und seine Antwort wird gegen den Vertrag des Handgriffs geprüft, bevor irgendetwas behalten wird. ein Programm ist auch ein Dokument: öffne eine <code>.thym</code>-Datei, und du liest sie in den drei Dichten — ihr Warum und ihre Schritte als Einzeiler (atem), so wie geschrieben (short) oder als Karten, unter jedem Schritt seine Verträge (fabula).

### how
<strong>ausführen mit…</strong> steht im Option-Klick- und im Shift-Klick-Menü eines Textes, auf der Karte einer canon-Datei und auf der eines Programms. wähl ein Programm — zuerst die dieses Projekts, dann die von canon, dann die mit enough mitgelieferten; eines, das nicht kompiliert, ist ausgegraut, mit dem Grund — und sein <strong>Plan</strong> erscheint, bevor irgendetwas läuft: wie viele Knoten, wie viele davon ein Modell fragen und ob es auf diesen Rechner passt. <strong>ausführen</strong> startet es; die Karte folgt ihm Knoten für Knoten, und du kannst abbrechen. wenn es landet, öffnet sich seine <strong>Spur</strong> im cosm-Betrachter, eine Karte pro Knoten mit jeder Prüfung und ihrem Urteil, und was es gemacht hat, liegt im Baum neben dem Text (<code>notes.package.cosm</code> und <code>notes.thym/</code> bei einem Paket). agentenfrei werden nur Programme angeboten, in denen kein Schritt ein Modell fragt, und eine Zeile sagt, wie viele weggelassen wurden.

### ideas
- lies den Plan eines Programms, bevor du es auf einen langen Text loslässt: die Kostenzeile sagt dir, wie oft das Modell gefragt wird.
- ein Programm, das nichts fragt, läuft in einem Augenblick, agentenfrei oder nicht: <code>words</code>, <code>count</code> und <code>cut</code> brauchen nie ein Modell.
- ein abgelehnter Lauf ist kein kaputter: seine Spur sagt, welcher Schritt ihn angehalten hat und warum, und nichts von dem, was er gerade machte, wurde behalten.
- Abschnitt 13.4 des Hilfe-Centers hat das Ganze: die Programme, die mit enough kommen, die Spur und die zehn Skalen.

## package
name: Paket
path: *.package.cosm · *.thym/

### what
ein <strong>Paket</strong> ist ein Text, der das Haus mit dem verlässt, was ihn beschreibt: der Text genau so, wie er geschrieben wurde, seine Fabula (sein Zwilling), der Morph des Autors, wenn es einen gibt — wie der Text auf zehn Skalen von der schlichtesten Folgerung aus derselben Fabula abweicht — und sein Kontext. ein Paket gibt es in zwei Formen nebeneinander: eine Datei, <code>notes.package.cosm</code>, die reist, und einen Ordner, <code>notes.thym/</code>, den du Datei für Datei öffnen kannst. sein Katalog listet jede Datei mit ihrer Prüfsumme auf, nennt das Programm und den Lauf, die es gemacht haben, und nennt den Autor nie, es sei denn, der Text tut es.

### how
öffne eine der beiden Formen, und der cosm-Betrachter zeigt die Karte des Pakets: was es enthält (in der Ordnerform jede Datei ein Link), womit es gemacht wurde und wann, <strong>den Text öffnen</strong> und <strong>lesen durch…</strong>, das den Text in einem Morph deiner Wahl neu fasst — dem eigenen des Pakets, damit du ihn auf die Art des Autors liest, einem von deinen oder dem Null-Morph. der Text darin wird nie angerührt. <code>publish-story</code>, eines der mit enough mitgelieferten Programme, legt neben jeden Text, auf dem du es ausführst, ein Paket. <strong>packen…</strong> macht auf einem Text, dessen Fabula aktuell ist, eines nach Regeln, ohne das Modell zu fragen, und kann es auch versiegeln, mit einem Schlüssel, den du genau einmal siehst und den nichts aufbewahrt; <strong>auspacken…</strong> prüft bei jeder Form eines Pakets zuerst jede Prüfsumme, schreibt den Text und seinen Zwilling wieder daneben und fragt nach dem Schlüssel, wenn das Paket versiegelt ist.

### ideas
- schick die einzelne Datei: alles, was ein Leser braucht, um den Text auf seine Art zu lesen, steckt darin.
- öffne <code>morph.cosm</code> in der Ordnerform, um die zehn Skalen des Autors zu sehen, mit den Sätzen, die jede davon bewegt haben.
- die Prüfsummen sind da, damit ein Leser erkennen kann, dass der Text der ist, der verpackt wurde.
- Abschnitt 12.6 des Hilfe-Centers sagt, was ein Paket enthält, wie ein versiegeltes seinen Schlüssel hütet und was das Auspacken zuerst prüft.

## reading
name: Lesart
path: *.read-*-YYYY-MM-DD-HHMM.md

### what
eine <strong>Lesart</strong> ist der Text eines anderen, durch einen Morph neu gefasst, eine Folgerung aus seiner Fabula — deinen, den des Autors oder den Null-Morph —, auf deinem Rechner, als neue Datei neben dem Text. sie ist doppelt gekennzeichnet: <code>read_through:</code> ganz oben und eine Fußzeile am Ende: <em>a reading of notes.md through plain-letter, made here on … ; the text stands unchanged</em>. das Band unter dem Kopf der Leseansicht zeigt diese Kennzeichnung, solange die Lesart offen ist, auf beiden Seiten und in beiden Größen, und es lässt sich nicht wegklicken: eine Lesart gibt sich nie als der Text aus.

### how
fordere eine an mit <strong>lesen durch…</strong> auf einem Paket oder auf einem Text, der eine Fabula hat; wähl einen Morph, und die Lesart öffnet sich, sobald sie geschrieben ist, als <code>notes.read-plain-letter-2026-11-01-1042.md</code> (mit <code>-2</code>, <code>-3</code>, wenn es aus dieser Minute schon eine gibt). eine Lesart braucht ein Modell — <code>read</code> hat keinen Ersatz nach Regeln —, darum sagt die Karte agentenfrei genau das und liest nichts. die Lesart einer Lesart wird abgelehnt: eine Lesart liest eine Fabula, und eine Lesart ist eine Folgerung aus einer.

### ideas
- lies einen dichten Bericht durch den Null-Morph, um genau zu sehen, was er behauptet, eine Aussage pro Satz.
- lies einen Brief durch deinen eigenen Morph, um zu hören, wie du es gesagt hättest, und geh dann zurück zum Original.
- behalte die Lesarten: jede nennt ihren Morph und ihren Tag, so kannst du die Lesarten eines Textes nebeneinanderlegen.
- Abschnitt 12.6 des Hilfe-Centers hat die Lesarten und ihre Kennzeichnung; Abschnitt 13.4 hat die Morphs, durch die sie gefasst werden.

## thym-editor
name: ein Programm, während du es schreibst
path: *.thym in the editor

### what
öffne eine <code>.thym</code>-Datei im Editor, und ein Streifen unter der Werkzeugleiste sagt jedes Mal, wenn du innehältst, was der <strong>Compiler</strong> daraus macht: <em>es kompiliert</em>, oder die Zeile, die er ablehnt, die Prüfung, die abgelehnt hat, und die eigenen Worte des Compilers, die die Anweisung nennen und, wo eine bekannt ist, die Abhilfe. er sagt auch, welche Grammatik die erste Zeile verlangt — <code>thym 0</code> oder <code>thym 1</code>, und was ein Programm in <code>thym 0</code> sagen muss, um ein Wort von <code>thym 1</code> zu nutzen — und, sobald es kompiliert, was das Programm nimmt, was es liefert und wie viele seiner Schritte ein Modell fragen. die Prüfung liest nur: nichts läuft, und kein Modell wird gefragt.

### how
<kbd>F8</kbd> setzt die Schreibmarke auf die Zeile, die der Compiler nennt, die ganze Zeile markiert; <kbd>shift</kbd>+<kbd>F8</kbd> geht zurück. <strong>die Handgriffe…</strong> öffnet Thym zur Hand, wo <strong>einsetzen</strong> einen Aufruf an die Schreibmarke schreibt. <strong>planen und ausführen…</strong> öffnet ausführen mit… für dieses Programm: Plan und Lauf lesen die Datei wie gespeichert, also speichere zuerst, um zu planen, was du siehst. ein mitgeliefertes Programm wird nie dort bearbeitet, wo es liegt: kopiere es ins Projekt (von seiner Seite oder aus den Programmen zum Anfangen) und ändere die Kopie.

### ideas
- schreib zuerst die Versionszeile: <code>thym 1</code> öffnet Ordner, sammelnde Schleifen, <code>keeps</code>, <code>depth</code> und mehrere Ausgaben.
- lass eine Ablehnung stehen und lies sie ganz: sie sagt, welche Anweisung, und meist, was stattdessen zu schreiben ist.
- halte ein Programm klein und plane es an einer echten Eingabe, bevor du ihm einen langen Lauf anvertraust.
- Abschnitt 13.6 des Hilfe-Centers hat den Streifen und Thym zur Hand; Abschnitt 13.5 hat, was `thym 1` öffnet.

## thym-moves
name: Thym zur Hand
path: the moves, and the programs to start from

### what
<strong>die Handgriffe</strong> sind alle Schritte, die ein Programm aufrufen darf, aus den Deklarationen, die der Compiler liest: jeder mit seiner Signatur (was er nimmt, seine Wörter wie <code>as</code>, <code>with</code>, <code>to</code>, und was er liefert), ob er ein Modell fragt, den Prüfungen, die sein Vertrag hält, seinem Gerüst für einen Lauf nach Regeln, dem Format, das ihn deklariert, und ob nur <code>thym 1</code> ihn sieht. sie sind nach diesem Format gruppiert und nach jedem ihrer Wörter durchsuchbar. <strong>Programme zum Anfangen</strong> sind die mit enough mitgelieferten, jedes mit seiner <code>why:</code>-Zeile.

### how
tippe in die Suche, um die Liste einzuengen; <kbd>↓</kbd> geht von der Suche zur Schaltfläche des ersten Handgriffs. ist ein Programm im Editor offen, schreibt <strong>einsetzen</strong> einen Aufruf des Handgriffs an die Schreibmarke und markiert seinen ersten Operanden, damit du ihn umbenennst. <strong>lesen</strong> öffnet ein mitgeliefertes Programm als Dokument; <strong>in dieses Projekt kopieren, um es zu ändern</strong> schreibt eine Kopie, die dir gehört, nach <code>programs/</code> und öffnet sie im Editor, und die mitgelieferte Datei bleibt, wie sie ist.

### ideas
- such nach dem Namen einer Prüfung, um die Handgriffe zu finden, die sie halten.
- wechsle zu <code>thym 0</code>, um zu sehen, was ein älteres Programm aufrufen darf.
- fang mit dem mitgelieferten Programm an, das dem am nächsten kommt, was du willst, und ändere eine Kopie.
- Abschnitt 13.6 des Hilfe-Centers hat die Handgriffe und die Programme zum Anfangen.

## stp-mode
name: der Modus Solution To Problem
path: probability-manager + girraph-merirmaid

### what
die Zeile unter den Readvisors und den Skills, die sagt, wie es um Solution To Problem steht. der Modus ist an, wenn der Readvisor <strong>probability-manager</strong> und der Skill <strong>girraph-merirmaid</strong> beide an sind; dann bekommt dein Readvisor die Werkzeuge, die ein Problem ändern, und das Panel einer Karte bekommt die Leiste <strong>Karte · Optionen · Chancen</strong>.

### how
schalte beide in der Seitenleiste an; ist nur einer an, bittet die Zeile um den anderen. der Modus braucht ein Kontextfenster von 16k Tokens oder mehr: bei einem kleineren sagt die Zeile das, und eine Nachricht, die du schickst, geht nicht an das Modell.

### ideas
- ist der Modus aus, zeigt eine Karte mit einem Problem daneben ihre drei Schritte trotzdem, nur zum Lesen.
- Abschnitt 22.1 des Hilfe-Centers hat die zwei Schalter und das 16k-Fenster.

## stp-steps
name: Karte · Optionen · Chancen
path: plan.girraph → plan.stp.cosm

### what
die drei Schritte von Solution To Problem, daneben die <strong>Stufe</strong> des Problems. <strong>Karte</strong> ist der Baum des girraph, mit einer Zeile, die sagt, ob du ihn bestätigt hast. <strong>Optionen</strong> stellt die Wege durch die Karte nebeneinander; die erste ist immer <strong>So wie es ist</strong>. <strong>Chancen</strong> hält, was hineingeht (Messlatten, Schätzungen, Verknüpfungen, bekannte Zahlen), neben dem, was herauskommt (der Lauf, die Entscheidung, die Lösung).

### how
klick auf einen Schritt, um dorthin zu gehen. zuerst <strong>Karte bestätigen</strong>: vorher wird keine Option geschrieben. eine <code>.stp.cosm</code>, im Baum geöffnet, öffnet ihre Karte bei Chancen.

### ideas
- ist der Modus aus, sind die Schritte nur zum Lesen: alles ist zum Ansehen da.
- Abschnitt 22.2 des Hilfe-Centers hat die drei Schritte.

## stp-estimates
name: Schätzungen
path: plan.stp.cosm

### what
deine Spannen, eine Zeile für jede unsichere Größe: <strong>niedrig · Mitte · hoch</strong>, gelesen als 1 von 10 darunter, die Hälfte, 1 von 10 darüber. die Markierung einer Zeile ist <strong>gegeben</strong>, ein Wert, der deiner ist, oder <strong>angenommen</strong>, einer, den dein Readvisor vorgeschlagen hat. eine an Daten angepasste Schätzung zeigt das Niedrig, die Mitte und das Hoch, die der Lauf nimmt, und an wie viele Werte sie angepasst ist; eine beobachtete sagt statt einer Markierung, woher ihre Daten kommen.

### how
<strong>Angeben</strong> schreibt eine Spanne, <strong>Ändern</strong> ändert eine, und <strong>Annehmen</strong> macht einen angenommenen Wert zu deinem. eine über Daten gespeicherte Spanne ersetzt sie, und das Panel fragt vorher.

### ideas
- eine Schätzung kann nur unter einer Option gelten: sie sagt, unter welcher.
- Abschnitt 22.3 des Hilfe-Centers hat Messlatten, Schätzungen, Verknüpfungen und bekannte Zahlen.

## stp-run
name: Ausführen
path: plan.stp.cosm

### what
<strong>Ausführen</strong> lässt jede Option auf denselben Durchgängen laufen und sagt, was es war: die Durchgänge, das Datum, wie viele Schätzungen angenommen waren. das Raster stellt die Optionen gegen die Messlatten, jede Zelle die <strong>Chance</strong>, die Messlatte zu bestehen. eine geöffnete Option zeigt ihre Spanne und unter <strong>bewegt es am meisten</strong>, was sie am stärksten bewegt; <strong>als Nächstes zu fragen</strong> nennt die Schätzungen, deren Antworten am häufigsten ändern würden, welche Option vorn liegt.

### how
drück <strong>Ausführen</strong>, oder <strong>Erneut ausführen</strong>, wenn das Panel sagt, dass der Lauf veraltet ist. eine Option, die nach einem Lauf dazukam, sagt <strong>Noch nicht ausgeführt</strong>, bis sie gelaufen ist.

### ideas
- dieselbe Datei, erneut ausgeführt, gibt dieselben Zahlen.
- Abschnitt 22.4 des Hilfe-Centers hat den Lauf.

## stp-decision
name: Entscheidung · Lösung
path: plan.stp.cosm

### what
die Entscheidung liegt bei dir: das Panel wählt nie. eine festgehaltene Entscheidung sagt, was du gewählt hast, vor welchen Optionen, warum und was sie ändern würde. <strong>Festlegen</strong> macht ihre Option zur <strong>Lösung</strong> des Problems.

### how
<strong>Entscheidung festhalten</strong> öffnet ihr Formular; ein Wert, den du unter <strong>Weil</strong> in Ziffern schreibst, muss einer sein, den der Lauf zeigt. <strong>Festlegen</strong> fragt noch einmal, und eine festgelegte Entscheidung wird nie ein zweites Mal festgelegt.

### ideas
- schreib hinein, was sie ändern würde: darauf heißt es achten.
- Abschnitt 22.5 des Hilfe-Centers hat die Entscheidung und das Festlegen.

## fabulaw
name: eine Fabulaw
path: *.fabulaw.cosm

### what
der Kopf, den eine Fabulaw im cosm-Betrachter bekommt, nach Regeln gezeichnet, ohne Modell: die Grenzen, die Uhr und die Zählungen der Kontinuität; ihre Lücken, die offenen zuerst; ihre Konflikte, die nicht beigelegten zuerst; was für eine Partei gilt, nach Rang, mit ihrem residualen Gesetz zuletzt; und die Ränge der Reihe nach. <strong>das Regelwerk zeigen</strong> zeigt das Regelwerk, wie enough es aus der Datei zusammenstellt, nur zum Lesen.

### how
wähl eine Partei, und hak die Orte und Zeiten an, auf die du sie eingrenzen willst, um jedes Gesetz zu sehen, das für sie gilt. das Regelwerk ist das dieser Partei, wenn eine gewählt ist, und das ganze, wenn keine gewählt ist. alles Genannte verlinkt auf seine Karte.

### ideas
- ein Regelwerk ist eine Lesart des Gesetzes, keine Rechtsberatung, und sagt das in seiner ersten Zeile.
- Abschnitt 12.12 des Hilfe-Centers hat die Fabulaw und ihr Regelwerk.
