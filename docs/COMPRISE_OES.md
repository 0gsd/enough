# Comprise OES

*Edition 0.9.4 · revised 2026-12-18 · cosmoes.org home: https://comprise.cosmoes.org/*

*This edition describes the `comprise/1` MiniCOSM: a catalog declaring `oes: comprise/1`, with P files headed
`cosm: 0.3`, the isotype `comprise-isotype/0`, the outside chart `comprise-paratype/0` and its automated form
`comprise-paratype/1`, the backup `comprise-bundle/0`, and the sealed package as a `thym/1` package.*

Comprise OES is the MiniCOSM for companies: the format of a Holotype, one company described in plain-text `.cosm` files
that are at once a file system and a relational database. Every part of the company the format knows (its legal bodies,
roles, markets, products, representations, inventories, systems and people) has a place in both readings.

Every part also lies in one of two layers. The **hub** is the company's structure: who it is, how it is governed, what
it offers and why, who it serves, what it runs on. It changes rarely, and it can be checked and signed on its own. The
**wheel** is everything that turns around the hub: money, stock, prices, seats and feeds. It is expected to move, and
it is judged by how current it is, never by whether it stands still (section 5.1).

A MiniCOSM is a domain's OES with a specification of its own, and there are two: Comprise OES, for companies, and
Ascribe, for a person. Both are written in MacroCOSM OES (https://macro.cosmoes.org/), an OES: the shared grammar and its
core, which holds the formats built into every reader, the densities and the dialectic, the one way of asking a person
what a source means. Thym (https://thym.cosmoes.org/), the transcognition language that connects OESes, is the language of the
programs this text names.

Comprise OES replaces COSM 0.3, the earlier specification of the product tree, as the description of the format; COSM
0.3's product tree is chapter P below, whole. Where this specification sits among the OES specifications, and why any of
them exists, is said at https://cosmoes.org/.

**Status.** Normative. Comprise OES is stewarded by Verroes (Graham Smith). Comprise, the product, is the reference
implementation: its reader and writer read and write this format, and the `python -m core …` lines quoted in this text
are its command line, given as examples of how a check is run, never as the rule. Where an implementation and this
text disagree, one of them is in error; the Changes appendix (section 14) records which was corrected. *Not checked*
marks a rule the checks do not enforce (section 13.3).

**The format does not change.** A Comprise OES file is a `.cosm` file: the COSM YAML subset (section 2.5) and, for
sketches, the one-line shorthand (P.6), exactly as Holotypes were written before the format had a name. `comprise/1`
names the format and maps it; it adds one line to the catalog (section 2.3) and one way to address things (section 6).
Every Holotype written before the declaration existed is a `comprise/1` Holotype as it stands.

## Contents

1. The map: a file system that is also a relational database
2. The volume
3. Concerns and relationships
4. The envelope
5. The eight modules
6. Paths
7. References
8. Open questions
9. Checks
10. Versions
11. The private/public split
12. Renderers
13. Conformance
14. Changes

## How to read this

**Words.** The words a person reads on screen come first; they are the product's, and this text borrows them. Where the
spec must be exact, the model's own term follows in parentheses, because it is the one the files, the ids and the
command line use: those words are this text's. *Details*, in the table below, is the disclosure on a page that shows
ids, files and paths.

| Here | The model's term | In the files |
|---|---|---|
| concern | atom | `atom/<slug>`, `atoms/<slug>/` |
| relationship | bond | `C:bond/<slug>` |
| outside organization | stub | `C:counterparty/<slug>` |
| item | node | `<Module>:<kind>/<slug>` |
| kind | type | `type:` |
| open question | pending | `{pending: "…"}` |
| checks | lint, the rules | `python -m core lint` |
| saved version, signed version | snapshot, attestation | `snapshots/<stamp>/` |
| the local database | store | `store.sqlite` |
| export for agents | pack | `CONTEXT.md` |

**Must and may.** *Must* is a rule a conforming reader or writer keeps. *May* is a permission. *Should* is advice the
checks do not enforce.

**Sources.** The rules here were drawn from Comprise, the reference implementation (its schema: kinds, references,
closed lists and the id grammar; its loading and resolution; its paths; its checks, the envelope and the rules;
the product-tree tooling behind chapter P's checks; its public projection), from the Comprise model document, and from
COSM 0.3, the earlier specification of the product tree, which this text supersedes and whose nine aspects survive as
P.3. The machine-readable form of everything here that a program needs is the MiniCOSM's manifest,
`comprise-oes.manifest.cosm`: a `.cosm` file outside every Holotype, which a Holotype never embeds, since it names its
MiniCOSM by the declaration alone (2.3). The manifest's fields per kind are the reference fields of section 5, exactly,
plus the fields a check reads; every other field is open. It also gives each kind its layer, and the fields of a kind
that lie in the other one (5.1). The word *manifest* has two senses in Comprise: this
declaration of a language, and the hash list of a saved version, a backup or a published atom; they never meet on
screen.

---

## 1. The map

A Holotype is a file system that is also a relational database. Every part of Comprise OES has a place in both.

| Comprise OES | As a file system | As a relational database | On screen | Section |
|---|---|---|---|---|
| Holotype | a volume: one folder, `holotype.cosm` at its root | a database | Holotype | 2 |
| `holotype.cosm` | the volume label and superblock | the catalog: the MiniCOSM and version, the concerns, the sources | (Details) | 2.2 |
| concern (*atom*) | a top-level folder, `atoms/<slug>/` | a schema | concern | 3.1 |
| module (C … E) | a folder per letter | a group of tables | module | 5 |
| kind (*type*) | a `.cosm` file (or several) holding that kind's items | a table | kind | 5 |
| item (*node*) | an entry, addressed by its path | a row; its id is the primary key | item | 4 |
| field | an attribute | a column | field | 4, 6.4.6 |
| the envelope (owner, status, visibility, provenance) | the entry's metadata: owner, permissions, origin | system columns every table has | responsible role, who can see it, source | 4 |
| reference (`P:offering/x` in a field) | a link | a foreign key | a link to the item | 7 |
| relationship (*bond*) | a link between two concerns' folders, with its own attributes | a join row with columns (bases, dates, sources) | relationship | 3.2 |
| outside organization (*stub*) | a mount point for something outside the volume | a foreign table | outside organization | 3.3 |
| open question (*pending*) | a placeholder entry, with who must fill it | NULL with a reason and an owner | open question | 8 |
| the hub | the layout and the files that are rarely rewritten | the dimension tables: what the facts are about | (Details) | 5.1 |
| the wheel | the files and tables rewritten on a cadence | the fact tables: dated measures and what a sync brings | (Details) | 5.1 |
| checks (lint, the fifteen rules) | `fsck`, the file system check | constraints | checks | 9 |
| saved version (*snapshot*) | a snapshot of the volume | a point-in-time copy | saved version | 10 |
| signed version (*attestation*) | a signed snapshot | a signed checkpoint | signed version | 10 |
| the local database (*store*) | the volume's index (what Spotlight keeps), plus a sealed vault for people | materialized indexes; the people tables, sealed | the local database | 2.8 |
| isotype | a read-only public mount of a projection | a view: default-deny, fixed columns | isotype | 11 |
| export (*pack*, `CONTEXT.md`) | an archive for one reader | a dump for one audience | export for agents | 12 |
| renderer | a viewer | a report | the 3D Overview, the Summary, the chapters… | 12 |
| backup (*bundle*) | an encrypted disk image | an encrypted backup | backup | 11 |
| path | a path | a qualified key | (Details) | 6 |

**What is real in each reading.** The file system is the Holotype itself: plain text, on the subject's machine,
canonical. The relational database is real in part. `store.sqlite` holds a `nodes` table (one row per item, keyed by
concern and id, with its envelope columns and the whole item as JSON), an `edges` table (one row per resolved
reference: source, field path, target) and a full-text index, all rebuilt from the files by `python -m core index`;
and it holds the tables that are canonical and never in a file (the people, feed rows, series, accounts, releases).
The "table" of a kind is the set of items whose id carries that kind; SQL views over the local database, one per kind,
are reserved for a later edition.

The two readings agree because one rule holds: **a path names the same thing a primary key does** (section 6).

---

## 2. The volume

### 2.1 Layout

```
<holotype>/                              the volume
  holotype.cosm                          the catalog (2.2): `oes: comprise/1`, id, concerns, sources, grants
  atoms/<concern>/                       one folder per concern declared in the catalog
    C/ O/ M/ R/ I/ S/   *.cosm           module files (2.4), at any depth under the module's folder
    P/  brand.cosm nodes.cosm doc.cosm   the product tree (chapter P.7)
    E/  README  or  none.cosm            people are never in a file (2.6)
  vendors/<domain>/<slug>/               a vendor-published atom, fetched and verified; read-only (3.5)
  snapshots/<stamp>/                     saved and signed versions; read-only (10)
  store.sqlite                           the local database (2.8)
  people.yaml  people.proposed.yaml      the people file, imported once into the local database
  feeds/<slug>/runs/  scans/  bindings/  reports/   kept payloads, replay pages, reviewed sources, report definitions
  codebases/<name>.fabulac.cosm          optional: the fabulacs the codebases point at (chapter S)
  logo.svg | logo.png                    optional: replaces the drawn company mark
```

A module folder's letter is read case-insensitively (`p/` loads as `P/`); a writer must write the capital. A folder
under `atoms/` that the catalog does not declare is a load error. A declared concern without a folder is a load error.

A `logo.svg` or `logo.png` in the volume replaces the drawn company mark (section 12). An SVG so supplied is served so
that no script in it runs: it is only ever a picture.

### 2.2 The catalog: `holotype.cosm`

One YAML mapping. Its keys:

| Key | Holds | Read by |
|---|---|---|
| `oes` | the declaration: `comprise/1` (2.3) | the loader |
| `comprise` | legacy: `0.1` in every Holotype made before the declaration existed; read as `oes: comprise/1` | the loader |
| `id` | `holotype/<slug>`; when absent the reader uses `holotype/<folder name>` | everything |
| `name`, `summary` | the subject's name and one line | the pages, the export |
| `sample` | `true` for a sample (fictional, or public sources only); only the literal `true` counts | the pages, the isotype |
| `alignment` | who said whose company this is, and how (a claim, never proof) | standing |
| `atoms` | the concerns: a list of `atom/<slug>` (or `{id: atom/<slug>}`) | the loader |
| `perspective` | the concern you stand in by default, `atom/<slug>` | the renderers, the isotype |
| `sources` | every source an item outside P cites: `{id, page, url, supports, date}` | the checks (`source-undeclared`) |
| `sessions` | the dialectic's sessions: one `D:session` record per elicitation sitting (section 8) | the pages |
| `attestations` | the signed versions on record | versions |
| `grants` | scoped, time-limited permissions for an agent to read: `net-scan`, `reflections`, `system-scan`, `directory`, `accounting`, `mcp`, `vendor`. A grant may carry `ttl`, how long it lasts, and `every`, how often it runs: both spans (5.3) | scans, feeds, rule 9 |
| `groups` | named sets of concerns (*atom groups*), usable as a relationship's end | rule 8 |
| `limits` | thresholds for findings, e.g. `roles-per-person` (default 3) | rule 13 |
| `store-key` | where the key that seals the people tables is kept: `{keychain: <service>}`, a name, never the key | the local database |

Unknown keys are kept and ignored. A writer must not invent keys the catalog does not list without a version change.

A sample holds no person's name anywhere, and every rendering of it is marked *(sample)*.

### 2.3 The declaration: `oes: comprise/1`

A Holotype says which MiniCOSM it is written in with one line in its catalog:

```yaml
oes: comprise/1
```

The value is `<MiniCOSM>/<version>`: the MiniCOSM's name (lowercase), a slash, its major version (an integer).

1. **Read.** A reader must accept `oes: comprise/1`.
2. **Default.** A catalog with no `oes:` key is read as `comprise/1`, silently. This covers every Holotype made before
   the declaration existed, which says `comprise: 0.1`. The legacy key is read and kept; it is never an error.
3. **Both.** When a catalog has both, `oes:` decides and `comprise:` is ignored.
4. **Write.** A writer creating a Holotype must write `oes: comprise/1` as the first line of the catalog. It must not
   rewrite the line of a Holotype it did not create: no migration.
5. **Refuse.** A catalog declaring a MiniCOSM or a version the reader does not know (`oes: industry/1`,
   `oes: comprise/2`), or an `oes:` with no value, is refused with a plain error (`declaration`) naming what it declares
   and what the reader knows. Nothing is loaded from it: the checks report the error (in Comprise, `python -m core lint`
   exits 1, the app will not register it, and a registered Holotype whose catalog is changed to such a line answers 409
   until it is changed back).

The P files keep their own header, `cosm: 0.3` (chapter P.7). It names the product tree's format, not the MiniCOSM.

### 2.4 Module files

A module file is a `.cosm` file anywhere under `atoms/<concern>/<letter>/`, at any depth (`R/reflections/*.cosm` is
legal). Every such file is one YAML mapping with one of two shapes:

```yaml
nodes:                         # the items, each a mapping with a string id
  - id: C:charter/articles
    type: charter
    …
```

```yaml
module: none                   # this module is empty on purpose
reason: people are not imported in a public sample; the model records seats, not holders
```

- **File names are free.** The convention is one file per family of kinds (`C/entity.cosm`, `C/bonds.cosm`,
  `M/markets.cosm`), and a file may hold items of several kinds: Mozilla Foundation's `C/entity.cosm` holds its
  entity, two charters, a policy, four filings and an event. No id and no path names a file (section 6.4.2).
- **Order.** Files are read in path order, case-insensitively; items keep their file order.
- **Duplicates.** An id already loaded in the same module of the same concern is a load error; the first wins.
- **`module: none`** must carry a `reason`. Without one it is a warning, and the reason reads "no reason given".
- **An empty module** (no folder, or a folder with no items) is legal: every concern has all eight modules.

### 2.5 Reading a file

- UTF-8, with or without a byte-order mark; CRLF and LF read the same.
- YAML 1.2 booleans only: `true` and `false`, in lower, title or upper case. `yes`, `no`, `on` and `off` are strings. (A claim's `on:` field
  depends on it.)
- The COSM subset: no anchors, no aliases, no tags, no multi-document streams. A writer must not produce them.
- A file that does not parse, or whose top level is not a mapping, is a load error; the rest still loads. The reader
  never stops at the first problem: load problems are collected and reported by the checks as errors.

### 2.6 E: people are never in a file

`atoms/<concern>/E/` holds a `README` saying where the people are, or a `none.cosm` with `module: none` and a reason.
The people of a concern live only in the local database (2.8), imported from `people.yaml`. A Holotype's files hold
counts and roles, never names. *Not checked:* the checks do not refuse an item written into an E file; a writer must
not write one (section 13.3).

### 2.7 Other folders

`vendors/` (3.5) and `snapshots/` (10) are read-only to the app. `feeds/`, `scans/` and `bindings/` hold what sources
brought in and what a person reviewed. `reports/` holds report definitions (`<slug>.report.yaml`). `codebases/` holds
the fabulacs that `S:codebase` items name in their `fabula` field (chapter S); a fabulac is read there, never written
by Comprise OES. None of them is part of the model; none is read by the checks except where a section says so.

### 2.8 The local database

`store.sqlite`, one per Holotype. Two kinds of table:

- **Derived** (rebuilt from the files by `python -m core index`): `nodes`, `edges`, `nodes_fts`.
- **Canonical, never in a file:** the people (`people_meta`, `persons`, `assignments`, `memberships`, `credentials`,
  `access`), their personal fields sealed field by field (chapter E); `series`; feed runs, synced SKUs, listings,
  levels and drift; scan runs, the scan log
  and candidates; logins, invites, tokens, keys (public halves only) and the audit; standing statements and evidence;
  isotype settings and releases.

No export of a Holotype includes the canonical tables, and no `.cosm` file ever holds what they hold. A member of the
team is named by an account id in the logins, the invites and the audit, never by an email address.

---

## 3. Concerns and relationships

### 3.1 Concerns (*atoms*)

A **concern** is one bounded whole, described on its own. It is usually a company: the branded face of a corporation,
sometimes a sub-brand, sometimes the corporation itself. Its id is `atom/<slug>`; its folder is `atoms/<slug>/`; its
slug is lowercase ASCII letters, digits, dots and hyphens, starting with a letter or digit.

**The test.** A candidate is a concern when it has ownership distinct from the perspective concern's (the concern the
Holotype is written from, below): outside owners, a partner, a franchisee, a licensee, a public float; or when it has
its own legal shell and its own offerings. Otherwise:

| It is only | So it is |
|---|---|
| a legal shell (a payroll vehicle, an IP holding company, a licence holder) | a `C:entity` inside a concern |
| a brand | an `R:brand` scoped to a unit or suite |
| a P&L | a `C:finance` keyed by a unit or a `C:segment` |
| a person | never a concern: the mark in `C:ip`, the seat in O, the public identity in `R:persona` |

**Never nest.** No concern contains another. What looks like nesting is a relationship (`owns`, `member-of`,
`operates`), drawn as a derived tree (3.2). The **perspective** (`holotype.cosm perspective:`) is the concern a reader
stands in by default.

A concern's display name is its anchor entity's name (`C:entity` with `anchor: true`), else its brand's name, else its
id.

### 3.2 Relationships (*bonds*)

A **relationship** is a typed, dated, sourced tie between two concerns, or between a concern and an outside
organization, a group or a vendor-published atom. It is an item of kind `C:bond`. Holding structures, licences, supply,
regulation and franchising are all relationships. The rules named below are those of section 9.3. From the
Mozilla sample Holotype, built from public sources, abridged:

```yaml
- id: C:bond/foundation-controls-org
  type: bond
  name: Foundation controls Mozilla.org
  kinds: [controls]
  from: atom/mozilla-foundation
  to: atom/mozilla-org
  control: full
  accounting: consolidated
  inherits: [principles]
  status: active
  visibility: public
  provenance: {mode: net-scan, sources: ['https://wiki.mozilla.org/Mozilla_org'], confidence: 0.8, state: known}
```

| Field | Holds | Checked |
|---|---|---|
| `kinds` | a non-empty list from the closed list below; a relationship may carry several | error otherwise |
| `from`, `to` | each a concern, a `C:counterparty`, a vendor-published atom or a declared group | rule 8 |
| `economic`, `voting`, `nci` | shares from 0 to 1 | error otherwise; an `owns` without `economic` is a warning |
| `control` | `full` · `joint` · `significant` · `de-facto` · `none`, with `basis:` saying why | error otherwise |
| `accounting` | `consolidated` · `equity` · `fair-value` · `cost` · `none` | error otherwise; rule 11 |
| `scope` | items the relationship applies to | as references |
| `contract` | the `C:contract` behind it | as a reference |
| `inherits` | what flows along it: rules, principles, vocabulary, policies, systems | not checked |
| `template`, `instances` | a class of relationships ("31 franchisees") | rule 14 |
| `terms`, `since`, `until`, `status` | as the envelope | |

**Its layers.** A relationship is of the hub: that it exists, its ends, its kinds, its dates, its control, its
accounting basis, its scope and the contract behind it are structure. Its shares (`economic`, `voting`, `nci`), its
`terms` and its `instances` turn on the wheel (5.1): a share that moves is a wheel fact, and one still open never
keeps the structure from being signed.

**Kinds:** owns · controls · licenses · operates · makes-for · distributes-for · supplies · franchises · funds ·
guarantees · shares-services-with · succeeded · affiliated · competes-with · member-of · hosts · manages · commits ·
pledges · co-invests · sponsors · leases-to · regulated-by · accredited-by · builds-on · bargains-with ·
common-control.

**Mirrored.** A relationship between two concerns of the same Holotype is written in both, with the same id, in each
concern's C module. Rule 8 fails when the copy is missing, and warns when the copies disagree on `kinds`, `from` or
`to`. A relationship to an outside organization lives only in the concern that names it.

**The derived tree.** Concerns never nest, so the tree a group reads as is computed from the `owns` relationships every
time and never stored (`python -m core tree`): roots are concerns nobody owns that own something; a concern owned two
ways appears under each owner with the share on each edge and is counted once; a cycle is cut where it closes and said.
Effective ownership is computed over `owns`, cycle-safe (rule 11).

### 3.3 Outside organizations (*stubs*)

An **outside organization** is one the Holotype names but does not model: a bank, a platform, a supplier, a former
company. It is an item of kind `C:counterparty` in the concern that deals with it, and the index of everything that
names it: relationships, contracts, channels, feeds, vendors, surfaces.

- It should carry a `global-id` where one exists (an LEI, a company-registry number, a domain), so two Holotypes that
  name the same outsider name the same thing.
- A platform's terms go in `platform-terms` (take rate, merchant of record, who owns the customer, payout cadence).
- `atom:` names the concern it is, when it is modelled in this Holotype.
- It can be promoted to a concern without changing any id that points at it.

In the file-system reading it is a mount point: a named place where something outside the volume would attach.

**An outsider named by its kind.** A reference field may also name an outside organization with no item behind it, by
its kind and a slug: `ext:carrier/ups` (7.1). It suits an outsider met in the ordinary run of the work, which nothing
else needs to find. It is an index of nothing, so rule 10 still asks a channel, a feed, a vendor and a platform
surface for a `C:counterparty`.

### 3.4 Groups

A **group** (*atom group*) is a named set of concerns ("the group", a reporting segment), declared in the catalog's
`groups:`. A group may be a relationship's end. Its id is free text. Groups as perspectives, rollup scopes and Holotype
roots are reserved for a later edition.

### 3.5 Vendor-published atoms

A vendor may publish one of its concerns at `https://<domain>/.well-known/comprise/<slug>/`: its public files, a
manifest of hashes, an attestation and the public keys (`python -m core publish`). A customer fetches it
(`python -m core fetch`) into `vendors/<domain>/<slug>/`, verified file by file; its id is `vendor/<domain>/<slug>`.

- It is the vendor's, never the customer's: loaded as a separate input, never edited, never linted as the customer's
  (its problems are notes).
- A `C:counterparty` whose global id matches is **upgraded**: the relationships that pointed at the outside organization
  now point at the vendor id, and the stub stays as each relationship's `counterparty`.
- A reference to a vendor id that has not been fetched is a warning (`vendor-missing`), never an error.
- Only the vendor as a whole has an id in the customer's Holotype. Its items have ids only in the vendor's own Holotype
  (section 6.4.5).

---

## 4. The envelope

Every item carries the same envelope: the system columns of every table. Outside P:

| Field | Holds | Checked |
|---|---|---|
| `id` | `<Module>:<kind>/<slug>`, written bare inside its own concern | error unless it parses, names this module, and is not qualified with another concern |
| `type` | the kind; must be one of the module's kinds, and equal the id's kind | error |
| `name`, `summary` | a label and one sentence | error when missing (`identity-min`) |
| `owner` | the responsible role: an `O:role/…`, never a person; may be an open question | error otherwise |
| `since`, `until` | dates; no `until` means active | |
| `status` | `active` · `dormant` · `planned` · `retired` | error otherwise |
| `visibility` | `public` · `internal` · `restricted` | error otherwise (4.2) |
| `provenance` | `{mode, sources, confidence, state}`, plus `synced-from`, `synced-at`, `max-age` for synced items, and `updated-at`, `reviewed-at`, `review-every` for what a person keeps | error when missing or malformed (4.3) |
| `pending` | an open question about the whole item | section 8 |
| `links` | typed links `{rel, to}` or ids | as references |
| `mattering` | why it matters, and to whom (chapter P.3.9) | |
| `body` | Markdown prose | full-text indexed |
| `at` | where it is, as an id; on a filing, an event or a reflection, a date | as a reference unless a date; `site/…` is a `ref-grammar` error, since a site is not an item (`I:location` keeps `site` as free text) |
| `attributed-to` | the concern something belongs to when it sits in another's books | as a reference |
| `template`, `instances` | a shell record that stands for many ("store manager × 31,000") | rule 14 |
| `counterparty` | the `C:counterparty` the item concerns | as a reference; rule 10 |
| `series` | pointers to time series in the local database | |
| `shared-with` | the concern or group a shared item is shared with | as a reference |

The envelope's reference fields are `owner`, `at`, `attributed-to`, `counterparty`, `shared-with` and `links`. Every
other field is the kind's own (section 5). Unknown fields are allowed, and a reader must keep what it does not
understand.

The envelope takes its item's layer (5.1), with three exceptions that are the wheel's on every item: `series`,
`instances`, and what dates a fact inside `provenance` (`synced-at`, `max-age`, `updated-at`, `reviewed-at`, `review-every`, and
the state `stale`).

### 4.1 P is different

Items in P (chapter P) carry COSM's identity instead: `confidence` and `sources` at the top level rather than a
`provenance` block, `owner` required (P's `identity-min`), `consensus` optional, and `kind` on the brand. Their sources
must be declared in the catalog's `sources:` or a P `doc.cosm` `sources:` (a warning otherwise). `reviewed-at` and
`review-every` sit at the top level too (P.3.1). P's own checks (P.9)
check the rest of a P item's identity and its visibility. The envelope's `status` list and its reference fields are not
checked on P items; instead every id-like string in a P item that points outside P must resolve (P.5.2).

### 4.2 Visibility

| Value | Who sees it |
|---|---|
| `public` | everyone; the only value any public rendering (the external export, a published atom, the isotype) may show |
| `internal` | every signed-in reader of the Holotype; never a public rendering |
| `restricted` | the operator, the Holotype's admins, and the module editors (*stewards*) of its module in its concern; nobody else (the command line runs without a session and sees everything) |
| absent | outside P, as `internal`; in P, by level (chapter P.3.1) |

A hidden item is absent, not refused: lists leave it out, its page answers as one that does not exist, renderers never
draw it, and a reference to it from a visible item keeps the id but gains no name. An id is an address, not a secret.

A pointer to an `E:person` from outside E is legal only in a `restricted` item (an error otherwise).

### 4.3 Provenance

Sources or it didn't happen.

| Field | Holds | Checked |
|---|---|---|
| `mode` | dialectic · net-scan · system-scan · integration · structured-intake · manual · derived · asserted · archetype · catalogue · directory · accounting | error otherwise |
| `sources` | a non-empty list of source ids declared in the catalog or a P doc | error when empty; warning when undeclared |
| `confidence` | a number from 0 to 1 | error otherwise |
| `state` | `known` (default) · `pending` · `not-disclosed` · `stale` | error otherwise; `stale` is the wheel's matter (rule 9, 5.4) |
| `synced-from` | the `I:feed` an `integration` item came from | warning when missing |
| `updated-at` | on an item a person keeps, outside P: when what it says last changed. A save that changes nothing is a review, and moves `reviewed-at` alone | |
| `synced-at`, `max-age` | when it was synced, and how old it may get: a span (`30d`, `12h`, `2w`, `3m`; 5.3) | error when malformed; rule 9 |
| `reviewed-at`, `review-every` | when a person last wrote or confirmed it, and how often it is to be looked at again: a span | error when malformed; rule 9 |

`not-disclosed` is a fact, not a question: the subject declined to say.

The last two rows are how a fact ages (5.4). They are the wheel's on every item, a hub item included: how current a
record is never bears on whether the structure holds. On an item with fields in both layers they date its wheel
fields.

---

## 5. The eight modules

Every concern has the eight modules, C · O · M · P · R · I · S · E. Each is a chapter: its kinds, what each holds, and
which of its fields are references (checked as references, section 7) or read by a check (section 9). A module may be
empty, or `module: none` with a reason.

The reference fields below are normative, exactly as listed. A dotted field (`rows.sku`) walks into lists and mappings:
the `sku` of every row.

### 5.1 The two layers: the hub and the wheel

Every kind, and every field, lies in one of two layers.

- **The hub** is the structure: the legal bodies and how they are tied and governed, the roles and seats, the
  audiences and channels, the product tree and what each part is for, what the concern says of itself, what it stocks
  and maps, the systems it runs on. The hub is protected: it changes by a person's deliberate edit, it is checked for
  whether it holds together (9.3), and it can be signed on its own (section 10).
- **The wheel** is what turns around the hub: money, shares and terms, prices, stock and listings, rates and
  capacity, measurements, dated events, what a feed brings, who sits in which seat. The wheel is expected to move. It
  is never asked to balance or to stand still; it is asked how current it is (5.4), whether its flows keep up
  (P.9) and whether it stays inside the limits the hub sets (5.5).

**How a field is placed.** Each kind has a layer, given in the *Layer* column of its chapter below. A field takes its
kind's layer unless that column names it for the other one: `hub; wheel: terms, until` is a hub kind whose `terms` and
`until` turn. A field the text does not name, an unknown field included, takes its kind's layer. The envelope takes
its item's layer, with the exceptions of section 4. In P the placing is by aspect (P.3).

**Dated records.** Some wheel kinds are written once and never renewed: a filing, an event, a decision, a release, a
reflection, a finance for its period. Each is true as of its date. The *Layer* column marks them *wheel, dated*; they
do not age (5.4).

**Outside the kinds.**

| Where | Hub | Wheel |
|---|---|---|
| the catalog (2.2) | `oes`, `id`, `name`, `summary`, `sample`, `alignment`, `atoms`, `perspective`, `sources`, `groups`, `limits`, `store-key` | `grants`, `sessions`, `attestations`: records of what was allowed, asked and signed |
| the local database (2.8) | nothing: its derived tables are rebuilt from the files | the people, the series, feed runs, synced SKUs, listings, levels and drift, scan runs. Logins, invites, tokens, keys and the audit are the install's own records and belong to neither layer |
| `feeds/`, `scans/`, `bindings/`, `reports/` (2.7) | | what sources brought in: the wheel's working files, outside the model |

### 5.2 How the layers are coupled

Four rules.

1. **The hub owns the wheel.** Every wheel item has an owner that is a role of the hub, and what it is of, by, for or
   about (its reference fields) resolves to an item of the hub, or to a wheel item that does. Nothing turns that is
   attached to nothing. A hub field may name a wheel item (a substrate's `assets`, a SKU's price book): the reference
   must resolve, as every reference must (section 7), and nothing else about the wheel item bears on the hub.
2. **The hub constrains the wheel.** A rule, a policy, a contract, a relationship's accounting basis and a flow's two
   ends are limits the hub sets. When a wheel fact breaks one (a price book that disagrees with an offering, a
   finance that consolidates a concern held at cost, a measure past a rule's limit), a wheel rule fails. A failed
   wheel rule is a **wheel alert**: it is shown and counted, it is never an error, and it never keeps the hub from
   being signed.
3. **The wheel measures the hub.** Usage, orders, levels, series and finance are the measurements of what the hub
   declares: a flow's `series` (P.3.2), a limit's `metric` (5.5), a claim's `evidence` (chapter R). A measurement
   is set beside the declaration and never rewrites it: only a person changes the hub.
4. **Signing is layered.** The checks give one verdict for each layer (9.4). The hub can be signed whenever the
   structure holds, whatever the wheel's state; a signed version records the wheel as it stood, with its status and
   its freshness watermark (section 10).

An **error** is of neither layer: a file that does not load, an id or a value that is malformed, a reference that
names nothing (9.2). While a Holotype has an error it is not ok, and nothing of it can be signed.

### 5.3 Cadence

Every wheel fact that is renewed has a **cadence**: how often it is expected to be renewed.

| The fact | Its cadence is stated by |
|---|---|
| a feed, and every item it syncs | the feed's `every` (chapter I) |
| a grant that runs on a schedule | the grant's `every` (2.2) |
| an item, or the wheel fields of an item, that a person keeps | `provenance.review-every`; in P, `review-every` (4.3, P.3.1) |
| a dated record | nothing: it has no cadence (5.1) |

**Spans.** A cadence, and every other length of time in a Holotype (`every`, `max-age`, `review-every`, `window`,
`grace`, a grant's `ttl`), is a **span**: a whole number and a unit, `h` (hours), `d` (days), `w` (weeks), `m`
(months), `q` (quarters) or `y` (years). A bare number is days. `12h`, `30d`, `2w`, `3m`, `1q`. Added to a date, a
month, a quarter and a year are calendar spans (one month after 31 January is the last day of February). An age is
measured in time, to the hour, never rounded to whole days.

**Periods.** A stretch of the calendar is written as a **period**: a day `2026-10-17`, an ISO week `2026-W42`, a month
`2026-10`, a quarter `2026-Q4`, a year `2026`. A series is bucketed by period, a finance is for a period, and an
isotype's epoch is one (11.3).

One grammar of spans and one of periods serve feeds, grants, reviews, flows, limits, series, finance and the isotype.

### 5.4 Half-life

A wheel fact ages. Its **half-life** is the span it stays fresh after it was last renewed, and it grades the fact
into one of three states:

| State | The fact is | The checks (rule 9) |
|---|---|---|
| **fresh** | no older than one half-life | pass |
| **aging** | older than one half-life, and not yet stale | a finding: it is listed, and nothing is refused |
| **stale** | older than its `max-age`; with no `max-age`, older than two half-lives; or marked `provenance.state: stale` | unverifiable: what is stale cannot be vouched for |

- **Its age** is the time since it was last renewed: `provenance.synced-at` for a synced item, the end of its last
  run for a feed or a scheduled grant, `provenance.reviewed-at` (in P, `reviewed-at`) for what a person keeps.
- **Its half-life** is its cadence (5.3). A fact with a `max-age` and no cadence has half its `max-age`.
- **`max-age` keeps its meaning**: how old a fact may get. Past it the fact is stale, as before; the half-life adds
  the earlier, quieter state.
- **Hand-kept facts age too.** A price book, a rate, a contract's terms or a cap table that a person keeps carries
  `review-every`, and `reviewed-at` moves when a person writes or confirms it. A writer must set `reviewed-at` when it
  writes a wheel fact (13.2).
- **Undated.** A renewed wheel fact with no date to age from, or no cadence and no `max-age`, is *undated*: it can be
  neither fresh nor stale. Rule 9 lists the undated as a finding, so that nothing stays green forever unseen.
- **Dated records do not age** (5.1), and neither does the hub. A hub item that was synced may carry `synced-at` and
  `max-age`; its age is then the wheel's matter (4.3), and a stale one is listed by rule 9 and refuses nothing of the
  hub.

### 5.5 Limits: `params`

A rule of P (P.3.4), a `C:policy` and a `C:contract` may carry `params`: the rule's numbers and dates, written so
that a check can read them. The words of the rule stay in the hub; its `params` turn on the wheel, so a limit can be
moved, or dated, without reopening the structure. `params` is one mapping, or a list of them:

| Key | Holds |
|---|---|
| `metric` | what is measured: the id of an `I:series`, `I:usage-stat`, `I:order-stat` or `I:capacity`; or a field of an item, written `<id>#<field path>` (6.4.6); or a few plain words, when nothing measures it yet |
| `op` | `<=` · `>=` · `==` · `between` · `max-age` · `before` |
| `value` | a number for `<=`, `>=` and `==`; a span for `max-age`; a date for `before` |
| `band` | `[low, high]`, with `between` |
| `unit` | the unit of `value` or `band` (P.3.2) |
| `window` | the span the metric is taken over. Absent: its latest point |
| `since`, `until` | the dates the limit is in force between. Absent: always |
| `grace` | a span: how long the metric may stay outside the limit before that is an alert |

```yaml
- must: "O:role/Support-Lead answer every ticket within 1 business day"
  params: {metric: time to a first answer, op: '<=', value: 1, unit: business-day, window: 1m, grace: 7d}
```

The rule is Meadow's; its metric is in plain words because nothing in Meadow measures it yet.

A `params` that is not one of these shapes is an error (`params`, 9.2). Rule 15 reads the rest (9.3):

- A metric that is a series is read as its unit says: a unit with a span (`orders/month`) is the sum of its points
  over the window, brought to that span; a unit without one (a level, a share) is its latest point in the window.
- `max-age` holds while the metric's age (5.4) is no more than `value`. `before` holds while a date field is earlier
  than `value`.
- A limit holds, or it is outside. Outside for longer than its `grace` is a wheel alert; outside within its `grace`
  is a finding.
- A limit whose metric is plain words, or whose series has no points in the window, is *unmeasured*: a finding. A
  metric that is an open question makes the rule unverifiable.
- Two limits in force at the same time on the same metric, for the same actor, that no value can satisfy together
  (`<= 10` beside `>= 20`) are a wheel alert.

### Chapter C · Corporation

*The legal body: ownership, contracts, filings, money.* The shell, whatever its legal form.

| Kind | Layer | Holds | References | Also checked |
|---|---|---|---|---|
| `entity` | hub | a legal shell. Several per concern; one is the anchor (`anchor: true`), the corporation behind the brand. `form`: corporation · llc · llp · partnership · sole-proprietor · nonprofit · cooperative · trust · foundation · public-body · dao · unincorporated · none. `roles[]`, `jurisdiction`, `global-id`, `domains` | `natural-person` (restricted) | rule 14 |
| `bond` | hub; wheel: `economic`, `voting`, `nci`, `terms` | a relationship (3.2) | `from`, `to`, `contract`, `scope` | kinds, bases; rules 8, 11 |
| `instrument` | wheel | a share class, note, option or other instrument and its holders | `holders.holder` | never public |
| `captable` | wheel | who holds which instruments | `instruments` | never public |
| `contract` | hub; wheel: `terms`, `until`, `guarantors`, `params` | an agreement; `scope: template` plus instances for a standard form; `params` for its numbers and dates (5.5) | `between`, `scope`, `guarantors` | rule 15 |
| `filing` | wheel, dated | a return, a registration, an annual report | `entity` | |
| `licence` | hub; wheel: `until`, `cycle`, `last-outcome` | a regulator's permission: scope, geography, what it enables, conditions, cycle | `enables`, `regulator` | |
| `certification` | hub; wheel: `until`, `cycle`, `last-outcome` | a standard met, and who certified it | `issuer` | |
| `charter` | hub | articles, bylaws, a trust deed, an operating agreement, a constitution | `entity` | |
| `asset` | wheel | equipment, property, a lease, cash in trust, securities, a fleet, a collection | `custodian`, `used-by`, `financed-by` | |
| `segment` | hub | a reporting rollup: its members are concerns or P items | `members` | |
| `counterparty` | hub; wheel: `platform-terms` | an outside organization (3.3) | `atom` | rules 8, 10 |
| `policy` | hub; wheel: `params` | a local source that rules cite (tip pool, refunds, comps); `params` for its numbers and dates (5.5) | | rule 15 |
| `ip` | hub | marks, patents, copyrights, a likeness; `co-owners` | `co-owners` | |
| `governance` | hub | the board and its committees | `elected-by` | |
| `finance` | wheel, dated | figures for a period, `by` a concern, unit or segment, on a `basis` | `by` | rule 11; never public |
| `event` | wheel, dated | something the concern did; its coverage is an `R:reflection`. `peak: true` marks a peak of the concern's trade, so that what names it and carries a `review-every` can be looked at again before it comes | | |
| `aim` | hub; wheel: `horizon` | what the concern seeks from outside (`stance: seeking`) or is open to (`open`), with a `kind`: customers · partners · suppliers · distribution · technology · talent · capital · other | `prompted-by` | kind and stance required; `horizon` a date, a year or a few words |

### Chapter O · Organizations

*Roles, teams, seats and who decides.* People appear in the files only as roles.

| Kind | Layer | Holds | References | Also checked |
|---|---|---|---|---|
| `role` | hub; wheel: `variance` | a named position with duties, decision rights and an escalation path; `pool: true` when several people share it; `variance` for how it behaves. Its slug is often capitalized (`O:role/Founder`) | `governs`, `escalates-to` | rule 5: governs something, owns something, or is a pool |
| `unit` | hub; wheel: `covered-by` | a team or division; `twin: P:suite/…` when it is also a line of what is sold; `covered-by` a bargaining contract | `twin`, `covered-by`, `parent` | |
| `position` | hub | a seat people sit in; `reports-to` one position, or `none` for the one at the top; `template` plus `instances` for many (how many is the wheel's, section 4) | `roles`, `primary`, `reports-to`, `dotted-to`, `unit` | rules 5, 12 (`requires-credential`) |
| `chart` | hub | an organization chart, from its root | `root` | |
| `decision-right` | hub | who may decide what | `holder`, `over` | |
| `decision` | wheel, dated | a vote, a resolution, a consent | `by`, `about` | |

### Chapter M · Markets

*Who it serves, through what, at what price.*

| Kind | Layer | Holds | References | Also checked |
|---|---|---|---|---|
| `audience` | hub | a kind of people served, funding or supplying: `relation[]` (customer · supplier · member · investor · voter · donor · student · franchisee · licensee · beneficiary · regulator), `side` (served · funding · supplying), `geography` | `served-by` | isotype markets |
| `market` | hub | a market by taxonomy (NAICS, NACE, ISIC, GICS, UNSPSC, HS, a product taxonomy, custom): `taxonomy`, `code` | | isotype markets |
| `geography` | hub | a region served or worked in | | isotype markets |
| `channel` | hub | how it sells: `counterparty` (required), `model` (sale · revshare · flat-licence · reseller), `seller` (self · counterparty), `tenders[]` | `tenders` | rule 10 |
| `account` | wheel | a named revenue-side customer, sponsor or payer; should be restricted | `contract`, `channel`, `pricebook` | |
| `competitor` | wheel | a competitor | | |
| `positioning` | hub | how a unit places itself | `unit` | |
| `pricebook` | wheel | a list or a rate card: `kind`, `set-by`, `currency`, `rates[]`. A rate may carry `since` and `until`, the dates it is in force; a rate that carries neither takes its book's, when the book carries both. A book dated so is a book for one promotion, and it covers what its `for` lists even where it prices nothing. A rate whose `model` is `multiplier` is not a price: its `value` is a number, the share of the list price that its book charges, in the unit `share-of-list`, for the offering the rate names or, with none named, for everything in its book. A wholesale book at half of the list price says `{model: multiplier, value: 0.5, unit: share-of-list}`. A rate in the unit `share-of-list` is read as a share whatever its model says | `for`, `rates.sku`, `rates.offering` | rule 3: a rate in force must agree with the offering's price |
| `sizing` | wheel | a market size, with its measure and date | `market` | |

### Chapter P · Products: the product tree

*What it offers, and why that matters.* Chapter P is COSM 0.3, the product tree, rewritten in Comprise OES's terms.
Everything normative in COSM 0.3 is kept, as this chapter states it. What COSM 0.3 described beyond the description of a
tree (simulation, an editing API, exports and imports, the tree written back as a sketch) is reserved for a later
edition; where COSM 0.3's text and this chapter differ, this chapter holds, and the Changes appendix (section 14)
records the differences.

#### P.1 What P describes

P describes what a concern offers as a tree under its **brand**: the whole it sells under one face. Every item in the
tree answers the same nine questions (P.3). The brand does no work of its own; it is the name for what its parts make
together: a structure that holds, and the flows that turn around it. The tree points at roles, never at people.

P describes things that matter to people as the sum of their parts. Three kinds of people are in scope: those who work
on it (*inside*), those who have already chosen it (*chosen*), and those who may one day (*prospective*). People who
will never meet it are out of scope on purpose: a model that claimed to matter to them would be marketing.

#### P.2 Levels (*strata*)

Five levels. An item may directly contain anything strictly below it, so a level may be skipped: a brand may hold a
service directly.

| Level | Kind | What it is | Typically contains | May not hold |
|---|---|---|---|---|
| L4 | `brand` | the whole: legal anchor, brand-wide rules, principles, vocabulary and mattering; does no work | suite, offering; a function that serves every offering | flow, substrate, economics, affect |
| L3 | `suite` | a portfolio of offerings sold or managed together; may nest | suite, offering; a function that serves its offerings | |
| L2 | `offering` | a market-facing promise: audience, contract, price, service level | function, product, service | |
| L1 | `function` | a cluster of units that share infrastructure and a job (make, sell, fulfil, support); may nest | function, product, service | |
| L0 | `product` · `service` | the unit that does the work: a product is an artifact, a service an activity | nothing: what is inside goes in `substrate` | parts |

P has one more kind, `release` (`P:release/<unit>@<version>`: date, channels, build, notes, listings), which stands
outside the levels. A release is one version of a unit put out, not a part of the tree: it holds no parts, is no item's
part, and names the product or service it releases in `unit` (and, in `build`, the `S:codebase` it was built from,
when there is one). It carries P's identity like every P item (P.3.1). The invariants below are the tree's and pass
over a release; P's checks know the kind and hold it to these rules (`release`, P.9), and P's conditions leave
it out. A release is a dated record of the wheel (5.1); the tree itself is of the hub, with the wheel fields P.3 names.

**Invariants**, checked except where marked:

1. A direct part sits at a strictly lower level, except that a suite may contain a suite and a function a function
   (`strata`).
2. Containment is acyclic (`acyclic`).
3. Every item reaches the brand through `parts` (`orphan`).
4. The brand holds no flow, substrate, economics or affect (`brand-holds-nothing`). It should hold at least one part
   (*not checked*).
5. Products and services hold no parts (`strata`).
6. The level is declared by the kind, never inferred from depth.
7. An item has exactly one parent (`single-parent`). Shared use is `feeds` or `depends-on`, never a second parent.

The lower the level, the more description an item carries; the higher, the more it relates and the less it says.

#### P.3 The nine questions (*aspects*)

Every item answers nine questions. A field left out means *not yet asked*, never *none*: write `none` when that is the
fact. A `band` is an ordinal the concern defines (`small | medium | large`), used wherever an exact number would go
stale or leak; where a number is wanted, as in a rate or a price, a band is a range, `{band: [low, high]}`.

1. **identity**: what is it?
2. **flow**: what does it take in and put out?
3. **substrate**: what does it run on?
4. **rules**: what must it, may it, must it not?
5. **principles**: what is it for, and what does it trade off?
6. **economics**: what does it cost and earn?
7. **vocabulary**: what do its words mean here?
8. **affect**: how is it meant to feel?
9. **mattering**: to whom does it matter, and why?

**The layers of an item.** An item of the tree is of the hub, and so is its place in the tree (`parts`). Some of its
fields turn on the wheel (5.1):

| Aspect | Hub | Wheel |
|---|---|---|
| identity | all of it | `reviewed-at`, `review-every` |
| flow | what flows and between whom: `inputs[].resource`, `inputs[].from`, `outputs[].resource`, `outputs[].to`, `schedule`, `degradation` | how much: `unit`, `rate`, `series` and `tolerance` on an input or an output; `capacity`, `latency`, `errors`, `window`, `tolerance`, `buffer` |
| substrate | `assets`, `platforms`, `tools`, `vendors`, `depends-on`, `roles-required[].role` | `roles-required[].load`, `budget` |
| rules | the rule: `must`, `may`, `must-not`, `when`, `else`, `counts-as`, `source`, `scope` | `params` |
| principles | all of it | |
| economics | | all of it |
| vocabulary, affect, mattering | all of it | |

##### P.3.1 identity

| Field | Holds |
|---|---|
| `id` | `P:<kind>/<slug>`; the brand's is `P:<slug>`, with no kind. Never renamed; `name` is for display |
| `name`, `summary` | a label; one sentence |
| `type` | `brand` · `suite` · `offering` · `function` · `product` · `service` (and `release`, see P.2) |
| `owner` | the accountable role, `O:role/…`; required |
| `since`, `until` | lifecycle bounds; no `until` means active |
| `status` | the envelope's; the isotype offers only items with no status or `active` |
| `version` | of this description, not of the thing; optional; no check reads it |
| `confidence`, `consensus` | 0 to 1: how sure the elicitation was; how much the sources agreed |
| `sources` | the sources it came from (4.1) |
| `reviewed-at`, `review-every` | when a person last wrote or confirmed the item's wheel fields, and how often they are to be looked at again (5.4); optional |
| `visibility` | `public` · `internal` · `restricted`. When absent: `public` for the brand, suites and offerings; `internal` for functions; for a product or service, `public` only when one of its flows touches a market or a channel (P.5.2); for a release, its unit's |
| `kind` | the brand only: `company` · `nonprofit` · `public-body` · `project` · `community` · `product-line` · `other` |

##### P.3.2 flow

| Field | Holds |
|---|---|
| `inputs[]` | `{resource, from, unit, rate?, series?, window?, tolerance?}`; `from` is an item or an external (P.5.2) |
| `outputs[]` | `{resource, to, unit, rate?, series?}` |
| `capacity` | `{nominal, peak, unit}` |
| `latency` | `{target, p99, unit}` |
| `errors` | `{rate, modes[]}` |
| `degradation` | past capacity: `queue` · `shed` · `degrade` · `fail` |
| `schedule` | `continuous` · `batch` · `on-demand` |
| `window` | a span (5.3): the stretch of time the item's flows are judged over |
| `tolerance` | a number from 0 to 1: how far short a supply may fall and still count as keeping up. Absent: 0.10 |
| `buffer` | `{size, unit}`: how much of what it takes in may wait (a queue, a stock) |

**A rate** is a number, or `{band: [low, high]}` where an exact number would go stale or leak. `series` names the
`I:series`, `I:usage-stat` or `I:order-stat` that measures that end of the flow, when one does (5.2). `window` and
`tolerance` on an input override the item's.

**Units.** A unit is words joined by `/`: first the quantity (`txn`, `USD`, `files`, or `1` for a plain count), then
what it is per. One of the per-words may be a span of time: `hour`, `day`, `week`, `month`, `quarter` or `year`
(`h`, `d`, `wk`, `mo`, `q`, `yr` are read the same), with a whole number before it for a multiple (`2wk`). So
`txn/day`, `USD/month`, `1/day/customer`, `run/2wk`, `USD/employee/month`, `1/run`.

Two units **compare** when they name the same quantity and the same per-words, the span of time apart, and either
both name a span or neither does. Rates in units that compare are brought to one span before they are set side by
side: a day is 24 hours, a week 7 days, a year 365 days, a quarter a fourth of a year and a month a twelfth, so
`900 USD/day` and `27375 USD/month` are one rate. Rates in units that do not compare are never set side by side:
`txn/day` against `USD/day`, or `1/run` against `1/day`.

##### P.3.3 substrate

| Field | Holds |
|---|---|
| `assets[]`, `platforms[]`, `tools[]` | what it runs on |
| `vendors[]` | third parties it cannot run without |
| `roles-required[]` | `{role, load: band}` |
| `budget` | a band |
| `depends-on[]` | what it needs to exist, which it neither contains nor consumes |

##### P.3.4 rules

A rule is written as `"<actor> <aim> <object>"` under `must`, `may` or `must-not`. The actor is a role (`O:role/…`),
the reserved actor `all-roles`, or an external.

| Field | Holds |
|---|---|
| `must` · `may` · `must-not` | the rule |
| `when` | the condition; optional |
| `else` | the sanction or fallback; optional for `may` |
| `counts-as` | a constitutive rule: `"<entity> counts as <function> when <properties>"` |
| `source` | a statute, a policy, a contract, or `local` |
| `scope` | `self` (default) · `descendants` |
| `params` | the rule's numbers and dates, where a check can read them (5.5); optional |

The words of a rule are of the hub. Its `params` turn on the wheel: moving a limit, or dating it, does not reopen the
structure, and whether a limit holds is rule 15's question, never the hub's.

##### P.3.5 principles

| Field | Holds |
|---|---|
| `purpose` | one sentence |
| `value[]` | `{to, proposition}`: what it offers, and to which item or audience |
| `priorities[]` | ordered trade-offs: `"accuracy over speed"` |
| `quality[]` | `{goal, measure}` |
| `decides[]` | what it settles without escalation |

##### P.3.6 economics

| Field | Holds |
|---|---|
| `price` | `{model, value?, unit?}`; model `free` · `flat` · `usage` · `seat` · `tiered` · `internal`; or `none`. `value` is a number, or `{band: [low, high]}` |
| `cost` | `{model, band}` |
| `margin` | a band |
| `settles-with[]` | `{node, basis}`: an internal chargeback or revenue share |

Every offering has a price, `none`, or an open question (rule 3).

##### P.3.7 vocabulary

| Field | Holds |
|---|---|
| `terms[]` | `{term, means, maps-to?, overrides?}`; `overrides: true` declares a deliberate divergence from an inherited word |
| `assumes[]` | what it takes for granted |
| `trusts[]` | `{node, for}`: what it assumes an upstream item has done |
| `boundary[]` | what it declines to know about |

##### P.3.8 affect

Offerings must declare affect; other items may.

| Field | Holds |
|---|---|
| `audience` | who feels it: an item, an external or an audience |
| `elicits[]` | `{feeling, intensity 0–1, when?}` |
| `avoids[]` | feelings to prevent |
| `probes[]` | hooks a simulation can call; default `satisfaction` · `motivation` · `anticipation` · `reward` |
| `tone[]` | register words |

##### P.3.9 mattering

The aspect the rest exist for. Affect says how an item is meant to feel; mattering says why it counts: what would be
lost, and by whom, if it stopped tomorrow.

| Field | Holds |
|---|---|
| `to-the-whole` | one sentence: what the whole loses without it. Required on every item but the brand |
| `weight` | `critical` · `major` · `supporting` · `peripheral` |
| `inside[]` | `{who, because, stakes?}`: the people who work on it; `who` lists roles |
| `chosen[]` | `{who, because, stakes?}`: people who have already chosen it; required on offerings and the brand |
| `prospective[]` | `{who, because, barrier?}`: people who may; required on offerings and the brand |

Each entry may carry its own `confidence` and `sources`, and any entry or field may be an open question. Two people who
choose the same thing for different reasons are two entries. Mattering does not inherit and does not sum. The question
that draws it out is always the same: *if this stopped tomorrow, who would notice first, and what would they lose?*

#### P.4 Roles, not people

People never appear in P. Names, emails, pronouns and personality words must not be written; the checks flag personal
pronouns and pairs of capitalized words that look like a name (P.9). People appear only as roles, `O:role/<Slug>`, which live in O (chapter O): a name, duties, decision rights, an escalation path,
the items it governs, and `variance` for behaviour that matters to the business.

When a person's behaviour matters, it is recorded in one of three systemic forms: `variance` on the role (execution,
cadence drift), a rule's threshold and a flow's latency, or divergent vocabulary between items that feed each other.

#### P.5 Relations and inheritance

##### P.5.1 Relations

Six relations. None is a separate edge object: each lives in the aspect it belongs to, so an item is self-contained and
the graph is derived.

| Relation | From → to | Written in |
|---|---|---|
| part-of | item → item, strictly downward | `parts:` on the parent |
| feeds | item → item or external | `flow.outputs[].to` and `flow.inputs[].from` |
| depends-on | item → item or external | `substrate.depends-on` |
| governed-by | item → role | `owner:`, and `governs:` on the role in O |
| bound-by | item ↔ item or external | a `C:contract` in chapter C |
| maps | term → term | `vocabulary.terms[].maps-to` |

`feeds` is declared at both ends: the provider says where its output goes, the consumer where its input comes from.
An edge only one end declares is a warning (`flow-mirror`), except where either end is a brand, suite, offering or
function, whose flows are derived from their parts.

##### P.5.2 Externals

In a Holotype, P declares no externals of its own. **Every reference out of P is an external**, and its kind is
derived from what it names:

| A reference to | Is an external of kind |
|---|---|
| `M:audience/…`, `M:account/…`, `M:market/…` | market |
| `M:channel/…` | channel |
| `S:vendor/…` | vendor |
| `S:system/…`, `S:platform/…` | platform |
| `C:counterparty/…`, a concern, an id in another concern | partner |

A reference out of P that resolves to nothing is an error (`ref-unresolved`).

##### P.5.3 Inheritance

Three aspects flow down the tree; six do not.

| Aspect | Inherits |
|---|---|
| rules | yes, when `scope: descendants` |
| principles (`priorities`) | yes |
| vocabulary | yes |
| identity, flow, substrate, economics, affect, mattering | no |

A child may redefine an inherited word, but must say so with `overrides: true` (or map it with `maps-to`); silent
redefinition of a brand word is an error (`override-explicit`). A child may add rules and may narrow a `may`; it must not
weaken an inherited `must` or `must-not` (*not checked*, section 13.3). The effective item, with every inherited line marked with
the ancestor it came from, is what an item's card shows.

#### P.6 The sketch (shorthand)

For whiteboards, interviews and chat. One item per line; indentation is containment; the first line is the brand.
Expanding a sketch writes the canonical YAML with an open question on every aspect the sketch did not fill (`python -m
core align sketch`, which runs the product-tree tooling's `expand` and adds the Comprise namespaces).

| Mark | Means | Lands in |
|---|---|---|
| `suite/` `offering/` `function/` `product/` `service/` | the kind | identity |
| indentation | part-of | `parts` |
| `> target` | feeds | `flow.outputs`, and the target's inputs |
| `~ target` | depends-on | `substrate` |
| `@Role` | owner | identity |
| `$49/mo` `$4/seat` | price | economics |
| `:) feeling` | elicits | affect |
| `! "must …"` | a rule | rules |

```text
meadow @Founder ! "must-not store card numbers"
  suite/books
    offering/ledger @Founder $49/mo :) relief, trust
      function/ingest ~ext/banks
        service/bank-sync > service/reconcile
        product/csv-importer > service/reconcile
      service/reconcile > offering/ledger
  offering/payroll @Payroll-Owner $4/seat :) fairness
    service/tip-out > offering/payroll
offering/ledger > offering/payroll, service/tip-out
```

A cross-tree edge is written at column zero. Nothing the sketch does not say is guessed.

#### P.7 The files of P

```
atoms/<concern>/P/
  brand.cosm      cosm: 0.3, then brand: (the L4 item, id P:<slug>)
  nodes.cosm      nodes: (every other item of the tree)
  doc.cosm        reading:, history:, findings:, sources: (the document, not the model)
```

- `cosm: 0.3` heads each file. A file without it loads; `opi:` (the oldest key) is read the same way.
- `brand:` holds the root item. A COSM 0.2 `firm:` block is read as `brand:`; a writer must write `brand:`.
- `reading` (how to read the draft: date, author, mode, perspective, note), `history` (dated events that explain the
  shape), `findings` (what the structure already shows: check, nodes, finding, proposal) and `sources` (the P items'
  sources) carry the document. The export renders them; nothing is assembled by hand.
- `roles:`, `externals:` and `contracts:` inside P are legacy: read, never written. Roles live in O, contracts in C,
  externals are derived (P.5.2).
- Ids in P files are namespaced (`P:offering/ledger`, `O:role/Founder`); the tooling strips and restores the namespace
  when it hands the tree to the product-tree checks.
- `type: firm` loads as `brand`, and `type: stack` as `function`, with a note. A writer must write the current kinds.
- P may be `module: none` with a reason. A concern whose P has neither a brand nor `module: none` is an error.

#### P.8 Drawings

Every drawing is a view over the same items, never drawn by hand. The text is canonical; the drawing is derived.

| Level | Mermaid shape | Reads as |
|---|---|---|
| brand | `id((Name))` | the whole |
| suite | `id{{Name}}` | a portfolio |
| offering | `id([Name])` | a promise |
| function | `id[[Name]]` | a cluster |
| product | `id[Name]` | an artifact |
| service | `id(Name)` | an activity |
| role | `id>Name]` | a position |
| external | `id[/Name/]` | a market, channel, vendor or partner |

| Relation | Mermaid |
|---|---|
| part-of | nesting, or `---` in flat views |
| feeds | `==>`, labelled with the resource |
| depends-on | `-.->` |
| governed-by | `--o`, from the role to the item |
| bound-by | `<-->`, labelled with the contract |
| maps | `-. maps .-` |

The views (the product-tree tooling's `render`): `map` (the tree with feeds over it), `tree`, `flow`, `affect`,
`mattering`; a `substrate` view and a `rules` view are reserved for a later edition. The app draws P in its own renderers
(section 12); the card (`card`) and the text tree (`ascii`) are the product-tree tooling's.

#### P.9 P's checks

Two levels. The per-item checks run on every write; the conditions judge the whole tree, six for the hub and one for
the wheel, and rule 1 (section 9) reports them, once for each layer. Severities: an error blocks, a warning is
recorded, a note is advice.

| Check | Severity | Fails when |
|---|---|---|
| `type` | error | the kind is not one of P's levels or `release` |
| `type-prefix` | error | the id's kind disagrees with `type` (the brand's id has no kind) |
| `legacy` | note | `firm` or `stack` was read as `brand` or `function` |
| `identity-min` | error | id, name, type, summary or owner is missing |
| `visibility` | error | not `public`, `internal` or `restricted` |
| `strata` | error | a part is undeclared or not strictly below (suite in suite and function in function allowed); a unit holds parts |
| `role-exists` | error | the owner is not a declared role |
| `brand-holds-nothing` | error | the brand has flow, substrate, economics or affect |
| `flow-ends` | error | an input has no `from` or an output no `to` |
| `external-exists` | error | a `from`, `to` or `depends-on` names nothing |
| `units` | warning | a rate without a unit |
| `flow-unit-mismatch` | warning | the two ends of a feeds edge give units that do not compare (P.3.2) |
| `rule-syntax` | warning / error | the actor is not a role, `all-roles` or an external (warning); a rule has no aim (error) |
| `params` | error | a rule's `params` is not of the shapes of section 5.5 |
| `override-explicit` | error | a brand word is redefined without `overrides: true` or `maps-to` |
| `affect-on-offerings` | warning | an offering declares no affect |
| `mattering` | error | mattering is not a mapping |
| `mattering-declared` | warning | no mattering, or no `to-the-whole` (brand exempt) |
| `mattering-weight` | error | `weight` is not one of the four |
| `mattering-refs` | error | a `who` names no declared role, external or item |
| `mattering-because` | warning | an entry has `who` but no `because` |
| `mattering-on-offerings` | warning | an offering or the brand lacks inside, chosen or prospective |
| `mattering-inside` | note | an owned item has no `inside` entry |
| `confidence` | note | `confidence` or `sources` missing |
| `no-humans` | warning | a personal pronoun in identity, rules or principles; a singular one in mattering |
| `no-humans?` | note | two capitalized words that could be a person's name |
| `orphan`, `single-parent`, `acyclic` | error | containment is broken (P.2); a release is never an orphan |
| `release` | error | a release holds parts or is an item's part, or its `unit` is not a product or service of the tree (P.2) |
| `flow-mirror` | warning | a feeds edge only one end declares (P.5.1) |

**The hub's conditions.** The tree holds together only when all six are `ok`:

1. **rule-consistency.** No `must` and `must-not` share an aim.
2. **closure.** No `orphan`, `external-exists`, `role-exists`, `brand-holds-nothing` or `mattering-refs` error.
3. **vocabulary-closure.** Two items joined by a feeds edge never define the same word differently.
4. **role-coverage.** Every role of the concern owns an item of the tree, has a `governs` list, or is a pool.
5. **affect-declared.** Every offering has an affect audience and at least one feeling.
6. **mattering-declared.** The brand and every offering name all three constituencies; every other item says what the
   whole loses without it. An open question makes it *unverifiable*, not a violation.

Holding together is a property of a description, not a promise about the business. A concern's tree can hold together
while the concern loses money. It means the description is closed: nothing dangles, nothing contradicts, nothing
points outside without saying so. None of the six reads a rate, a price or a date, so nothing that turns can keep the
tree from holding.

**The wheel's condition: flow-continuity.** Over a window of time, what each part of the tree needs is supplied. It
is judged edge by edge. An internal edge is an input whose `from` is an item of the tree, set beside the outputs
that item sends it for the same resource.

- **Measured or declared.** An end that names a `series` is read from it over the window. An end without one is its
  declared rate, taken as steady over the window. A band is read as its range: the low end of what is needed, the
  high end of what is supplied.
- **The window** is the input's `window`, else its item's `flow.window`, else the longest span the edge's units name.
- **Units.** The supplying outputs are brought to the input's unit (P.3.2) and summed.
- **The tolerance** is the input's `tolerance`, else its item's `flow.tolerance`, else 0.10.

Each edge is in one of five states:

| State | When | Counts as |
|---|---|---|
| `ok` | over the window, the supply, raised by the tolerance, reaches the need | ok |
| `lagging` | it does not, the consuming item's `degradation` is `queue`, and the shortfall over the window is no more than its `buffer`: the work waits and catches up | a finding |
| `over-capacity` | the edge is supplied, and the item's inputs in units that compare with its `capacity`, summed over the window, are above `capacity.nominal` and no more than `capacity.peak` | a finding |
| `breach` | the supply falls short and nothing covers it, or the item's inputs are above `capacity.peak` | a violation |
| `unmeasured` | a rate is missing or an open question at either end, or the two ends' units do not compare | unverifiable |

The condition is `ok` when no edge is in breach or unmeasured; a *violation* when any edge is in breach;
*unverifiable* when none is in breach and any is unmeasured. A tree with no internal flows is `ok`. With plain
numbers, one unit and no series, `ok` is the old test: an input is supplied when it is no more than its providers'
outputs raised by a tenth.

Flow-continuity never asks the flows to balance. A company whose flows all balanced would have stopped; this asks
only that, over a stretch of time, nothing the tree needs runs short without a buffer to carry it.

#### P.10 How P renders for an audience

The **internal** rendering holds everything. The **external** rendering keeps the shape of the whole (the brand, the
suites, the offerings, the public units, the words, the externals, mattering to the chosen and the prospective) and
drops substrate, costs, margins, settlements, role details, open questions, findings, checks and every item that is not
public by P.3.1. The top of the tree looks the same to a customer as to an employee; only the depth differs. The pack,
a published atom and the isotype's offers all use this rule.

#### P.11 (withdrawn)

Chapter P.11 was withdrawn in edition 0.5.4; its content, where it survives, is in the Changes appendix (section 14).

#### P.12 (withdrawn)

Chapter P.12 was withdrawn in edition 0.5.4; its content, where it survives, is in the Changes appendix (section 14).

### Chapter R · Representations and reflections

*What it says, and what others say back.*

| Kind | Layer | Holds | References | Also checked |
|---|---|---|---|---|
| `surface` | hub | where it speaks: a website, a store page, a listing, a profile; `kind`, `url` | `presents`, `hosted-on` | rule 10 for platform surfaces; the isotype's domains come from public `kind: website` surfaces with no counterparty |
| `brand` | hub | a further brand, scoped to a unit or suite (the concern's own brand is P's brand item) | `scope` | |
| `persona` | hub | a sanctioned public identity; its link to a person is restricted | | |
| `claim` | hub; wheel: `evidence` | something it says: `text`, `about`, `on`, `evidence` (`state`: whole · partial · contested · unsupported) | `about`, `on`, `evidence.by` | rule 7 |
| `rendering` | hub | a document made for an audience from a perspective | `audience`, `perspective` | |
| `reflection` | wheel, dated | what others say: a review, a rating, coverage, a regulator's finding | `about`, `surface` | rule 9 via a reflections grant |

### Chapter I · Inventories

*What exists, is stocked or is listed.*

| Kind | Layer | Holds | References | Also checked |
|---|---|---|---|---|
| `feed` | hub; wheel: `schedule`, `every`, `max-age`, `status` | a live source (a shop platform, a CSV, rows typed by hand, an MCP source): `adapter`, `counterparty`; `schedule`, and `every`, a span: how often it is pulled, its cadence (5.3); `max-age` | `system`, `mapping` | rules 9, 10 |
| `sku` | hub; wheel: `billing`, `priced-by` | a stock item: `kind` (finished-good · raw-material · digital · subscription-plan · service-sku · bundle · …), `unit`, `billing`, `entitles` | `entitles`, `requires`, `parent`, `priced-by` | rule 2 |
| `mapping` | hub | rows from SKUs to P units (`maps-to` or `entitles`), and exclusions with reasons | `feed`, `rows.sku`, `rows.maps-to`, `rows.entitles`, `exclusions.sku` | rule 2 |
| `location` | hub | a place stock sits: `site`, `kind`, `stock-owner` | `stock-owner` | |
| `series` | wheel | a measure over time on an item (on-hand, available, balance, …); its points may live in the local database | `of` | rules 1, 15, where a flow or a limit names it |
| `listing` | wheel | an item listed on a channel, at a release | `sku`, `channel`, `version` | |
| `position` | wheel | a fund's holding | `bond`, `instrument` | |
| `capacity` | wheel | beds, seats, hours, servers, with occupancy | `of` | |
| `usage-stat`, `order-stat` | wheel | series that feed P's rates | `of` | rules 1, 15, where a flow or a limit names it |

SKUs a feed brings in live in the local database, not the files; a mapping row may name one (section 7.4). The
declaration of a feed (what it reads, through which system, mapped how) is of the hub; when it runs, and everything it
brings, is the wheel's.

### Chapter S · Stacks

*The systems and vendors it runs on.*

| Kind | Layer | Holds | References | Also checked |
|---|---|---|---|---|
| `system` | hub | a system it runs: `category`, `regulatory-criticality`. What it costs and what a census finds of it are kept in the local database, on the wheel | `vendor`, `admin`, `used-by` | rule 4: an owner and a referrer, or it is orphan spend |
| `platform` | hub | one declared platform from the shipped catalogue of platform shapes | | rule 10 |
| `vendor` | hub | a supplier of systems or services | `contract` | rule 10 |
| `integration` | hub | data moving between two systems | `from`, `to` | |
| `datastore` | hub | where a system keeps data | `system` | |
| `account` | wheel | an account on a system, and who holds it | `system`, `holder` | |
| `codebase` | hub | source code, and what it runs; `fabula`, optional: the fabulac that describes the code. Whether that fabulac is fresh against its source is the wheel's | `runs` | `codebase-fabula` (`fabula`) |

**A codebase's fabulac.** A codebase may point at a **fabulac**, the fabula of a folder of source code, as MacroCOSM OES
(https://macro.cosmoes.org/), its section 18.4.7, defines it, in its `fabula` field: the path of a `.fabulac.cosm`
file inside the Holotype, relative to its root and written with `/`, conventionally under `codebases/`
(`fabula: codebases/firefox.fabulac.cosm`). The field is a path, not a reference (section 7): it names a file of the
volume, never an item, and it never leaves the Holotype.

- **Checked** (`codebase-fabula`): the file must be there, inside the Holotype, load, and declare `oes: fabula/1` with
  `flavour: fabulac` (an error otherwise). When the source folder the fabulac describes is present (the folder its
  `source.path` names, relative to the fabulac's file), the fabulac must be fresh against it, its tree digest unchanged
  (a warning when it is stale). With no folder present, freshness is not judged.
- **Shown.** A reader shows the fabulac's atem line beside the codebase, under the codebase's visibility (4.2). No other
  part of the fabulac is rendered from the Holotype.
- **Read, never built.** Comprise OES reads a fabulac; it does not build one. A fabulac is made by decompiling the
  folder, as MacroCOSM OES defines it, and one a Holotype holds was made elsewhere and copied in.

### Chapter E · Employees

*The people: counted here, never named.* Every person with a position, a membership or a credential. E is the only
module with personal data, and it is never in a file (2.6). Its kinds are tables in the local database:

| Kind | Where | References |
|---|---|---|
| `person` | `persons`, the name and data sealed | |
| `assignment` | `assignments`: a person in a position, with a share, dates and the employer | `position`, `employer` |
| `membership` | `memberships`: a person in an audience (member-owner, partner, player) | `audience` |
| `credential` | `credentials`: a licence or certification a person holds; issuer, scope and data sealed | |
| `access` | `access`: a person's level of access to the Holotype in the app, one row per person per concern: `admin` · `steward` (with `scope`, the modules the person edits) · `editor-of-own` · `viewer`. An active person with no row is a `viewer`. The row holds the person's id and no personal data, and is not sealed | |
| `intake`, `continuity` | a person's profile, inside `persons.data` | |
| `broadcast` | declared; reserved for a later edition | |

A person's profile may hold `allograph`, the tag of the person's own listing in the Allograph Registry (Ascribe, its
section 14.8). Only the person writes it, on their own profile page, which takes the tag or its address and keeps the
tag alone. It is sealed in `persons.data` with the rest of the profile, carried over a re-import, and never in a file,
an export or the isotype; admins read it as they read the rest of a profile. Nothing else of the person's listing is
kept: the company reads the entry from the registry when it needs it (11.3).

Pages show E as counts. Rules 6, 12 and 13 read it from the local database; without it they are unverifiable, unless
E is `module: none` (or the database says `people: none`) with a reason.

**E's layers.** Every kind of E is of the wheel: people join, move and leave, and who holds a seat or a credential,
and who may edit, turns with them. Rules 6, 12 and 13 are wheel rules, so people not yet imported never keep the
structure from being signed. What the hub holds of E is only its declaration: that the people are kept in the local
database, or that E is `none`, with the reason.

---

## 6. Paths

Every concern, module, kind, item and field has a **path**: its id respelled as a location.

```
mozilla-foundation/P/offering/creative-futures      ⇄   atom/mozilla-foundation//P:offering/creative-futures
```

A path is `<concern>/<module>/<kind>/<slug>`, with `#<field>` for a field. The shorter prefixes name the folder
levels. Paths are accepted beside ids, never instead of them.

### 6.1 Properties

- **A respelling.** A path is computed from an id, and an id from a path, with no lookup. Every item of the reference
  implementation's sample Holotypes has a path, and every path turns back into its id.
- **Slug-based.** It is built from slugs, which never change when an item is renamed.
- **Absolute.** It always starts with the concern. There are no relative paths: a bare id inside a concern becomes a
  path by adding that concern.
- **ASCII, and one spelling.** No colon, so it is safe as a file name on Windows; no percent-encoding, no `..`, no
  leading or trailing slash. A path has exactly one spelling, and a reader refuses any other rather than guessing.
- **An address, never a door.** A path never touches the disk by itself. It names a row; it is never joined to a folder
  to open a file.

### 6.2 Grammar

```
path         = concern-path / vendor-path
concern-path = concern [ "/" module [ "/" kind [ "/" slug [ "#" field ] ] ] ]
vendor-path  = "vendor/" domain "/" concern                    ; a vendor-published atom, as a whole
concern      = alnum *( lower / DIGIT / "." / "-" )            ; ATOM_RE's slug: [a-z0-9][a-z0-9.-]*
domain       = concern                                          ; the vendor's domain, lowercase
module       = "C" / "O" / "M" / "P" / "R" / "I" / "S" / "E"
kind         = lower *( lower / DIGIT / "-" )                   ; a kind the module declares, or "brand" in P
slug         = alnumx [ *( alnumx / "." ) alnumx ]              ; [A-Za-z0-9]([A-Za-z0-9._@-]*[A-Za-z0-9_@-])?
alnumx       = ALPHA / DIGIT / "_" / "@" / "-"
field        = key *( "." key / "[" 1*DIGIT "]" )
key          = ( ALPHA / DIGIT ) *( ALPHA / DIGIT / "_" / "-" )
```

A kind segment must be a kind of that module in the manifest; `brand` is accepted in P (6.4.1). A field may follow
only an item. Segments are case-sensitive: module letters are capitals, kinds and concerns lowercase, slugs as written.

### 6.3 From an id to a path, and back

| The id | The path | Names |
|---|---|---|
| `atom/<concern>` | `<concern>` | a concern (its folder) |
| (a concern, a letter) | `<concern>/<M>` | a module (its folder; a group of tables) |
| (a concern, a letter, a kind) | `<concern>/<M>/<kind>` | a kind (a table) |
| `<M>:<kind>/<slug>` inside `<concern>` | `<concern>/<M>/<kind>/<slug>` | an item (a row) |
| `atom/<concern>//<M>:<kind>/<slug>` | `<concern>/<M>/<kind>/<slug>` | the same item, from anywhere |
| `P:<slug>` inside `<concern>` | `<concern>/P/brand/<slug>` | P's brand item |
| an item and a field path | `<item path>#<field>` | a field (a cell) |
| `vendor/<domain>/<slug>` | `vendor/<domain>/<slug>` | a vendor-published atom |

The module and kind levels have no id; the path is their only name. The reverse is the same table read right to
left. The concern of a bare id is the concern whose files hold it.

### 6.4 Edge cases, settled

#### 6.4.1 P's brand item

The brand's id has no kind: `P:<slug>`. Its path puts the kind in: `<concern>/P/brand/<slug>`.

```
mozilla-foundation/P/brand/mozilla-foundation    ⇄   P:mozilla-foundation   (in atom/mozilla-foundation)
mzla/P/brand/thunderbird                         ⇄   P:thunderbird          (in atom/mzla)
```

This is one-to-one because `P:brand/<slug>` is never a valid id: the checks require the brand's id to have no kind and
every other P item's kind to match its type. `<concern>/P/brand` is the brand's table, with one row. The brand's slug
need not equal the concern's (`mzla`'s brand is `thunderbird`). `<concern>/P/<slug>` is not a path: the third segment
is always a kind. `R:brand/…` is an ordinary R item (`mozilla-foundation/R/brand/mozilla-foundation`).

#### 6.4.2 Kinds that share a file

The kind level is a table, not a file. `mozilla-foundation/C/charter/articles` names the charter wherever it is
written; it happens to be in `C/entity.cosm`, beside the entity, a policy, filings and an event. Moving an item to
another file changes neither its id nor its path. The file is metadata, shown in Details and in messages.

#### 6.4.3 Relationships

A relationship between two concerns is written in both (3.2), with one id. Each copy has a path in its own concern, and
both name the same relationship:

```
mozilla-foundation/C/bond/foundation-controls-org    the copy in the from concern (cite this one)
mozilla-org/C/bond/foundation-controls-org           the mirror in the to concern
```

Cite the copy in the `from` concern. A relationship to an outside organization has one copy, in the concern that names
it.

#### 6.4.4 Outside organizations

An outside organization is an ordinary item of C: `mozilla-corporation/C/counterparty/google`. Its global id is a
field (`#global-id`), not a path: a path addresses the volume, never the world.

#### 6.4.5 Vendor-published atoms

A vendor-published atom's path is its id, `vendor/<domain>/<slug>`, and nothing below it. Its items have no address in
the customer's Holotype in `comprise/1`: they belong to the vendor's own Holotype, where they are an ordinary concern,
and the qualified form (6.4.7) addresses them there. `vendor/<domain>/<slug>` never collides with a concern named
`vendor`, because a concern path's second segment is a module letter, a capital, and a domain never is. The examples in
this section are placeholders, not items of a sample Holotype.

#### 6.4.6 Fields

`#` and a field path name a field of an item. The field path is the one the checks already write for open questions:
keys joined by `.`, list positions as `[n]`, counted from zero.

```
mozilla-foundation/C/contract/artists-make-technology#terms
mozilla-foundation/P/offering/mozilla-festival#economics.price
meadow/P/offering/ledger#flow.outputs[0].to
mozilla-foundation/C/bond/foundation-licenses-corporation#scope[0]
```

A field path names a value that is there; a path to a missing field names nothing. An open question on a whole item
(a `pending:` key on the item) is addressed by the item's path with no field. A key outside the `key` rule (one with a
slash or a space) has no field path. In a URL, `#` is the fragment: the browser keeps it across the redirect, so
`/h/{key}/at/<path>#<field>` opens the item's page (the item, not the field); the command line and MCP address fields
(6.5).

#### 6.4.7 The qualified form

For use outside one install, a path is qualified with the MiniCOSM and the Holotype:

```
oes:comprise/<holotype>/<path>
oes:comprise/mozilla/mozilla-foundation/P/offering/creative-futures
oes:comprise/meadow/meadow/P/brand/meadow
oes:comprise/mozilla                                    the Holotype itself
```

`<holotype>` is the Holotype's id without `holotype/` (`holotype/mozilla` → `mozilla`). The form carries no version:
a path keeps its meaning across versions of a MiniCOSM, and a change that would alter a path's meaning must be a new
MiniCOSM. A Holotype's id is unique within one install's registry, not in the world; a globally unique Holotype name
and a resolver for qualified paths across installs are reserved for a later edition. A qualified path names a private
address; it opens nothing to a reader who may not see it.

#### 6.4.8 Case, characters and what has no path

- Ids and paths are case-sensitive and keep their case: `meadow/O/role/Founder`. Two ids that differ only in case are
  two items, and a case-insensitive file system (Windows, macOS by default) would merge them if a writer ever used paths
  as file names. `comprise/1` never does; a tool that does must refuse such a pair. *Not checked:* the checks do not
  warn about ids that differ only in case (section 13.3).
- A slug uses ASCII letters, digits, `.`, `_`, `@` and `-`, and never ends in `.` (Windows drops a trailing dot). This is
  the set the tooling already reads in bare P ids, and it holds `P:release/<unit>@<version>`. No segment is a Windows
  reserved name, alone or before a dot (6.6).
- An id whose slug falls outside that set (one with a slash, a colon, a `#`, a space or a non-ASCII letter) parses as an
  id but has **no path** in `comprise/1`; the command line says so. *Not checked:* the checks do not warn about such ids
  (section 13.3).
- The catalog's own entries (sources, sessions, grants, groups, attestations) have no path in `comprise/1`.

### 6.5 Where paths are accepted

Beside ids, never instead of them:

| Where | What it does |
|---|---|
| the CLI | `python -m core path <holotype> <id-or-path>` prints the path, the id, what it names, its name, its file and its qualified form; it also takes a qualified path or an id with `#<field>`, and `--atom atom/<slug>` says which concern a bare id is read in. It exits 1 when nothing is there |
| MCP | `node` takes an id or a path (either may end in `#<field>`) and returns `path`; `context`, `pending` and `lint` take a concern's path `<slug>` as their `atom`; `search` hits carry `path`; `pending` keeps `path` (the field path, as before) and adds `item_path` (`<item path>#<field>`) |
| the export | each item's heading carries its path after its id, and each open question its address `<item path>#<field>` |
| the app | `/h/{key}/at/<path>` redirects: a concern to the Overview rooted at it, a module to its chapter, a kind to the Overview rooted at that table (a kind of P, or a kind with nothing visible in it, to the module's chapter), an item to its page, a vendor-published atom to its page. The item page shows its path in Details, with Copy |

The app's own links stay id-based (`/h/{key}/node/<concern>/<id>`); `/at/` is how a path opens. A browser never sends
`#<field>` to the server, so `/at/` opens items and folders, and the CLI and MCP address fields. `/at/` takes the path
only, never the qualified form: it already knows the Holotype.

### 6.6 Scope and safety

- A path to something the reader may not see answers exactly as its id would: the same 404, no name, no link. A path is
  never a way around visibility.
- Refused, never normalized: `..` and `.`; an empty segment; a leading slash (an absolute path) or a trailing one;
  percent-encoding, an encoded slash included (the app checks the path exactly as it was sent); a backslash; whitespace,
  control characters and anything outside ASCII; a colon; a segment ending in a dot; a segment that is a Windows reserved
  name (`con`, `prn`, `aux`, `nul`, `com0` to `com9`, `lpt0` to `lpt9`, in any case, wherever it stands), alone or before
  a dot (`con.txt`, `NUL.tar.gz`: Windows reserves those too); a second `#`; a kind its module does not declare; more
  than four segments.
- A path is resolved against the loaded Holotype, never against the disk.

### 6.7 Examples

Every example in this document resolves on the reference implementation's sample Holotypes.

| Path | Id | Names |
|---|---|---|
| `mozilla-foundation` | `atom/mozilla-foundation` | a concern |
| `mozilla-foundation/P` | (atom/mozilla-foundation, P) | its Products module, 33 items |
| `mozilla-foundation/P/offering` | (atom/mozilla-foundation, P, offering) | its offerings, 8 items |
| `mozilla-foundation/P/offering/creative-futures` | `P:offering/creative-futures` | an offering |
| `mozilla-foundation/P/brand/mozilla-foundation` | `P:mozilla-foundation` | the brand item |
| `mzla/P/brand/thunderbird` | `P:thunderbird` | a brand whose slug is not the concern's |
| `mozilla-foundation/R/brand/mozilla-foundation` | `R:brand/mozilla-foundation` | an R brand |
| `mozilla-foundation/C/charter/articles` | `C:charter/articles` | a charter, in `C/entity.cosm` |
| `mozilla-foundation/M/geography/operations` | `M:geography/operations` | a geography, in `M/markets.cosm` |
| `mozilla-corporation/S/codebase/firefox` | `S:codebase/firefox` | a codebase, in `S/systems.cosm` |
| `mozilla-foundation/C/bond/foundation-controls-org` | `C:bond/foundation-controls-org` | a relationship, from end |
| `mozilla-org/C/bond/foundation-controls-org` | `atom/mozilla-org//C:bond/foundation-controls-org` | its mirror |
| `mozilla-corporation/C/counterparty/google` | `C:counterparty/google` | an outside organization |
| `mozilla-org/C/ip/mozilla-trademarks` | `atom/mozilla-org//C:ip/mozilla-trademarks` | a mark, as another concern cites it |
| `mozilla-foundation/O/role/Executive-Director` | `O:role/Executive-Director` | a role (case kept) |
| `mozilla-foundation/P/offering/mozilla-festival#economics.price` | (`P:offering/mozilla-festival`, `economics.price`) | an open question's field |
| `mozilla-ai/E` | (atom/mozilla-ai, E) | a module that is `none`, with its reason |
| `meadow/P/brand/meadow` | `P:meadow` | Meadow's brand |
| `meadow/P/offering/ledger#flow.outputs[0].to` | (`P:offering/ledger`, `flow.outputs[0].to`) | a field inside a list |
| `meadow/O/role/Founder` | `O:role/Founder` | a role |
| `meadow/C/counterparty/banks` | `C:counterparty/banks` | an outside organization |
| `meadow/I/sku/ledger-monthly` | `I:sku/ledger-monthly` | a stock item |
| `meadow/E` | (atom/meadow, E) | a module holding only a README |

---

## 7. References

A reference is an id written in a field: a foreign key.

### 7.1 Forms

| Form | Example | Names |
|---|---|---|
| bare | `O:role/Founder` | an item in the same concern |
| qualified | `atom/mozilla-org//C:ip/mozilla-trademarks` | an item in another concern of the Holotype |
| a concern | `atom/mozilla-org` | a concern |
| the brand | `P:meadow` | P's brand item |
| a vendor | `vendor/<domain>/<slug>` | a fetched vendor-published atom |
| an outsider by kind | `ext:<kind>/<slug>`, as in `ext:carrier/ups` | an outside organization with no item of its own (3.3); the kind is one of supplier · carrier · vendor · maker · platform · partner · customer · regulator · other |
| at a version | `<id>@<version>`, as in `S:integration/carrier-apis@v3` or `ext:supplier/acme-yarns@2026-10` | what the id names, at the version written after `@` |
| a typed link | `{rel: …, to: <id>}` | the `to` (or `id`) inside it |
| a sentinel | `none`, `self` | nothing, on purpose; the concern itself |
| an open question | `{pending: "…"}` | an answer still owed (section 8) |

An item's own id is written bare in its concern's files; an item id that names another concern is an error
(`id-atom`). References to items of the same concern are written bare too.

### 7.2 Where references are checked

The envelope's reference fields (section 4) and each kind's reference fields (section 5) are checked as references:
each value must be an id string of one of the forms above that resolves, or a sentinel, or an open question. In P every
string that looks like an id outside P is checked the same way (P.5.2). A path is not a reference: files hold ids.

### 7.3 Resolution

A bare id resolves in its own concern's module; a qualified id in the named concern; `atom/<slug>` to the concern;
`vendor/…` to the fetched vendor. Anything else resolves to nothing, and that is an error (`ref-unresolved`), with
these exceptions:

- a vendor id not yet fetched is a warning (`vendor-missing`);
- a SKU named by a mapping row, a price-book rate or an exclusion that a feed brought in resolves against the local
  database; before any feed has been pulled it is a warning (`sku-unverified`);
- a typed link with neither `to` nor `id` is skipped;
- an `ext:` reference names nothing in the Holotype, on purpose: its form and its kind are checked, and one that is
  malformed or of a kind outside the list is an error;
- a version after `@` is set aside before the id is resolved.

### 7.4 Scope

A reference to an item the reader may not see stays as the id with no name (4.2). Resolution never depends on the
reader; display does.

### 7.5 Named relations

The cross-module relations have names (owner, holds, serves, sold-through, priced-by, maps-to or entitles, listed-on,
runs-on, presents, about, bound-by, shared-with, feeds, attributed-to, at, twin, counterparty, licensed-by,
requires-credential, member-of). In `comprise/1` each is a field; the relation's name is the field's, and the checks know
them only as reference fields. A typed link's `rel` is free text.

---

## 8. Open questions

An **open question** (*pending*) is a value nobody has yet given, written where the value would go:

```yaml
terms: {pending: "funding amount and term are not published"}
pending: After the 2026 transfer the FAQ says Mozilla.org owns the trademarks; which entity is the licensor now?
```

- **Pending beats plausible.** A writer must never guess a value; it writes the question instead.
- **Who answers.** The item's owner; a role answers for itself; otherwise "unassigned". The checks list every open
  question with its item, its field path and who can answer it (`python -m core pending`).
- **Its address.** The item's path plus the field path (`…/C/contract/artists-make-technology#terms`); an open question
  on the whole item is the item's path.
- **What it does to the checks.** An open value is never an error. It makes a rule *unverifiable* where the rule needs
  the value (a price, a rate, a reporting line, a counterparty). An unverifiable hub rule refuses signing (an open
  reporting line, an open counterparty); an unverifiable wheel rule (an open price, an open rate) is recorded in the
  wheel's status and refuses nothing (9.4).
- **Not the same as "not disclosed".** `provenance.state: not-disclosed` says the subject declined to say: a fact.
- **Not the same as "to fill in".** *To fill in* counts the details the question banks (below) would still ask about an
  item, its open questions included; an item with nothing left to fill in is **complete**. The three health figures
  (open questions, to fill in, complete) come from one place.

**Asking** (*elicitation*). Comprise OES fills a Holotype by asking with the dialectic, the core's one way of asking a
person what a source means and recording what they say, as MacroCOSM OES (https://macro.cosmoes.org/),
its section 18.6, defines it. What Comprise OES adds to it:

- **The banks.** Comprise OES's question banks are the dialectic banks of its manifest (its `dialectic:` key, read as
  the core reads every manifest's banks), each kept in a file of Comprise OES's own that the bank names in `from:`, so a
  reader without those files reads banks with no questions: one bank per module, each question about a field of one or
  more kinds, asked of the item with the most left to fill in. A bank may also hold a *counter* per check: the question
  to put when that check refuses an answer.
- **The sitting.** One elicitation sitting is one session of the dialectic, written as a `D:session` record in the
  catalog's `sessions:` (2.2). Its id keeps the spelling `elicit-<date>-<hex>` (`D:session/elicit-2026-11-02-a3f9`), and
  the catalog's `sources:` declares the same id as a source, as before; the record sits beside that declaration and does
  not replace it. The record holds `at` (when the sitting began), `with: {to, who}` (`to` the role answering or `owner`;
  `who` a plain description, never a name), `through` (`person` or `agent`), `model` (the model that parsed or rephrased
  answers, when one did), `covers: {part, module}` (the concern, and the module's letter; a sitting across the Holotype
  is `{module: '*'}`, with no `part`), and `asked`, `answered` and `skipped`: the fields put to the person, each as
  `atom/<concern>//<id>#<field path>`.
- **Ask, check, commit.** A question is put to one field. The answer becomes the field's value, and the write goes
  through the checks (section 9): a write that would add an error is undone, and the bank's counter for that check is
  put instead. Outside P, the item written takes `provenance.mode: dialectic`, the session's id among its `sources` and
  the answer's `confidence`; in P, the session's id joins the item's `sources` (4.1). The bare id `elicit-…` names the
  session wherever it is written, so `provenance: {mode: dialectic, sources: [elicit-…]}` reads as it always has.
- **"I don't know"** stays an open question, in the person's own words: the field is written `{pending: "<their
  words>"}`, and the question waits for the next sitting.
- **Who is asked.** A question goes to the item's owner by default, as every open question does (above): a role, never
  a person.
- **No question items.** A Holotype holds no `D:question` items: a question asked in a sitting is a bank's question put
  to one field, and one left open is an open question where the value would go.

---

## 9. Checks

The checks (*lint*) are the constraints of the database, run on the whole Holotype: `python -m core lint <dir>`. Every
write the app makes goes through them, and a write that adds an error is undone.

### 9.1 What runs

1. **Load problems**: every file that would not parse or did not fit (errors).
2. **The envelope** on every item (section 4), and the reference checks (section 7).
3. **P's checks** per concern (P.9), reported with a `P` prefix.
4. **The fifteen rules** per concern, each in its layer (9.3).
5. **Notes**: each fetched vendor-published atom; items still exactly as an archetype gave them.

Steps 1 to 3 find errors, which are of neither layer (5.2). Step 4 gives the two verdicts (9.4).

### 9.2 The envelope's checks

| Check | Severity | Fails when |
|---|---|---|
| `load` | error | a file did not parse, or a declared concern or an undeclared folder did not fit |
| `id-grammar`, `id-module`, `id-atom` | error | an id does not parse, names another module, or is qualified with another concern |
| `type`, `type-prefix` | error | the kind is not the module's, or disagrees with the id |
| `identity-min` | error | name or summary missing |
| `provenance` | error / warning | missing or malformed, a span that does not parse included (error); `integration` without `synced-from` (warning) |
| `params` | error | a policy's or a contract's `params` is not of the shapes of section 5.5 |
| `source-undeclared` | warning | a source id the catalog and the P docs do not declare |
| `status`, `visibility` | error | not one of the closed values |
| `owner` | error | the owner is not an `O:role` |
| `ref`, `ref-grammar`, `ref-unresolved` | error | a reference is not a string, not an id, or names nothing |
| `vendor-missing`, `sku-unverified` | warning | section 7.3 |
| `no-humans` | error / warning | a pointer to `E:person` from an unrestricted item (error); a singular pronoun in name or summary (warning) |
| `bond`, `bond-mirror` | error / warning | section 3.2 |
| `aim` | error | kind or stance missing or outside its list; a malformed horizon |
| `codebase-fabula` | error / warning | a codebase's `fabula` is not a fabulac inside the Holotype (error); the fabulac is stale against its source folder (warning); chapter S |
| `module-none` | warning | `module: none` without a reason |

### 9.3 The fifteen rules

Each rule belongs to a layer, and reports one of: **pass**, **fail**, **unverifiable**, **finding**. A rule with an
end in each layer reports twice, once for each, and each result names its layer. A failed wheel rule is a wheel alert
(5.2). The bold titles below are in this document's words. The names the checks print (the CLI, the checks page, the
export, MCP's `lint` `rules[].name`) are the manifest's, which keep the model's words where the two differ: rule 1 is
`product tree holds together`, rule 7 `claims about real nodes`, rule 8 `bonds two-ended and sourced`, rule 9
`nothing stale`.

**The hub's rules** ask whether the structure holds.

| Rule | Passes when |
|---|---|
| 1 | **The product tree holds together.** P's six hub conditions are all `ok`, and there is no P error (`module: none` passes). |
| 2 | **SKUs map to P units.** Every stock item in the files maps to at least one P unit, by `maps-to` or `entitles`, or is excluded with a reason. |
| 4 | **Systems owned and referred.** Every system has an owner and something that refers to it; otherwise a finding (orphan spend). |
| 5 | **Positions, roles, owners.** Every position reports to a position (one `none` at most); every role governs or owns something, or is a pool; every owner resolves. |
| 7 | **Claims about real items.** Every claim is about something that exists, and no claim restates a `must-not`. |
| 8 | **Relationships two-ended and sourced.** Both ends are concerns, outside organizations, vendors or groups; mirrored where both are modelled; with sources. |
| 10 | **Counterparties resolve.** Every channel, feed, vendor, platform and platform surface names one `C:counterparty` (a direct channel, or a feed read from a file, by hand or from an MCP source, may say `none`). |
| 14 | **Shell records to promote.** A non-anchor entity or a template instance with its own owners or offerings is a finding: promote it to a concern. |

**The wheel's rules** ask whether what turns is current, keeps up and stays inside its limits.

| Rule | Passes when |
|---|---|
| 1 | **Flows keep up.** P's flow-continuity is `ok` (P.9). |
| 2 | **Synced SKUs mapped.** Every SKU a feed brought in maps to a P unit or is excluded; unverifiable while one does not. |
| 3 | **Offerings priced.** Every offering has a price or `none`, and every price-book rate in force agrees with it: the same model and unit, and the same value, or a value inside the price's band. A rate outside its `since` and `until` is not read. A rate in force only between two dates, beside a standing rate for the same offering, is a promotion and is not compared. A rate that names an offering is compared with that offering's price. In a list, a rate that names a product or a service of the tree is compared with that item's price, and a rate keyed by a SKU alone with the price of the item its mapping row sends it to, where that price is in the rate's unit. A rate with nothing in P to compare is counted and said. A multiplier (chapter M) is not compared with the offering's price: each priced rate of its book must be that share of the rate a list gives the same thing. |
| 6 | **Employed persons assigned.** Every active person of an employment kind holds at least one current assignment, to a position that exists. |
| 7 | **Claims evidenced.** Partial, contested or unsupported evidence is a finding. |
| 9 | **Nothing stale.** No wheel fact is stale (5.4): no item marked stale or past its `max-age`, no active feed never pulled or overdue, no scheduled grant overdue. Aging and undated facts are a finding. |
| 11 | **No double-counted rollups.** Effective ownership over `owns` is cycle-safe, and no `C:finance` consolidates a concern held at equity or cost. |
| 12 | **Credentialed positions.** A position that requires a credential is held by someone who holds it. |
| 13 | **Bus factor.** A person holding more roles than the limit (default 3) is a finding. |
| 15 | **Limits hold.** Every `params` limit in force that can be measured holds, and no two limits contradict (5.5). |

Rules 6, 12 and 13 read the local database; without it they are unverifiable, unless the people are `none` with a
reason. Rule 11 is the wheel's because what it reads turns: shares and finance. The accounting basis it holds them to
is the hub's (5.2, the second rule).

### 9.4 The two verdicts

- **ok**: no error and no failed hub rule. This is the exit code. A wheel alert does not change it.
- **`hub_attestable`**: ok, and no hub rule unverifiable. Findings never block. This is "can the structure be
  signed?", and nothing on the wheel can answer no.
- **`wheel_status`**: one word for the wheel as it stands, the first of these that applies:

  | Status | When |
  |---|---|
  | `alert` | a wheel rule fails |
  | `stale` | a wheel fact is stale (5.4) |
  | `unverifiable` | a wheel rule cannot be judged: an open price or rate, people not imported |
  | `aging` | every wheel rule passes or is a finding, and a fact is aging |
  | `fresh` | every wheel rule passes or is a finding, and no dated fact is aging or stale |

- **`wheel_attestable`**: `wheel_status` is `fresh` or `aging`. With `hub_attestable`, it says that the whole
  Holotype, as it stands, can be vouched for.

The checks give both verdicts every time, each with its rules, so a reader sees which layer a result belongs to.

### 9.5 Meadow, read in two layers

Meadow Software is the reference implementation's one-concern sample: bookkeeping for small restaurants, with a
ledger offering and a payroll offering. Read as it stands, with no people imported:

**Its hub.** One legal entity and two outside organizations (the banks and the payments platform); four roles and
four positions; two audiences; the product tree, the brand and eight items under it; a website and the claim on it;
two SKUs and the mapping that ties each to its offering; three systems and two vendors; the declaration of a feed.
The contract with the banks is of the hub in who it binds and what it covers (`meadow/C/contract/banks#scope`), and
of the wheel in its `terms`.

**Its wheel.** The two price books; each SKU's `billing`; in the tree, every rate, unit, capacity, latency and price;
the claim's evidence; the feed's `schedule`, `max-age` and `status`; the contract's `terms`; the payments platform's
`platform-terms`.

| Rule | Layer | Meadow | Result |
|---|---|---|---|
| 1 | hub | the six conditions are `ok` | pass |
| 1 | wheel | six internal edges, each rated at both ends in one unit, each supplied in full: 4,000 and 600 `txn/day` into reconciling, against a nominal capacity of 5,000; 900 `USD/day` of pooled tips; one morning summary a day for each customer | pass |
| 2 | hub | both SKUs map to an offering | pass |
| 2 | wheel | nothing has been synced | pass |
| 3 | wheel | both offerings are priced, and both price-book rates agree: 49 `USD/month`, 4 `USD/employee/month` | pass |
| 4, 5 | hub | three systems, each owned and referred to; four positions, one at the top | pass |
| 6, 13 | wheel | no people imported | unverifiable |
| 7 | hub | the claim is about the ledger, and restates no `must-not` | pass |
| 7 | wheel | its evidence is not partial, contested or unsupported | pass |
| 8, 10, 14 | hub | no relationships; the feed and both vendors each name their outside organization; no shell to promote | pass |
| 9 | wheel | the feed is planned, so it is not yet due; no hand-kept wheel fact carries `reviewed-at` | finding: undated |
| 11, 12 | wheel | nothing consolidated; no seat needs a credential | pass |
| 15 | wheel | no `params` | pass |

So: **ok**; **`hub_attestable`**, and Meadow's structure can be signed today; **`wheel_status: unverifiable`**,
because whether every employee holds a seat cannot be judged until the people are imported. Under the single verdict
this text had before, the same two unverifiable rules refused the signing of everything.

With the people imported, rules 6 and 13 pass and the wheel reads `fresh`, with rule 9's finding still listing the
price books and rates nobody has dated. Giving the ledger's price book `review-every: 3m`, and confirming it, makes
it fresh for three months, aging for three more, and stale after that. Were the availability the banks promise
written as a limit on the contract,

```yaml
params: {metric: bank feed availability, op: '>=', value: 0.995, window: 1m}
```

rule 15 would list it as unmeasured until a series measures it, and after that would raise a wheel alert in any
month the feeds fell short, without reopening the contract or the structure.

---

## 10. Versions

- **A saved version** (*snapshot*) is an immutable copy of the model files at a moment, at `snapshots/<stamp>/`: the
  catalog, everything under `atoms/`, the fabulacs under `codebases/`, the bindings and the fetched vendors; never the
  local database, the people file,
  feed payloads or scan runs. Its `manifest.yaml` holds when and by whom, every file's sha256, each concern's content
  hash and item count, the export's hash, the checks' two verdicts (9.4), the people counts, the perspective concern's
  standing, and its own hash. Taking one changes nothing and is always allowed. A saved version holds both layers as
  the files had them; the wheel's tables in the local database are never in it.
- **The diff** is item by item, between two saved versions or one and now: concerns and items added and removed, items
  changed with the field paths that moved, an open question answered, a value reopened. A reader's hidden items stay out.
- **As of.** A saved version opens read-only (`as_of`), and reports run against it. `snapshot timeline` is the change
  across all of them.
- **A signed version** (*attestation*) is a saved version whose hub the checks allowed (`hub_attestable`, 9.4), whose
  files still match their hashes, signed by the holders of the roles that govern it: one Ed25519 signature per signer
  over a canonical statement (the Holotype, the stamp, the manifest hash, the export hash, the signer, the roles, the
  time, and what is attested), in `attestation.yaml` beside it. Signers are person ids, never names. Signing needs a
  first-party perspective concern. A signed version is a signed snapshot; never "legally equivalent" to anything.
- **What is attested** is the hub, always, and the wheel too only when it was attestable (`wheel_attestable`): the
  statement says `attests: hub` or `attests: hub, wheel`. The state of the wheel never refuses a signing. The
  attestation records the wheel as it stood, beside `modules`, which lists the modules the signers' roles govern
  (`signed`) and the rest (`unsigned`):

  ```yaml
  wheel:
    status: aging                        # wheel_status (9.4)
    attested: true                       # wheel_attestable
    watermark: 2026-12-01T06:00:00+00:00
    facts: {fresh: 41, aging: 3, stale: 0, undated: 2}
  ```

  The **watermark** is the wheel's freshness watermark: the time the oldest fact that was not stale was last renewed.
  Every fact the status counts as fresh or aging was renewed at or after it; with no dated fact it is absent. `facts`
  counts the renewed wheel facts by state (5.4). A statement with no `attests` line was made before the layers: it
  attests both, since signing was then allowed only when every rule held.
- **Hashes.** A concern's content hash is the sha256 of its module files in path order. The export's hash moves with
  its content.

---

## 11. The private/public split

**The Holotype is private by construction; the isotype is public by construction.** Two formats, not one format with a
setting.

**Standing** is whether the people keeping a Holotype speak for its subject, and to what proven level: the domain, the
legal entity, the person acting for it. First-party standing is proven at one of those levels by Comprise Connect; a
claim in the catalog (`alignment`, 2.2) is never proof; an outsider's standing is third-party (11.4).

### 11.1 The private side

- The files stay on the subject's machine. Nothing leaves unless a person set up where it goes.
- People are only in the local database, sealed field by field under a key kept in the keychain: encrypted
  (AES-256-GCM) when the optional `cryptography` package is present, tamper-evident only (HMAC) without it, and
  plaintext when there is no key at all, which `people list` says plainly.
- Credentials are in the keychain, never in a file; private keys under the home folder, never in a Holotype.
- A backup (`comprise-bundle/0`) is encrypted on the machine before it leaves; Comprise Connect stores ciphertext and
  holds no key.
- Inside, visibility (4.2) decides who reads what: `restricted` items reach only their module's editors.

### 11.2 Renderings for an audience

| Rendering | Shows |
|---|---|
| the export, `internal` | everything; people as counts; open questions, mismatches and checks |
| the export, `external` | public items only; no owners, provenance, open questions, links, places, sharing, costs, roles, mismatches or checks; no E; no C finance, cap tables or instruments; P by P.10 |
| the export, `agent-for-support` | the public items of every module, plus all of P and R; no C finance; no E |
| a published atom | the external rule, as files a vendor serves, signed |

### 11.3 The isotype: a view, default-deny

The isotype (`comprise-isotype/0`) is a separate document with a fixed schema, computed from the Holotype by rules, one
rule per field. It is a view with fixed columns: a field added to the model later never flows into it by itself.

```
{isotype, hid, epoch, cadence, sample, identity, shape, offers, seeks, open_to}
identity:  name, domains, jurisdiction, founded, kind
shape:     employees (some | none), structure (single | group), markets
offers[]:  name, summary, kind (suite, offering, function, product, service, audience)
seeks[], open_to[]:  kind (the aim kinds), summary
optional:  program, trace, bonds, policies, and the optional keys of items (below)
```

| Field | Derived from |
|---|---|
| `identity.name`, `kind`, `founded` | the public brand (P.10), and a public anchor entity for the founded year |
| `identity.jurisdiction` | a public anchor entity only |
| `identity.domains` | public `kind: website` surfaces with no counterparty, and a public anchor entity's domains |
| `shape.employees` | `some` when the database holds an employed person or a public position is live; `none` only when E says so in its reason; else absent |
| `shape.structure` | `group` when public `owns`, `controls` or `common-control` relationships join concerns; `single` when none touches it; else absent |
| `shape.markets` | public audiences (at most 12), the regions they and public geographies name, public markets (at most 6) |
| `offers` | the live, public suites and offerings of every member (products and services when there are none), at most 50 |
| `seeks`, `open_to` | public, live or planned `C:aim` items, by stance |

**The rules that bind it:**

- **Assertions, not measurements.** No counts of anything internal; the only number is the founded year.
- **Withhold, never falsify.** What is not public is left out and leaves no mark. An offer whose summary holds a
  digit keeps its name and loses the summary; an aim or a market with a digit is left out.
- **Verified and stated.** Identity, shape and offers are derived from the Holotype (*verified*); seeks and open to are
  the company's own words (*stated*), and so are `bonds` and `policies` when a release carries them.
- **Epochs and bands.** The date is the epoch (`2026-Q4`, `2026-10`, `2026-W43`), never the day of an edit; lists are
  sorted so file order leaks nothing; a banded number moves only after 90 days past the boundary.
- **One release per epoch, signed.** Quarterly by default; monthly or weekly by choice. A release needs a first-party
  concern, unless the Holotype is a sample, whose isotype says `sample: true` and is signed by the install's sample key.
- **Opt-indexed.** Nothing is listed on the Index as its subject unless the subject released it and chose to list it. An
  outside chart (11.4) is listed under Outside View, and never as the subject. Comprise Connect charges fees for what it
  does, and its terms page states them; a promoted entry on the Index is always labelled as promoted.
- **Beside the Index, the Allograph Registry.** Comprise Connect also serves Ascribe's Allograph Registry, where people
  and agents list what they can do for others, with the Index's accounts, passkeys and rate limits (Ascribe, its
  section 14.7, https://ascribe.cosmoes.org/). A company listed on the Index makes four statements there, each signed
  with the key that signs its current isotype: `attest`, work a person or an agent did for it; `remove`, an
  attestation it gave; `bond`, an agent it owns; and `unbond`, the end of that bond (Ascribe, its sections 14.9, 14.10
  and 14.12). The key is the current release's: a release under another key makes that key the signer from then on,
  and statements taken before stay taken. The registry names the company by its Index handle, and holds nothing of its
  Holotype. The company knows a person's listing only by the tag the person wrote on their own profile (chapter E).

**What a release may also carry.** Each of these is optional and the version stays `/0`, so a stored isotype stays
valid and an older one reads as it always did. Default-deny still holds: anything not named here is refused, never filtered. A text is
at most 600 characters, a list 50 items, and a document 64 KB. The numbers rule holds: the words in these keys hold no digit, and a
digest's digits count nothing.

| Key | Holds | Emitted by |
|---|---|---|
| `program` | `{name, sha256}`: the preset or program that made it, and the sha256 of its `.thym` bytes | every release through the app |
| `trace` | `{sha256}`: the sha256 of the cleaned trace, which stays on the machine | every release through the app |
| `shape.markets` | a list of names, as above, or one word: `few` (1 to 2 regions), `several` (3 to 9), `many` (10 or more, or a region named exactly `worldwide` or `global`, in any case) | a list from *minimal*, a word from *fuller* and *house* |
| `offers[].entailed`, `seeks[].entailed`, `open_to[].entailed` | one line built from the item's summary and the names of its public children, by a rule and never by a model, and only when it says more than `summary`: an entailment of the item, made by rule. `told` is its earlier spelling: a reader accepts it for good, and a writer writes `entailed` | *fuller*, *house* |
| `offers[].tiers` | at most 10 of `{name, price}`, `price` being `free`, `paid` or `on-request`, from the offer's public pricebook | *house* |
| `seeks[].horizon`, `open_to[].horizon` | `this year`, `next year` or `later`, relative to the epoch, or a few words of the company's with no digit | *house* |
| `bonds` | `{kinds, from, to}`: public relationships with both ends concerns of this Holotype, by name, and never an outside counterparty | *house* |
| `policies` | `{name, summary}`: public policies | *house* |

**The dial: a release is a program's projection.** A projection is an entailment made by rule: the Holotype entails its
isotype, and what is projected holds by construction (MacroCOSM OES, its section 18.1). `project` calls the rules in the table above, then narrows to what a Thym program
emitted and withheld, so a program only chooses: it can keep more back, and it can't add a row, word one or ask a model. Three presets ship
with Comprise: *minimal*, which reproduces those rules byte for byte; *fuller*, with `entailed` and a word for `shape.markets`; and *house*,
which adds the rest of the table. A subject with first-party standing may write its own program, and a program that breaks a rule is refused,
with the line. A first release states a market word, and after that it moves only after 90 days past its boundary. The moves are declared
in a sidecar, `comprise.moves.cosm`, and never in the manifest. The move that writes `entailed` is `entailment`; its
earlier name, `telling`, is read for good as the same move, and a program written now says `entailment`. The language a program is written in is Thym
(https://thym.cosmoes.org/), the transcognition language that connects OESes.

Further isotype fields a subject may open one at a time, each opt-in and marked verified or stated, are reserved for a
later edition.

### 11.4 The outside chart: `comprise-paratype/0`

An outsider's isotype of a subject, at third-party standing and never the subject's word. On a screen it is an *outside chart*, in full.

```
{paratype, standing, submitter, of, hid, epoch, program, trace, identity, shape, offers, seeks, open_to}
optional:  bonds, policies, and the optional keys of items (11.3)
refused:   isotype, sample, cadence, agreement
```

| Key | Holds |
|---|---|
| `paratype` | `comprise-paratype/0` |
| `standing` | `third-party`, always |
| `submitter` | the maker's stable holder id, `h-` and 16 of `a-z2-7`, which a page shows as their current handle. Never a name, an email or an organization |
| `of` | the subject: one primary domain in normal form (lower case, no trailing dot, no scheme, no `www.`), holding a dot and no IP address |
| `hid` | a random id the app makes for this chart, and not a vault id, so uploading needs no vault |
| `epoch` | a calendar quarter, `2026-Q4`, not later than the current one |
| `program`, `trace` | as 11.3, and required here, because a chart is always a program's projection |

Every other key, and every limit on it, is `comprise-isotype/0`'s. Comprise and Comprise Connect check a chart against one and the same
contract, and reach one verdict on it.

- **Signing.** Ed25519 over the canonical JSON, sent as `{paratype, signature, public_key}`, by a chart key kept per holder in the keychain
  (`comprise/chart`), and never the key that signs an isotype, which would link the person to the company in a public document.
- **A chart can't become an isotype.** It never carries `sample`, is never listed as the subject, and nothing an outsider derives is marked
  verified.
- **The handle.** A holder's handle is words and digits joined by hyphens, so it never reads as a subject's handle, and
  names no one. It changes at most once in 90 days; at 365 days Connect replaces it at the holder's next visit; every
  handle a holder has had stays on their public history page. A line beside a handle saying what Connect has verified of
  the holder's organization shows only when something was checked, and never names the organization.
- **The monthly limit.** Connect takes 3, 10 or 30 new charts a month from a holder, by what the holder's organization
  has proven: 3 with nothing proven, 10 with a proven domain, 30 with the entity or its representative verified. A
  replacement counts, the same chart sent again does not, and a withdrawal gives none back.
- **On the Index.** One live chart per holder per subject: a new one replaces it. Agreement is computed by Connect, is never in the document, and
  counts only closed or banded fields and sets of kinds. Prose is never merged. A count says what these holders say, not
  that the thing is so, and since one person may hold many accounts it can be farmed. Counts stop once the subject picks
  among its charts or deletes one, and do not come back.
- **Once the subject lists.** A listing that has proven the domain demotes its charts, computed at read, and the owner chooses what shows.

#### 11.4.1 An automated chart: `comprise-paratype/1`

A chart that a pipeline made from public sources. It is read beside `comprise-paratype/0`, which does not change: a
`/0` chart reads as it always did, and a reader that knows only `/0` refuses a `/1` chart. On a screen it is an
*automated outside chart*. Everything 11.4 says of a chart holds for it: the standing, the submitter, the subject, the
signing, the limits, one live chart per holder per subject. Three things differ: it must say what was read
(`provenance`), it may say how the subject is arranged (`topology`), and each of its `bonds` names its source.

```
{paratype, standing, submitter, of, hid, epoch, program, trace, provenance, identity, shape, offers, seeks, open_to}
optional:  topology, bonds, policies, and the optional keys of items (11.3)
refused:   isotype, sample, cadence, agreement, verified
```

`paratype` is `comprise-paratype/1`. Default-deny holds: a key not named in this section is refused, never filtered.

**What was read: `provenance`.** Required, with exactly these keys.

| Key | Holds |
|---|---|
| `mode` | how the chart was made: `auto-scan` (public pages, read by a program), `sec-edgar` (a company's public filings), `registry-ingest` (a public register), or `manual-research` (sources a person chose, read by the same pipeline). No other word, and never `verified` or `first-party` |
| `generated_at` | when the pipeline finished: a moment in UTC to the second, written `2026-12-10T19:42:44Z` and no other way. `epoch` is the quarter it falls in |
| `pipeline` | `{name, version, model?}`. `name` is lower-case letters, digits and hyphens, starting with a letter, as a program's name is. `version` is 1 to 32 letters, digits, `.`, `+` and `-`. `model` names a model that had a part in the chart, in at most 100 characters and with no contact; when it is absent, the chart was made by rules alone |
| `sources` | 1 to 50 of `{kind, url, sha256, fetched_at}`: every document the chart was made from. In ascending order of `url`, by code point, and no `url` twice |

A source's `kind` is one of `website`, `sec-10k`, `sec-def14a`, `sec-ex21`, `registry`, `subprocessors`,
`trust-center`, `press-release` and `ats-feed`. Its `sha256` is that of the bytes fetched, 64 characters of lower-case
hex. Its `fetched_at` is written as `generated_at` is, and is not later than it. Its `url` is the one field of a chart
that may hold an address. It starts `https://`; its host is a domain in lower case, holding a dot and never an IP
address, with no user, password or port; it holds no `@` and only visible ASCII characters, so no space; and it is at
most 600 characters. A source is a page about the company, never a page about a person.

The numbers rule holds for a chart's words as before. The digits of a time, a digest, a version and an address count
nothing.

**How the subject is arranged: `topology`.** Optional, and never empty: it holds one or more of three lists, each of 1
to 50 rows with no row twice.

```
topology:
  units[]      {name, parent?, kind?}                   in order of name
  positions[]  {title, reports_to?, unit?, kind?}       in order of title
  systems[]    {name, category, counterparty?}          in order of name
```

- A **unit** is a part of the organization. `parent` is the name of another unit in the list, and no unit is above
  itself. `kind` is one word of the letters `a` to `z`, with hyphens allowed inside it.
- A **position** is a seat, by its title, and each title appears once. `reports_to` is another title in the list, and
  no seat is above itself. `unit` is the name of a unit in the list. `kind` is `board`, `executive`, `officer`,
  `department-head` or `functional-lead`.
- A **system** is a product the subject is seen to use. `category` is one word, as a unit's `kind` is.
  `counterparty` is the organization that supplies it, by name. A system's `name` and `counterparty` hold no contact;
  they may hold digits, as product and company names do, and are names, never counts.

The order is ascending, by code point. A text is at most 600 characters.

**Seats, never people.** A chart names no person and counts none. It says that a seat exists, never who holds it or
how many do. A unit's `name` and a position's `title` therefore hold, besides no digit and no contact:

- no `@`, and no bracket of any kind (`( ) [ ] { } < >`), where a holder's name is most often put;
- no honorific as a word of its own, in any case: `mr`, `mrs`, `ms`, `miss`, `mx`, `dr`, `prof`, `sir`, `dame`;
- no pronoun for one person as a word of its own, in any case: `he`, `she`, `him`, `his`, `her`, `hers`.

A word here is a run of the letters `a` to `z`, in either case. The rule leans toward refusing: a title it refuses
(an abbreviation that reads as an honorific, say) is respelled or left out. No rule
can tell every name from a title, so the maker withholds what a rule cannot judge: a title that may be a person's name
is left out, and so is a unit named for a person.

**`bonds`** are `{kinds, from, to, source}`. `kinds` holds only `owns`, `controls` and `common-control`. `from` and
`to` are organizations by name, as the source names them: the subject, and what it owns, is owned by or stands beside.
`source` is the `sha256` of one of `provenance.sources`, the document that states the relationship. A bond holds no
share, no percentage and no digit.

**What it never does.**

- **It never counts toward agreement.** Agreement (11.4) counts only the charts people made. A subject that has
  automated charts and no other has no agreement at all, and a reader shows it as it shows a subject nothing has been
  confirmed about.
- **It never claims to be checked.** Nothing in it is marked verified, a card that shows it says it is automated and
  says how many sources were read, and the word *verified* is never beside it.
- **It never replaces a person's chart.** A holder's automated chart of a subject and that holder's own `/0` chart of
  it are two charts, and neither replaces the other.

Comprise and Comprise Connect check an automated chart against one contract of its own, as they do a `/0` chart: a
list of documents, each with the verdict both must reach. Its draft is kept beside this text's source, as
`comprise-oes/paratype-1-contract.json`. Which holders may send one, and how many, is Comprise
Connect's to say.

### 11.5 The sealed package: a cryptotype

The owner's encrypted package of a Holotype, or of a program's projection of it, handed with a key to a chosen party. It is a Thym package
(Thym, its section 15, https://thym.cosmoes.org/) in its encrypted form. On a screen it is a *sealed package*, and a projection in one is a *reduced copy*.

```
<name>.thym/           the folder form, with its catalog package.cosm
<name>.package.cosm    the single file: the same catalog, with each file's bytes on its row
<name>.thym.enc        the sealed file: the single file, encrypted
catalog:   oes: thym/1, kind: package, id: thym/<name>, name, contents: [{path, sha256, role}], made: {program?, trace?, at, by}, notice, nodes: []
roles:     holotype, projection, program, trace
```

- **Two kinds.** *The whole Holotype* is one `holotype` row per model file, at its own path. *A projection* is `projection` (`projection.json`, a
  `comprise-isotype/0` document with its `program` and `trace` digests, unsigned), `program` (`program.thym`, its source) and `trace`
  (`trace.cosm`, the cleaned trace). Nothing else is a package: no local database, no store key, no people file, and no chart key.
  A reduced copy's record still shows counts: the trace holds the steps and how many items each went through, which can
  be more than the copy says.
- **Text.** A file that isn't text, or that YAML would change, goes under a row's `base64`, with `sha256` still over its bytes.
- **The seal.** The bundle's cipher (`comprise-bundle/0`: AES-256-GCM chunks and an encrypted manifest) under a **fresh data key for the package**,
  never the Holotype's, with one recovery-code keyring entry. The sealed file is a `thym/1` catalog with `encrypted: {cipher: comprise-bundle/0,
  aead: a256gcm, key: shown-once, hid, bundle, keyring, manifest, chunks}`, its `id` is `thym/<hid>`, and `hid` is a random id of its own. Its manifest
  also holds `clear`, the sha256 of the file's own bytes with that value taken out, so a byte changed anywhere refuses it.
- **The key** is a recovery code: 24 characters of A-Z and 2-7, shown once and stored nowhere. A lost key is a lost package.
- **Standing.** Any standing may make one, since it speaks as no one and is not signed. Below first-party its notice says it is research.
- **Hosting** is the owner's choice per package. Comprise Connect stores the sealed file in parts, zero-access, in a storage area of its own, with a
  capability it keeps only hashed, and sees its size, its times and its fetches. A withdrawal really removes it, and
  cannot recall a copy already fetched.
- **Match tokens** are the one exception to zero access, by the owner's consent: `{about, token}`, `token` being the lowercase hex HMAC-SHA256
  of `about`, a newline and the value's normal form, under a key per package that Connect holds with a hosted copy. `about` is one of `identity.kind`,
  `identity.country`, `shape.employees`, `shape.structure`, `shape.markets`, `offers.kind`, `seeks.kind` and `open_to.kind`, and a value is a closed word or a
  two-letter country, so Connect can work out what each says. A package handed over directly has none. Someone who found
  what a package says may write to its owner: the words are plain words Connect holds, not sealed, and only the owner's
  yes, in the owner's own words, reaches the asker.

---

## 12. Renderers

A **renderer** turns a Holotype into another form. Renderers only read. Each applies the reader's scope (4.2): a hidden
item is absent.

| Renderer | Makes |
|---|---|
| the 3D Overview | the scene: a campus with a building per concern, its modules as blocks, kinds, items as bricks, fields as stairs |
| the circles (V1) | concerns, modules, kinds and items as circles within circles |
| the Field Guide | the Summary, the eight chapters, the item pages, the questions |
| the text tree | P as indented text, with the relationships and the derived tree (`python -m core ascii`, `tree`) |
| the export | `CONTEXT.md` for an audience and a scope, with its hash (`python -m core pack`) |
| reports | columns and rows from a definition, as of now or a saved version |
| the diff and the timeline | change between saved versions |
| the company mark | an isometric cluster in the module colours, sized by contents |
| the published atom | a concern's public files, signed, for a vendor to serve |
| the isotype | the public projection (11.3), under a program |
| the outside chart | an outsider's projection (11.4) |
| the sealed package | the whole Holotype or a projection, encrypted (11.5) |
| P's card and Mermaid views | one item's nine aspects (`card`); `map`, `tree`, `flow`, `affect`, `mattering` (P.8); the product-tree tooling's |
| the deck | PDF, SVG and HTML pages of a product tree, made by the agent skill's deck tool; the app does not call it |

Renderers driven by a reader's own style profile, and shorts compiled for one audience (for beginners, as story
problems, as narrative), are reserved for a later edition.

---

## 13. Conformance

### 13.1 A reader must

1. Read the catalog; accept `oes: comprise/1`; read a catalog without `oes:` as `comprise/1`; refuse an unknown
   MiniCOSM or version with a plain error (2.3).
2. Load every declared concern's eight modules from `*.cosm` files at any depth, as UTF-8 with an optional BOM, with
   YAML 1.2 booleans, never stopping at the first problem (2.4, 2.5).
3. Read P's `brand:` (and a legacy `firm:`) with `nodes:`, and the legacy kinds `firm` and `stack` (P.7).
4. Keep unknown fields and unknown catalog keys.
5. Resolve references as section 7 says; treat a path as a respelling of an id (section 6), resolved against the loaded
   Holotype, never the disk.
6. Apply visibility (4.2) before showing anything: a hidden item is absent, and a reference to it keeps its id and no
   name.
7. Never read the local database's people into anything but counts, outside E's own pages.
8. Read through another system's tool (an MCP source) and never write through it.
9. Read `told` on an isotype's or a paratype's `offers[]`, `seeks[]` and `open_to[]` as `entailed`, and the move
   `telling` as `entailment` (11.3); write only the new spellings.
10. Place every field in its layer by the manifest (5.1), judge each layer on its own, and report the two verdicts
    (9.4): the hub's, which alone decides signing, and the wheel's, which never refuses it.
11. Read an attestation whose statement has no `attests` line as attesting both layers (section 10).
12. Read `comprise-paratype/1` beside `comprise-paratype/0`, each by its own rules, and never count an automated
    chart toward agreement (11.4.1).

### 13.2 A writer must

1. Write `oes: comprise/1` first in a new catalog, and never rewrite another's (2.3).
2. Write only the COSM YAML subset: no anchors, aliases, tags or multiple documents.
3. Write ids bare inside their own concern, with the kind equal to `type`, and the brand as `P:<slug>`.
4. Write `brand:`, never `firm:`; roles in O, contracts in C; no `externals:` in P.
5. Never write a person into a file: no names, no `E` items, people only in the local database.
6. Write an open question, never a guess. Cite sources for every fact.
7. Write nothing a person did not accept: a model, scan, feed or agent only proposes.
8. Leave a Holotype's checks no worse: a write that adds an error is undone.
9. Date every fact of the wheel it writes: `synced-at` when a feed wrote it, `reviewed-at` when a person entered or
   confirmed it (5.4). A write to the hub sets neither.
10. Never write a fact of the wheel into a field of the hub, and never let a feed write a hub field without a
    person's acceptance (5.2).
11. Write `comprise-paratype/1`, never `/0`, for a chart a pipeline made, with every source it read (11.4.1).

### 13.3 What the checks verify, and what they do not

**Verified:** the load, the `oes:` declaration included (2.3); the id grammar; kinds per module; the envelope's closed
lists, required fields and provenance; owners are roles; every reference resolves (with the exceptions in 7.3);
relationship kinds and bases; aims; a codebase's fabulac; the keys of `params` (5.5); P's per-item checks, releases
included; P's six conditions for the hub and its one for the wheel (P.9); the fifteen rules, each in its layer (9.3).

**Not verified** (a writer must still keep them):

- that no item is written into an E file;
- that exactly one entity per concern is the anchor, and that the brand holds at least one part;
- that a `restricted` item's pointer to a person is lawful;
- inherited `must` and `must-not` are not weakened (P.5.3);
- that ids differ by more than case, and that every slug is path-safe (6.4.8);
- that an `M:account` is restricted.

### 13.4 (withdrawn)

Section 13.4 was withdrawn in edition 0.5.4; its content, where it survives, is in the Changes appendix (section 14).

---

## 14. Changes

Newest first. An entry records what changed in the text; where an implementation and this text had disagreed, it says
which was corrected.

**Edition 0.9.4 · 2026-12-18.** No change of substance: the edition moves with the suite, and `comprise/1` is as it was.

**Edition 0.9.3 · 2026-12-13.** Equilibrium gives way to the hub and the wheel, signing is layered, and an automated outside chart is `comprise-paratype/1`.

1. **Two layers** (5.1). Every kind and every field lies in the hub or in the wheel. The hub is the structure, and it
   is protected; the wheel is what turns around it. Each chapter's table gains a *Layer* column, P is placed by aspect
   (P.3), the envelope by section 4, and the catalog, the local database and the working folders by 5.1. Dated
   records are named: wheel kinds that are written once and do not age.
2. **How the layers are coupled** (5.2): the hub owns the wheel, the hub constrains the wheel, the wheel measures the
   hub, and signing is layered. A failed wheel rule is a wheel alert. An error is of neither layer and blocks both.
3. **Cadence, spans and periods** (5.3). One grammar for every length of time, with `q` and `y` beside `h`, `d`, `w`
   and `m`, and one for every stretch of the calendar. An age is measured to the hour, and a month, a quarter and a
   year are calendar spans; the reference implementation had counted whole days and thirty to a month, and is
   corrected to this text.
4. **Half-life** (5.4). A wheel fact is fresh, aging or stale. `max-age` keeps its meaning, and the half-life adds
   the earlier state. `provenance` gains `reviewed-at` and `review-every` (4.3; in P at the top level, P.3.1), so a
   fact a person keeps ages as a synced one does. A renewed fact with nothing to age from is undated, and rule 9
   lists it.
5. **Limits** (5.5). A rule of P, a policy and a contract may carry `params`: a metric, an operator, a value or a
   band, a unit, a window, the dates it is in force and a grace. The checks `params` (P.9, 9.2) and rule 15, *limits
   hold* (9.3), are new.
6. **The word *equilibrium* leaves the text, and so do its seven conditions.** In their place the product tree
   *holds together*, which is six conditions of the hub, and its *flows keep up*, which is one condition of the
   wheel, flow-continuity (P.9). Flow balance, one number against another within a tenth, gives way to
   flow-continuity: units that compare (P.3.2), a window, a tolerance, a buffer, measured series beside declared
   rates, and five states for an edge. With plain numbers in one unit it gives the earlier answer. The check
   `flow-unit-mismatch` is new. Rule 1's printed name is `product tree holds together`.
7. **Fifteen rules, each in a layer** (9.3). Rules 1, 2 and 7 report once for each layer. Rule 3 reads a price book's
   rates in force, accepts a value inside a price's band, and leaves a promotion out. Rule 9 reads the three states,
   and its printed name is `nothing stale`. Rule 11 is the wheel's. Rule 15 is new.
8. **Two verdicts** (9.4). The single verdict (ok, and signing allowed when no rule was unverifiable) becomes `ok`,
   `hub_attestable`, `wheel_status` and `wheel_attestable`. A wheel alert no longer changes the exit code, and only
   the hub decides signing. An open question that makes a wheel rule unverifiable no longer refuses signing (section
   8).
9. **Signing is layered** (section 10). A signed version attests the hub always and the wheel when it was attestable;
   its statement says which, and the attestation records the wheel's status, its freshness watermark and its facts by
   state. A statement made before the layers attests both.
10. **Meadow, read in two layers** (9.5): the worked example.
11. **An automated chart: `comprise-paratype/1`** (11.4.1), read beside `/0`, which does not change. It must say what
    was read (`provenance`), may say how the subject is arranged (`topology`: units, seats and systems, and never a
    person or a count), names a source for each of its `bonds`, and never counts toward agreement.
12. **Conformance** (section 13). A reader places fields by layer, reports both verdicts and reads `/1` beside `/0`. A
    writer dates every wheel fact it writes.
13. **Rules the reference implementation keeps and this text had not stated**: a feed's `every` (chapter I); a
    grant's `ttl` and `every` (2.2); the attestation's `modules`, the signed and the unsigned (section 10).
14. **Words.** *Hub* and *wheel* are the two layers. *Half-life*, *cadence*, *span*, *period*, *dated record*,
    *limit*, *wheel alert* and *watermark* are used as sections 5 and 10 define them. *Checks* covers the rules.
15. **A multiplier** (chapter M; rule 3, 9.3). A price-book rate whose `model` is `multiplier`, in the unit
    `share-of-list`, is the share of the list price its book charges. Rule 3 holds each priced rate of that book to
    that share of the list's rate.
16. **What rule 3 compares** (chapter M; 9.3). A rate with no dates takes its book's, when the book carries both. In
    a list, a rate that names a product or a service, and a rate keyed by a SKU alone, are compared with the price
    the tree gives that item. The reference implementation did so, and this text had not said it.
17. **What the reference implementation writes and this text had not stated**: `provenance.updated-at` (4.3);
    `peak` on a `C:event` (chapter C); a reference to an outsider by its kind, `ext:<kind>/<slug>`, and a version
    after `@` on any reference (3.3, 7.1, 7.3).

**Edition 0.9.2 · 2026-12-03.** No change of substance: the edition moves with the suite, and `comprise/1` is as it was.

**Edition 0.9.0 · 2026-11-22.** No change of substance: the edition moves with the suite, and `comprise/1` is as it was.

**Edition 0.8.0 · 2026-11-20.**

1. **A person's own tag** (chapter E). A person may write the tag of their own listing in the Allograph Registry on
   their own profile, `profile.allograph`, sealed in `persons.data` and never in a file, an export or the isotype; the
   app keeps the tag alone.
2. **The four statements beside the Index** (11.3): `attest`, `remove`, `bond` and `unbond`, each signed with the key
   of the company's current release, which moves with a release under another key; statements taken before stay
   taken.

**Edition 0.7.0 · 2026-11-13.**

1. **Entailment** (11.3). A release is an entailment made by rule: the Holotype entails its isotype, and what is
   projected holds by construction. The line built by rule from an item's summary and its public children is
   `offers[].entailed`, `seeks[].entailed` and `open_to[].entailed`, and the move that writes it is `entailment`; `told`
   and `telling`, their earlier spellings, are read for good and never written (11.3, 13.1).
2. **Beside the Index, the Allograph Registry** (11.3). Comprise Connect also serves Ascribe's registry, with the
   Index's accounts, passkeys and rate limits. A company listed on the Index may own an agent listed there and may
   attest work a person or an agent did for it, by a statement signed with the key that signs its current isotype; the
   registry names the company by its Index handle and holds nothing of its Holotype.
3. **Stewardship.** The colophon licenses the text under CC BY 4.0 and makes the OWFa 1.0 promise for it; the names of
   the family are not licensed, and the author holds them for now.

**Edition 0.6.0 · 2026-11-06.**

1. **Where Comprise OES stands.** The lead says there are two MiniCOSMs, Comprise OES and Ascribe, both written in
   MacroCOSM OES, an OES: the shared grammar and its core, which holds the formats built into every reader, the
   densities and the dialectic; Thym is
   named the transcognition language that connects OESes (the lead and 11.3). The status paragraph names the steward.
2. **Elicitation is the dialectic** (section 8). The question banks are the dialectic banks of the manifest, each kept in
   a file of Comprise OES's own that the bank names in `from:`. A sitting
   is a session of the dialectic, written as a `D:session` record in the catalog's new `sessions:` (2.2) beside the
   source the catalog already declares for it, its id still spelled `elicit-<date>-<hex>`; ask, check and commit, "I
   don't know" and who is asked are said against the core's primitive. Provenance written before,
   `{mode: dialectic, sources: [elicit-…]}`, stays valid as written. Sessions join the catalog entries that have no
   path (6.4.8).
3. **`S:codebase` gains `fabula`** (chapter S): an optional path to a fabulac inside the Holotype, by convention under
   `codebases/` (2.1, 2.7), checked by `codebase-fabula` (9.2, 13.3), its atem line shown beside the codebase. Comprise
   OES reads a fabulac and never builds one. A saved version copies `codebases/` (section 10).
4. **`P:release` is resolved.** The first edition recorded a disagreement: `P:release` declared in the schema and
   rejected by P's checks as an unknown kind. In this edition P's checks know `release`, a kind outside the levels:
   no parts, in no item's parts, naming its unit, its visibility its unit's (P.2, P.3.1; in P.9, `type`, `orphan` and
   the new `release`). The reference implementation's checks were corrected.
5. **`access` is described** (chapter E): one row per person per concern holding a level, and for a steward the
   modules; it holds no personal data and is not sealed. Section 2.8 says it is the people tables' personal fields
   that are sealed.
6. **The isotype's schema line** (11.3) names its optional keys, `program` and `trace` among them; an outside chart
   still requires both (11.4).
7. **Words.** Section 12 names the reserved tellings for one audience as shorts; the trade's word for them is dropped.

**Edition 0.5.4 · 2026-11-03, second revision.** Rules the reference implementation keeps and this text had not stated
are written in: the logo file served script-free (2.1); a sample's names and mark (2.2); team members named by account
id (2.8); standing and its proven levels (section 11); fees and promoted entries (11.3); the holder's handle, the
monthly limit and what agreement counts and never means (11.4); a reduced copy's record, what a withdrawal cannot
recall, and a finder's words to an owner (11.5); reading, never writing, through another system's tool (13.1).

**Edition 0.5.4 · 2026-11-03.** The canonical edition, published at https://comprise.cosmoes.org/. The name carries no
number: Comprise OES, describing the `comprise/1` MiniCOSM; the dated introduction gives way to the status line and the
lead. Comprise, the product, is named as the reference implementation in place of its code, and "the code wins" gives
way to this appendix's rule. Chapter P.11 (what COSM 0.3 described and the implementation did not build), chapter P.12
(where COSM 0.3's text and the implementation disagreed) and section 13.4 (where the code wins) are withdrawn: P.11's
and P.12's substance is recorded in the entry for 2026-10-20 below, 13.4's rules stand in their own sections, and its
rule for `at: site/…` is folded into section 4. The *not built* markers are withdrawn and each gap is stated where it
falls as reserved for a later edition (SQL views per kind, groups as perspectives, the `substrate` and `rules` views,
the resolution of `P:release`, a globally unique Holotype name and a resolver for qualified paths, further opt-in isotype
fields, style-profile renderers). The manifest's rules, formerly among the decisions of 2026-10-20, are folded into
"How to read this". Status passages, decision and slice references, repository paths, pointers to planning documents
and the item counts of the sample Holotypes are removed; the cross-references to Thym and to the overview are their
cosmoes.org homes. Section 14, "Decisions in this version", becomes this appendix.

**Edition 1 · 2026-11-03, the outside chart and the sealed package.** Section 11.4, the outside chart
(`comprise-paratype/0`), and section 11.5, the sealed package (a cryptotype: a Thym package in its encrypted form), are
added, and section 11.3 gains what a release may also carry and the dial, a release as a program's projection. They
write down rulings made on 2026-11-02; Comprise 0.3.0, the reference implementation that carries them, shipped on
2026-11-04.

**Edition 1 · 2026-10-20.** The first edition of the format under its own name, replacing COSM 0.3.

1. **One document.** The product tree is chapter P and the other seven modules are chapters of the same shape. COSM
   0.3's normative text survives in chapter P. What COSM 0.3 described beyond the description of a tree is not part of
   the format: simulation (units as queues, aggregates by min-cut, role variance as jitter, rule gates, affect probes,
   scenarios); `whatif`, `harmonize`, `propose`, `rank`, `uat`, `qa` and `hooks` (the findings in `doc.cosm` keep
   harmonize's words); `depersonalize` (the `no-humans` checks find, a person fixes); export to JSON-LD, Turtle, OWL,
   SHACL, ArchiMate and CSV, and import; `save`, `put`, `remove`, `where`, `upstream`, `downstream`, `glossary`,
   `capacity` and `cost` as an API (the app's editor writes through the checks); `sketch`, the tree written back as
   shorthand (`expand` is kept). The Remote Assistance Protocol is replaced by grants in the catalog, proposals a person
   accepts and the audit; the State Library (`history`, `diff`, `at`, `attest`) by saved and signed versions (section
   10); firms within firms by concerns and relationships (section 3). COSM 0.3's own open questions (mattering shares,
   an affect scale, product internals) are not taken up.
2. **Where COSM 0.3's text and this edition differ, this edition holds.** The tree's version is 0.3 (the brand and
   `restricted` added), and P files say `cosm: 0.3`. `rule-syntax` is a warning when the actor is not a role (an
   external may also be an actor) and an error only for a rule with no aim. `no-humans` is a warning for a pronoun and
   a note for a name-like pair; outside P, a pronoun in name or summary is a warning and a pointer to `E:person` from
   an unrestricted item an error. `term-resolves` and `no-weakening` are not checked. `role-exists` covers the owner
   only. Rule-consistency compares a `must` and a `must-not` with the same text. Flow balance is always within 10%. The
   equilibrium conditions are seven. A saved version is always taken and records the verdict; only signing is refused.
   Any `*.cosm` under P is read; `brand.cosm`, `nodes.cosm` and `doc.cosm` are the convention. `P:release` is declared
   in the schema and rejected by P's checks: a disagreement recorded, not resolved.
3. **Paths are a pure respelling of ids** (section 6): no lookup, no index; every item of the sample Holotypes
   round-trips.
4. **The brand's path is `<concern>/P/brand/<slug>`**, mapping to `P:<slug>`; one-to-one because `P:brand/<slug>` is
   never a valid id. `<concern>/P/<slug>` is not a path.
5. **The kind level is a table, never a file.** Neither ids nor paths name files; the file is metadata.
6. **A relationship has one path per copy**, each in its own concern; the copy in the `from` concern is the one to cite.
7. **Outside organizations are ordinary C items.** Their global id is a field, not part of a path.
8. **A vendor-published atom is addressed only as a whole**, `vendor/<domain>/<slug>`, which is also its id. Its items
   are addressed in the vendor's own Holotype by the qualified form. The case of the second segment keeps it apart from
   a concern called `vendor`.
9. **Fields use the checks' own field paths** after `#`: keys by `.`, list positions by `[n]` from zero. Fields only
   follow items. An open question on a whole item is the item's path.
10. **The qualified form is `oes:comprise/<holotype>/<path>`**, with the Holotype's id slug and no version. A path keeps
    its meaning across versions of a MiniCOSM; a change of meaning is a new MiniCOSM. A globally unique Holotype name is
    reserved for a later edition.
11. **Case is kept and significant.** A slug's characters are `[A-Za-z0-9._@-]`, with no trailing dot. An id outside
    them has no path. A warning for such ids, and for ids that differ only in case, is not specified as a check.
12. **One spelling.** A reader refuses a malformed path rather than normalizing it: no trailing slash, no `..`, no `%`.
13. **The catalog's entries have no path** (sources, grants, groups, attestations).
14. **When a catalog has both `oes:` and `comprise:`, `oes:` decides.** An unknown version of a known MiniCOSM is
    refused like an unknown MiniCOSM. A new catalog carries the declaration as its first line, so a person or a tool
    sees it without parsing the file.
15. **P files keep `cosm: 0.3`.** It is the product tree's format version, read by P's checks, and says nothing about
    the MiniCOSM.
16. **The manifest is a `.cosm` file outside every Holotype.** A Holotype names its MiniCOSM by the declaration only and
    never embeds the manifest. The word *manifest* has two senses in Comprise: this declaration of a language, and the
    hash list of a saved version, a backup or a published atom; they never meet on screen.
17. **The manifest's fields per kind are the schema's reference fields, exactly**, plus the fields a check reads. Every
    other field is open. P lists its nine aspects. E's kinds are marked as stored in the local database.
18. **An absent visibility outside P reads as `internal`**: visible to every signed-in reader, never public.
19. **Words.** The text says concern, item, relationship, open question, outside organization and kind, with the
    model's term in parentheses where exactness needs it. Ids, file names and check names keep the model's words,
    because they are the format.

---

## Colophon

Comprise OES — Copyright © 2026 Graham Smith. The text is licensed under the Creative Commons Attribution 4.0 International licence (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). A copy carries the author, Graham Smith; the text's name and edition; and a link to its home, https://comprise.cosmoes.org/. For Comprise OES, the author makes the Open Web Foundation Final Specification Agreement 1.0 (OWFa 1.0) promise (https://www.openwebfoundation.org/the-agreements/the-owf-1-0-agreements-granted-claims/owfa-1-0). The names of the family are not licensed by either; the author holds them for now. The canonical edition is published at https://comprise.cosmoes.org/; its source and history are at https://github.com/0gsd/cosmoes-site.
