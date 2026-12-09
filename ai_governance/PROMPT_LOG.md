# Prompt Log

High-stakes prompts used with the AI assistant (target: 4 to 6 entries, at least one per team member).
For each entry: what we asked, the constraints we set, what came back, and what we decided after our own checks.

## Entry template

    ## Entry N — <short title>

    - **Date:** YYYY-MM-DD
    - **Author:** Clément / Paul
    - **Module:** M1 / M2 / M3 / M4 / project-wide
    - **Objective:** what we wanted from the AI, in one sentence.

    **Exact prompt:**

        <the prompt exactly as sent>

    **Constraints imposed on the AI:**

    - *Data schema:* …
    - *Assumptions:* …
    - *Leakage guardrails:* …

    **Summary of the AI's answer:**

    - …

    **What we kept / rejected:**

    - Kept: …
    - Rejected or corrected: … (and why)

---

## Entry 1 — Dataset selection

- **Date:** 2026-11-21
- **Author:** Clément
- **Module:** project definition (mainly M1 and M3)
- **Objective:** get a checked shortlist of legal data sources (event data and per-match player ratings) so that we could choose our dataset.

**Exact prompt:**

    Étape 1 – Données (ne code rien encore) :
    a. Statistiques : nous voulons les calculer nous-mêmes à partir de données d'événements. Vérifie StatsBomb Open Data (github.com/statsbomb/open-data) : licence exacte et obligations de citation, compétitions et saisons disponibles, nombre de matchs, et quelles statistiques par joueur on peut en tirer (minutes, passes, passes réussies, tirs, xG, duels, tacles, interceptions, dribbles…). Propose au plus 2 autres sources d'événements ouvertes.
    b. Notes par joueur et par match (la cible) : cherche des sources dont la licence ou les conditions d'utilisation AUTORISENT explicitement la réutilisation (dataset publié sur Kaggle, Hugging Face, Zenodo, article scientifique, API avec offre gratuite éducative…). Exclus FotMob, SofaScore, WhoScored et tout site dont les conditions interdisent le scraping. Pour chaque candidat : URL, licence citée mot pour mot, compétitions et saisons, nombre de joueurs-matchs, et surtout recouvrement avec les matchs de l'étape a (mêmes matchs ? comment relier les joueurs ?).
    c. Repli si aucune source de notes ne convient : note construite à partir des événements par un modèle de valeur des actions (VAEP, librairie socceraction). Explique-la en 10 lignes, avec ses limites et ce que deviendrait la baseline.
    Règle : n'affirme rien que tu n'as pas vu sur la page ; sinon écris « NOT VERIFIED ». Nous vérifierons chaque lien.
    Arrête-toi et attends notre choix.

**Constraints imposed on the AI:**

- *Data schema:* one row = one player in one match; continuous target; features limited to in-match statistics, minutes and position.
- *Evidence and legality:* nothing stated without a source, otherwise "NOT VERIFIED"; no source whose terms forbid scraping.
- *Leakage guardrails:* no feature derived from or published with the target; chronological split by match, 70/15/15; frozen test set.

**Summary of the AI's answer:**

- Two candidates: Wyscout events + PlayeRank scores (figshare), and Fantasy Premier League data; other sources rejected (season-level, paywalled or scraped). VAEP fallback outlined. Several licences and sizes left NOT VERIFIED.

**What we kept / rejected:**

- Kept: Wyscout + PlayeRank, chosen by us.
- Verified ourselves: the `playerank.json` licence on figshare (CC BY 4.0).
- Corrected: the documented 0–1 target scale does not match the observed values (about −0.03 to 0.07); we use the raw scale.
- Our decisions for the specification: `minutesPlayed` and `goalScored` kept in a separate quarantine table; both of us work on every module, with a fixed weekly task allocation.

---

## Entry 2 — Repository set-up

- **Date:** 2026-11-25
- **Author:** Clément
- **Module:** infrastructure (all modules)
- **Objective:** set up a reproducible two-person repository that matches the Moodle structure, with no data in git.

