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
your local, offline copy of (a slice of) english wikipedia — a single Kiwix ZIM archive read in place, never extracted, so the file manager only ever shows articles you explicitly save. the 🚰 button opens a browser-style reader with full-text search, cross-links, a random-article die, a readvisor chat pill, comments, and a single <strong>save button</strong> whose flyout offers two destinations (this project's <code>wiki/</code>, or the global <code>~/enough/canon/wiki/</code> volume shared across projects). your readvisors can search and read the whole archive through their wiki tools.

### how
first click of 🚰 runs the setup wizard: pick a size (top-1M-articles no-images ≈ 16 GB is the default; full english ≈ 49 GB; smaller options too), pick a storage folder (external drives work), confirm, and let the resumable download run — pause, quit, resume anytime. you can keep <em>several installs</em> in different places (say, the full archive on an external drive plus a small one on the internal disk) and switch between them in the ⚙ installs list; if a drive is detached, its install just shows as unreachable until the drive returns. once installed, ask your chief readvisor to run a <strong>wikisink</strong> to refresh your saved/commented ("watched") articles from live wikipedia and get a report: watched-article changes, edit spikes, pageview movers &amp; losers, and suspicious deletions. the 🛡 button on any article is the <em>deletion override</em>: keep your local copy forever, excluded from updates. ⚙ opens the installs manager, including base-archive replacement when a newer snapshot ships. you don't have to go looking for that: when a newer build of your flavor exists, a small pill appears in the reader toolbar (<code>newer snapshot: date · size</code>) — click it, confirm the size, and the same in-place upgrade runs, downloading first and swapping in only when it's done. the check happens at most once a day, never blocks the reader, and stays silent when you're offline.

### ideas
- save the articles a project leans on into its <code>wiki/</code> folder — full-fidelity copies that open back in the reader, each with a CC BY-SA attribution manifest built in.
- comment on claims you doubt, then run a wikisink later — comments survive article updates (re-pinned or orphaned, never lost) and commented articles are watched automatically.
- when a wikisink report flags a suspicious deletion (deleted for "notability" rather than quality — the classic case), open the article and hit 🛡 before the next base-archive swap.

## project-wiki
name: wiki/
path: wiki/

### what
wikipedia articles saved into this project from the wikisink browser (the save button → "this project"). each save is a folder: <code>article.html</code> (the article exactly as the archive had it — click it to read in the wikisink viewer, full fidelity, infoboxes and all) plus <code>_manifest.md</code> (source URL, CC BY-SA license, retrieval date, origin).

### how
created automatically on your first project-level save — no setup. wikisink update runs treat everything here as <em>watched</em>: refreshed from live wikipedia and reported on. re-saving an article overwrites the folder with the freshest copy; to remove one, hover its folder in the tree a moment and click the 🗑 that appears. saved copies aren't meant to be hand-edited — they'd drift out of sync with the archive. (the save button's other choice saves to the global <code>~/enough/canon/wiki/</code> volume instead, shared across all projects.)

### ideas
- saved articles open in the reader even when the archive's drive is detached — they're your offline-offline copies.
- your readvisors read articles through their wiki tools (clean text extraction), so they can ground themselves on saved and archived articles alike.
- wikipedia text is CC BY-SA: if part of an article ends up in something you publish, the manifest has everything you need for attribution.

## wiki-comments
name: comments
path: ~/enough/wikisink/comments/

### what
google-docs-style comments on wikipedia articles — highlight text and hit 💬, or use the toolbar 💬 to pin a comment to a paragraph. threads support replies and resolve/reopen. comments attach to the <em>article</em>, not to any saved file, so they follow the article whether it's saved, merely browsed, updated, or even deleted from live wikipedia.

### how
select text in the wikisink reader → 💬 comment. anchoring degrades gracefully when articles change: exact text match first; if the quoted text was edited away, the comment re-pins to its paragraph (marked "re-pinned"); if the paragraph is gone too it survives as "orphaned" in the panel. nothing is ever deleted automatically. commenting on an article adds it to the watched set for wikisink updates.

### ideas
- comment on statistics or claims likely to change — after a wikisink run, re-pinned comments are a signal that exact spot was edited.
- ask your chief readvisor about a highlighted passage via 🤖 in the selection popup — the passage is quoted into the chat automatically.

## paradigm-active
name: paradigm
path: rness/active-paradigm

### what
the reasoning frameworks your readvisors are working in right now. one paradigm is always on, and up to three can be on together; click ● to turn one on or off. one paradigm alone rides in full in the system prompt every turn; two or three together ride one text written for that combination (a metaparadigm), or, where nobody wrote one, a text enough composes from the opening of each, and the list says so. your chief readvisor also sees a brief catalog of the other available paradigms, so they can suggest (or make) a change when the work would benefit from one.

### how
click ● next to a paradigm to turn it on or off for this project. a fourth is refused until you turn one off, and the last one on stays on until you turn another on. the set is recorded in <code>rness/active-paradigm</code>, one name a line; a change your chief readvisor makes happens by writing that file too, and takes effect on the next turn. some paradigms have faces, parts kept only while a skill is on: the note under the list names the face that rides. add new paradigms by dropping a markdown file into <code>~/enough/defaults/paradigms/</code> (or into your project's <code>rness/paradigms/</code> for project-local ones). a YAML frontmatter block at the top — <code>name:</code> and <code>description:</code> — tells your readvisors what the paradigm is for.

### ideas
- Paradigms available in this project: {{paradigms-list}}
- write a paradigm for a distinct mode of work (research vs. writing, exploration vs. execution) and switch between them as the day unfolds.
- a paradigm description is essentially "when should I use this" — write it for your chief readvisor's benefit, since that's the signal they read to recommend switching.

## requests
name: requests/
path: rness/requests/

### what
persistent task and sub-task containers. each request is a markdown file capturing the goal of your request, your chief readvisor's reasoning so far, and a continuation block so work can resume across context resets — these are the unit of long-running effort in enough. they are also helpful to continue work if you hit a context window. completed requests live alongside the active ones in <code>rness/requests/done/</code>.

### how
new requests appear in <code>rness/requests/</code> automatically as you and your chief readvisor work — click any file in the project tree to view it in the file panel. from there you can <em>mark done</em> (the file moves to <code>rness/requests/done/</code>) or <em>customize</em>. to start a request manually, drop a markdown file into <code>rness/requests/</code> with a brief goal at the top.

### ideas
- treat a request as a long-running project — break a vague intent into one and let your chief readvisor flesh it out across multiple sessions.
- browse <code>rness/requests/done/</code> as a journal of what you've actually completed — it's the most honest record of the work you and your chief readvisor have actually shipped.
- at context window auto-reset checkpoints, your chief readvisor writes a Continuation block to the active request — read it before resuming if you want to redirect.

## skills
name: skills
path: rness/skills/

### what
per-project toggle switches for skills — units of focused capability symlinked from <code>~/enough/defaults/skills/</code>. active skills add vocabulary, recipes, or behaviors your readvisors will reach for during conversation. skills enough ships are <em>trusted</em> and toggle instantly; anything else under <code>rness/skills/</code> — downloaded, gifted, or written for you by your own chief readvisor — is <em>untrusted</em> until it's been read, and the first time you switch it on, enough audits it before a word of it reaches your readvisors.

### how
click ● / ○ to toggle a skill on or off for this project. you can add project-level skills to <code>rness/skills/</code> — skill statuses are saved per project. to install new skills globally, drop a folder into <code>~/enough/defaults/skills/</code>; it appears in every project (off by default). edit a global skill at the source and the change propagates everywhere it's symlinked. an untrusted skill shows a small mark beside its name that walks <em>unverified</em> → <em>auditing…</em> → <em>audited</em>; if the audit finds something the row reads <em>flagged</em>, the skill stays off, and you get two buttons — <em>read report</em> (opens the full report) and <em>enable anyway</em> (confirms, then records the call as yours). reports land in <code>rness/io/output/analyzer/audits/&lt;skill&gt;/</code>. edit a skill's files afterwards and it's re-read on the next toggle-on.

### ideas
- Skills available in this project: {{skills-list}}
- build global or project-local skills to capture your house style or domain conventions.
- turn everything off for "pure conversation" — sometimes the model has more breathing room for emergent epiphanies with no scaffolding.
- ask your chief readvisor to <em>audit</em> a skill before you enable it (analyzer's fourth mode) — same report the first-use audit writes, just on your schedule.

## roles
name: readvisors
path: rness/readvisors/

### what
the other readers in the room. a readvisor is a folder holding AGENT.md (who they are) and MOTIVATION.md (what they care about) — one shape, fixed headings, so every readvisor works the same way despite its own voice and quirks. switched on here, they are folded into your chief readvisor's single voice in ordinary conversation; in a council composure each one speaks separately, under its own name.

### how
click ● / ○ to switch one on or off for this project. each row's tooltip names its origin: <em>shipped</em> ones come with enough (<code>defaults/readvisors/</code>) and have no remove button; <em>global</em> ones are yours, live in <code>~/enough/readvisors/</code> and show up in every project on this machine; <em>project</em> ones belong to this folder alone (<code>rness/readvisors/&lt;name&gt;/</code>). the × on a global or project row deletes it, after a confirm. the <em>readvisory</em> skill interviews you and writes a new one.

### ideas
- Readvisors available in this project: {{roles-list}}
- build a "rubber duck" that asks Socratic questions instead of answering.
- use your knowledge base's files with the <em>workflow-design</em> paradigm to make a domain expert (legal, design, copy).
- switch on two who disagree, then hold a council and let them argue it out on the canvas.

## rness
name: rness/
path: rness/

### what
the project's externalized system. rness/ is where each project's config, instructions, knowledge files, and history logs live — everything your readvisors use for this project. it sits at the top of the project so you can edit it directly with any file manager or editor; the enough UI also surfaces its contents in the sidebar.

### how
some contents are symlinks to <code>~/enough/defaults/</code> and update centrally. to diverge for a project, open a file and click <em>customize</em> — it becomes a project-local copy. add new files freely via conversations or your system's file manager; your readvisors will see any files added locally on the next turn.

### ideas
- get to know the components that drive your enough workflow and edit them wherever you like.
- treat it as living documentation — what would a new teammate, or a new readvisor, need to know?
- periodically prune stale knowledge so your readvisors don't cite obsolete decisions.

## agent-md
name: AGENT.md
path: rness/AGENT.md

### what
who your chief readvisor is and how they operate here: their working instructions for this project, used on every turn alongside MOTIVATION.md. everything in here shapes how they talk, what they do, and what they avoid.

### how
click the file to view it; hit <em>customize</em> to fork a project-local copy and edit. or open <code>rness/AGENT.md</code> in any editor — saved changes take effect on the next message.

### ideas
- add project-specific guardrails (e.g., "always double-check both spelling and factuality before finalzing an edit").
- list the naming conventions of your project so your chief readvisor doesn't have to guess (or hallucinnovate).
- encode the collaboration style you want — terse, exploratory, deferential, blunt.

## motivation-md
name: MOTIVATION.md
path: rness/MOTIVATION.md

### what
your chief readvisor's "why" for this project — values, priorities, and goals beyond the literal task list. used alongside AGENT.md every turn.

### how
same as AGENT.md — click to preview, customize for a project-local copy, or edit the file directly.

### ideas
- spell out tradeoffs you care about: correctness over speed, brevity over thoroughness, etc.
- name the user-facing experience the project aims for, in your own words.
- describe what "done" feels like — your chief readvisor will calibrate their sense of progress against that.

## paradigms
name: paradigms/
path: rness/paradigms/

### what
the full set of reasoning frameworks available in this project. each paradigm is a markdown file with a YAML frontmatter block (<code>name</code> + <code>description</code>) and a body describing how to approach work — heuristics, decision criteria, when to ask vs. act. one is always on and up to three can be on together; two or three together ride a metaparadigm, a text written for that combination, when there is one (see the <strong>paradigm</strong> section at the top of the sidebar to turn them on and off).

### how
symlinked from <code>~/enough/defaults/paradigms/</code>. edit globally to update behavior across every project; click <em>customize</em> on any file to fork it just for this project. new paradigms can be added simply by dropping a markdown file into the defaults folder — give it a frontmatter <code>name:</code> and <code>description:</code> so your chief readvisor knows when to recommend it.

### ideas
- Paradigms available in this project: {{paradigms-list}}
- write a paradigm for a distinct mode of work (research vs. writing, exploration vs. execution) and switch between them as the day unfolds.
- a paradigm description is essentially "when should I use this" — write it for your chief readvisor's benefit, since that's the signal they read to recommend switching.

## policies
name: policies/
path: rness/policies/

### what
hard rules your readvisors must follow — what tools to use, which files they can read or write, how to format requests, how to handle context-window pressure, and which paths are allowlisted.

### how
symlinked from <code>~/enough/defaults/policies/</code>. edit globally to update the rules for every project, or customize per-project. allowlists in particular are the most common thing to tune, as both local paths and web URLs need to be explicitly listed.

### ideas
- tighten the read/write allowlist when working with secrets or sensitive code.
- add a policy for how to handle long-running scripts or background processes.
- define your own checkpoint format if the default Continuation block doesn't fit.

## knowledge
name: knowledge/
path: rness/knowledge/

### what
project-specific knowledge that doesn't belong in <code>rness/io/</code> or <code>~/enough/infoworld/</code>: always contains <code>project-profile.md</code> (living notes your chief readvisor keeps about this project — your preferences and working style as observed here, recurring people / files, conventions adopted) and <code>session-logs/</code> (each turn's prompt and response, saved as markdown).

### how
<code>project-profile.md</code> is piped into the system prompt on every turn — both you and your chief readvisor can edit it. session logs are append-only. add new subfolders for any project-local memory you want your readvisors to consult.

### ideas
- maintain a glossary subfolder for project-specific jargon.
- let your chief readvisor write a "lessons learned" file as you iterate together.
- archive old session logs periodically so your readvisors' searches stay fast.

## io
name: io/
path: rness/io/

### what
a project-level space for files your readvisors read from (<code>input/</code>) or write to (<code>output/</code>). useful when you want a file worked on without polluting the project root.

### how
drop files into <code>rness/io/input/</code> and your readvisors will see them. anything they generate lands in <code>rness/io/output/</code> — review and move what you want to keep, then clear the rest. documents count: a word file or a pdf dropped in here opens as a markdown twin and reads like any other file, to you and to them.

### ideas
- drop a CSV or transcript into <code>input/</code> and ask your chief readvisor to summarize it.
- drop the pdf someone emailed you into <code>input/</code>, click it, and read it as markdown — the original stays exactly as it arrived.
- collect multiple draft outputs in <code>output/</code> and pick the best one (or have the model cross-evaluate them).
- clear both periodically — your readvisors don't need yesterday's scratch work in their context.

## infoworld
name: canon
path: ~/enough/canon/

### what
the machine-global file store, shared across every enough project. (this replaces the old <code>infoworld/</code> library — on your first launch of this version, your <code>personal/</code>, <code>public/</code>, and <code>wiki/</code> folders were moved here, each becoming a volume.) a <em>volume</em> is a top-level folder in the store: either plain text you want to keep forever, or a "cached replica" ingested from a local path, a website, or a set of wikipedia articles. the store is hidden from every project's file tree and managed through canon mode + your readvisors' canon tools.

### how
open canon mode (the topbar canon button) for a two-pane view: your project on one side, the volumes on the other. drag a file across to copy it, shift-drag to move; the ingest bar composes a request to your chief readvisor to pull in a path/site/wiki topic. or just ask in the panel — your readvisors can list, create, and ingest into volumes (gated by the "canon tools" broker toggle). each volume carries an auto-generated <code>canon.cosm</code> catalog of its contents (read-only — it regenerates from the files) and hidden metadata; you never edit those directly.

### ideas
- ingest a documentation site to a shallow depth so your readvisors can ground on it fully offline.
- keep a <code>personal</code> volume of reference material queryable from any project.
- save wikipedia articles you rely on to the global <code>wiki</code> volume — shared everywhere, not tied to one project.

## mode-system
name: read / edit mode
path: the file viewer

### what
clicking a file opens it in one unified <strong>read/edit mode</strong> with two faces — a read face (eye) and an edit face (pencil). it lives either as a mini side panel next to the chat or expanded to a full frame; use the mini↔full toggle to switch. edits are dirty-guarded, so you won't lose unsaved changes by navigating away by accident. files enough doesn't display natively still open: a word file, pdf, deck or workbook opens as its markdown <em>twin</em> (see the <em>converted document</em> bubble on any such row), and an image opens in a plain viewer with fit and 1:1 sizes.

### how
single-click a file in the tree to open it in the mini panel; expand it to a full frame when you want room. flip between the read (eye) and edit (pencil) faces with the dedicated face-toggle buttons in the read/edit chrome. every open mode shows a square indicator top-right (newest on the left) with a little red-x ribbon to close it — modes <em>stack</em>, so closing one reveals the mode beneath exactly as you left it. click a buried indicator to bring that mode forward; press <code>esc</code> to close the topmost mode. the same indicator + ribbon pattern covers every full-frame mode: wikisink, girraph, merirmaid, canon, the cosm viewer, the dictionary, and the <strong>docs viewer</strong>, where you read this help center and the MacroCOSM specification (the small <strong>help</strong> button at the top right of the ui window opens it).

### ideas
- keep a file open in the mini panel while you chat — reference and conversation side by side.
- go full-frame for long documents or when editing, back to mini when you just need a peek.

## converted-file
name: converted document
path: the original, plus its markdown twin

### what
a document enough doesn't display natively — a word file, a pdf, a deck, a workbook — shown as <em>one</em> row that opens as markdown. click it and you get its <strong>twin</strong>: a markdown copy written beside the original (<code>memo.docx</code> → <code>memo.docx.md</code>) that reads, highlights and edits like any other markdown file. the twin, any images lifted out of the document (<code>memo.docx.assets/</code>) and a small hidden manifest are folded into that single row, so the tree stays as tidy as your folder looks in finder. the badge at the right edge of the row says where things stand: quiet means the twin matches the original; a highlighted badge with a dot means either you've edited the twin (and can export those changes back) or the original changed outside enough — and red means both, which is the one case enough asks you about. a hollow badge means "not converted yet", or, for pdfs, that the pdf extra isn't installed.

### how
click once. the first time you open each <em>type</em> of document a short modal explains what's about to happen; after that it just opens. edit the twin like any file, then use <strong>export</strong> in the document's chrome: the default writes a datestamped copy beside the original (<code>memo-2026-08-19-1042.docx</code>), and "overwrite the original" is one radio below it, with an undo offer afterwards. the same modal carries <em>keep the original in sync</em> — every save of the twin rewrites the original for you — offered only for the formats that can be written back. if the original changed underneath you (edited in word, re-exported from somewhere), enough notices on open or on save and asks which side wins: keep your twin, export over the original, or re-convert from the original — and the twin it replaces is stashed for undo either way. <strong>originals are never rewritten unless you ask</strong>, and every overwrite leaves an undo.

### ideas
- what enough can open this way, and what it can write back: {{convert-formats}}
- ask your chief readvisor to read a document by name — <code>read_file</code> on <code>report.pdf</code> hands them the twin, converting one first if there isn't one yet.
- reading pdfs, powerpoint decks and excel workbooks needs the <strong>pdf extra</strong> (⚙ ui window → extras): about 250 MB to download, about 1 GB installed, plus about 0.7 GB of document models in <code>~/enough/weights/docling/</code>. <em>writing</em> pdfs out of markdown works on every install, no extra.

## merirmaid
name: merirmaid
path: *.merirmaid

### what
enough's flavor of a <a href="https://mermaid.js.org/" target="_blank" rel="noopener">Mermaid</a> diagram: plain-text diagram source with a small header, rendered live to a picture in the browser (flowcharts, sequence diagrams, state machines, ER diagrams — anything Mermaid supports). two kinds: a <em>wip</em> diagram you can tweak, and a <em>mirror</em> that reflects some structure (like a volume's contents) and is read-only.

### how
ask your chief readvisor to draw or revise a diagram — they write the <code>.merirmaid</code> source; opening the file renders it. in a wip diagram you can click a node's text to edit the label in place (with a live character count); structural changes go through your chief readvisor via the chat pill. nodes can link to other diagrams or docs — click them to follow, with breadcrumbs to step back. a bad diagram shows the error plus the raw source, never a blank pane. mirror diagrams show a "mirror" badge instead of edit handles.

### ideas
- have your chief readvisor diagram a process or architecture you're reasoning about, then refine it in conversation.
- link a set of diagrams together with clickable nodes to build a navigable map.
- pair it with girraphs: a girraph for the argument, a merirmaid for the flow.

## canon
name: canon
path: ~/enough/canon/

### what
the machine-global store of <em>volumes</em> — top-level folders holding text you want to keep forever, or cached replicas ingested from a local path, a website, or wikipedia articles. shared across every project and hidden from project file trees. this is where the old <code>infoworld</code> library now lives.

### how
open canon mode from the topbar for the two-pane view (project ↔ volumes): drag to copy a file between them, shift-drag to move, and use the ingest bar to ask your chief readvisor to pull a source into a volume — or, agent free, to see the source and its limits in a plain confirmation and run the ingest yourself. or just say so in the panel — your readvisors can list, create, and ingest into volumes when the "canon tools" broker toggle is on (url ingests also respect your fetch_url toggles). every volume keeps an auto-generated catalog of its contents (<code>canon.cosm</code>, read-only) and hidden metadata you don't touch. double-click that catalog — or a holotype, or any other <code>.cosm</code> file — to browse it in the cosm viewer; the <strong>project catalog</strong> button does the same for this project's own (<code>rness/canon.cosm</code>). a text that has a fabula wears a small tinted twin badge.

### ideas
- ingest a docs site or a folder of notes so your readvisors can work from it offline.
- move a finished artifact into a volume to keep it out of the working project but still reachable everywhere.
- click the little diagram button on a volume's tile to see its shape at a glance in the merirmaid viewer.

## cosm-viewer
name: cosm viewer
path: *.cosm

### what
the structured view of any <code>.cosm</code> volume — a canon volume's catalog, a comprise holotype, a text's fabula, a fabulac, a standalone product tree. the rail on the left shows the catalog (its name, the language it is written in, its address), its modules and kinds with how many items each holds, and the checks; the column beside it shows one card per item: its id, kind and status, its name and summary, then every other field. an id that points at another item is a link, and an open question is marked with a ringed <strong>?</strong>.

### how
double-click a catalog, a holotype or any <code>.cosm</code> file in canon, or click a <code>.cosm</code> row in the file tree. click a module or kind in the rail to go there, and any linked id to jump to that item — a "back" pill takes you back. <strong>lens</strong> draws the volume as a diagram in merirmaid; shift-click a node there and pick <strong>show item</strong> to come back to its card. <strong>open raw</strong> shows the file itself as plain text, <strong>about this format</strong> opens the specification at the section on this volume's language, ⌘F finds words in the cards, and the size button docks the viewer to the side.

### ideas
- open this project's catalog from canon's <strong>project catalog</strong> button to see every file, its twins and its atems at a glance.
- a big holotype shows forty cards per kind at first; <strong>show all</strong> brings the rest.
- the checks are MacroCOSM's generic ones; a holotype's own rules belong to comprise, and the rail says how many it leaves to them.

## docs
name: docs viewer
path: docs/HELP_CENTER.md · docs/MACROCOSM_OES.md · docs/THYM.md · docs/ASCRIBE.md · docs/COMPRISE_OES.md

### what
where enough's five documents are read: this <strong>help center</strong>, in your ui language, and the four OES specifications as cosmoes.org publishes them: the <strong>MacroCOSM OES specification</strong>, the shared grammar every <code>.cosm</code> file is written in; <strong>Thym</strong>, the small language enough's programs are written in, with its compiler and its runtime; <strong>Ascribe</strong>, the MiniCOSM for a holograph, one person described well enough that no name is needed; and <strong>Comprise OES</strong>, a company as Comprise describes one. the four specifications are in english, and enough keeps them current from cosmoes.org: on launch it asks once for their manifest and fetches only a text that changed (a preference in this window turns that off). each comes at three densities: <strong>fabula</strong>, every part of it as a card; <strong>short</strong>, the document to read, just as it was written; and <strong>atem</strong>, the whole of it as an outline of one-liners. a word the document defines is a quiet link to its card, and a section's margin says how often the rest of the document points at it and how many examples it holds — click it for the section's card. a card opens with its one line and its place in the document, then says the rest: where its words come from, what it is made of, the checks that touch it, the lenses that draw it, its examples, and every place that mentions it.

### how
open the help center from <strong>help</strong> at the top of the ui window, and the specifications from <strong>MacroCOSM</strong> beside it, a small menu of the four: MacroCOSM OES, Thym, Ascribe and Comprise OES. the MacroCOSM specification also opens from <strong>about this format</strong> in the cosm viewer, which lands on the right section. the three buttons in the toolbar switch density (the arrow keys move between them), and the viewer remembers your choice for each document. at <strong>short</strong>, <strong>contents</strong> lists the sections, a section number in the text is a link, ⌘F finds, and a jump leaves a "back to where you were" pill. at <strong>atem</strong>, click any line to read that section; ⌘F there searches only the names and the one-liners. at <strong>fabula</strong>, the <strong>outline</strong> beside the cards turns to a section page, narrows the cards to some kinds of item or to one MiniCOSM, and lists the checks; a card's breadcrumb takes you to its place in the short and the back pill brings you back, <strong>graph around this</strong> draws the item and its neighbours in merirmaid (shift-click a node for <strong>show item</strong>), and ⌘F searches the cards on the page. an example's card is live: its block is read as a volume of its own, says whether it checks out, and opens in a lens or in the cosm viewer. the size button docks the viewer beside your work.

### ideas
- in the help center, try <strong>atem</strong> first: the whole manual on a few screens, one line per section.
- in the specification, start with section 2, the model on one page, and keep it docked beside a holotype in the cosm viewer while you learn to read one.
- a specification's badge names its edition; hover it to see whether the text came from cosmoes.org, and when it was revised, or is the copy enough ships.
- at <strong>fabula</strong>, the help bubbles are cards too: every (?) in the app, with the parts of the help center it points to.
- in the specification, open a kind from <strong>atem</strong>'s reference list: its card shows its fields, the closed lists they use and the manifest that declares it.

## canon-chip
name: canon chip
path: notes.md → notes.md.fabulan.cosm

### what
the little group in a text's header, beside the convert chip, that says whether this text has a <strong>fabula</strong>, its twin: a <code>.cosm</code> file written beside it (<code>notes.md</code> → <code>notes.md.fabulan.cosm</code>) that takes the text apart into the words it leans on, the people and things it names, the claims it makes and how it knows them, and the events it tells. the twin badge is tinted when there is a twin, hollow when there isn't, and wears a dot when the text has changed since its twin was written. nothing is decompiled on its own — only when you ask.

### how
<strong>twin</strong> turns the reader to the twin, at the same size, in place of the text: the cosm viewer's cards, with <strong>back to the text</strong> to return, <strong>compile a short</strong> to write the twin back out as a <em>short</em> — a new markdown entailment of it, beside the text, <code>notes.short-2026-10-23-1042.md</code>, as the author told it or by weight (the little ▾ chooses; the twin keeps a list of every short made from it) — <strong>lens</strong> for a diagram and <strong>open raw</strong> for the file itself. with no twin yet, twin decompiles first and turns over when it's done. the <strong>atem</strong> button gives you the whole text in one line (see the atem card). <strong>decompile</strong> makes the twin and <strong>refresh twin</strong> makes it again; both open a small card first: prose or verse (enough suggests one; the choice is yours) and where the model runs, and it says when the twin is already up to date. the work shows as a toast you can cancel. with a model running it takes a while, and a chat message you send meanwhile waits its turn; with no model running you get a labelled scaffold — the words and the names, no claims yet — and agent free, the label says <em>agent-free</em>.

### ideas
- decompile a long chapter once, then read the twin's claims as a checklist of what the chapter really argues.
- <strong>atem</strong> and <strong>decompile</strong> are also on canon's shift-click menu and the file tree's option-click menu, and <strong>atem</strong> is on merirmaid's node menu for a node that names a text.
- a twin opened raw is plain text you can read and edit; the cosm viewer checks it for you.

## fabula-card
name: decompile… / the fabulac
path: notes.md → notes.md.fabulan.cosm · tool/ → tool.fabulac.cosm

### what
the card that comes before a decompile, and the card of a folder's <strong>fabulac</strong>. on a text it asks two things: whether to read it as <strong>prose</strong> (a <code>fabulan</code>) or as <strong>verse</strong> (a <code>fabulap</code>) — enough suggests one from how the text looks, and the choice is yours — and where the model runs. it lists the twin the text already has of each kind, says when one is up to date, and when a twin still has its old name (<code>notes.md.cosm</code>) it says that decompiling again writes the new name and removes the old file. on a folder of python it shows the build of its fabulac, <code>tool.fabulac.cosm</code>, in five stages: survey and history by rules, then read, fold and question, which ask a model.

### how
<strong>decompile</strong> or <strong>refresh twin</strong> opens it on a text; <strong>build its fabulac…</strong> on a folder's option-click menu, or <strong>build and compile…</strong> on a fabulac in the cosm viewer, opens it on a folder. <strong>where the model runs</strong> is <em>here</em>, the model this machine runs, unless you choose the cloud for this one job, which is only offered while the cloud is open; a cloud build can take a ceiling on the model calls each stage makes. the build shows its stage, the files read and the model calls made; <strong>cancel</strong> keeps every stage that landed, and <strong>take up again</strong> goes on from where it stopped while the folder is unchanged. with no model, a build lands the <em>outline</em>, survey and history, and says what waits. <strong>compile</strong> makes the fabulac's entailments: <strong>as code</strong>, a <em>cshort</em>, or a <em>catem</em> at depth line, overview or manual; what it has made is listed underneath, each with <strong>open</strong>.

### ideas
- build a small tool's fabulac once, then read its catem at depth overview before you read its code.
- agent free, a build still lands the outline: the files, their interfaces, the history and the licence.
- a cshort is text to read: enough never runs it.
- section 12.4 of the help center has the decompile card and the twins it writes; section 12.7 has a folder's fabulac, stage by stage.

## cshort
name: cshort / catem
path: tool.cshort-2026-11-05-1412/ · tool.catem-2026-11-05-1415.md

### what
what a fabulac compiles into, read here. a <strong>cshort</strong> is a folder of source code written from the fabulac alone, file by file, with <code>CSHORT.md</code> saying which item each file came from, the footer that says how it was made, and the licence of the source. a <strong>catem</strong> is markdown that says what a user can do with the program, at one depth: <code>line</code>, <code>overview</code> or <code>manual</code>.

### how
open one from the fabulac card's list, from a toast when a compile lands, or from the option-click menu of the cshort's folder or the catem's file. a cshort's files are on the left; click one to read it as plain text. nothing here runs it, opens it in a terminal or downloads it to run: enough never runs a cshort. esc closes the viewer.

### ideas
- read <code>CSHORT.md</code> first: it says which part of the fabulac every file was written from.
- set a cshort beside the original and compare: what the fabulac missed is what the cshort lacks.
- section 12.8 of the help center says what a cshort and a catem are, and why enough never runs a cshort.

## fabulac-author
name: your fabulac
path: tally.fabulac.cosm → tally/

### what
the card of a fabulac <strong>you authored</strong>: the plan of a program you write in enough, every item an axiom in your words. a <strong>tool</strong> is a command a person types, a <strong>library</strong> is functions another program calls, a <strong>service</strong> serves on a port (served on your yes, on this machine alone). the card shows the interview stage by stage — what it is for, its ways in, what it needs, what it leaves out, its cases, what is still open — and the one or two questions it asks now. you can add a requirement, a decision, a case or an interface in your own words, and check it. <strong>entail</strong> writes the program, the folder <code>tally/</code> beside it: a model writes each source, and the tests are written from its cases by rules.

### how
<strong>begin a fabulac here…</strong> on a folder's option-click menu opens the begin face: what it is, its name, and how to begin — from a starter (at once), from a brief you wrote, or from nothing (the interview asks). on a fabulac you authored, <strong>entail and run…</strong> opens this card, in the cosm viewer or the menu; on its folder the menu offers <strong>entail again…</strong>, <strong>test and run…</strong> and <strong>what moved…</strong>, never "build its fabulac…". answer the questions shown and <strong>send these answers</strong>; <strong>go on</strong> settles them and asks the next stage. a case's given and expect written as data become a test. after entailing, the card lists each file that moved or was changed by hand; a file changed by hand waits for your choice: <strong>write over it</strong>, <strong>keep it</strong> (a recorded decision, until you <strong>let it go</strong>), or <strong>take it back</strong> into the fabulac. a <strong>head</strong> names several fabulacs as the parts of one program.

### ideas
- begin from the tool starter, change its cases to say your program, then entail: the tests come from your cases.
- check before you entail: it lists the requirements no case shows yet.
- the developers' manual, in the docs viewer, says every step at every door: the page, the command line and the client.

## fabulac-run
name: test and run it in the sandbox
path: tally/ · tally/tests/test_cases.py

### what
where enough runs the entailment of a fabulac you authored: its tests, and its tool with the arguments you give. it runs a copy of the folder, with no network and Python's standard library only; it writes only in its own folder, and its time, output and disk are limited. on macOS it does not limit memory, and promises nothing about it; on Linux it needs bubblewrap. after each run the card shows what the box did and did not promise for that run, and says plainly when the box did not hold it.

### how
<strong>run its tests</strong> runs the tests written from its cases; for a tool, give <strong>its arguments</strong>, the <strong>files handed over</strong> (each goes in as a read-only copy) and, if it reads any, <strong>its input</strong>, then <strong>run it</strong>. <strong>stop</strong> ends a run at once. the output is shown as it was kept, the first part only when it is long. a service's tests run too; running it answers, in enough's words, with the sentence that asks for your yes, and the yes is given from the command line for now (<code>python -m enough.fabulac run greet --yes</code>). a library has no tool to run; run its tests. nothing here runs a cshort, the code of a program you did not author: that is read, never run.

### ideas
- run the tests after every entailing: the cases are the judge.
- hand over a small file of your own and run the tool on it before you trust it with a big one.
- the box's promises are listed under each result: open the list to see what held.

## fabulac-transconception
name: transconception
path: vulture.fabulac.cosm → vulture.cshort-go-…/

### what
the card of a fabulac kept for <strong>transconception</strong>: a program carried into another language through its fabulac, read only. it shows its two <strong>gates</strong>, <strong>ready to keep</strong> and <strong>ready to entail</strong> in each target language, with every check that holds or does not and why; its <strong>rulings</strong>, what you said must stay as it is, may differ, or may change, and the questions about them still open; its <strong>ground</strong>, each thing the program leans on in its language, with where the language's own text says so; its <strong>targets</strong>, each language weighed on twelve points, three of them gates, with the verdict, the conditions and the gaps; and its <strong>cshorts</strong>, each with its target, entailed <em>apart</em> from the source or <em>beside</em> it, its layout and its evidence.

### how
<strong>build and compile…</strong> on the fabulac opens it. <strong>answer them…</strong> under its rulings opens the questions, answered as every question is; one you skip keeps the gate shut. under its ground, each citation opens the section in the docs viewer, from the <strong>language library</strong>: when the text is not on this machine it says <em>fetching</em> while it comes from cosmoes.org, and <em>not aboard</em> when it cannot, a warning, never a pass. a cshort, in any language, is read: <strong>read</strong> and <strong>its layout</strong> open it, and nothing here builds or runs it.

### ideas
- read the gates first: a check that does not hold says which item and why.
- open a citation before you rule a reliance: the language's own words are there.
- a cshort with no evidence is not judged yet: the outside judge runs it, never enough.

## dialectic-card
name: the questions
path: notes.md.fabulan.cosm → notes.md.fabulan.answers-2026-11-05-1200.cosm

### what
what a volume asks of a person: what its source could not say, each a <strong>question</strong> about one place in it, of one kind (words, a choice, yes or no, a number, a date, an item, the lines that show it), put to someone: the author, an expert, the makers, anyone who knows. the card shows one or two at a time, checks an answer as you type, and keeps what you say in a <strong>session</strong> you send whole. a twin's session is written beside it as an answers file; the volume itself changes only when the answers are <strong>settled</strong>.

### how
<strong>questions</strong> in the cosm viewer's toolbar opens it, with how many are open; so do the fabula card and the toast of a decompile or a build that landed questions. answer, or say <strong>I don't know</strong> (an answer too: the place stays open, in your words), <strong>I'd rather not say</strong> (kept as a fact) or <strong>skip for now</strong>. <strong>keep these, and the next</strong> moves on; <strong>send the session</strong> records them all and says, question by question, what was recorded, skipped or refused, a refused answer coming back with what you typed. <strong>settle the answers</strong> folds them in, with the model here unless you choose the cloud for that one job; what waits for a model to read its item again is listed, and a question a check raised against an answer is put next. <strong>ask again</strong> reopens a settled or declined question; a volume with none can <strong>raise the questions</strong>, by rules.

### ideas
- "I don't know, but the support lead would" is a good answer: the field stays open in those words, for the next person to be asked.
- answer two, send, settle: a short session is still a session.
- section 13.7 of the help center has the whole of it: a question's parts, sessions, settling and asking again.

## holograph
name: a holograph's questions
path: self/ → self/D/questions.cosm

### what
a <strong>holograph</strong> (Ascribe) describes a person with no name, and is filled in by being asked about yourself. its questions are for the <strong>holder alone</strong>; what you say is recorded in its own module D, in your words, and never leaves it. an answer that reads like personal data (an email address, a phone number, a birth date, a street address, a person's name) is refused, in words that say why, and nothing of it is written. a reading of your own text proposes <em>candidates</em>, each asked <strong>yes</strong>, <strong>partly</strong> or <strong>no</strong>. no model line is offered: nothing of a holograph goes to a cloud model.

### how
open it with <strong>questions</strong> in the cosm viewer on the holograph; the thinnest part of the self is asked first, and a holograph is settled at once, by rules. <strong>the isograph…</strong> makes its public projection by a program of yours that takes the holograph alone: kinds, FEED words, bands and decades, every one marked stated, and no name, no words of yours, nothing of the dialectic. the release is recorded in the holograph before the isograph is written beside it, one in each epoch.

### ideas
- describe people by what they are to you ("a retired harbour pilot"), or by a pseudonym you declare in the catalog.
- say <strong>partly</strong> to a candidate that is nearly right, then say it your way.
- section 13.8 of the help center has Ascribe's rules, candidates and the isograph.

## allograph
name: the allograph
path: self/ → self.allograph-<run>.json

### what
an <strong>allograph</strong> (Ascribe) is your public account of what you can do for others, made from your holograph by rules: each experience, skill and understanding you made public, by the FEED word of its form, a band of its strength and the decade of when, every one <em>stated by you</em>. nothing else of the holograph enters it, and no name. it is made here and sent nowhere until you <strong>list</strong> it in the Allograph Registry, which Comprise Connect serves.

### how
pick a program of yours whose only input is the holograph and which ends <code>give project h as allograph</code>, then <strong>make the allograph</strong>. to list it, <strong>sign in…</strong> to Connect (a code you approve in your browser), give a user name and, if you like, a dangler, and <strong>list it</strong>. a person's listing can take faceplace proofs, accept attestations and answer for agents; <strong>look people up</strong> needs no account.

### ideas
- make it again when your holograph changes: the card says when the listed one is out of date.
- live proofs on two faceplaces make your listing an Allograph+.
- <strong>by name or tag</strong> finds a listing by its user name, or the one listing a #tag names; <strong>open it</strong> shows its entry.
- signed in, <strong>every proof your listing holds</strong> lists each one, live, missed or lapsed, with its address and the day it was checked; <strong>remove…</strong> asks before it drops one.
- section 13.9 of the help center has the allograph and the registry.

## atem-card
name: atem card
path: (the atem of a text or a passage)

### what
an <strong>atem</strong> is the tightest fair, full, plain-English reduction of a text or of a passage. the card sets <em>the line</em> large — one sentence of fifteen to twenty-five words that says what the whole says — then three short parts: <strong>focus</strong>, what is happening and where the author points you; <strong>push</strong>, what the author wants you to take away; <strong>pull</strong>, what you should actually take away, with any hidden assumption or dependency named. where push and pull differ is usually the most useful thing on the card. rest the pointer on a label for its definition. when the model says how the claims are known, a strip shows the six stances with their counts.

### how
ask for one with <strong>atem</strong> on the canon chip or a file menu (the whole text — its atem is kept in the text's fabula), or select a passage and right-click it: <strong>atem of selection</strong> is there in the reader, the editor, a wikisink article, the help center, the specification and a composure text page. while it reads, the card says so and offers cancel. <strong>copy</strong> copies the line (⇧-click copies all four parts), <strong>pin to twin</strong> keeps a passage's atem in the text's twin together with where it sits, and <strong>open twin</strong> shows the twin a whole-text atem went into. with no model running the card shows a scaffold: the line and the focus come from the text's first sentences, and push and pull stay open questions.

### ideas
- read a draft's atem before you send it. if the line isn't what you meant, the draft isn't either.
- pin the atems of a long piece's key passages and you have a spine to revise against.
- compare push and pull on someone else's argument: the gap between them is where to push back.

## footnotes
name: footnotes
path: (inside your markdown files)

### what
real footnotes for texts in progress. write <code>[^1]</code> in the prose and put <code>[^1]: the note itself</code> at the bottom of the file — in the reading view each note appears as a small card in the margin, aligned with its marker. cards are editable in place: flip one to edit, save or cancel, done. the file on disk stays plain, portable markdown.

### how
in the editor, type <code>[^]</code> and it becomes the next footnote number automatically, or use the toolbar's insert-footnote button at the cursor. drop a new footnote between two existing ones and everything after it renumbers itself, definitions included. named footnotes like <code>[^aside]</code> are left exactly as you wrote them. a marker with no definition yet shows an empty card — type into it and saving writes the definition for you.

### ideas
- draft with quick <code>[^]</code> markers and fill the bodies later from the margin cards.
- footnote numbering stays clean no matter what order you write in — paginate relies on this, so a "prose complete" text needs no cleanup pass.

## paginate
name: paginate
path: (next to the markdown it came from)

### what
turns a completed text into a cleanly typeset pdf — real pages, chapters starting fresh, footnotes reconciled to wherever you want them (on the page, at each chapter's end, or gathered in a final footnotes section). the markdown stays the editable original; the pdf is a dated snapshot beside it, e.g. <code>book-2026-08-23.pdf</code>.

### how
open a markdown file in the reading view and hit the paginate button in the toolbar. pick a page size (letter, a4, trade paperback… or custom), portrait or landscape, one of the bundled fonts, a margin, and optionally page numbers and running headers (your text, or the chapter name). 2-up puts two pages per sheet; booklet interleaves them so a double-sided print folds into a stapleable book. "bring pdf into enough" adds a page-by-page view with arrow-key turning and fullscreen. every exported pdf secretly carries its own source markdown, so importing one back into a project restores the text — footnotes and all — exactly.

### ideas
- proof a draft in trade size with chapter-end notes before deciding the final shape.
- print a booklet of a short piece: booklet layout, half letter, staple the result.
- send someone the pdf; if it ever comes back without the original, importing it recovers the markdown perfectly.

## composure
name: composure
path: rness/io/composure/

### what
the canvas that is always there behind everything else — the base layer of the window, not a mode you enter or leave. a <strong>composure</strong> is a <code>.comp</code> file: boxes of writing (<em>modules</em>) and freehand ink on an unbounded desk you pan and zoom. it opens in any browser as a plain page, with no enough installed, because the file itself is ordinary html.

### how
the toolbar runs along the top: the title (rename by typing and clicking away), the read/edit switch, the tools, undo/redo, the zoom group, search, the comments panel and the composures menu. pan with two fingers, space-drag or the middle button; zoom with pinch, ⌘-scroll, ⌘+ / ⌘− / ⌘0, or "fit". there is no save button — everything is written as you go, and a composure you open and never touch writes no file at all. zoom far enough out and each module folds down to its <em>face</em>: its title, as large as fits, with the body greeked, so sixty cards read as sixty titles.

### ideas
- keep one plane per project as the map you look at before you start writing.
- a <code>.comp</code> module that points at another <code>.comp</code> turns a plane into a drill-down: clicking it swaps the canvas underneath you.
- select a passage inside a module and it rides along with your next message to your readvisor, fenced and labelled.

## composure-modules
name: modules
path: (inside a .comp file)

### what
the boxes on a composure. a <strong>text</strong> module is writing — headings, lists, checklists, quotes, links, highlights — with as many pages as you want inside it. the other five point at something: a <strong>file</strong> in this project, a <strong>wikisink</strong> article, a <strong>web link</strong>, a cached <strong>web page</strong>, or an <strong>image</strong>. a pointing module shows a live preview while you are reading, and clicking it opens the real thing.

### how
the add-module button opens a short list of the six types. with a module selected in edit mode the inspector appears beside it: background swatch, text size, pages, front/back, the type's own field (a file picker, an article search, an address), and a comment button. drag to move, drag a handle to resize, arrow keys to nudge (hold shift for a bigger step), delete to remove — with a warning first if there is writing in it, and ⌘Z to take it back. text that outgrows its box offers you a new page rather than silently growing.

### ideas
- give a module a title and it keeps its name when you zoom out past reading size.
- the <code>ink</code> and <code>clear</code> swatches are for structure — a dark card for a heading row, a clear one for a label that is not a card at all.
- point a module at a file you keep re-opening; the plane becomes a desk with the right papers already on it.

## composure-tools
name: tools
path: (the composure toolbar)

### what
four tools, and they only exist while you are editing: <strong>pointer</strong> (V) selects, moves, resizes and rubber-bands; <strong>text</strong> (T) puts the caret inside a module; <strong>pencil</strong> (P) draws; <strong>eraser</strong> (E) rubs out. ink is freehand polylines lying on the desk, under the modules, so a note can cross three cards and an arrow can join two.

### how
with the pencil, just draw — the line is smoothed and simplified when you let go. hold <strong>shift</strong> while you drag and you get a straight segment with an arrowhead on the end. the eraser is a circle that stays the same size on screen however far you zoom; dragging it through a line removes the part under the circle and leaves the two ends as separate strokes, and ⌘Z puts the line back in one piece. pick a stroke up with the pointer tool by clicking near it — the inspector then offers the five ink colours, and delete removes it. lines thin more slowly than the drawing shrinks, so a zoomed-out sketch still reads as a sketch.

### ideas
- circle the three cards that belong together before you decide what the group is called.
- shift-drag arrows between modules to show what follows what, then move the modules; the arrow stays where you drew it, which is usually the honest answer.
- draw in red over a plane you are reviewing and erase the marks when you have dealt with them.

## journal
name: journal
path: rness/io/composure/

### what
a composure form for keeping a dated record. one module, one entry per page. opening a journal lands you on <em>today's</em> page with the caret already in it — and that page exists only in memory until you type something, so opening the journal and thinking better of it leaves nothing behind.

### how
write. the entry saves itself as you go, and if you leave without filing it the journal reopens on that same unfinished draft. when the entry is done, hit <strong>file this entry</strong>: the page is stamped with the date and becomes permanently read-only — enough will refuse to change it afterwards, and the caret will not go into it. filing moves you on to a fresh page for next time. flipping back through filed entries is safe: turning a page you did not write in saves nothing at all. you can still comment on filed text, which is the point of filing it.

### ideas
- file at the end of a working session rather than the end of a day; the date is a fact, not a deadline.
- comment on an old filed entry when it turns out to have been wrong — the record stays, and the second thought sits beside it.
- ask your readvisor to read the journal when you want a summary of where a long piece of work actually went.

## scaffold
name: scaffold
path: rness/io/composure/

### what
a composure form where you write every word yourself. a <strong>scaffold</strong> is a page, a deck or a document laid out as frames, each a page or a slide, that hold <em>plecholders</em>: boxes that show a plec in brackets (what that part must get across) and a target length, with a free field for your text. the readvisor builds the scaffold from a plectrum and changes a plec, a target or the layout when you ask. it never writes into a plecholder's field.

### how
these buttons show only while a scaffold is open. the <strong>eye</strong> reads it as the finished thing, with the brackets gone. the <strong>lock</strong> closes the whole scaffold: after that nothing in it changes, and unlocking makes the next version as a new file and keeps this one as it is. once it is locked, <strong>check</strong> reads the spelling, the grammar and the claims. each finding sits on its box with a suggested fix that you accept or decline, and a claim that cannot be checked is marked so, never passed. the last button says what the scaffold becomes (a page, a deck or a document) and exports it in that thing's formats. the count beside them says how many boxes are written. select a box and the inspector gives its name, plec, target, what goes in it and what it is on the finished thing. a box moves and resizes only inside its frame. every change, what it becomes included, is on ⌘Z.

### ideas
- mark a box written when you are done with it; the count tells you what is left.
- ask the readvisor about one box from its context menu: it answers in chat and leaves your words alone.
- export a deck as PPTX to dress it elsewhere, and as PDF for the finished copy.

## readvisor-panel
name: readvisor panel
path: (the right-hand panel)

### what
the conversation, in a column of its own beside whatever you are working on. your <strong>chief readvisor</strong> is named at the top, with any other readvisors you have switched on listed next to them — in ordinary conversation they answer as one voice, drawing on all of those perspectives.

### how
⌘/ opens and closes it; ⇧⌘/ gives it the whole window and ⌘/ again brings it back. it sits beside the canvas or beside any open mode, so you never have to close what you are reading in order to ask about it. select text — in a document, in a wikisink article, in a composure module — and a chip appears above the message box showing exactly what is about to be attached; × drops it. when a turn finishes while the panel is closed, a dot appears on its button in the top bar.

### ideas
- leave it docked while you write and ask in passing; it is a colleague at the next desk, not a window you open.
- attach a selection rather than describing it — the exact words go across, fenced, with where they came from.
- give it the whole window when you want to read a long answer properly, then dock it again to act on it.

## council
name: council
path: (a composure whose form is council)

### what
several readvisors and you, thinking about one thing in turn, in writing, on the canvas. a council is an ordinary composure with the brief at the top and one card per statement below it, tinted per speaker and headed with a name and a turn number. the statements belong to the engine: you can move them, restyle them, ink over them and comment on them, but not rewrite them.

### how
fill in the brief — input, parameters, constraints, desired output — tick who is in the room, give anyone a one-line <em>charge</em> if they are here for something particular ("owns continuity", "argues the reader's side"), set the max rounds, and press convene. then drive it: <em>next turn</em> takes one statement, <em>run a round</em> goes all the way around, <em>run to the end</em> runs to the round cap, <em>pause</em> stops it, <em>conclude</em> asks the chief for the decision. the composer at the bottom is yours: whatever you say takes the next slot without costing anybody their turn, and <code>/pal</code> typed there sends one distilled question out to the cloud model and brings the answer back as a statement. concluding writes what the council decided in the shape you chose — a highlighted card, a markdown file at a path of your choosing, or a whole new composure of cards beside this one — and exports the transcript to <code>rness/knowledge/councils/</code>. a concluded council can be <em>reconvened</em>: a new council with the same room, the same charges and what this one decided as its starting point.

### ideas
- give one readvisor the counter-case and find out whether it survives contact with the others.
- a charge is the cheapest way to stop three readvisors saying the same thing three ways.
- set the output to a document when the decision should leave the canvas as a file you can cite, or to a composure when what you want is the shape of the decision rather than its paragraphs.
- say something yourself the moment a council starts circling; an interjection is cheaper than another round.
- reconvene rather than starting over when the answer was right but not finished.

## chief-readvisor
name: chief readvisor
path: (the name on every reply)

### what
the one readvisor you are always talking to. it has a name — Ed out of the box — and that name signs every reply in the conversation, heads the readvisor panel, and speaks first in a council. the name is global: one per machine, kept beside your theme and your interface language rather than inside any one project.

### how
press the rename button beside the × in this header, type a new name and save. 1 to 24 characters: letters and digits, plus space, hyphen, apostrophe and full stop, in whatever script you like. every surface showing the name catches up straight away, with no reload. a council that has already spoken keeps the name its statements were signed with — statements are attributed by name, and a rename part-way through would read as two people.

### ideas
- pick something you would say out loud; you are going to be reading it all day.
- rename before you convene a council, not during one.

## pal
name: pal
path: (the OPRO-API model slot)

### what
one question, sent out, in the open. a <strong>pal</strong> is the cloud model you already configured in the OPRO-API slot, reached once, by hand, from a turn that is otherwise entirely local. there is no pal setting, no pal account and no second switch: if the cloud slot works, a pal works, and if it does not, the broker's usual explanation is the whole story. typing <code>/pal</code> is the consent — there is no confirm step, because a confirm step that appears every time is a button people learn to click. what replaces it is that the prompt which leaves this machine is shown to you word for word, before the answer, every time, live and after a reload.

### how
start a message with <code>/pal</code> and the rest of it is the ask: <code>/pal what is the state of the art for on-device speech recognition?</code>. type <code>/</code> as the first character and a hint row appears above the composer naming the model that would be reached; tab or a click completes it, and when the cloud slot is shut the row greys itself and says why. your readvisor then thinks it through here first — its own knowledge, the files in this project, the wiki tools — works out what it genuinely cannot settle locally, sends <strong>one</strong> refined prompt, and answers you in its own voice saying which parts came from the pal. one call per <code>/pal</code> message. the same command works in a council's composer, where the chief distils the brief and the whole transcript into the prompt; the answer lands as a gray statement whose first line folds away what was sent.

### ideas
- put <code>:online</code> on the end of the model id in the OpenRouter settings — <code>anthropic/claude-sonnet-4.5:online</code> — and your pal answers with the web in front of it. it bills extra per search, and it is the fix for a model frozen at its training cutoff.
- keep it for what a local model cannot have: this week's news, a library released last month, a second opinion on a judgement call you have already made.
- read the outgoing bubble before you read the answer. it is the only place that shows exactly what left, and it is there on purpose.

## agentmode
name: agent free
path: ~/enough/config/ui.json → agent_free

### what
one switch for the whole machine. <strong>free agent</strong> is how enough has always worked: a model runs, your readvisor reads beside you, councils sit, skills and paradigms shape the replies. <strong>agent free</strong> is no AI at all — no model starts, and everything that needs one steps aside: the readvisor panel and its toggle, the selection chip, "ask your readvisor", the brief introduction, the sidebar's paradigms, readvisors and skills, councils and <code>/pal</code>. what stays is yours to work with by hand: composure, the dictionary, wikisink, canon, convert, paginate, girraph and merirmaid, the cosm viewer, and the docs viewer with this help in it.

### how
slide it in the ui window, beside the language, or in the model window, where it is the same switch. the words swap as it moves: <em>free agent</em> when it is off, <em>agent free</em> when it is on, and the top bar's badge says <em>agent free</em> for as long as it is. turning it on stops the model at once; turning it off starts it again the ordinary way, and the model window shows it loading. while it is on you can still install and delete models, but not switch to one. canon's ingest bar asks you to confirm the source, the depth and the limits and then fetches by itself, and decompile, atem and compile still work — by rules, labelled agent-free. the choice is kept in <code>~/enough/config/ui.json</code>, and every project opens the way you left it.

### ideas
- turn it on when the machine needs its memory for something else: a project opens in seconds, with no 5–17 GB model to load.
- write a first draft agent free, then slide it back and ask your readvisor what it makes of it.
- on a plane, or anywhere you would rather nothing ran in the background, agent free is the honest setting.

## thym
name: run with…
path: *.thym → a plan, a run, a trace

### what
<strong>thym</strong> is the small language enough's programs are written in. a <strong>program</strong> is a <code>.thym</code> file that says, step by step, what to do with a text — take it apart into its fabula, measure how it is written, pack it up — and why. every step names a move; a step that asks the model is marked with a filled diamond, and its answer is checked against the move's contract before anything is kept. a program is a document too: open a <code>.thym</code> file and you read it at the three densities — its why and its steps as one-liners (atem), as written (short), or as cards with each step's contracts hanging under it (fabula).

### how
<strong>run with…</strong> is on a text's option-click and shift-click menus, on a canon file's card and on a program's card. pick a program — this project's first, then canon's, then the ones shipped with enough; one that does not compile is greyed with the reason — and its <strong>plan</strong> shows before anything runs: how many nodes, how many ask a model, and whether it fits this machine. <strong>run</strong> starts it; the card follows it node by node and you can cancel. when it lands, its <strong>trace</strong> opens in the cosm viewer, one card per node with every check and its verdict, and what it made sits beside the text in the tree (<code>notes.package.cosm</code> and <code>notes.thym/</code> for a package). agent free, only programs with no step that asks a model are offered, and a line says how many were left out.

### ideas
- read a program's plan before you run it on a long text: the cost line tells you how many times the model will be asked.
- a program that asks nothing runs in a moment, agent free or not: <code>words</code>, <code>count</code> and <code>cut</code> never need a model.
- a refused run is not a broken one: its trace says which step stopped it and why, and nothing it was making was kept.
- section 13.4 of the help center has the whole of it: the programs that come with enough, the trace, and the ten scales.

## package
name: package
path: *.package.cosm · *.thym/

### what
a <strong>package</strong> is a text that leaves the house with what describes it: the text exactly as written, its fabula (its twin), the author's morph when there is one — how the text departs, on ten scales, from the plainest entailment of the same fabula — and its context. it comes in two forms side by side: one file, <code>notes.package.cosm</code>, that travels, and a folder, <code>notes.thym/</code>, you can open file by file. its catalog lists every file with its digest, names the program and the run that made it, and never names the author unless the text does.

### how
open either form and the cosm viewer shows the package's card: what it holds (each file a link, in the folder form), what made it and when, <strong>open the text</strong>, and <strong>read through…</strong>, which says the text again in a morph you choose — the package's own, so you read it the author's way, one of yours, or the null morph. the text inside is never touched. <code>publish-story</code>, one of the programs shipped with enough, lands a package beside any text you run it on. <strong>package…</strong>, on a text whose twin is up to date, makes one by rule with no model asked and can seal it too, with a key shown to you once and kept nowhere; <strong>unpack…</strong>, on any form of a package, checks every digest first, writes the text and its twin back beside it, and asks for the key when the package is sealed.

### ideas
- send the single file: everything a reader needs to read it their way is inside it.
- open <code>morph.cosm</code> in the folder form to see the author's ten scales, with the sentences that moved each one.
- the digests are there so that a reader can tell the text is the one that was packed.
- section 12.6 of the help center says what a package holds, how a sealed one keeps its key, and what unpacking checks first.

## reading
name: reading
path: *.read-*-YYYY-MM-DD-HHMM.md

### what
a <strong>reading</strong> is someone else's text said again through a morph, an entailment of its fabula — yours, the author's, or the null morph — on your machine, as a new file beside the text. it is labelled twice: <code>read_through:</code> at its top, and a footer line at its end: <em>a reading of notes.md through plain-letter, made here on … ; the text stands unchanged</em>. the band under the reader's header shows that label for as long as the reading is open, in either face and at either size, and it cannot be dismissed: a reading is never passed off as the text.

### how
ask for one with <strong>read through…</strong> on a package, or on a text that has a fabula; pick a morph, and the reading opens when it is written, as <code>notes.read-plain-letter-2026-11-01-1042.md</code> (with <code>-2</code>, <code>-3</code> when one of that minute is already there). a reading needs a model — <code>read</code> has no rules-only stand-in — so agent free the card says so and reads nothing. a reading of a reading is refused: a reading reads a fabula, and a reading is an entailment of one.

### ideas
- read a dense report through the null morph to see exactly what it claims, one claim to a sentence.
- read a letter through your own morph to hear how you would have said it, then go back to the original.
- keep the readings: each names its morph and its day, so you can lay one text's readings side by side.
- section 12.6 of the help center has readings and their label; section 13.4 has the morphs they are said through.

## thym-editor
name: a program as you write it
path: *.thym in the editor

### what
open a <code>.thym</code> file in the editor and a strip under the toolbar says what the <strong>compiler</strong> makes of it each time you pause: <em>it compiles</em>, or the line it refuses, the check that refused it and the compiler's own words, which name the statement and, where one is known, the fix. it also says which grammar the first line asks for — <code>thym 0</code> or <code>thym 1</code>, and what a <code>thym 0</code> program has to say to use a <code>thym 1</code> word — and, once it compiles, what the program takes, what it gives and how many of its steps ask a model. checking only reads: nothing runs and no model is asked.

### how
<kbd>F8</kbd> puts the caret on the line the compiler names, the whole line selected; <kbd>shift</kbd>+<kbd>F8</kbd> steps back. <strong>the moves…</strong> opens Thym at hand, where <strong>put it in</strong> writes a call at the caret. <strong>plan and run…</strong> opens run with… on this program: a plan and a run read the file as saved, so save first to plan what you see. a shipped program is never edited where it lives: copy it into the project (from its page, or from the programs to start from) and change the copy.

### ideas
- write the version line first: <code>thym 1</code> opens folders, loops that collect, <code>keeps</code>, <code>depth</code> and several outputs.
- leave a refusal on screen and read it whole: it says which statement, and usually what to write instead.
- keep a program small and plan it on a real input before you trust a long run to it.
- section 13.6 of the help center has the strip and Thym at hand; section 13.5 has what `thym 1` opens.

## thym-moves
name: Thym at hand
path: the moves, and the programs to start from

### what
<strong>the moves</strong> are every step a program may call, from the declarations the compiler reads: each with its signature (what it takes, its words such as <code>as</code>, <code>with</code>, <code>to</code>, and what it gives), whether it asks a model, the checks its contract keeps, its scaffold for a run by rules, the format that declares it, and whether only <code>thym 1</code> sees it. they are grouped by that format and searchable by any word of them. <strong>programs to start from</strong> are the ones shipped with enough, each with its <code>why:</code> line.

### how
type in the search to narrow the list; <kbd>↓</kbd> moves from the search to the first move's button. with a program open in the editor, <strong>put it in</strong> writes a call of the move at the caret and selects its first operand for you to rename. <strong>read it</strong> opens a shipped program as a document; <strong>copy into this project to change it</strong> writes a copy you own in <code>programs/</code> and opens it in the editor, and the shipped file stays as it is.

### ideas
- search for a check's name to find the moves that keep it.
- switch to <code>thym 0</code> to see what an older program may call.
- start from the shipped program closest to what you want, and change a copy.
- section 13.6 of the help center has the moves and the programs to start from.

## stp-mode
name: Solution To Problem mode
path: probability-manager + girraph-merirmaid

### what
the line under the readvisors and the skills that says where Solution To Problem stands. the mode is on when the <strong>probability-manager</strong> readvisor and the <strong>girraph-merirmaid</strong> skill are both on; then your readvisor gets the tools that change a problem, and a map's panel grows the strip <strong>Map · Options · Chances</strong>.

### how
turn both on in the sidebar; with one on, the line asks for the other. the mode needs a model window of 16k tokens or more: on a smaller one the line says so, and a message you send isn't passed to the model.

### ideas
- with the mode off, a map with a problem beside it still shows its three steps, read only.
- section 22.1 of the help center has the two switches and the 16k window.

## stp-steps
name: Map · Options · Chances
path: plan.girraph → plan.stp.cosm

### what
Solution To Problem's three steps, with the problem's <strong>Stage</strong> beside them. <strong>Map</strong> is the girraph's tree, with a line saying whether you've confirmed it. <strong>Options</strong> sets the ways through the map side by side; the first is always <strong>As it is</strong>. <strong>Chances</strong> holds what goes in (passmarks, estimates, links, known figures) beside what comes out (the run, the decision, the solution).

### how
click a step to go to it. <strong>Confirm the map</strong> first: no option is written before it. a <code>.stp.cosm</code> opened from the tree opens its map at Chances.

### ideas
- with the mode off the steps are read only: everything is there to look at.
- section 22.2 of the help center has the three steps.

## stp-estimates
name: Estimates
path: plan.stp.cosm

### what
your ranges, a row for each uncertain quantity: <strong>low · middle · high</strong>, read as 1 in 10 below, half, 1 in 10 above. a row's mark is <strong>given</strong>, a figure that's yours, or <strong>assumed</strong>, one your readvisor proposed. an estimate fitted from data shows the low, middle and high the run uses and how many figures it's fitted from; an observed one says where its data come from in place of a mark.

### how
<strong>Give</strong> writes a range, <strong>Change</strong> changes one, and <strong>Accept</strong> makes an assumed figure yours. a range saved over data replaces them, and the panel asks first.

### ideas
- an estimate can hold under one option alone: it says which.
- section 22.3 of the help center has passmarks, estimates, links and known figures.

## stp-run
name: Run
path: plan.stp.cosm

### what
<strong>Run</strong> runs every option on the same trials, and says what it was: the trials, the date, how many estimates were assumed. the grid sets the options against the passmarks, each cell the <strong>chance</strong> of passing. an opened option shows its range and what <strong>moves it most</strong>; <strong>worth asking next</strong> names the estimates whose answers would most often change which option leads.

### how
press <strong>Run</strong>, or <strong>Run again</strong> when the panel says the run is out of date. an option added after a run says <strong>Not run yet</strong> until it's run.

### ideas
- the same file, run again, gives the same figures.
- section 22.4 of the help center has the run.

## stp-decision
name: Decision · Solution
path: plan.stp.cosm

### what
the decision is yours: the panel never chooses. a recorded decision says what you chose, over which options, why, and what would change it. <strong>Settle</strong> makes its option the problem's <strong>Solution</strong>.

### how
<strong>Record a decision</strong> opens its form; a figure you write in digits under <strong>Because</strong> has to be one the run shows. <strong>Settle</strong> asks once more, and a settled decision is never settled again.

### ideas
- write in what would change it: it's what to watch.
- section 22.5 of the help center has the decision and settling.

## fabulaw
name: a fabulaw
path: *.fabulaw.cosm

### what
the top a fabulaw gets in the cosm viewer, drawn by rule with no model: the continuity's bounds, clock and counts; its gaps, open first; its conflicts, unsettled first; what bears on a party, by rank, with its residual law last; and the ranks in order. <strong>show the rulebook</strong> shows the rulebook as enough compiles it from the file, read only.

### how
choose a party, and tick the places and times to narrow it to, to see every law that bears on it. the rulebook is that party's when one is chosen, and the whole one when none is. everything named links to its card.

### ideas
- a rulebook is a reading of the law, not legal advice, and says so in its first line.
- section 12.12 of the help center has the fabulaw and its rulebook.