**Exact prompt:**

    Configure le dépôt pour un travail à deux, reproductible, en Python, ET conforme à la structure .zip imposée par Moodle (docs/LAB5-FullProject.pdf, page 5) :

    Group_[XX]_DS_Project/
    ├── requirements.txt          (versions figées)
    ├── notebooks/ et src/        (chemins relatifs uniquement)
    ├── report/                   (Report_Group_[XX].pdf à la fin)
    └── ai_governance/
        ├── CONTRIBUTIONS.md
        ├── PROMPT_LOG.md
        └── AI_AUDIT.md

    Avant tout, vérifie que le dépôt n'est pas dans un dossier synchronisé (OneDrive, Google Drive, Dropbox, iCloud). Si c'est le cas, arrête-toi et préviens-moi.

    - Environnement : uv, pyproject.toml, uv.lock, ruff, pytest, pre-commit. requirements.txt généré par `uv export --no-hashes > requirements.txt`.
    - Makefile : install, format, lint, test, requirements, `make check` (lint + tests, renvoie 0 seulement si tout passe, moins d'une minute, test de fumée sur un petit échantillon commité dans tests/fixtures/, jamais un entraînement complet) et `make zip` (produit Group_[XX]_DS_Project.zip sans data/ ni modèles).
    - Dossiers : src/, tests/, notebooks/, configs/ (dont une seed globale utilisée partout), docs/, report/, results/, ai_governance/, data/raw et data/processed (ignorés par git), .env.example, README.md en anglais (installer, télécharger les données, reproduire les résultats).
    - CI GitHub Actions qui lance `make check` sur chaque PR.
    - CONTRIBUTING.md : une branche par tâche (feat/, fix/, exp/), commits courts et préfixés, PR relue par l'autre, CI verte, squash merge. Interdits : push direct sur main, force push, secrets, données et modèles dans git.
    - Verrous : dans .claude/settings.json, refuse `git push --force` et tout push sur main. Donne-moi la liste exacte des protections de main à activer sur GitHub.
    - Modèle de PR (ce qui change, pourquoi, comment vérifier) et modèle d'issue.
    Vérifie la syntaxe des réglages dans la documentation officielle de Claude Code, lance `make check` et `make zip` toi-même et liste le contenu du zip. Explique en dix lignes ce que tu as créé et pourquoi.

**Constraints imposed on the AI:**

- *Data schema:* raw files in `data/raw/`, processed tables in `data/processed/`; quarantine table kept apart from the feature table.
- *Guardrails:* no data, model or secret in git; course PDF and personal planning files stay local.

**Summary of the AI's answer:**

- Folder layout, `.gitignore`, uv environment, Makefile, CI, contribution guide and templates, on branch `feat/repo-tooling`.

**What we kept / rejected:**

- Kept: the layout, the `.gitignore` rules, `make check` as single quality gate.
- Our actions: we enabled branch protection on GitHub and pushed `main` ourselves.
- Corrected: the first answer covered only part of the request; it proposed creating a GitHub repository although ours existed; the course PDF was still tracked (we had it removed); its check commands did not run from the project folder.
- Verified ourselves: `make check` fails on a failing test; the zip contains no data or model.

---

## Entry 3 — Quality gate and task loop

- **Date:** 2026-11-26
- **Author:** Paul
- **Module:** project-wide
- **Objective:** confirm that `make check` is a reliable judge, and set up a bounded loop that works on one task until it passes (T20).

**Exact prompt:**

    Mets en place notre loop engineering, niveaux 1 et 2. Arrête-toi après chaque niveau pour me montrer ce que tu as fait et attendre mon accord. Note dans docs/boucles.md où nous en sommes.

    Niveau 1, le juge : vérifie que `make check` est fiable (il échoue quand un test échoue, passe sinon) et rapide. Il doit inclure les tests de schéma des données et de non-fuite du split dès qu'ils existent.

    Niveau 2, la boucle par objectif : crée docs/PLAN.md (tâches, module, propriétaire, état, prochain pas) et un skill /boucle qui prend une tâche, travaille jusqu'à ce que `make check` renvoie 0, s'arrête après 10 tours, met à jour docs/PLAN.md et résume ce qui bloque. /boucle ne modifie jamais un test pour le faire passer sans me le signaler.

    Pour chaque boucle, écris dans docs/boucles.md : déclencheur, condition d'arrêt, plafond, comment la couper. Vérifie la syntaxe dans la documentation officielle, et teste chaque niveau sur une petite tâche réelle.

    Avant de coder, donne-moi un plan étape → vérification et attends mon accord. Montre-moi chaque document avant de l'enregistrer. Ne fais aucun commit et ne touche pas au miroir.

**Constraints imposed on the AI:**

- *Process:* plan first, our approval after each level.
- *Leakage guardrails:* schema and split-leakage tests part of `make check`; an existing test never changed to make it pass.
- *Loop limits:* cap of 10 rounds; trial on the synthetic fixture only.

**Summary of the AI's answer:**

- `make check` left unchanged (passes when clean, fails on a failing test or lint error); `docs/PLAN.md`, the `/boucle` command and `docs/boucles.md`; trial on a minimal schema test, passed in round 1.

**What we kept / rejected:**

- Corrected: the stop rule "no change in `tests/`" was too broad; we limited it to existing tests.
- Corrected: we added an optional sub-goal so the loop does not take T20's own goal as its target.
- Corrected: the PowerShell exit-code command (`$LASTEXITCODE`) and the owner of T3 ("Both").
- Added by us: the trial passed in round 1, so failure recovery and the cap remain untested.

---

## Entry 4 — Player-match table (T4)

- **Date:** 2026-12-06
- **Author:** Paul
- **Module:** M1
- **Objective:** implement the player-match table (`player_match.parquet`, one row per player and match, event counts) according to the scope, data sources and tests we defined, with the schema validated by Clément before any code.

**Exact prompt:** (messages sent, in order)

    Je suis Paul, je fais T4 (module M1) sur cette branche. Lis docs/repartition.md (T4), docs/ARCHITECTURE.md, le prompt 4 de prompts/PROMPTS.md et le code de T1 dans src/footrating/data/. Propose-moi le schéma de player_match.parquet (colonnes, types, clé) sans rien coder : je dois le montrer à Clément avant.

    On suit repartition.md : T4 = clés et comptes, T5 = minutes, buts, note. 2. OK pour l'union sur les 1 826 matchs de split_matches.csv. Avant de finaliser le schéma : télécharge les dictionnaires officiels des tags et des événements depuis la collection figshare Wyscout (URL et MD5 tirés de l'API, comme dans T1, dans download.py) et refais la table des comptes à partir d'eux ; retire tout tag que tu ne trouves pas. Compte les valeurs réelles de role.code2. Cite la source de l'orientation de x, sinon retire events_final_third. Pas de xG : à noter dans la fiche de décision. Le PROMPT_LOG de T4 est l'Entry 4. Ne code rien d'autre et ne fais aucun commit : montre-moi le schéma révisé.

    Clément a validé le découpage T4/T5, l'union des lignes et la liste des colonnes. Après la révision, montre-moi le schéma final et la fiche docs/decisions/0003-player-match-table.md (ou le numéro suivant libre) avant de l'enregistrer.

    /boucle T4

    Oui, lance la boucle. Dans tests/test_player_match.py, ajoute ces cas sur la fixture synthétique :
    - un joueur présent sur la feuille de match mais sans aucun événement → une ligne avec tous les comptes à 0 ;
    - un tag 503/504 sur un duel défensif → non compté dans dribbles ;
    - une clé en double ou un compte « réussi » supérieur au total → validate lève une erreur.
    Montre-moi la sortie du script (nombre de lignes total et par compétition) à la fin.

**Constraints imposed on the AI:**

- *Data schema:* schema validated by Clément before any code; T4 = keys and counts only (minutes and target in T5); rows = union of players with events and players on the team sheet, over 1,826 matches.
- *Evidence:* tag meanings from the official Wyscout dictionaries only; every number in `docs/` printed by a repository script.
- *Leakage guardrails:* no column from `playerank.json` in the table; no xG.
- *Tests (specified by us):* the three cases in the last message.

**Summary of the AI's answer:**

- Dictionary download in `download.py`, `player_match.py`, its tests and a build script; decision record 0003; `make check` passing.
- Output: 50,636 rows, 1,826 matches (England 10,450, France 10,521, Germany 8,509, Italy 10,594, Spain 10,562); 8 substitutions with `playerIn = 0` ignored.

**What we kept / rejected:**

- Our design decisions:
  - Scope: we kept T4 to keys and event counts, as planned in `docs/repartition.md`, rather than the full scope of prompt 4; minutes, goals and the target join stay in T5 (Clément).
  - Rows: we chose the union of players with events and players on the team sheet, restricted to the 1,826 matches of our split, so that a player who played without any event still appears.
  - Sources: we required the official Wyscout dictionaries as the only reference for event and tag meanings, and the removal of any tag not found there.
  - Features: we excluded xG (not in the raw data, and a model of its own) and every `playerank.json` column, to keep the table free of target leakage; `events_final_third` was kept only on condition of a cited source for the pitch orientation.
  - Validation: Clément reviewed and approved the T4/T5 split, the rows and the column list before implementation.
  - Tests: we specified the three edge cases (player with no event, take-on tag on a defending duel, invalid counts).
- Corrected: the first schema gave tag meanings from memory; with the official dictionaries, `fouls_suffered` was dropped and `shots_on_target` renamed `shots_accurate`; 30 count columns, not 31.
- Corrected: the ignored-substitution count must be printed by the build script, not an ad hoc command (our rule 3).
- Verified ourselves: the dictionaries' licence on figshare (CC BY 4.0).
- Added by us: open point on how `playerIn = 0` affects minutes in T5.
