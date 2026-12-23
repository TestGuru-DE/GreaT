# G.R.E.A.T. — User Manual

**Georgs Radikal Einfacher Automatisierter TestcaseDesigner** (Georg's radically simple automated test case designer)

*Version 2.5.0 | As of December 2026*

> **Note on screenshots:** The screenshots show the German user interface, and some of them were taken with an earlier version (for example, the sidebar without project groups, archive, analysis and reviews). Labels and layout in your installation may differ; the text of this manual describes the current version.

---

## Table of Contents

1. [Getting Started](#1-getting-started)
   - 1.1 Login
   - 1.2 First start & default password
   - 1.3 Changing your password
   - 1.4 Project overview
   - 1.5 Example projects
   - 1.6 Beginner tour and learning path
2. [Managing Projects](#2-managing-projects)
   - 2.1 Creating a project
   - 2.2 Deleting a project
   - 2.3 Resetting the database
   - 2.4 Exporting and importing a model as a file
   - 2.5 Project information
   - 2.6 Archiving projects
   - 2.7 Project groups
   - 2.8 Undo and redo
3. [Categories & Values](#3-categories--values)
   - 3.1 Creating categories
   - 3.2 Renaming & deleting categories
   - 3.3 Category types (Normal, Cause, Effect, Result)
   - 3.4 Managing values
   - 3.5 Marking error values
   - 3.6 Default value (linear expansion)
   - 3.7 Risk weight
   - 3.8 Drag & drop sorting
   - 3.9 BVA (boundary value analysis)
   - 3.10 Classification tree
4. [Decision Table](#4-decision-table)
   - 4.1 Overview & getting started
   - 4.2 Cause and effect categories
   - 4.3 Decision table view
   - 4.4 Automatic rule generation
   - 4.5 Constraints (E, O, I, R, M)
   - 4.6 Constraint dialog
   - 4.7 Collapsing (merging rules)
   - 4.8 Don't care (—)
   - 4.9 Extended entry (multiple values per cause)
   - 4.10 Effects as text
   - 4.11 Checksum validation
   - 4.12 Contradiction detection
   - 4.13 Completeness check (gaps)
   - 4.14 Cause-effect graph
   - 4.15 Test cases and export from the decision table
5. [Rules (classic)](#5-rules-classic)
   - 5.1 Rule types overview
   - 5.2 Forbidden combinations (Forbidden)
   - 5.3 Dependencies (Dependency)
   - 5.4 Combine (Combine)
   - 5.5 Rule visualization
   - 5.6 Detecting rule contradictions
   - 5.7 Logical constraints (multiple conditions)
   - 5.8 Oracle rules (expected results)
6. [Test Case Generation](#6-test-case-generation)
   - 6.1 Generation strategies overview
   - 6.2 All Combinations
   - 6.3 Pairwise
   - 6.4 Each Choice
   - 6.5 Linear Expansion
   - 6.6 T-Wise
   - 6.7 MC/DC
   - 6.8 Risk-Based
   - 6.9 Applying rules during generation
   - 6.10 Mandatory test cases (seeds) and gap filling
   - 6.11 Coverage display
   - 6.12 Naming test cases
   - 6.13 Filtering the test case table
   - 6.14 Repeating a generation
   - 6.15 Model changed since the generation
   - 6.16 Regenerating stably (delta)
   - 6.17 Applying changed values to test cases
7. [Risk Coverage](#7-risk-coverage)
   - 7.1 Risk coverage per test case
   - 7.2 Risk coverage percentage
   - 7.3 Risk summary
8. [Export](#8-export)
   - 8.1 CSV export
   - 8.2 JSON export
   - 8.3 Excel export
   - 8.4 Error value marking in exports
   - 8.5 Language and long values in exports
   - 8.6 Further export formats
9. [Data Classes](#9-data-classes)
   - 9.1 System data classes
   - 9.2 Your own data classes
   - 9.3 Using data classes in projects
10. [Settings](#10-settings)
   - 10.1 Appearance (themes)
   - 10.2 Maximum number of test cases
   - 10.3 Data backup
   - 10.4 Updates
   - 10.5 AI integration (see chapter 11)
11. [AI Requirements Analysis](#11-ai-requirements-analysis)
   - 11.1 Overview and workflow
   - 11.2 Setting up the AI integration (admin)
   - 11.3 Agent chain and prompts
   - 11.4 Collecting requirements
   - 11.5 Analysing categories and values
   - 11.6 Deriving rules and a decision table
   - 11.7 Transferring to a project
   - 11.8 Source and traceability
   - 11.9 Data protection, costs and limits
   - 11.10 Tips for good results
12. [Reviews (Static Testing)](#12-reviews-static-testing)
   - 12.1 Overview
   - 12.2 Creating reviews and importing requirements
   - 12.3 AI review
   - 12.4 Quick check without AI
   - 12.5 Bad word list
   - 12.6 Checklist of typical weaknesses
   - 12.7 Story splitting
13. [Users & Roles](#13-users--roles)
   - 13.1 Roles: Admin, Editor, Viewer
   - 13.2 Project sharing
   - 13.3 Managing users
   - 13.4 Who changed it last?
14. [Keyboard Navigation & Shortcuts](#14-keyboard-navigation--shortcuts)
15. [Glossary](#15-glossary)
16. [Frequently Asked Questions (FAQ)](#16-frequently-asked-questions-faq)
17. [API Integration](#17-api-integration-for-developers)

---

## 1. Getting Started

### 1.1 Login

![Login page](./screenshots/01-login.png)

G.R.E.A.T. starts with a login page. Enter your username and password.

| Field | Description |
|------|-------------|
| **Username** | The username assigned to you by the admin |
| **Password** | Your personal password |

If you enter incorrect credentials, an error message appears. After three failed attempts, the account is locked for a short time.

### 1.2 First start & default password

The very first time the system starts, the login page shows the **default password** of the admin account. This is a deliberate trade-off between simplicity and security:

- The default admin user is called `admin`
- The default password is shown once on the login page
- After your first login you **must** change the password (see 1.3)
- The default password only works **on this computer** (localhost). Sign-ins with it from other computers are rejected, and the login page shows no hint there.

**Network:** by default, G.R.E.A.T. is only reachable on this computer (`127.0.0.1`). For access from the network, set `GREAT_HOST=0.0.0.0` as an environment variable or as a line in the `.env` file and restart. Change the admin password first. G.R.E.A.T. can then be opened via the computer name and its own IP addresses; add further names (e.g. a DNS alias or a reverse proxy) to `GREAT_ALLOWED_HOSTS`. Behind a reverse proxy, also set `GREAT_TRUST_PROXY_HEADERS=true` and `GREAT_TRUSTED_PROXIES` (addresses of the proxies).

> **Note:** Copy the default password into a password manager right away. Once you leave the login page, you can no longer see it.

### 1.3 Changing your password

![Password change](./screenshots/02-passwortwechsel.png)

After your first login you are automatically redirected to the password change page. You can also change your password later via **"Change Password"** in the sidebar.

**Requirements for the new password:**

| Criterion | Minimum |
|-----------|---------|
| Length | 12 characters |
| Uppercase letters | at least 1 |
| Lowercase letters | at least 1 |
| Digits | at least 1 |
| Special characters | at least 1 |

> **Warning:** You cannot reuse the old default password as your new password (`password_is_default`).

### 1.4 Project overview

After logging in, you see the **sidebar** on the left (Overview, Projects, Generations, Data Classes, Settings, Help). Under **Projects** you find all projects you have access to. The search field at the top of the sidebar (Ctrl+K) filters the project list by name. The button next to the logo collapses or expands the sidebar. In a narrow window or at high zoom (e.g. 200 %) it collapses automatically; when the window becomes wider again, your saved choice applies again.

![Project overview](./screenshots/03-projektuebersicht.png)

| Action | Description |
|--------|-------------|
| **New project** | Creates a new, empty project |
| **Delete project** | Removes a project permanently (with confirmation) |
| **Bulk delete** | Deletes several projects at once |
| **Reset database** | Restores the initial configuration (all data is lost) |

### 1.5 Example projects

On first start and after resetting the database, G.R.E.A.T. creates five example projects. They show the most important techniques using one common theme (shipping in an online shop):

| Example project | Shows |
|-----------------|-------|
| **Portoberechnung (Beispiel)** (postage calculation) | Categories, values, risk weights and a result category (`Portopreis`) whose value you enter for each test case as the expected result |
| **Lieferbedingungen – Regeln (Beispiel)** (delivery terms – rules) | Five classic rules of all three types: Dependent, Forbidden, Combine (chapter 5) |
| **Versandkosten – Constraints (Beispiel)** (shipping costs – constraints) | Five logical constraints with AND/OR/NOT, "is one of" (IN) and if-then (chapter 5.7) |
| **Retourenabwicklung – Entscheidungstabelle (Beispiel)** (returns handling – decision table) | Three causes and three effects; **"Generate rules"** in the Decision Table tab produces 2³ = 8 rules (chapter 4) |
| **Versandoptionen – Entscheidungstabelle mit Constraints (Beispiel)** (shipping options – decision table with constraints) | All constraint types E, O, I, R and M; of 2⁷ = 128 combinations, 21 valid rules remain, effects are filled in (chapter 4.5) |

The examples are shared with all users. Editors can edit their content; only an admin may rename, archive, change the sharing of or permanently delete them. If an editor deletes an example, it only disappears from their own project list. Examples deleted by an admin only come back after you reset the database. In the sharing list of an example, non-admins only see themselves. The examples are also available as model files in the `examples/` folder (chapter 2.4).

For the **AI requirements analysis** (chapter 11), G.R.E.A.T. also creates three **example analyses**. They contain only the requirements, in typical forms in which requirements come; you start the AI analysis yourself (an admin must approve an AI provider first). The examples are in German:

| Example analysis | Form of the requirement |
|------------------|-------------------------|
| **Rabattcode einlösen (Beispiel)** (redeem a discount code) | User story with eight acceptance criteria (value ranges, boundary values, prohibitions) |
| **Anmeldung mit Kontosperre (Beispiel)** (sign-in with account lockout) | Feature file in Given/When/Then format: scenarios and a scenario outline with an examples table; every scenario is a requirement of its own |
| **Eintrittspreise Freizeitbad (Beispiel)** (leisure pool admission prices) | Business description as prose with an ATDD table (17 acceptance tests with expected price) |

Deleted example analyses also only come back after you reset the database; they are available as files in the `examples/analysen/` folder.

### 1.6 Beginner tour and learning path

On your first sign-in (and after **"Reset database"**), G.R.E.A.T. welcomes you with a short dialog:

![Welcome](./screenshots/01-06-willkommen.png)

- **Start tour:** shows the most important areas of the sidebar in six steps (projects, generations, requirements analysis, reviews, learning path, help) and then opens the learning path.
- **Later:** closes the dialog for this session; it appears again at the next sign-in.
- **Don't show again:** hides the dialog permanently. The learning path remains available in the sidebar.

The **learning path** (sidebar, with a score such as "3/38") guides you through test case design in six chapters: build the test model, generate test cases, use the results, advanced topics (including project groups and stable regeneration, 6.16), **AI requirements analysis** (collect requirements, review AI suggestions, transfer to a project; chapter 11) and **reviews and story splitting** (quick check without AI, create and fill a review, check an AI review, download the report, split a user story, export or adopt the parts; chapter 12). For the AI lessons an admin must first set up and approve an AI provider.

![Learning path](./screenshots/01-06-lernpfad.png)

- You only earn **learning points** when you actually perform the task, e.g. create a rule or generate test cases. A message shows the points reached ("+2 learning points ... 7 of 38").
- **"Show me where"** switches to the right view and highlights the place. You can practise in the example project "Portoberechnung".
- Viewers only see tasks that are possible without write access.
- Progress is stored per user. In **Settings** under "Beginner tour" you open the learning path or restart the tour (this resets your progress).

---

## 2. Managing Projects

### 2.1 Creating a project

Under **Projects**, enter a name in the "New project..." field and click **"Create"**. The project is empty at first. If there are project groups, you can choose the group of the new project right next to it (2.7).

### 2.2 Deleting a project

In the project list, **"Delete"** deletes a single project; to delete several at once, select them with the checkboxes and click **"Delete"** in the selection bar. A confirmation ("Really delete?", with the number of generations if there are any) always appears before deleting. The focus is on "Cancel"; Esc also cancels.

> **Caution:** All categories, values, rules and generated test cases of the project are permanently lost. If you might need the project later, choose **"Archive instead of deleting"** or **"Save as archive file and delete"** in the confirmation (2.6).

### 2.3 Resetting the database

In **Settings** you find the **"Reset database"** button. It deletes all projects, generations and your own data classes and recreates the example projects (1.5). User accounts are kept.

> **Warning:** This action cannot be undone. Back up important data first (see 10.3).

### 2.4 Exporting and importing a model as a file

You can save a test model (categories, values, rules, constraints, seed sets) as a readable file, for example to put it under version control or to pass it on:

- **Export model** (header of the project view): YAML (default) or JSON. Generations, users and IDs are not included; references use names.
- **Import model**: as a new project or to update an existing project. Before an update, a preview shows what will be added, changed or removed. Existing generations remain unchanged.

The file is checked on import: required field `schemaVersion` (number), no unknown keys, unique category names (case-insensitive). Constraints whose categories or values are missing are imported as "invalid" and reported. Examples are in the `examples/` folder.

### 2.5 Project information

![Project information](./screenshots/02-05-projektinformationen.png)

Use the **"Test model | Project information"** switch below the project title to record information about the project, based on the test plan according to ISTQB and ISO/IEC/IEEE 29119-3:

- **General:** description (Markdown with preview), test object and version, test objectives, scope (in and out of scope), assumptions and constraints.
- **Requirements (test basis):** list with ID, title and link, e.g. a Jira ticket. Links must start with `http://` or `https://` and open in a new tab.
- **Test environment:** hardware, software, network and test data.
- **Stakeholders:** name, role and contact.
- **Entry and exit criteria** and **project risks** with level (low, medium, high) and mitigation.
- **Attachments**, e.g. a specification as PDF: at most 10 MB per file (configurable via `GREAT_MAX_ATTACHMENT_MB`), up to 50 attachments per project. Attachments are always downloaded, never executed in the browser.

**"Save"** stores the information; **"Discard"** restores the saved state. A dot on the switch indicates unsaved changes; they are kept when you switch to the test model.

**Passing it on:** the information is included in the model file (key `projectInfo`) and in data backups. The contents of attachments are only included in data backups (encrypted as well for encrypted backups); the model file only lists the attachments with name, type and size. A model file without `projectInfo` leaves existing information unchanged when updating.

---

### 2.6 Archiving projects

![Confirmation with archiving](./screenshots/02-06-loeschdialog-archiv.png)

Instead of deleting a project, you can archive it. The delete confirmation (2.2) offers two ways:

- **"Archive instead of deleting"**: the project keeps all its data but disappears from the project list and becomes read-only. Changes and new generations are only possible after restoring it. To archive several selected projects, use **"Archive"** in the selection bar.
- **"Save as archive file and delete"** (single project only): G.R.E.A.T. downloads an archive file `<project name>.great-archiv.zip` and only then deletes the project. If the file cannot be created, the project is kept. Check that the file arrived in your download folder.

Archived projects are listed below the project list in the expandable **"Archive"** section with the archiving date. There you can **restore** a project, download it as an **archive file** or **delete it permanently** (with confirmation).

![Archive section](./screenshots/02-06-archiv.png)

**What does the archive file contain?** Everything that belongs to the project: categories and values, rules, logical constraints, the decision table with its constraints, seed sets, all generations with their test cases and settings, project information and attachments including their content. Users, shares and the cross-project data classes are not included.

**Importing an archive file:** the **"Import archive file"** button next to "Create project" fully recreates the project from the file as an active project. If the name already exists, the new project is called "Name (wiederhergestellt)". Whoever imports it gets the editor share. A full backup (10.3) is not an archive file and is rejected here.

**Permissions:** like deleting, archiving, restoring and the archive file are reserved for users with write permission and an editor share for the project.

> **Tip:** for readable, versionable models without generations, the model export (2.4) is still the right choice; for a complete backup of a single project, use the archive file.

### 2.7 Project groups

A **project group** brings related projects together, e.g. all projects created from one user story: the project for the business combinations, one boundary value project per value range and the project with the decision table (11.7).

- **Create a group:** **"New project group"** next to "Create" opens a field for the name; **"Create group"** creates the empty group. The field for its first project opens right below.
- **Create a project in a group:** **"+ Project"** in the group's row creates a new project directly in this group. Alternatively choose the group when creating a project at the top (2.1). An empty group shows a hint on how to fill it.
- **Assign:** Tick existing projects in the list, choose a group or **"New group …"** under **"Move to group"** in the selection bar and click **"Assign"**. **"Remove from group"** removes the assignment.
- **One level:** A group contains projects but no further groups – like the groups created by the AI requirements analysis.
- **View:** The project list first shows the groups (alphabetically) with their projects, then **"Without group"**. The arrow collapses a group. The search also finds projects by their group name.
- **Rename** and **Dissolve** are in the group's row. Dissolving only removes the group; its projects are kept unchanged.

**Rights:** A group has no permissions of its own; every project keeps its own. You see a group if you can see at least one of its projects (admins and its creator always), and within it only your projects. Assigning requires write access to the project; renaming and dissolving are for the creator, an admin or anyone who may edit all projects of the group. Archive files and backups keep the group name; on import the group is created if needed.

### 2.8 Undo and redo

Changes to the test model can be undone. Every project has **one shared history** for all tabs: **Ctrl+Z** (Mac: Cmd+Z) or **↩ Undo** to the right of "Test model / Project information" undoes the last change in the project, whichever tab it was made in. **Ctrl+Y** (or Ctrl+Shift+Z) or **↪ Redo** applies it again. The buttons' tooltip says what will be undone, e.g. "Undo: Rule deleted".

| Area | Undo available for |
|------|--------------------|
| Categories | create, delete (including values and the rules deleted with them), rename, sort, type, category weight |
| Values | create, delete (including the rules deleted with them), rename, sort, risk, data type, error value, default value, pasting a value list, bulk editing (3.4), boundary value analysis (3.9), applying a data class |
| Classic rules | create, edit, delete (5.1) |
| Logical constraints | create, edit, delete (5.7) |
| Oracle rules | create, edit, delete, order, converting a classic rule (5.8) |
| Seed sets | create, CSV import, change, delete (6.10), saving as a seed set in the classification tree |
| Decision table | changing cells, generating the table, collapsing (4.3); cells changed in quick succession form one step |
| Generations | rename, delete including test cases and result values |

- After a deletion a notice with **Undo** appears at the bottom right; clicking it undoes exactly that deletion, as long as nothing else has been changed since. Notices with "Undo" stay until you close them with **✕**; other notices disappear after a few seconds unless the mouse pointer or keyboard focus is on them.
- In an input field Ctrl+Z and Ctrl+Y only affect the typed text, not the model.
- The history lasts for the session in the open project (up to 100 steps). It starts empty after reloading the page or when you switch to another project.
- When a deleted value or category is restored, logical constraints and oracle rules that became invalid point to it again and are valid again. Oracle rules removed together with their result category come back at their old position.
- A deleted generation returns with its name, test cases and result values; this is possible for up to 12 hours after the deletion. On the "Generations" page (outside a project) this only works through the notice shown right after the deletion.
- A restored seed set is no longer linked to the generations that used it.
- If the data has changed differently in the meantime (e.g. by another person), G.R.E.A.T. reports that undo was not possible and clears the history.

## 3. Categories & Values

Categories are the building blocks of a test project. Each category corresponds to a test parameter (e.g. "Operating system", "Browser", "Database").

### 3.1 Creating categories

![Creating a category](./screenshots/03-01-kategorie-anlegen.png)

1. Open a project
2. In the left area (category tree) you see the input field **"Enter new category..."**
3. Enter the name and press Enter
4. The category appears in the tree

**Category types when creating:**

| Type | Meaning | Symbol |
|-----|-----------|--------|
| **Normal** | Standard category | — |
| **Cause** | Cause in cause-effect diagrams | U |
| **Effect** | Effect in cause-effect diagrams | W |
| **Result** | Not part of generation; expected result, entered by hand or by an oracle rule (5.8) | E |

### 3.2 Renaming & deleting categories

| Action | How |
|--------|-----|
| **Rename** | Right-click → "Rename (F2)" or **F2** on the selected category |
| **Delete** | Right-click → "Delete" (with confirmation) |
| **Change type** | Right-click → "Type: Normal/Cause/Effect" |

### 3.3 Category types in detail

**Result categories (`is_result=True`):**
- Are **not** used in automatic test case generation
- Are filled automatically from the **oracle rules** (5.8) or entered by hand in the test case table after generation
- Recognizable by the **E** badge in the category tree

### 3.4 Managing values

Each category can contain any number of values. Values represent the possible input values for a test parameter.

![Managing values](./screenshots/03-04-werte-verwalten.png)

| Action | How |
|--------|-----|
| **Add value** | Click "+" next to the category |
| **Rename value** | Right-click → "Rename (F2)" or **F2**; if the value occurs in test cases, G.R.E.A.T. asks whether to update them (6.17) |
| **Delete value** | Right-click → "Delete" |
| **Sort values** | Drag & drop in the value list |
| **Paste a value list** | Copy a list (one line per value, also a column or row from a spreadsheet) and paste it into the "New value" field |
| **Select several values** | **Ctrl**-click (Mac: **Cmd**) single values, **Shift**-click for a range, right-click the category → "Select all values" |

**Pasting a value list:** If the clipboard holds several lines or spreadsheet cells, G.R.E.A.T. creates each entry as a value of its own. Empty lines are ignored, leading and trailing spaces removed. Values that already exist in the category are skipped; the message says how many. A single value is pasted into the field as usual.

**Bulk editing:** As soon as several values are selected (also from different categories), a bar appears above the tree:

| Action | Effect |
|--------|--------|
| **Risk** | sets the risk weight (1–10, see 3.7) for all selected values |
| **Mark as error value** / **Mark as valid** | marks all selected values as error values or back as valid (3.5) |
| **Delete** (or the **Del** key) | deletes all selected values after a confirmation; rules using these values are deleted as well, referencing constraints are marked invalid after a further confirmation |
| **Clear selection** | ends the multiple selection (so does a plain click on a value) |

Every bulk action and every pasted value list is **one** step for undo/redo (Ctrl+Z / Ctrl+Y).

**Value counter:** A badge to the right of each category shows the number of values. If the category has not been opened yet, "…" appears; click it to load the values.

### 3.5 Marking error values

Error values (also called "invalid values") are inputs that are **not allowed** and that the system should reject. They are important for negative tests.

![Marking an error value](./screenshots/03-05-fehlerwert.png)

**Marking a value as an error value:**
1. Right-click the value
2. Click **"Mark as error value"**
3. The value is marked with a **✕** symbol (red)

**Behavior during generation:**
- Error values are included in test case generation; by default with **at most one error value per test case** (6.9)
- Test cases with error values are sorted **to the end of the list**
- Exports contain an "Error Value" column (YES/NO)

### 3.6 Default value (linear expansion)

The **"Linear expansion"** strategy needs a **default value** for each category. Together, the default values of all categories form the **base test case (TF_1)**. Every further test case deviates from it in exactly one category; all other categories keep their default value.

Choose the **usual, valid normal case** as default (e.g. the most frequent input), not the riskiest value: the base test case is the reference every deviation is checked against. An **error value** is never used as base. If a category has no default, its valid value with the **highest risk weight** is used; if all valid values have the same weight (e.g. all 1), its first valid value. In both cases the generation points this out.

**MC/DC** (6.7) builds its base test case by the same rules. For **Risk-Based** (6.8) the default only decides the context of the focus test cases on equal risk.

![Default value](./screenshots/03-06-default-wert.png)

**Setting the default value:**
1. Right-click the value
2. Click **"★ Mark as default"**
3. The value is marked with a **★** symbol (gold)

**With the keyboard:** Click the value and press **D**. The key toggles the default on and off.

**Removing the default value:**
1. Right-click the default value
2. Click **"✕ Remove default"** (or click the value and press **D**)

> **Important:** Each category can have only **one** default value. If you set a new default, the old one is removed automatically.

**Symbol overview:**

| Symbol | Meaning | Color |
|--------|-----------|-------|
| ★ | Default value (linear expansion) | Gold/amber |
| ✕ | Error value (not allowed) | Red |
| R1–R10 | Risk weight | Orange |

### 3.7 Risk weight

Risk weights (1–10) control the **"Risk-based"** strategy (6.8). There are two levels:

- **Value weight:** input next to each value (default 1). Values with a weight above 2 carry the badge **R{n}**.
- **Category weight:** input "Category weight" at the top of the expanded category (default 1). A weight above 1 is shown in the header as **×{n}**.

![Risk weight](./screenshots/03-07-risiko.png)

**How it is distributed:** every category receives its share of the total weight of all categories; this share is distributed to its values according to the value weights. Categories without their own weight count as 1.

> **Example:** category "Gewicht" (weight) has the weight 3, "Zone" the weight 1. "Gewicht" therefore receives 3/4, "Zone" 1/4. The values "leicht" (light, 1) and "schwer" (heavy, 3) share the 3/4 in the ratio 1 : 3: "leicht" = 3/16, "schwer" = 9/16. "EU" and "Welt" (world, 1 each) receive 1/8 each.

The weights are kept in model files and data backups. The risk column of the test case table and the risk coverage (chapter 7) still use the value weights.

### 3.8 Drag & drop sorting

You can sort categories and values by **drag & drop**:

- **Categories:** Drag a category up or down in the tree
- **Values:** Drag a value to a new position in the value list. Values can only be moved within their category.
- **With the keyboard:** Move to the category or value with **Tab** or the **arrow keys** and press **Alt+Up/Down arrow**. Alternatively choose "Move up" or "Move down" in the menu of the category or value.

Both actions can be undone with **Ctrl+Z**. While typing in a field, Ctrl+Z and Ctrl+Y only affect the typed text, not the model.

The order determines the order in generated test cases and exports.

### 3.9 BVA (boundary value analysis)

**Boundary value analysis (BVA)** automatically generates test values at the boundaries of value ranges. It is integrated directly into category management.

![BVA dialog](./screenshots/03-09-bva.png)

**Getting started:**
1. Right-click a category and choose **"Boundary Value Analysis..."**, or click the **BVA symbol** (↗↘) next to the category
2. The BVA dialog opens

**Simple BVA (one range):**
| Field | Description |
|------|-------------|
| **Minimum** | Lower limit of the allowed range |
| **Maximum** | Upper limit of the allowed range |
| **Points per boundary** | 2, 3 or 4 values per boundary |

**Points per boundary:**
| Points | Generated values per boundary |
|--------|----------------------------|
| 2 | boundary, boundary+1 |
| 3 | boundary-1, boundary, boundary+1 |
| 4 | boundary-2, boundary-1, boundary, boundary+1 |

**Example (minimum=10, maximum=100, 3 points):**
| Position | Value | Type |
|----------|-----|-----|
| Below | 9 | Error value (✕) |
| Lower boundary | 10 | Valid |
| Inside | 11 | Valid |
| Inside | 99 | Valid |
| Upper boundary | 100 | Valid |
| Above | 101 | Error value (✕) |

**Multi-range BVA (several ranges):**
For complex scenarios with several allowed/forbidden ranges:
1. Switch to **"Multiple ranges"** in the BVA dialog
2. Define minimum, maximum and allowed/forbidden status for each range
3. BVA generates values at all boundaries of all ranges

**Open ranges:** If minimum or maximum is left empty, the range is open downwards or upwards. The existing boundary gets the same values as in a closed range, including the value outside. Example: only maximum 100, 2 points gives 100 (valid) and 101 (error value). Whether a value is valid depends only on the range it lies in.

**Decimal places:** The step size follows the boundary with the most decimal places (at most 10), e.g. 0.0000001 for 0 to 0.0000001. Trailing zeros count as well: 1.50 to 2.50 gives the step size 0.01 (1.49 and 2.51), 0.1 to 0.9 gives 0.0 and 1.0. Values are always written out in full, never in exponential notation such as 1E-7.

**Preview and checks:** While you type, the dialog shows a preview of the values for all data types with position (e.g. min-1, max), range and status, and for numbers also the number line. The server calculates the preview with the same calculation as when applying, so it shows exactly the values that will be created. Invalid input (e.g. minimum greater than maximum, overlapping ranges, a range without any boundary, text instead of a number) is reported with the number of the range; **Apply** is then disabled.

**Result:**
- Valid values are created as normal values
- Invalid values (outside the ranges) are automatically marked as **error values** (✕)
- The values appear in the category and can be used for generation right away

---

### 3.10 Classification tree

The **Classification tree** tab shows the test model as a tree according to the classification tree method: the root, below it the categories (classifications), and below those their values (classes). Below the tree is the test case matrix with one column per class; a dot (●) marks the class that the test case uses.

![Classification tree](./screenshots/03-10-klassifikationsbaum.png)

| Action | How |
|--------|-----------|
| Add a classification or class | "+ Classification" or "+ Class" |
| Rename | Double-click or F2 |
| Delete | Del (with confirmation) |
| Change order | Drag or Alt+arrow key |
| Undo / Redo | Ctrl+Z / Ctrl+Y |
| Zoom | Ctrl+mouse wheel, "+" and "−", "Fit" |
| Rename a test case | Double-click the name in the test case matrix (6.12) |
| Create a manual test case | "+ Test case", then click one class per classification; rule violations are marked immediately |
| Export | SVG or PNG, optionally "with matrix" |

Symbols: ★ result category, ⚠ error value, ◆ default value. You can save manually created test cases as a seed set (6.10).

---

## 4. Decision Table

The **decision table** (cause-effect table) is a systematic test design technique according to ISTQB. It models the logical relationships between **causes** (inputs) and **effects** (results) and generates minimal, complete test sets from them.

### 4.1 Overview & getting started

![Decision table overview](./screenshots/04-01-uebersicht.png)

**Getting started:**
1. Open a project
2. Click the **"Decision Table"** button in the "Categories & Values" area
3. The decision table view opens in a new tab

**Important rule:**
- As soon as the decision table is active, the classic combinatorial strategies (All Combinations, Pairwise, etc.) are **grayed out**
- Generation is done exclusively via the decision table

### 4.2 Cause and effect categories

The decision table distinguishes two category types:

| Type | Symbol | Role | Position in the table |
|-----|--------|-------|---------------------|
| **Cause** | U | Input/condition | Upper half of the table |
| **Effect** | W | Result/effect | Lower half of the table |

**Assigning a category type:**
1. Right-click the category in the tree
2. Select **"Type: Cause"** or **"Type: Effect"**
3. The type is shown by the corresponding badge (U/W) in the tree

**Requirements:**
- At least **one cause** and **one effect** are required
- Normal categories and result categories are not used in the decision table
- You can change the type at any time later

### 4.3 Decision table view

![Decision table view](./screenshots/04-03-tabelle.png)

The table consists of three areas:

**Upper half — causes (conditions):**
| Column | Meaning |
|--------|-----------|
| Cause name | Category name of the cause |
| Yes/No/— | Value assignment for this rule (column) |

**Separator:** Visual separation between causes and effects

**Lower half — effects:**
| Column | Meaning |
|--------|-----------|
| Effect name | Category name of the effect |
| Yes/No/text/— | Result for this rule (column) |

**Right column — constraints:**
- Constraints per cause (E, O, I, R, M, see 4.5)

**Each vertical column** represents a **rule** (one test case).

### 4.4 Automatic rule generation

When you activate the decision table, G.R.E.A.T. **automatically** generates all valid combinations of the causes:

- With 2 causes: 2 × 2 = **4 rules** (Yes/Yes, Yes/No, No/Yes, No/No)
- With 3 causes: 2 × 2 × 2 = **8 rules**
- With n causes: **2^n rules**

**Procedure:**
1. The table is filled with all cause combinations
2. Effects are initially empty (—)
3. You fill in the effects manually or semi-automatically
4. **"Collapse rules"** merges equivalent rules (collapsing, see 4.7)

> **Generating again:** if effects have already been entered, "Generate rules" asks: **Keep effects** (for rules with the same causes), **Discard all effects** or **Cancel**.

> **Note:** The number of rules is limited by the maximum test cases setting (default 1000).

### 4.5 Constraints (E, O, I, R, M)

**Constraints** define logical relationships between causes. They reduce the number of valid combinations and thus the number of test cases.

| Constraint | Abbreviation | Meaning | Example |
|------------|-----------|-----------|----------|
| **Exclusive** | E | At most one cause can be "Yes" | Only one format can be selected |
| **One-and-Only-One** | O | Exactly one cause must be "Yes" | Exactly one payment method must be chosen |
| **Inclusive** | I | At least one cause must be "Yes" | At least one contact option must be provided |
| **Requires** | R | If A="Yes", then B="Yes" | If "Premium", then "Login required" |
| **Mask** | M | If effect A is set (X), effect B is cleared | If "free shipping", then no "calculate shipping costs" |

**Usage:**
- E, O and I apply to a group of causes, R to two causes, M to two effects.
- When the table is generated, combinations that violate E, O, I or R are removed.
- M applies when you enter effects: if you set effect A to X (in text mode: any text), effect B is cleared in that rule.
- When you change constraints, an existing table is regenerated when you close the dialog. Effects already entered are kept for identical cause combinations.
- Constraints are saved with the model file and the data backup (by category name).

> **Example:** The example project "Versandoptionen – Entscheidungstabelle mit Constraints" uses all five types.

### 4.6 Constraint dialog

![Constraint dialog](./screenshots/04-06-constraint-dialog.png)

**Opening it:** In the **Decision Table** tab, click **"Add constraint"**.

**In the dialog:**
1. Select the **constraint type** (E, O, I, R, M)
2. Mark the **affected causes** (multiple selection possible)
3. For **Requires (R)**: choose cause A (trigger) and cause B (requirement)
4. For **Mask (M)**: choose effect A (trigger) and effect B (cleared)
5. **"Apply"** → the constraint is saved and listed at the bottom of the dialog, where you can also delete it
6. **Close the dialog** → an existing table is regenerated with the changed constraints

**Explanation in the dialog:** At the bottom of the dialog, a box explains the selected constraint type with an example. Use the **"Show explanation of the constraint type"** checkbox to hide or show it; the setting is remembered in the browser.

### 4.7 Collapsing (merging rules)

**Collapsing** reduces the number of rules by merging rules with identical effect behavior.

**Principle:**
- If two rules have the same effects, they are merged into one rule
- The cause that differs between the two rules becomes **"—" (don't care)**

**Example (before collapsing):**

| | Rule 1 | Rule 2 |
|---|---------|---------|
| Cause A | Yes | No |
| Cause B | Yes | Yes |
| Effect X | Yes | Yes |

**After collapsing:**

| | Rule 1+2 |
|---|---------|
| Cause A | — (don't care) |
| Cause B | Yes |
| Effect X | Yes |

**Result:**
- The number of rules (test cases) is reduced
- Completeness is preserved
- You start collapsing with the **"Collapse rules"** button; afterwards the button shows the number of merged rules

### 4.8 Don't care (—)

**"—" (don't care / irrelevant)** means: "The value of this cause does not matter for this rule."

**Created by:**
- Collapsing ("Collapse rules", see 4.7)
- Manually choosing **"—"** in the drop-down list of a cause cell

**During generation:**
- Don't care means: "Both values (Yes and No) are possible"
- **Two test cases** are generated from it (one with Yes, one with No)
- This ensures that no combination is missed

**Example:**
| Cause A | Cause B | Effect |
|-----------|-----------|---------|
| — | Yes | X=Yes |

→ Generates: (A=Yes, B=Yes → X=Yes) **and** (A=No, B=Yes → X=Yes)

### 4.9 Extended entry (multiple values per cause)

Classic decision tables use only **Yes/No** (binary). G.R.E.A.T. supports **extended entry**: multiple values per cause in one rule.

**Usage:**
- Right-click a cell → select a value from the value list
- Not limited to Yes/No — all values of the category can be used

**Advantages:**
- More realistic modeling (not everything is binary)
- Fewer rules in complex scenarios

**Example:**
| Browser | OS | Effect |
|---------|-----|---------|
| Chrome | Windows | Compatible |
| Firefox | Linux | Compatible |
| IE | — | Incompatible |

### 4.10 Effects as text

Besides binary effects (Yes/No), you can define effects as **free text**.

**Setting it:**
- Right-click the effect category → activate **"Effects as text"**
- From now on you can enter any text values in the table

**Example:**
| Cause: Login | Effect: Message |
|---------------|-------------------|
| Yes | "Welcome" |
| No | "Please log in" |

**Advantages:**
- The expected test results directly as text
- Better traceability of the test cases

### 4.11 Checksum validation

**Checksum validation** checks whether the table is consistent:

**Checks:**
- Each rule has a unique combination of cause values
- No two rules have identical cause values (duplicate)
- All effects are defined for every rule (or explicitly set to don't care)

**Display:**
- **Green:** The table is consistent ✓
- **Red:** Contradiction or gap detected ✕
- Hovering shows details about the error message

**Activation:**
- Click **"Check"** in the table toolbar

### 4.12 Contradiction detection

G.R.E.A.T. automatically detects **contradictions** in the decision table:

| Type | Description | Example |
|-----|-------------|----------|
| **Duplicate** | Two rules with the same causes | Rules 1 and 3 both have A=Yes, B=Yes |
| **Conflict** | Same causes, different effects | Rule 1: A=Yes → X=Yes; rule 2: A=Yes → X=No |
| **Impossible** | A constraint is violated | E constraint, but two causes are "Yes" |

**Display:**
- Affected cells/rules are **marked in red**
- A toast message describes the contradiction
- **"Show contradictions"** button in the toolbar

### 4.13 Completeness check (gaps)

The **completeness check** identifies **missing combinations** of causes:

**Principle:**
- All possible cause combinations are compared with the table
- Missing combinations are marked as **gaps**

**Display:**
- **Complete:** All combinations covered ✓
- **Gaps:** n combinations not covered (details expandable)

**Example:**
- 2 causes (A, B) → 4 possible combinations
- The table has only 3 rules → 1 gap
- Gap: "A=No, B=No" is not in the table

**Action:**
- **"Fill in gaps"** → missing rules are added automatically
- Or manually: add a new rule with the missing values

### 4.14 Cause-effect graph

Below the decision table, the **cause-effect graph** summarises the table. It answers two questions: which causes determine which effect, and which constraints apply?

![Cause-effect graph](./screenshots/04-14-graph.png)

| Element | Meaning |
|---------|---------|
| Rectangle on the left (blue) | Cause |
| Rectangle on the right (green) | Effect |
| Arrow cause → effect | The cause helps determine the value of the effect |
| Circle **E**, **O**, **I** | Constraint on a group of causes (at most one, exactly one, at least one) |
| Circle **R** with arrow | Cause 1 requires cause 2 |
| Circle **M**, dashed | Effect 1 masks effect 2 |

**Where do the arrows come from?** From the entered effects: for each effect, G.R.E.A.T. looks for the smallest group of causes that determines its value in all rules. As long as no effects are entered, the graph only shows the causes, the effects and the constraints. With constraints such as O, one cause can stand in for another: if exactly one of "standard shipping", "express shipping" and "pick-up in store" is chosen, "pick-up in store = No" already means that the order is shipped.

**Usage:** The graph updates whenever the table or the constraints change. Use **−**, **+** and **Reset** to zoom. Hovering over a node dims the others; the tooltip shows the full name, or the type and description of a constraint.

> **Example:** Open the example project "Versandoptionen – Entscheidungstabelle mit Constraints". The graph shows all five constraint types, for example the circle **O** at the three shipping methods and the dashed circle **M** from "Versandkostenfrei liefern" (free shipping) to "Versandkosten berechnen" (calculate shipping costs).

### 4.15 Test cases and export from the decision table

The decision table is **saved automatically** per project: after "Generate rules", "Collapse rules" and every change to a cell (shown as "Saved" next to the buttons). It is still there the next time you open it, and it is included in backups and model files.

**Create test cases**

1. Fill in causes and effects.
2. Click **"Create test cases"**.
3. G.R.E.A.T. creates a new generation "Decision table" with **one test case per rule**:
   - Causes become input values. Y/N is mapped to the first two values of the category (e.g. "ja"/"nein"), otherwise to "yes"/"no".
   - Effects become the **expected result**. In binary mode, X becomes the first value of the category and an empty cell the second; in text mode the entered text is used.
   - Don't care (—) is taken over as **"any"**: one test case per rule, the tester picks a suitable value.
4. The test cases appear under **"Generated Test Cases"** and can be exported in **all formats** (CSV, Excel, JSON, JSON data-driven, Gherkin, pytest, Robot, Markdown, Xray, TestRail, Azure DevOps). In the test management formats the effects appear as "Expected Result", in Gherkin as "Then" steps.

If the causes have changed since the table was saved (category added or removed), G.R.E.A.T. shows a hint; you can create test cases again after "Generate rules".

**Export table**

**"Export table"** saves the decision table in its classic layout (conditions and actions as rows, rules R1 … Rn as columns) as **CSV**, **Excel** or **Markdown**, e.g. for reviews with business experts or for test documentation.

> **Example:** The example project "Retourenabwicklung – Entscheidungstabelle" contains a fully filled-in table with 8 rules.

---

## 5. Rules (classic)

Rules define relationships between values of different categories. They reduce the test space to relevant combinations.

### 5.1 Rule types overview

| Type | Symbol | Meaning | Color |
|-----|--------|-----------|-------|
| **Forbidden** | ✕ | If A=X, then B!=Y | Red |
| **Dependent** (Dependency) | → | If A=X, then B=Y | Violet |
| **Combine** | ⊂ | If A=X, then B in [Y,Z,...] | Green |

**Naming and editing:** Every rule can have a freely chosen **name** (optional, e.g. "No cash for shipping abroad"); it appears above the rule in the rule list. The pencil icon on a rule loads it into the form, where you change name, rule type, if and then; **"Save changes"** applies them, **"Cancel"** discards them. The rule keeps its number. Saving runs the same checks as creating (5.6). Name and changes are included in the model export, the backup and the model snapshot of generations (6.15).

### 5.2 Forbidden combinations (Forbidden)

A forbidden combination says: "If category A has value X, category B must **not** have value Y."

![Forbidden rule](./screenshots/05-02-forbidden.png)

**Example:**
- If **Browser = Internet Explorer**, then **CSS feature != Grid Layout**
- This combination is automatically excluded during generation

**Creating it:**
1. In the rules area, click **"Forbidden rule"**
2. Select the if-category and the if-value
3. Select the then-category and the then-value
4. The rule is saved immediately

### 5.3 Dependencies (Dependency)

A dependency says: "If category A has value X, category B **must** have value Y."

![Dependency rule](./screenshots/05-03-dependency.png)

**Example:**
- If **Database = Oracle**, then **Driver = JDBC**
- When generating with rules, only test cases that satisfy the dependency are created; the other values are chosen so that all other rules and constraints are satisfied as well.

### 5.4 Combine (Combine)

A combine rule says: "If category A has value X, category B may **only** have one of the values from the list [Y, Z, ...]."

![Combine rule](./screenshots/05-04-combine.png)

**Example:**
- If **Operating system = Linux**, then **Web server in [Apache, Nginx]**
- Other web servers (IIS, Tomcat) are excluded for Linux

### 5.5 Rule visualization

![Rule visualization](./screenshots/05-05-visualisierung.png)

In the **Rules** tab, the **rule connections** appear below the rule list: G.R.E.A.T. shows rules as **SVG-based connecting lines** between the values of different categories. After a rule is created or deleted, the view updates automatically.

| Rule type | Line style | Color |
|----------|-----------|-------|
| Forbidden | Dashed + ✕ | Red |
| Dependent | Solid + → | Violet |
| Combine | Dotted + ⊂ | Green |

**Interaction:**
- **Hover:** Hovering over a line shows a tooltip with the rule details
- **Refresh:** The ↻ button refreshes the visualization
- **Adjust height:** Drag the resize handle to enlarge or shrink the area

### 5.6 Detecting rule contradictions

G.R.E.A.T. checks rules at these points:

- **Duplicates:** A rule that already exists is rejected when you create it. The rule is not saved, and an error message appears.
- **Contradictions:** If a new rule enforces a different value than an existing one, saving shows the notice "Rule contradiction with rule #…". The affected rules stay marked in the list.
- **Dead values:** Values that the rules prevent from appearing in any test case are listed right away when you create or edit a classic rule and when you save a logical constraint (5.7), e.g. "These values can no longer occur in any test case because of the rules: Payment = Cash." If no combination of values satisfies all rules any more, G.R.E.A.T. points this out as well. The rule is saved anyway. After generation, G.R.E.A.T. also reports dead values (6.9).

---

### 5.7 Logical constraints (multiple conditions)

Classic rules connect exactly two categories. **Logical constraints** (**Constraints** tab) describe conditions across any number of categories:

| Kind | Meaning | Example from "Versandkosten – Constraints" |
|-----|-----------|---------------------------------------------|
| **Forbid** (forbid) | This combination must not occur in any test case | Versandart = Spedition **and** Gewicht = bis 2 kg |
| **Implication** (implies) | If the condition holds, the consequence must hold too | **If** Gewicht = ueber 10 kg, **then** Versandart = Spedition |

(In the example, Versandart = shipping method, Spedition = freight forwarder, Gewicht = weight, bis 2 kg = up to 2 kg, ueber 10 kg = over 10 kg.)

Building blocks of a condition:

- **equals (=) / not equals (!=)** a value
- **IN / NOT IN** a set of values (e.g. Zielland NOT IN Deutschland, EU – destination country is neither Germany nor EU)
- **AND group**, **OR group** for groups; **NOT** to negate a condition or group (up to 5 levels deep)

When you save, G.R.E.A.T. checks the constraint and lists values that can then no longer occur in any valid test case. If a category or value used by a constraint is about to be deleted, G.R.E.A.T. asks you first; affected constraints are marked as **invalid** and are not applied during generation until you edit them. Generation reports constraints that were not applied as a notice.


**Operation ("Constraints" tab):**
1. Choose the kind: **Forbid** or **Implication** (if-then) and enter a name.
2. Build the condition: **"Add condition"** (category, operator, value or values) and, if needed, **"Add group"** (AND/OR, can be negated with NOT). For an implication, build the **consequence** the same way.
3. The **text preview** shows the constraint as a sentence (e.g. "IF Gewicht = ueber 10 kg THEN Versandart = Spedition"); **"Copy"** copies it, e.g. for reviews.
4. **"Save constraint"**. Saved constraints appear in the list below; **"Edit"** loads a constraint back into the editor, the trash icon deletes it after a confirmation.

**Rule, logical constraint or decision table constraint?**

| | Classic rule (5.1-5.4) | Logical constraint (5.7) | Decision table constraint (4.5) |
|---|---|---|---|
| Tab | Rules | Constraints | Decision table |
| Scope | exactly two categories | any number of categories, AND/OR/NOT | causes and effects of the decision table |
| Applies to | all generation strategies (option "Generate with rules") | all generation strategies (like rules) | only the rules of the decision table |
| Typical for | simple prohibitions, dependencies, allowed value sets | business conditions across several parameters | E, O, I, R, M according to the cause-effect graph method |

> **Tip:** Start with classic rules. If a rule with two categories is not enough (e.g. "freight forwarder only for weight over 10 kg **and** destination Germany"), write a logical constraint.

### 5.8 Oracle rules (expected results)

A test case is only complete once its **expected result** is known (the "test oracle"). Oracle rules fill the result categories (3.3) of every test case automatically instead of entering them row by row:

> **IF** Weight = "over 10 kg" **AND** Destination = "EU" **THEN** Postage = "16.49"

They are in the **"Oracle rules"** tab of the project view. At least one result category is required.

**Creating a rule:**
1. **"New oracle rule"**, enter a name.
2. Build the **IF** condition as for logical constraints (5.7): conditions and groups with AND/OR/NOT, over input categories only. Several conditions below each other are combined with AND. Conditions with parent values also apply to their subclasses.
3. **"Without condition"** makes a rule that always applies, typically as the last rule for "otherwise".
4. **THEN**: choose the result category and take the value from the list or type it freely (e.g. an amount or an error message).

**Order:** For each test case and result category the **first matching rule from the top** applies. Use the arrows to change the order; specific rules belong at the top, the "otherwise" rule at the end. If no rule matches, the cell stays empty.

**When are results filled?**
- With **every new generation** automatically, regardless of "Apply rules". Gap filling also fills the added test cases.
- For **existing generations**: **"Recalculate results"** above the test case table, e.g. after you changed rules. Values set by a rule that no rule matches any more are cleared.
- **Results entered by hand are never overwritten.** This applies to every value not set by an oracle rule, including results from older versions and from classic dependency rules. A magic wand icon in the cell marks a value from a rule (tooltip with the rule name), a hand marks a manual entry. If you clear a cell, the next recalculation may fill it from the rules again.
- Generations from the **decision table** have their own effects and are not changed.

**Checking results:** The **"Check results"** button above the test case table checks the displayed generation without changing anything. The overview counts the findings, an exclamation mark in the cell names them in its tooltip, and the filter **"With result check findings"** shows only the affected test cases:

| Finding | Meaning | What to do |
|---------|---------|------------|
| **Without a result** | The result cell is empty. The tooltip says whether a rule matches. | Add a rule or "Recalculate results" |
| **Conflicting rules** | Several rules **with a condition** match and give different values; the first one applies. The rule without a condition does not count, it is deliberately the fallback. | Make conditions more specific or check the order |
| **Manual entry differs** | The value does not come from an oracle rule (entered by hand, from an older version or a dependency rule), and the first matching rule gives something else. | Correct the manual entry or the rule |
| **Outdated** | The value comes from a rule, but the rules now give something else. | "Recalculate results" |

The check also lists invalid rules (see below). While it is open, the overview refreshes after every change in the table.

**Exports:** All formats use the results: Gherkin as "Then" steps, pytest as `expected_...` with a check (8.6), Robot Framework as "Expected …", Xray, TestRail and Azure DevOps as "Expected Result".

**Classic dependency rules** with a result category in the THEN part also set a result, but only with "Apply rules" and only with one condition. They keep working as before; the "Oracle rules" tab lists them and converts them with **"Convert to oracle rule"** (the classic rule is removed).

**Deleting:** If a category or value named in a condition is deleted, the rule is marked **invalid** and no longer applied until you edit it. If the result category is deleted, its rules are removed. Oracle rules are part of the backup and the model file.

---

## 6. Test Case Generation

### 6.1 Generation strategies overview

| Strategy | Abbreviation | Description | When to use |
|-----------|-----------|-------------|----------------|
| **All Combinations** | All | Complete Cartesian product | Small projects, reference |
| **Pairwise** | Pair | Every pair of values at least once | Default, good coverage/effort ratio |
| **Each Choice** | Each | Every value at least once | Minimal test set |
| **Linear Expansion** | Linear | Base test case from defaults, one test per further value with exactly one deviation | Low effort |
| **T-Wise** | T-Wise | T-wise combinations (t=2–5) | Configurable depth |
| **MC/DC** | MC/DC | Modified Condition/Decision Coverage | Safety-critical (DO-178C) |
| **Risk-Based** | Risk | Risk-weighted selection | Risk focus |
| **BVA** | BVA | Boundary value analysis | Numeric ranges |

**Subclasses (refinement):** If a value has subclasses (e.g. from the AI transfer, "up to 20 kg" -> "up to 5 kg", "5 to 20 kg"), all strategies combine only the **leaf classes**, not the parent value itself. A parent value stands for "one of its leaf classes": rules and constraints with a parent value apply to all its leaf classes (for a dependency in the then part: "then one of its leaf classes"); a parent value marked as error value makes its leaf classes error values; a default on a parent value applies to its valid leaf class with the highest risk (with a note). **Risk:** a leaf class gets the higher weight of itself and all its parent values, so a high risk on the parent is not lost (parent 5, leaf 1 -> 5; leaf 7, parent 5 -> 7).

### 6.2 All Combinations

Generates **all possible combinations** of all values of all categories.

**Formula:** `Number of test cases = W1 × W2 × ... × Wn` (W = values per category)

**Example:** 3 categories with 3 values each → 3 × 3 × 3 = **27 test cases**

> **Caution:** With many categories/values the number explodes quickly. Default limit: 1000 test cases per generation.

**Properties:**
- 100% combinatorial coverage
- Theoretical maximum for risk coverage
- Good as a reference for other strategies

### 6.3 Pairwise

**Pairwise (all pairs):** Tests every **pair combination** of values at least once. With 3 categories of 3 values each: only about 9 test cases instead of 27.

**Note on "Orthogonal":** G.R.E.A.T. does not offer true orthogonal arrays. Older projects and API calls with the strategy `orthogonal` keep working. They are generated exactly like **Pairwise**.

**When to use:**
- Pairwise defects are the most common (studies: 95%+ of defects are caused by interactions of 1–2 parameters)
- Good ratio of coverage to effort

### 6.4 Each Choice

Ensures that **every value** occurs in at least one test case. Produces the **smallest possible** test set.

**Example:** 3 categories with 3, 4 and 2 values → at least 4 test cases (determined by the largest category)

**When to use:**
- Quick overview
- Very large test spaces
- In combination with other strategies

**Negative tests:** with the option "At most one error value per test case" (6.9), every error value gets its own test case, and a final combined negative test case contains all error values at once.

### 6.5 Linear Expansion

Linear expansion (also *base choice*) starts with a **base test case** and then creates a test case for **every further value** of each category that deviates from the base test case **in exactly this one category**. All other categories keep their default value. Result categories are not varied.

**Base test case (TF_1):** The **default value** of each category (marked with ★, see 3.6). It always comes first. Sorting by risk only orders the following test cases; test cases with error values come last.

**Without default:** The valid value with the highest risk weight is used (on a tie at the top, the first of these). If all valid values have the same weight, the first valid value is used. A notice names the chosen value and the reason for each category. An **error value** marked as default is not used as base (also with a notice); error values each appear in a test case of their own.

**With rules:** If the rules forbid the default combination, TF_1 is the **closest valid** combination (as few deviations from the defaults as possible); a notice names the deviation. If a single deviation is forbidden, the value is tested in a test case that deviates as little as possible from the base test case.

**Seeds:** When generating with seeds, linear expansion only adds the values still missing from the seeds (without a base test case of its own).

**Count:** 1 + sum (values per category − 1). **Example:** weight (4 values), size (4), transport (3), destination (3) → 1 + 3 + 3 + 2 + 2 = **11 test cases**.

**When to use:**
- Minimal test effort
- Smoke tests
- Quick regression

### 6.6 T-Wise

Generalization of pairwise: tests all **t-wise combinations**. Default: t=2 (identical to pairwise). Configurable up to t=5.

**Rule of thumb:** Higher t → better coverage, but exponentially more test cases

**Setting it:** In the generation UI, you choose the **T strength** (2–5).

**Coverage:** Every value combination of any t categories occurs at least once. If t equals the number of categories, this is All Combinations. With rules, only combinations that can occur in a valid test case count, including those ruled out only through several chained rules. The same input always yields the same test cases, also for large models.

### 6.7 MC/DC

**Modified Condition/Decision Coverage** is a test criterion from aerospace (DO-178C). It ensures that each condition in a Boolean expression independently affects the outcome.

In G.R.E.A.T. every category is a condition. The evidence is a **pair of test cases that differ only in this category** (unique cause). The starting point is a **base test case (TC_1) as in Linear Expansion (6.5)**: the default value of each category, without a default the valid value with the highest risk weight (the first valid one on a tie), never an error value; notes name missing defaults and deviations caused by rules. Every further value gets a test case that differs only in that value. With n categories of two values each, that is n+1 test cases.

**With rules:** If the rules forbid the base test case, the nearest valid combination is used. If a deviation is forbidden, G.R.E.A.T. builds the pair in a context that deviates as little as possible from the base test case. If the rules allow no such pair at all for a value, it is tested in a valid test case and a note names it ("MC/DC: Fuer Wert ... gibt es unter den Regeln kein Testfallpaar ...").

**When to use:**
- Safety-critical software (avionics, medical technology, automotive)
- Certification requirements (DO-178C, ISO 26262)

### 6.8 Risk-Based

Creates **focus test cases** based on the risk weights (3.7): each test case tests one value specifically. How many test cases test a value depends on its share of the total risk; every value is tested at least once.

- The **context** also follows the risk: in the first focus test case of a value, the other categories are set to their **riskiest value** (on equal risk to the default, 3.6). Further focus test cases of the same value test it in a different context; risky values appear more often in proportion to their share. This avoids identical test cases, and risky values are tested most often overall.
- **Number of test cases:** input next to the strategy. If left empty, the **suggestion** applies: the smallest number at which every value is tested at least once according to its share. A larger number distributes the additional test cases according to the shares.
- **"Show distribution"** lists the share and the number of focus test cases per value for the chosen number.
- Rules and constraints are respected. If there are fewer different valid test cases than requested (small model or many rules), fewer are created.

> **Example (from 3.7):** for 16 test cases, "Show distribution" lists 9 focus test cases for "schwer", 3 for "leicht" and 2 each for "EU" and "Welt". The suggestion is 8, because the smallest share is 1/8. As this small model has only 4 different combinations, at most 4 test cases are actually created; in larger models the distribution is reached.

**When to use:**
- Focus on high-risk areas
- Limited test time

### 6.9 Applying rules during generation

In the generation UI you find the **"Generate with rules"** option (checkbox). It is preselected as soon as the project has rules or constraints. When it is enabled:

1. The rule engine is loaded before generation
2. Generated test cases are filtered by the rules
3. Forbidden combinations are removed
4. Dependencies are enforced
5. Combine rules restrict the allowed values

> **Note:** Rules can significantly reduce the number of generated test cases. The coverage goal of the method (e.g. every value pair for pairwise) applies to all combinations that are possible under the rules.

**Order:** (1) Rules and valid constraints are combined into one rule engine. (2) The method already generates rule-compliant test cases: it only picks values that violate no rule and no constraint, sets dependencies and checks again. This keeps coverage under the rules complete (deleting forbidden test cases afterwards would also remove valid combinations). (3) Test cases for error values are added. (4) A final check removes any remaining violations (combine, forbidden, dependency, constraints) and duplicates and reports values that cannot occur in any valid test case. (5) Sorting by risk and error values, (6) limit. All Combinations first creates all combinations; step 4 leaves exactly the valid ones. If rules or constraints contradict each other, no test case is created.

Without the checkbox, neither rules nor constraints are applied; a note states how many the project has.


**At most one error value per test case (negative tests)**

The option **"At most one error value per test case"** (checkbox, on by default) ensures clean negative tests: if several error values meet in one test case, the first error masks the others because the system stops at the first one.

- The chosen strategy only uses the **valid** values (e.g. all valid pairs for pairwise).
- **Each error value** gets **its own test case**; the other categories are set to their default value (3.6), otherwise to the first valid value. If a rule forbids this combination, G.R.E.A.T. uses a matching test case of the generation as the basis; if the error value cannot be tested at all, a hint appears.
- **Each Choice:** a final **combined negative test case** contains all error values at once (if a category has several error values, as many are created as needed until each one was included).
- For such generations, the **pair coverage** (6.11) only counts valid values; the 1-wise coverage shows that every error value is tested. "Fill gaps" also only adds valid combinations.
- Without the checkbox, error values are combined like all other values (previous behavior). Via the API, `single_error` (default `true`) controls the option; seed generations are not affected.

---

### 6.10 Mandatory test cases (seeds) and gap filling

**Seeds** are test cases that must be included in every generation, e.g. from bug reports or acceptance tests. In the **Seeds** tab you create seed sets, edit them or import them from a CSV file (column headers = category names). An empty field means "any": generation fills it with the rule-compliant value that adds the most value pairs not yet covered (on a tie, the first value of the category); in the test case table such fields are shown in *italics*.

When generating, you choose a seed set. G.R.E.A.T. takes over all seeds and only adds the combinations of the chosen strength that are still missing. The test case limit never cuts seeds, only the added test cases (with a notice).

**Gap filling:** For an existing generation, **"Fill gaps"** creates a new generation that keeps the previous test cases and only adds missing combinations. The strategy and strength of the generation apply: a 3-wise generation is completed to all triples, Each Choice to every value once. Generations from the decision table are completed pairwise.

### 6.11 Coverage display

The generation overview shows the **2-wise coverage** in percent for each generation. Combinations that are impossible because of rules or constraints do not count as "possible". G.R.E.A.T. calculates the coverage once when the generation is created and stores it with the generation. If the model or a test case of the generation changes afterwards, it is recalculated the next time the coverage matrix is opened; the same applies to generations from older versions. Viewing it does not change any data, not even in archived projects.

**Opening the coverage matrix:** click **"Coverage"** in the row of a generation, either in the project on the **"Generated Test Cases"** tab or under **"Generations"** in the sidebar (which lists the generations of all projects). The coverage matrix expands below it:

- at the top the **1-wise** and **2-wise coverage** in percent (covered / possible),
- below it **one tile per pair of categories** with the percentage and number of covered value pairs; the colour shows how well the pair is covered,
- if there are gaps, the buttons **"… not covered"** (list of missing value pairs) and **"Export as CSV"**.

![Coverage matrix with tiles](./screenshots/06-11-abdeckung-kacheln.png)

**Heatmap of a pair of categories:** clicking a tile opens the heatmap for that pair. Rows are the values of the first category, columns the values of the second; each cell shows in how many test cases the value pair occurs:

- **green or teal**: covered (the stronger the colour, the more often),
- **✕ on dark red**: not covered; clicking it reminds you of **"Fill gaps"**,
- **⊘ grey**: excluded by a rule or constraint.

Use **"Category A"** and **"Category B"** to switch to another pair without going back to the overview; **"← Back to overview"** returns to the tiles. **"Fill gaps"** in the row of the generation adds missing pairs (6.10).

![Heatmap of a pair of categories](./screenshots/06-11-heatmap.png)

**Coverage curve:** below the coverage matrix, a curve shows what percentage of the pairs the first N test cases cover (in the order of the generation, i.e. high risks first). Above it you see after how many test cases 80 % and 100 % are reached; the dashed line marks 80 %. Move the mouse over the curve to see the value for a specific test case; **"Show as table"** lists all values. When test time is short, you can see from which test case further tests hardly add anything.

![Coverage curve](./screenshots/06-11-abdeckungskurve.png)


### 6.12 Naming test cases

New test cases are called TC_1, TC_2 and so on. You can give them meaningful names directly in the user interface:

| Action | How |
|--------|-----|
| Rename one test case (test case table) | **Double-click** the name in the "Name" column (or select the name and press **F2**), type the name, **Enter**; **Esc** cancels |
| Rename one test case (classification tree) | **Double-click** the name on the left of the test case matrix |
| Name all test cases of a generation | **"Name test cases ..."** above the table: enter a name (e.g. "Postage test") and the first number, check the preview, **"Rename"**. Result: Postage test 1, Postage test 2, ... |

- Names are **unique** within a generation (case-insensitive); a duplicate name is rejected.
- Naming all test cases numbers them in the order in which they were created and **replaces all current names** of the generation. If test cases already have custom names (not TC_n), G.R.E.A.T. asks first.
- The names appear in **all exports** (CSV and Excel in the first column "Test case", JSON, Markdown, Gherkin, test management and automation formats). The order of the test cases in the exports remains the order of creation (descending by risk, error values last; see 7.1).
- With **gap filling**, test cases taken over keep their names; added test cases are called TC_n.

### 6.13 Filtering the test case table

Above the test case table there is a **"Show"** selection and a search field:

| Filter | Shows |
|--------|-------|
| All test cases | all (default) |
| Negative tests only | test cases with an error value (8.4) |
| Positive tests only | test cases without an error value |
| Mandatory test cases (seeds) only | test cases taken over from a seed set (only if there are any; 6.10) |
| Supplemented test cases only | test cases added by gap filling (only if there are any) |

The **search field** finds test cases whose name or one of whose values contains the text (case-insensitive) and applies in addition to the selection. While a filter is active, "x of y shown" and **"Reset filter"** appear next to it. The filter only applies to the view and to the **"CSV (table)"** button: it exports exactly the rows shown, in the order shown. The other exports (JSON, Excel, CSV (API) and the formats under "Export") always contain all test cases of the generation.

### 6.14 Repeating a generation

Every new generation stores its **parameters**: strategy, "Apply rules", limit, strength t (T-Wise), requested number (Risk-Based), "At most one error value per test case" and the seeds. The list of generations (tab **"Generated test cases"**) shows them below the name, together with the user who created the generation.

**"Regenerate"** creates a new generation with exactly these parameters, e.g. after you changed values or rules. The previous generation is kept so that you can compare both. Generations from older versions and gap-filling generations have no stored parameters; the button is missing for them. If a seed set used in the meantime was deleted, G.R.E.A.T. reports this when regenerating.

### 6.15 Model changed since the generation

Every new generation remembers the **state of the test model** it was created from: categories and values (with risk, error value, type and default value), classic rules, logical constraints and oracle rules.

If you change any of these afterwards, the generation shows the hint **"Model changed"**, both in the list inside the project and on the **Generations** page. Clicking it expands the differences, grouped by area, e.g.:

- Category "Shipping method" is now "Shipping"
- Values: "Express" added, "Letter" removed, risk of "Parcel" 1 → 5
- Classic rule added: Forbidden, if weight = 0 kg, then shipping method = Express

The test cases may then no longer match the model. **"Regenerate"** (6.14) creates an up-to-date generation.

Good to know:

- Changing only the **order** of categories and values does not count as a change. For oracle rules the order matters because the first matching rule applies.
- If you undo a change, the hint disappears again.
- Project info, attachments and seed sets are not part of the model state.
- Generations from older versions have no stored model state and show no hint.
- Backups contain the model state. After a restore, G.R.E.A.T. matches categories and values by name; a renamed value then appears as "added" and "removed".

**"Regenerate stably"** (6.16) brings the test cases up to date without losing their IDs.

### 6.16 Regenerating stably (delta)

**"Regenerate"** (6.14) creates a completely new set of test cases. If you have already transferred your test cases to a test management tool, they should stay as similar as possible. That is what **"Regenerate stably"** on every generation is for (except decision tables; regenerate those in the decision table). If the model has changed (6.15), the button is highlighted.

G.R.E.A.T. creates a **new generation**; the previous one stays unchanged. The rules are:

1. Every previous test case is taken over and **keeps its name** (TC ID).
2. A renamed value is carried along.
3. If a value is missing (value removed, new category) or a rule now forbids the old combination, G.R.E.A.T. replaces only that value. The test case counts as **changed**.
4. If a test case cannot be repaired, or it is then identical to another one, it is **removed**.
5. Finally G.R.E.A.T. adds only the test cases still missing for the coverage of the strategy. They are **new** and continue the numbering (e.g. TC_13, TC_14).

Strategy, strength t, "Apply rules", "At most one error value" and the limit are taken from the previous generation.

**Expected results:** Results entered by hand are kept only for test cases whose inputs stayed the same (also when values were only renamed). For test cases whose content changed, the result cell is empty again; oracle rules (5.8) fill it anew.

**Viewing the delta:** Below the new generation you see the base and the number of unchanged, changed, new and removed test cases. **"Delta"** expands the details: which values changed per test case and why, which test cases are new and which were removed. In the test case table, changed and new test cases are marked (tooltip with the changes); the filter offers **"Changed (delta)"** and **"New (delta)"**.

**Exporting the delta:** In the delta details:

| Button | Content |
|---|---|
| **Delta only (CSV)** | new, changed and removed test cases with the columns "Status" and "Changes" |
| **All with status (CSV)** | all test cases, including unchanged ones |
| **JSON** | all test cases with status and changes, plus base and counts |

This way you only maintain what changed in your test management tool: create new test cases, update changed ones, close removed ones.

### 6.17 Applying changed values to test cases

The values in the test cases are linked to the values in **Categories & Values**. When you rename a value (e.g. "Parcel" to "Parcel up to 5 kg"), G.R.E.A.T. immediately updates everything that belongs to the model: classic rules, oracle results, seed sets and the saved decision table. G.R.E.A.T. never changes the **test cases** without asking.

Instead, after renaming, the question **"Apply changed values to test cases?"** appears if the value occurs in test cases:

- Each pending change is listed with the old and new value, the number of test cases and the affected generations. The value you just renamed is preselected.
- If you renamed several values without applying them, all of them can be selected. **"Select all"** selects all of them.
- For each change you can deselect individual generations, e.g. a generation whose test cases have already been executed.
- **"Apply"** changes the selected test cases; **"Later"** leaves everything unchanged.

Every affected generation shows changes that have not been applied yet with the hint **"value changes pending"** (in the project and on the **Generations** page). Clicking it opens the same selection, preselected for this generation.

Good to know:

- Applying is **one** step for undo/redo (Ctrl+Z / Ctrl+Y). On the **Generations** page, the message after applying offers "Undo". Afterwards the changes are pending again.
- If you rename a value several times, only the current name is offered (e.g. "Parcel" → "Parcel up to 5 kg"). If you rename it back, nothing is pending any more.
- Manually entered values that do not match a value of the category stay unchanged.
- After applying, the rename also counts as done in the generation's model state: the hint "Model changed" (6.15) disappears if there are no other changes. The coverage is recalculated.
- If you delete a value, the test cases keep the text; the link is removed.
- Backups do not contain the link. After restoring, G.R.E.A.T. links the test cases again by their text; changes that had not been applied then count as done.

---

## 7. Risk Coverage

### 7.1 Risk coverage per test case

Each test case gets a **risk_coverage** value: the **sum of the risk weights** of all assigned values.

**Example:**
| Test case | Browser (R3) | OS (R5) | DB (R2) | risk_coverage |
|----------|-------------|---------|---------|--------------|
| TC_1 | Chrome | Linux | MySQL | 3 + 5 + 2 = **10** |
| TC_2 | Firefox | Windows | Oracle | 3 + 1 + 5 = **9** |

Test cases are sorted **in descending order of risk_coverage** (high risks first). Test cases with error values still go to the end.

### 7.2 Risk coverage percentage

**risk_coverage_percent** indicates how large the share of covered risks is compared with the theoretical maximum (All Combinations):

```
Percent = (sum of all risk_coverage / maximum for All Combinations) × 100
```

| Strategy | Typical value |
|-----------|---------------|
| All Combinations | 100% |
| Pairwise | 40–70% |
| Each Choice | 10–30% |
| Linear Expansion | 5–15% |

> **Note:** A low percentage does not mean poor quality — it only shows that fewer combinations are tested. Pairwise, for example, covers 95%+ of pairwise defects with only 30–50% risk coverage.

### 7.3 Risk summary

After generation, G.R.E.A.T. shows a **risk summary**:

| Metric | Meaning |
|----------|-----------|
| **total_risk** | Sum of all risk_coverage values |
| **max_possible_risk** | Theoretical maximum (All Combinations) |
| **risk_coverage_percent** | Share achieved in % |
| **testcase_count** | Number of generated test cases |

---

## 8. Export

### 8.1 CSV export

Exports test cases as a CSV file (semicolon-separated, UTF-8 with BOM for Excel compatibility).

**Columns:**
- `Test case` (name of the test case, see 6.12; in German: `Testfall`)
- One column per category
- `TC-ID`, `Generation ID`, `Strategy`
- `Status` (optional, with `?status=1`)
- `Error Value` (YES/NO; in German: `Fehlerwert`, JA/NEIN)

**URL parameters:**
| Parameter | Default | Description |
|-----------|---------|-------------|
| `encoding` | `utf-8-sig` | utf-8-sig, utf-8, cp1252, iso-8859-1, latin-1, utf-16le, utf-16be |
| `excel` | `true` | Adds `sep=;` as the first line |
| `bom` | auto | BOM on/off |
| `status` | `false` | Adds a rule status column |

If a value contains characters that do not exist in cp1252 or ISO-8859-1 (e.g. ✓ or Chinese characters), the export is rejected with 422 (`export_encoding_unsupported`) and names the character. Choose UTF-8 in that case.

> **Security:** Values that start with `=`, `+`, `-` or `@` are protected with an apostrophe in CSV exports so that Excel/LibreOffice does not execute them as formulas (formula injection protection).

### 8.2 JSON export

Exports test cases as structured JSON with a project, category and test case hierarchy.

**Structure:**
```json
{
  "generation_id": 1,
  "project_id": 1,
  "strategy": "all",
  "testcase_count": 27,
  "testcases": [
    {
      "name": "TC_1",
      "assignments": {"Browser": "Chrome", "OS": "Linux"},
      "has_error_value": false
    }
  ]
}
```

### 8.3 Excel export

Exports test cases as an `.xlsx` file (openpyxl). Same columns as CSV, but as a native Excel table with bold headers.

> **Security:** All text cells are marked as string type so that Excel does not interpret any values as formulas (formula injection protection). Numeric IDs (TC ID, generation ID) remain numbers.

### 8.4 Error value marking in exports

All export formats contain a column/field `Error Value` (German: `Fehlerwert`) or `has_error_value` that indicates with **YES/NO** (or `true/false`) whether the test case contains at least one error value.

In the test management formats, the marking is placed so that it survives the import; the origin (seed, gap filling) is shown there as well:

| Format | Error value | Origin |
|--------|-----------|----------|
| Xray (Jira) | `Labels` column: `error-value` | `Labels`: `seed` or `gap-fill` |
| TestRail | `Error Value` column: Yes/No | `Origin` column: generated, seed, supplemented |
| Azure DevOps | `Tags` column: `error-value` (first row of the test case) | `Tags`: `seed` or `gap-fill` |
| JSON (data-driven) | `has_error_value` | `origin` |

In the "JSON (data-driven)" format, `id`, `has_error_value` and `origin` keep their meaning; a category with one of these names appears as `id (2)` and so on.

### 8.5 Language and long values in exports

- Column headers follow the language of the user interface. Via the API, `?lang=de|en` selects the language; if it is not given, the `Accept-Language` header applies, otherwise German.
- G.R.E.A.T. stores very long values from boundary value analysis (string length over 500 characters) as placeholders, e.g. `<STR len=1001 charset=alnum>`. When the test cases are exported, the placeholder becomes a real string of the given length; the same placeholder always produces the same string. In the user interface and in the model file, the placeholder stays as it is.
- Two limits apply to long values that are written out: a value with more than 1 million characters stays a placeholder in the export as well. If all long values of an export have more than 50 million characters in total, the export stops with a message; in that case, use fewer or shorter long values. Every test case counts separately, even if the same value occurs several times.

### 8.6 Further export formats

Besides CSV, Excel and JSON, **"Export"** in the generations overview offers further formats, grouped by purpose:

| Group | Format | Content |
|---|---|---|
| Automation | **Gherkin (DE/EN)** | `.feature` file with scenario outline and examples table; steps with placeholders, result categories as "Then" steps |
| Automation | **pytest** | `.py` file with `@pytest.mark.parametrize`; result categories as `expected_...` with a check, negative tests with the marker `negative` (see below) |
| Automation | **Robot Framework** | `.robot` file as data-driven test (`Test Template`, one row per test case) |
| Automation | **JSON (data-driven)** | List of objects, one per test case, e.g. for `test.each` or JUnit 5 |
| Test management | **Xray (Jira)** | CSV according to the Xray test import, one test case per row |
| Test management | **TestRail** | CSV, one test case per row |
| Test management | **Azure DevOps** | CSV according to "Bulk import" of Azure Test Plans, one row per step; the ID column stays empty (new test cases) |
| Documentation | **Markdown** | Table for wikis and pull requests |

All formats use the test case names (6.12), mark error values (8.4) and protect spreadsheet formats against formula injection.

**pytest file:** Input categories become parameters, result categories become `expected_<category>`. The only place to fill in is the function `run_system_under_test(...)`: it calls the system under test with the inputs and returns the actual results as a dictionary `{result category: value}`. The test compares each result with the expected value; if a test case has no result entered, that comparison is skipped. As long as the function is not filled in, the tests are skipped. Test cases with an error value carry the marker `negative`: `pytest -m negative` runs only the negative tests, `pytest -m "not negative"` only the positive ones. Register the marker in `pytest.ini` (`markers = negative: test with an error value`), otherwise pytest prints a warning.

---

## 9. Data Classes

### 9.1 System data classes

G.R.E.A.T. provides predefined data classes (equivalence classes) for common test parameters:

| Data class | Content |
|-------------|-------|
| **Text – Grenzwerte & Sonderzeichen** (text boundaries and special characters) | Empty text, spaces, very long texts, special characters, umlauts and characters that often crash systems |
| **Zahlen – Grenzwerte & Sonderwerte** (numbers) | 0, -1, 1, extreme values such as -2147483648, floating-point and special values |
| **Datum – Grenzwerte** (dates) | Leap year, invalid dates, very old and very distant dates |
| **E-Mail – Gültige Beispiele** (valid e-mail addresses) | Valid addresses for positive tests, e.g. with a plus sign or subdomain |
| **E-Mail – Ungültige Beispiele** (invalid e-mail addresses) | Invalid addresses for negative tests, e.g. without domain or without @ |
| **Wahrheitswerte – Alle Varianten** (boolean values) | Common spellings of true/false including edge cases |
| **URLs – Grenzwerte** (URLs) | URL inputs for security and validation tests |
| **Passwörter – Schwache Beispiele** (weak passwords) | Common weak passwords and edge cases for password fields |

Apply the values to a category with **"Apply data class"** (9.3).

Only admins change or delete system data classes and the nodes of an imported system catalogue (e.g. BugMagnet); editors use them read-only. You import your own data classes and data nodes as a JSON file of up to 5 MB.

### 9.2 Your own data classes

Create your own data classes in the **Data Classes** view (`/dataclasses`). A data class is a named set of values that you can reuse in several projects.

### 9.3 Using data classes in projects

When you create a category, you can use an existing data class as a template (**"Apply data class..."** in the category's context menu). All values of the data class are automatically created as values of the category.

---

## 10. Settings

### 10.1 Appearance (themes)

![Theme selection](./screenshots/09-01-themes.png)

G.R.E.A.T. supports several themes. All of them share the same design (sidebar, cards, icon tiles) and are easy to read in all menus and dialogs (contrast according to WCAG AA, checked automatically):

| Theme | Description |
|-------|-------------|
| **Normal (graphite)** | Default: dark graphite background, light text, blue accent |
| **Light** | Light background, white cards, dark text, blue accent |
| **Dark** | Deep black background, blue accent |
| **Steampunk** | Brown/gold in a steampunk style |
| **Rainbow** | Light theme with pink/purple accents |
| **Heavy Metal** | Black/red |
| **System (OS)** | Follows the operating system setting: Light in light mode, Dark in dark mode |

Your choice is saved automatically in the browser (localStorage).

**System (OS):** Uses the `prefers-color-scheme` setting of the browser/operating system. If the system setting changes, G.R.E.A.T. adapts automatically.

### 10.2 Maximum number of test cases

By default, at most **1000 test cases** are created per generation. This prevents an unintended explosion of resources with large test spaces.

**Configuration:**
- Visible and changeable as the **"Maximum Number of Test Cases"** card in Settings
- Backend: environment variable `GREAT_MAX_TESTCASES`
- An explicit `limit` parameter in the generation request can only lower this value; a larger `limit` is capped at the maximum (with a warning)

### 10.3 Data backup

In Settings you find the **Data Backup** option. It creates a JSON export of all projects, categories, values, rules and test cases.

> **Administrators only:** backup, restore and resetting the database affect all projects. Editors and viewers see a hint in Settings instead; they pass on single projects with **"Export model"** (2.4).

**Backup options:**
- **Unencrypted:** Download without a password (fast, for local backups)
- **Encrypted:** Enter a password for AES-128 encryption (recommended for external storage); the password must have at least 8 characters

**Confirmation with your login password:** Restoring and resetting replace all data. G.R.E.A.T. only carries them out after you enter your own login password (field below the file selection or in the "Reset database" dialog). Via API: form field `current_password` for `POST /backup/restore`, JSON `{"current_password": "..."}` for `POST /backup/reset`; without or with a wrong password the server responds with 403.

**What is backed up:**
- All projects, categories, values (incl. risk weights, default markings, error values)
- All rules (dependencies, forbidden combinations, combine rules)
- All generations and test cases
- User-defined data classes
- Hierarchical data nodes
- Decision table constraints
- Project information and attachments (2.5)

**Data classes and data nodes** apply to all projects. The backup contains them exactly once, even if there is no project. On restore they are merged with the existing ones: a data node with the same name at the same position is reused and receives any missing values and child nodes. Likewise, a data class with the same name is reused and receives any missing values; existing values and the value type stay, system data classes stay unchanged. Older backups that still contain this data per project can still be read; there, too, each node and each data class is created only once.

**What is NOT backed up:**
- **Users and passwords:** For security reasons, no user data or passwords are backed up. After restoring, you must log in with existing accounts.
- **System data classes:** Predefined system data classes (boundary values for text, numbers, dates etc.) are not backed up. They are recreated automatically on the next start.
- **System data nodes:** Predefined system data nodes are not backed up.

> **Tip:** Always create a backup before resetting the database (see 2.3).
> **Note:** Encrypted backups can only be restored with the correct password. If you lose the password, the data cannot be recovered.

### 10.4 Updates

Under **Settings → Updates** (admins only) you decide whether and how G.R.E.A.T. looks for new versions:

| Setting | Effect |
|---------|--------|
| **Off** | No update checks. |
| **Check and notify only** (default) | New versions are shown (sidebar: dot next to "Settings"); installation only starts when you trigger it. |
| **Install automatically** | New versions are downloaded at startup with an automatic backup and installed at the next start. |
| **Check for updates at startup** | Check in the background at every start. |
| **Offer pre-release versions** | Pre-releases are offered as well. |

**Installing an update**

1. Choose **"Install version …"**.
2. G.R.E.A.T. asks whether to create a **backup** first (recommended). It is stored in the `backups/` folder of the program directory: a data backup (as in 10.3) and, with SQLite, a copy of the database file. Both are **unencrypted**; on Linux/macOS only the owner can read them, on Windows the permissions of the program folder apply. Keep the `backups/` folder protected accordingly and delete old backups you no longer need.
3. The update is downloaded and its **signature** verified. Only packages signed with the project's key are installed.
4. **"Restart now"**: G.R.E.A.T. stops, `Start.bat` or `Start.sh` installs the update, updates the packages and restarts. The page then reloads by itself.

**Your data is kept:** databases (`*.db`), session keys (`jwt_secrets.json`), the key for stored API keys (`great_secret.key`), `.env` and the folders `backups/` and `updates/` are never overwritten. The previous program files are kept in `updates/previous/`; if installing fails, the old version is restored automatically.

**Git clone:** If G.R.E.A.T. was installed with `git clone`, the updater only shows new versions. Update with `git pull` and restart G.R.E.A.T.

> **For release managers:** A release can only be installed if it contains the files `great-<version>.zip` and `great-<version>.zip.sig`. Run `python tools/make_release.py keygen` once (the private key is then stored in `~/.great/` and must not be committed), then for each release `python tools/make_release.py build <version>` and attach both files with `gh release upload`.

### 10.5 AI integration

An admin sets up the AI integration (providers, approvals, cost limit, agent chain and prompts) under **Settings**. It is described together with the requirements analysis in **chapter 11** (11.2 and 11.3).

---

## 11. AI Requirements Analysis

With a connected AI model, G.R.E.A.T. derives suggestions for **categories, values and sub-classes**, **constraints** and a **decision table** from requirements (user stories, specifications, Gherkin scenarios, tables). The AI only suggests: you review each suggestion individually, and only what you accept reaches the project. Every suggestion names the text passage it is based on; this source is kept in the project as well.

### 11.1 Overview and workflow

| Step | Who | Where |
|---|---|---|
| 1. Connect and approve an AI model | Admin | Settings → AI integration (11.2) |
| 2. Adjust agent chain and prompts (optional) | Admin | Settings → Agent chain (11.3) |
| 3. Create an analysis, import, combine or split requirements | Editor | Requirements analysis (11.4) |
| 4. Start the AI analysis and review categories, values, sub-classes | Editor | Sparkle icon on the requirement, run page (11.5) |
| 5. Derive rules: review constraints and decision table | Editor | Run page → Derive rules (11.6) |
| 6. Transfer to a project | Editor with write access to the project | Run page → Transfer … (11.7) |
| 7. Trace the source | everyone with project access | Project → Source (11.8) |

Viewers see analyses, runs and suggestions but cannot change anything. Users do not store their own API keys; the admin decides which providers they may use.

### 11.2 Setting up the AI integration (admin)

Under **Settings → AI integration** an **admin** connects one or more AI models. Other roles do not see this area.

**Providers:** OpenAI, Azure OpenAI, Anthropic (Claude), Google Gemini, Mistral and **Local / OpenAI-compatible** (e.g. Ollama, LM Studio, vLLM in your own network). For each provider enter a display name, the model (for Azure the deployment name), a URL if needed and the API key. For Azure and local servers the URL is required; for local servers the key is optional. **Target URL:** Reach local models on the same computer via `localhost` (e.g. `http://localhost:11434/v1`). G.R.E.A.T. rejects addresses in the internal network (e.g. `192.168.x.x`, `10.x.x.x`, link-local) as well as `localhost` for cloud providers until an admin allows them with the environment variable `GREAT_AI_ALLOW_PRIVATE_URLS=1` (e.g. for Ollama on a server in the LAN). If you change the URL or the provider, enter the API key again; the stored key is not sent to a new target without asking.

**Temperature:** Controls how much the AI answers vary. The default is **0.2**: low, so that repeated runs turn out as similar as possible. Allowed are 0 to 2, for Anthropic 0 to 1. An **empty field** sends no temperature, so the provider's default applies. This is needed when a model does not accept a temperature (some reasoning models report an error otherwise; "Test connection" shows this). The temperature applies to all calls of this provider and is part of the chain fingerprint (see "Repeatability" in 11.5).

**API keys:** The key is stored encrypted and never shown again, only a hint with its last four characters (e.g. `Key …WXYZ`). When editing, an empty key field keeps the key; "Remove stored key" deletes it. The encryption key is in the file `great_secret.key` next to the database (or in the environment variable `GREAT_SECRET_KEY`). If this file is lost, the API keys have to be entered again. Backups do not contain the AI integration; "Reset database" removes it.

**Data protection approval:** A provider is only used for analyses once you tick **"Approve for analyses"**. For cloud providers the dialog points out that requirement texts leave the installation. "Test connection" also works without approval; it only sends a short test text.

**Who may use what:** "All users" makes the provider available to all editors and viewers. Without this tick you select the users individually. Admins may use every approved provider. Users do not store their own keys.

**Test connection:** Sends a short request and shows the result with token usage or an understandable error (e.g. "check the API key", "model or URL not found", "provider not reachable").

**Cost limit:** Maximum number of tokens per analysis and per month (all users together); `0` means no limit. Below it the usage of the current month is shown.

**Call log:** Every AI call with time, user, provider, model, purpose, tokens and result. Contents (requirement texts, answers) are not logged.

### 11.3 Agent chain and prompts

**Agent chain:** The analysis is a dialogue between several AI roles. Default: **Analyst** (creates the draft) → **Critic** (reviews it) → **Merger** (delivers the cleaned-up result as JSON). Under **Settings → Agent chain** admins can add steps (e.g. a second critic acting as domain expert), move and remove them, and set a label, an own provider and the maximum answer length per step. Rules: the chain starts with an analyst, contains at least one critic and ends with a merger; at most 10 steps.

There are **four chains**, switchable at the top of the card: **Categories and values** (first step of the analysis), **Rules and decision table** (second step, "Derive rules"), **Review** (AI review in the Reviews area, 12.3) and **Split** (story splitting: splits a large user story into smaller ones using known patterns, with an INVEST rating before and after). Each has its own steps, providers and prompts and is saved or reset separately.

**Prompts:** Each step has a German and an English prompt; the prompt in the language of the analysis is used. "Insert default prompt" restores the supplied text, "Restore default" resets the whole chain. Placeholders are replaced when the chain runs:

| Placeholder | Content |
|---|---|
| `{anforderung}` | the requirement text to analyse (must appear in at least one prompt) |
| `{datenklassen}` | catalogue of data classes (path: values) as a source of error and boundary values, shortened |
| `{entwurf}` | latest draft (result of the last analyst or merger) |
| `{kritik}` | critique since the latest draft |
| `{verlauf}` | dialogue of all previous steps |
| `{sprache}` | language of the answer (Deutsch or English) |
| `{kategorien}` | reviewed categories and values with sub-classes (rules chain only; must appear there in at least one prompt) |
| `{kriterien}` | review criteria with key and explanation: ISO 29148, for user stories additionally INVEST (review chain only; must appear there) |
| `{badwords}` | bad words found in the requirement and the active bad word list (review chain only) |
| `{checkliste}` | active checklist items (review chain only) |
| `{muster}` | patterns for splitting user stories with key and explanation; patterns given by the user come first ("Split" chain only; must appear there) |
| `{invest}` | INVEST criteria with key and explanation ("Split" chain only) |

Unknown placeholders are reported when saving. Other curly braces, such as a JSON example in the prompt, stay unchanged.

**Trial run:** Runs the chain as shown (even unsaved) with a short sample text and an approved provider and shows the answer of each step, the token usage and the result. For cloud providers G.R.E.A.T. asks first. The token limit per analysis applies to the whole chain. For the rules chain you also enter the categories and values, one per line such as "- Destination: domestic | EU".

### 11.4 Collecting requirements

Under **Requirements analysis** in the sidebar you collect the requirements from which the AI will later derive test suggestions. Admins and editors create and edit analyses, viewers can read them. Only the creator or an admin may change the title, description and language of an analysis or delete it.

**New analysis:** Set the title and the language of the analysis (German or English). The language later determines the language of the AI's answers.

**To try it out:** The three example analyses (1.5) show a user story with acceptance criteria, a Given/When/Then feature file and a prose text with an ATDD table. Open one of them, select the requirement and start the analysis.

**Adding requirements:**
- **Paste text:** as one requirement, one requirement per paragraph or by Markdown headings (`#`, `##`).
- **Import file** (at most 10 MB) with the split **Automatic**, **As one requirement** or **Per paragraph**:

| Format | Automatic |
|---|---|
| `.txt` | whole text |
| `.md` | by headings, sub-chapters as sub-items |
| `.feature` | Feature → Rule → Scenarios (Gherkin, English and German) |
| `.docx` | by headings (styles "Heading 1, 2, …"); table rows as "cell \| cell" |
| `.pdf` | whole text with page reference; only PDFs containing text, no scanned documents |
| `.csv`, `.xlsx` | one requirement per row; columns such as *ID/Key*, *Title/Summary*, *Description* and *Epic/Parent* are recognised, other columns are appended as "Column: value"; rows with the same epic are grouped |

Every requirement keeps its **origin** (file name and location, e.g. "Zeile 5", "Seite 2" or "Scenario: …").

**Combine:** Tick several requirements on the same level, enter a title, **Combine**. A story is created with the selected requirements as sub-items.

**Split:** Scissors icon on a requirement without sub-items. Put a separate line with `---` at every split point or choose **Split by paragraphs**. The parts become sub-items; the text itself stays unchanged (change it beforehand via **Edit**).

**Split with AI:** the tree icon on a requirement with text creates a split in story splitting (12.7): the AI suggests smaller user stories. Unlike the scissors, this does not change the analysis; accepted parts can be adopted back later.

**Ungroup** moves the sub-items up one level; a group without own text disappears. Use the arrows to change the order and **Edit** to change title, key and text.

### 11.5 Analysing categories and values

**AI analysis of a requirement:** Sparkle icon on a requirement with text (for a group, its sub-items are sent along). If parts that belong together are in separate requirements, such as the story, acceptance criteria and a tariff table, tick them and choose **AI analysis of selection**: all selected requirements then go into **one** run with their headings. Only then does the AI see e.g. the weight ranges from the tariff table and can suggest boundary values for them. Choose a provider; for a cloud provider you first confirm that the text may be sent to it. If no provider is enabled for you, a note says so. The analysis runs in the background through the agent chain (11.3); only one run at a time per analysis. The run page shows a **progress bar** per step of the chain with elapsed time and tokens used and refreshes itself; you can leave the page, the run continues. The duration depends almost only on the amount of text the AI generates; the default prompts therefore ask for brief answers and compact JSON. If a run stops with **"cut off at the token limit"**, the answer was longer than allowed: start the run again or raise the maximum answer length of the step in the agent chain.

**Run page in steps:** A step bar at the top guides you through the run: **1 Review**, **2 Tree**, **3 Rules**, **4 Transfer**; next to it on the right the **AI dialogue**. A check mark shows that a step is done (e.g. no open suggestions left). Switch steps with the buttons at the bottom or the arrow keys in the bar; each step has its own address and can be bookmarked. Long columns scroll inside themselves, so the page stays short. The AI's open questions can be expanded above the result.

In the **Review** step the result is shown in two columns:
- **Left** the analysed text. The passages the suggestions refer to are highlighted. Clicking a suggestion emphasises its source.
- **Right** the suggested **categories** with their **equivalence classes** (valid, invalid) and **boundary values** (inside, outside). If the requirement distinguishes further within a value, the AI suggests **sub-classes** (refinement, e.g. "up to 20 kg" → "up to 5 kg"); they are indented below their value. **Accept**, **reject**, **edit** or reopen each suggestion individually, or all at once with **Accept all**, **Reject all** and **Reset** above the list. Accepting a category or value also accepts the still open values and sub-classes below it (already rejected ones stay rejected) and everything above it; rejecting a category or value rejects everything below it. Categories can be collapsed with the arrow; they then only show how many values are accepted and open. Categories with the same name are already merged and duplicate values removed.

**Making the review traceable:**
- **Who reviewed it?** Hover over the buttons of an accepted or rejected suggestion to see who reviewed it and when. Suggestions reset to "open" lose this record.
- **Reason for rejecting (optional):** Rejected suggestions get a **Reason** button. Pick **wrong**, **duplicate**, **not relevant** or **source missing** and add a note if needed. The reason can be changed or removed at any time; if the suggestion is accepted later, the reason is dropped.
- **Accept all with a check:** If some suggestions have no evidence in the requirement text, G.R.E.A.T. asks first. **Accept quoted only** leaves the unquoted ones open so you can review them one by one; **Accept all anyway** accepts all of them.
- **Acceptance rate:** Below the heading of the suggestions you see the percentage of reviewed suggestions that were accepted and how often each reason for rejecting occurred. A low rate or frequent reasons like "wrong" show where the prompts of the agent chain should be sharpened.

**Equivalence classes and boundary values kept apart:** Each category shows two groups one below the other, because they serve different purposes and must not be mixed:
- **Equivalence classes** (valid and invalid classes, e.g. "over 0 up to 2 kg", "empty", "not a number") form the **business combinations** ("country X with weight Y gives postage Z"). Only they go into the rules run and into the project for the combinations.
- **Boundary values** (e.g. 0 kg, 0.01 kg, 2 kg, 2.01 kg) check whether the **value ranges** in the test object are set correctly, each **inside** or **outside** the range. The AI only suggests them if the requirement names ranges (numbers, amounts, times, dates, text lengths, quantities). Edge values such as -1, 0 or values that are too high belong here.

If a value is in the wrong group, change its **type** when **editing** (valid/invalid class, boundary inside/outside). Sub-classes always belong to the group of their value.

**Passage not found verbatim** (marked yellow) means: the quote the AI gives as justification does not appear in the requirement like that. The search ignores Markdown characters (`**`, `|`, `#`), quotation marks, a leading reference such as "AC2:" and ellipses ("…"); if the quote is not in the text but the value itself is, the value is highlighted. Review such suggestions particularly critically; often the AI has paraphrased or added something that is not required. **Open questions** list what the AI could not find clearly in the text. Open the full **AI dialogue** at the top right of the step bar: one expandable section per agent with tokens and duration. Answers in Markdown are formatted (headings, bold, lists, tables), JSON is indented; **Raw text** shows the unchanged answer.

In the **Tree** step the **classification tree preview** shows what the tree would look like: accepted suggestions with a solid border, open ones dashed, invalid classes red. **Clicking a node** switches it on (accept) or off (reject); switched-off nodes are grey and struck through and are not transferred. "Accepted only" hides open and switched-off ones. If there are boundary values, a second preview **Value ranges (boundary values)** shows the later boundary project.

Every run stores the text as it was analysed. If the requirement is changed or deleted later, the run stays traceable. **AI runs** on the analysis page lists all runs with their status; editors can delete finished runs. If a run stops (e.g. token limit or provider error), the run page names the step and the reason. Runs that were still working when the server restarted count as interrupted.

**Repeatability:** The header of the run page shows which agent chain produced the run, e.g. "Chain: default (3f9a…)" or "Chain: customized (…)". The fingerprint covers steps, providers, token limits, prompts in the language of the run and the temperature of each step; the same fingerprint means the same chain. If the chain was changed since the run, it says **"changed since"**: a new run may then turn out differently. In addition, every step stores a fingerprint of its prompt. Even with the same chain, AI answers can differ slightly from run to run. Runs from older versions have no fingerprint.

### 11.6 Deriving rules and a decision table

**Derive rules (second step):** Once categories and values are reviewed, **Derive rules** on the run page starts the rules chain. It receives the text and **only the accepted** categories, equivalence classes and sub-classes (no boundary values); at least one category with an accepted value is required. The rules run suggests:
- **Constraints:** prohibitions ("NOT (Weight = over 20 kg AND Destination = EU)") and if-then dependencies ("IF Shipping = Express THEN Destination = domestic").
- **Decision table:** **causes** as yes/no conditions (e.g. "parcel up to 20 kg", "domestic destination") and **effects** as results (e.g. "price 6.99 EUR"), each with names of their own – they need not match the categories, because the decision table becomes a project of its own. The role can be switched. In addition the **rule rows** (yes, no or "–" = don't care per condition, X per effect that occurs) and the **decision table constraints**: **E** (at most one condition is true), **O** (exactly one), **I** (at least one), **R** (the first requires the second) and **M** (the first effect masks the second).

In the **Rules** step you start the rules run and see the earlier rules runs of this run; **Review** opens one of them. Again each suggestion is shown with its source in the text; constraints and the decision table each have their own **Accept all**, **Reject all** and **Reset** buttons. Accepting a rule row or a decision table constraint accepts the causes and effects it uses; rejecting a cause or effect rejects the rule rows and constraints that use it. If the AI refers to a category or value that is not among the reviewed ones, a red note appears on the suggestion. The rules run keeps its basis (expandable below the text); if you change the review of the values afterwards, simply start a new rules run. In the run list rules runs are marked **Rules**.

**Continue to transfer:** When a rules run has finished, the card **Rules reviewed?** appears below the result. **Continue to transfer** opens the **Transfer** step of the related values run with this rules run already selected; **To the categories and values** returns to the review. A rules run has two targets: the constraints go with the equivalence classes into the project for the business combinations, the decision table into a project of its own (11.7).

### 11.7 Transferring to a project

**Transfer to project:** A requirement thus leads to up to three kinds of projects. The **Transfer** step of a values run has three sections for this, each with its own target (**existing** or **new project**):
- **Transfer equivalence classes to a project** – the project for the business combinations.
- **Transfer boundary values to a project** – **one project of its own per value range (category)**, e.g. weight, size and delivery time separately (suggested name: "… – boundary values Weight"). Every category with accepted boundary values has its own field for this. Values outside the range become disallowed values; rules do not go along here.
- **Transfer the decision table to a project** – appears as soon as a rules run has finished; a project of its own (suggested name: "… – decision table"). Every accepted cause becomes a cause category with the values "ja" and "nein", every effect an effect category; the table uses actions (X). The rule rows are appended, duplicates skipped; the constraints E, O, I, R and M are created unless they already exist.

**Project group:** At the top of the step, **"Put the projects into a project group"** is ticked and prefilled with the title of the requirement. All projects you transfer from this run then end up together in this group of the project list (2.7); if it does not exist yet, it is created.

For the equivalence classes, optionally the accepted **constraints** of a rules run of this run go along. Before anything is saved, the **preview** shows what will be created, what already exists and what is skipped. The rules:
- Categories and values with the same name (ignoring case) are reused, not duplicated. Sub-classes become refinements of their value.
- Invalid classes become disallowed values. Categories without values of the respective group are not created; the source of boundary values notes "boundary value".
- Constraints with the same content as an existing constraint are skipped. If different constraints have the same name, the name gets a number, e.g. "No tariff (2)". Constraints that refer to categories or values that do not exist in the project (e.g. added by the AI) are skipped and named in the preview.
- Rules runs from earlier versions, whose causes and effects are categories, still append their decision table to the equivalence class project. For the new form, start a new rules run; if you customised the rules chain in the settings, reset it with **Restore default** first.
- Transferring again creates no duplicates. Below the section you see the projects the run has already been transferred to.

You need write access to the target project; archived projects are excluded. A new project is shared with you.

### 11.8 Source and traceability

**Source in the project (traceability):** Transferred categories, values and constraints carry a **source icon** in the project. A click shows requirement, analysis and the text passage and leads back to the analysis run. The **Source** view (next to Test model and Project information, once something has been transferred) lists all elements with requirement and text passage, searchable. Elements deleted in the project stay visible, struck through; if the analysis is deleted, requirement and quote are kept.

Traceability works in both directions: from the project element to the text passage (icon, **Source** view) and from the analysis run to the projects (list under **Transfer to project** on the run page). The requirement itself keeps its origin from the import (file and location, 11.4).

### 11.9 Data protection, costs and limits

- **Data protection:** With a cloud provider the requirement text and, when deriving rules, the reviewed categories and values leave the installation; G.R.E.A.T. asks before every run. A local model (e.g. Ollama in your own network) keeps all data in house. A provider is only used once the admin has approved it.
- **Log:** Every AI call is logged with user, provider, model and tokens, without content. API keys are stored encrypted in the database.
- **Costs:** Every run shows its token usage. The cost limit caps tokens per analysis and per month.
- **Backup:** AI integration, analyses and the source of project elements are not part of the backup and the model file; **Reset database** deletes them. Transferred categories, values, constraints and the decision table are normal project content and are backed up.
- **Limits:** A run analyses at most 100,000 characters; only one run per analysis works at a time. Scanned PDFs without text are not read (no OCR). There is no direct connection to Jira or other ALM tools; use their Excel/CSV export.

### 11.10 Tips for good results

- **Cut small:** Short, clearly delimited requirements give more precise suggestions than long documents. Split large stories before the analysis (11.4).
- **State the limits:** If boundaries and exceptions are explicit in the text ("up to 20 kg", "from 18 years"), the AI also finds the matching boundary and error values.
- **Review critically:** Suggestions with **source not found in the text** and the **open questions** show where the AI added something or the text is unclear. Clarify this with the business side instead of simply accepting it.
- **Keep the order:** Review categories and values carefully first, then derive rules; the rules chain only knows what you accepted.
- **Adjust the chain:** A second critic as domain expert (11.3) often improves the results. Test new prompts with the **trial run** first.
- **Test design stays your job:** The suggestions do not replace test analysis. Add missing classes and rules in the project (chapters 3 to 5) and choose a suitable generation strategy (chapter 6).

---

## 12. Reviews (Static Testing)

### 12.1 Overview

A **review** checks a requirement before test cases are derived from it (static testing). Defects found here are the cheapest to fix. The **"Reviews (static testing)"** area in the sidebar is independent of projects and of the AI requirements analysis.

It has five tabs:

| Tab | Purpose |
|-----|---------|
| **Reviews** | Collect and import requirements, see bad words per requirement (12.2), AI review (12.3) |
| **Story splitting** | Split large user stories into smaller ones with AI help (12.7) |
| **Quick check** | Paste a text, ambiguous words are marked (without AI) |
| **Bad word list** | Words and phrases that are often misunderstood, with a hint |
| **Checklist** | Typical weaknesses in requirements as a review guide |

Both lists exist in German and English. They apply to the whole installation. Every logged-in user may read them and use the quick check; admins and editors may change them. The AI review (12.3) uses both lists.

### 12.2 Creating reviews and importing requirements

In the **"Reviews"** tab, admins and editors create a collection of requirements to be checked together with **"New review"**. A title and a language are enough; the language decides which bad word list applies.

On the review's page you add requirements as in the requirements analysis (11.4): **paste text** (as a whole, per paragraph or split by headings) or **import a file** (text, Markdown, Gherkin, Word, PDF, CSV, Excel). Headings without own text do not become requirements but part of the title, e.g. "Chapter 2 › Login".

For each requirement G.R.E.A.T. shows:
- the text with **marked bad words** (hint on hover), without AI;
- the **type**: **requirement** or **user story**. G.R.E.A.T. detects user stories by the pattern "As a … I want …" ("Als … möchte ich …"); the note "detected" shows this. If the detection is wrong, switch the type; it then counts as "set manually". When editing, "detect automatically" restores the detection. The AI review (12.3) rates all requirements against ISO 29148, user stories additionally against INVEST.

The pencil changes ID, title, text and type; the bin removes a requirement. The tree icon on a user story creates a split in story splitting (12.7). Only the creator or an admin may change the title, description and language of a review or delete it. Like analyses, reviews are not part of the backup.

### 12.3 AI review

The **AI review** checks each requirement with its own agent chain **"Review"**: reviewer → critic → merger (customisable under Settings → Agent chain, see 11.3). It is based on
- the characteristics of good requirements according to **ISO/IEC/IEEE 29148** (necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming) for every requirement,
- additionally **INVEST** (independent, negotiable, valuable, estimable, small, testable) for user stories (type see 12.2),
- the **bad word list** (with the occurrences already found) and the **checklist** in the language of the review.

**Starting:** "Start AI review" checks all requirements, the spark button on a requirement only that one. Choose the provider; for cloud providers you first confirm that the texts leave the installation. Each requirement gets its own run; the runs are processed one after another (at most 200 per start). While the review is running, each requirement shows its state: "waiting", "running", "done" or "aborted".

**Result** ("Show result"):
- **Rating:** per criterion 1 (not met) to 5 (fully met), plus a short overall impression. The list of requirements shows the average.
- **Findings**, sorted by severity (**critical**, **high**, **medium**, **low**): criterion, problem, suggestion for improvement and the quoted passage, which is marked in the checked text. Clicking a finding jumps to the passage. If G.R.E.A.T. cannot find the quote in the text, it says "not found in the text" – a hint at an invented statement.
- **Suggestions for the lists:** new entries for the bad word list or checklist suggested by the AI. Admins and editors adopt a suggestion with the tick, adjust it first with the pencil (e.g. `*` for any ending) or dismiss it. Adopted entries appear in the list with the origin "AI suggestion" and take effect immediately, also in the quick check. If a term is already on the list, this is noted.
- **Agent dialogue:** all answers of the steps, for traceability.

**Review the findings** like the suggestions of the requirements analysis (11.5): accept, reject (optionally with reason and note) or reopen; who reviewed when is saved. "Accept all" asks first if findings without a source in the text are included. **Accepted findings go into the report; the requirement text stays unchanged.**

**Report:** On the review's page every user downloads the report as **Markdown** or **CSV** (texts in the language of the review). For each requirement, the latest completed AI review run counts.
- **Markdown:** overview of all requirements (type, average rating, number of accepted findings, bad words), then per requirement its text, bad words found, overall impression, rating per criterion and the accepted findings with severity, quote, suggestion and review record. Requirements without an AI review are noted.
- **CSV** (semicolon, UTF-8): one row per accepted finding with ID, requirement, type, average rating, criterion, severity, problem, suggestion, quote, reviewed by and at – for further processing, e.g. as tasks in the ticket system.

Open and rejected findings are not in the report; the number of findings still open is stated so it is visible that the review is not finished yet.

### 12.4 Quick check without AI

1. Open the **"Quick check"** tab and paste the text of a requirement.
2. Choose the language and click **"Check text"**.
3. Words found are marked in the text. Hover over them to see the hint. Below, each entry shows how often it occurs and what would be better.

The check runs entirely in G.R.E.A.T.; the text does not leave the installation and is not stored. A hit is a hint, not an error: "fast" in "breakfast" is not matched, and "fast loading" deserves a number.

### 12.5 Bad word list

The list contains words and phrases such as "usual", "similar", "like before", "relatively", "modern", "user-friendly", "if necessary" or "etc.", each with a hint on how to do better.

- A **\*** at the end matches any word ending: "usual\*" finds "usually". Without \* only the whole word counts, so "good" does not match "goodwill".
- Upper and lower case do not matter; phrases of several words are possible.
- Switching off **Active** removes an entry from the check without deleting it.
- **Origin** shows whether an entry is built in, your own or (later) suggested by an AI agent.
- **"Add built-in entries"** adds built-in entries that are missing from the list again. Your own entries are kept.

### 12.6 Checklist of typical weaknesses

The checklist names typical weaknesses, for example missing error and exception cases, unclear limits and units, an incomplete case distinction, missing roles and permissions, untestable wording or open points such as "TBD". Each item has a hint on what to look for.

Use the checklist as a guide for team reviews. Add items that keep coming up in your projects; it is maintained like the bad word list.

### 12.7 Story splitting

A user story that does not fit into one iteration can be split into smaller stories with AI help. Each part should have its own value (a complete slice, not a technical layer), and together the parts cover the original story.

**Create a split** (admin, editor):
- in the **Story splitting** tab with **"New split"** and pasted text, or
- in a review with the tree icon on a user story, or
- in the requirements analysis with the tree icon on a requirement.

The split remembers its source and links back to it. Optionally give one or more **patterns**; without a selection the AI chooses itself.

**Patterns** (following known patterns for splitting user stories, e.g. by Richard Lawrence):

| Pattern | Split |
|---|---|
| Workflow steps | one story per step of a flow; first a thin slice from start to end |
| Operations | one story per activity, e.g. create, view, change, delete |
| Business rule variations | first the simple rule, further rules and exceptions in their own stories |
| Data variations | first one kind of data, format or part of the data |
| Interfaces and input channels | first one channel, user interface or device |
| Simple core first | the simplest useful variant first, extensions afterwards |
| Major effort first | the most complex or risky part first |
| Non-functional aspects later | function first, then performance, security, usability |
| Spike | only when knowledge is missing: time-boxed investigation, then split again |

**Split:** "Split" starts the "Split" agent chain (11.3) with an approved provider; for cloud providers G.R.E.A.T. asks first. The run works in the background. The result shows:
- **Rating of the original story:** recommendation whether to split, with reason, and INVEST per criterion 1–5.
- **Parts** as a tree with at most two levels (stories and small stories): ID, pattern, text with acceptance criteria, reason for the pattern, INVEST per part (S 4 = Small 4 of 5) and dependencies ("Depends on: S1").
- the **agent dialogue**.

**Review and edit** (admin, editor): accept, reject (optionally with reason) or reopen parts, one by one or with "Accept all". Editing changes title, text and pattern. The arrows change the order, the indent icons make a story a small story of the previous one or the other way round; a story with small stories stays on top. Add your own stories and small stories with "+"; they count as accepted. If you change the original story or the patterns, start a new run afterwards; earlier runs remain selectable. Only the creator of a split or an admin may change its original story, title and patterns or delete it.

**Use the result:** below the tree is the "Use the result" card.
- **Export** (all users): Markdown, CSV (Jira) or JSON, either accepted parts only or all parts. The CSV file (comma, UTF-8) fits the Jira import: the original story becomes an epic (`Issue Id` E), stories and small stories become stories with a `Parent Id`; the pattern is in `Labels`. Map the columns during the Jira import.
- **Adopt** (admin, editor): adopt accepted parts into an existing or new review or analysis. In a review they become user stories with their ID (e.g. S2a) and can be checked there with the AI review (12.3). In an analysis a tree is created below a group with the title of the split. If a story is not accepted but its small story is, the small story moves up one level.

---

## 13. Users & Roles

### 13.1 Roles

| Role | Permissions |
|-------|---------------|
| **Admin** | Everything: manage users, create/delete projects, reset the database |
| **Editor** | Edit projects, create categories/values/rules, generate, export |
| **Viewer** | Read only: view projects, export test cases |

### 13.2 Project sharing

![Sharing](./screenshots/11-02-freigaben.png)

Everyone only sees the projects shared with them. **Administrators see all projects.**

- Whoever creates a project or imports it as a model file automatically gets the access **"Edit"**.
- **"Sharing"** in the header of the project view shows who has access. Administrators and editors with "Edit" access can add people, change their role or remove access there. Only the creator of the project (the oldest "Edit" access) and administrators may remove another person's "Edit" access or downgrade it to "Read"; everyone may remove their own access.
- **"Edit"** allows changes if the person is an editor; **"Read"** only viewing and exporting. A viewer cannot change anything even with "Edit". Viewers see the notice "Read-only access" on the project page; fields and buttons for changes (e.g. New category, Rename, Import model, Regenerate) are hidden or disabled, and the "API Docs" menu item is not shown. If a change fails because of a missing share, the notice states the reason.
- The **example projects** are shared with all users, including users created later.
- Technical users (API tokens) also need access to the projects their pipeline uses.

> **Switch-over:** on the first start with this version, all existing projects are shared once with all existing users (editors with "Edit", everyone else with "Read") so that nobody loses access. Afterwards you control sharing deliberately.

### 13.3 Managing users

In Settings (**User Management**), admins can create new users, assign roles, and edit or deactivate existing users.

### 13.4 Who changed it last?

If a category, a value or a test case was changed (e.g. renamed, risk or error value changed, value adjusted in a test case), G.R.E.A.T. shows a small **clock icon** next to it. Hovering over it (or using a screen reader) tells you **who** changed it last and **when**. Elements not changed since they were created have no icon. The list of generations also shows who created each generation (6.14). If a user is deleted, their changes are kept; the icon then only shows the time.

---

## 14. Keyboard Navigation & Shortcuts

| Key combination | Action |
|------------------|--------|
| **F1** | Open help |
| **Ctrl+K** | Search in the sidebar (filter projects by name) |
| **Alt+N** | Category tree: jump to the field for a new category |
| **F2** / **Double-click** | Rename the selected category or value |
| **Del** | Delete the selected category or value (with confirmation) |
| **D** | Category tree: set or remove the default value (chapter 3.6) |
| **Ctrl+Z** | Undo (chapter 2.8) |
| **Ctrl+Y** | Redo (also **Ctrl+Shift+Z**) |
| **Arrow keys** | Category tree: move between categories; export menu: switch between formats |
| **Enter** | Confirm / expand category |
| **Escape** | Close / cancel |
| **Right-click** | Open the context menu |
| **Menu key** or **Shift+F10** | Open the context menu of the focused category or value; in the menu the **arrow keys** select an entry, **Enter** runs it, **Escape** closes |
| **⋯ (Actions)** | Button next to every category; opens the same menu as a right-click |
| **Alt+arrow keys** (category tree, up/down) | Move the focused category or value (alternative to drag & drop) |
| **Drag** | Sort categories and values (chapter 3.8) |
| **Tab** | Move between elements |
| **Enter** or **Space** (coverage matrix) | Open the focused cell or tile, like a click |
| **Up/Down arrow** (height handle of the rule graphic) | Make the view smaller or larger |

Single keys such as **D** and **Del** have no effect while an input field has the focus; there **Ctrl+Z** and **Ctrl+Y** apply to the text in the field.

---

## 15. Glossary

| Term | Definition |
|---------|-----------|
| **Bad word** | Word or phrase that is often misunderstood, e.g. "usual" or "like before" (12.5) |
| **Equivalence class** | Set of input values that the system treats the same way (ISTQB) |
| **All Combinations** | Complete Cartesian product of all values |
| **Constraint (decision table)** | Condition between causes or effects of the decision table (E, O, I, R, M; chapter 4.5) |
| **Constraint (logical)** | Prohibition or if-then condition across any number of categories (chapter 5.7) |
| **Boundary value analysis (BVA)** | Test technique that examines the boundaries of value ranges |
| **Default value** | Standard value for linear expansion; exactly one per category |
| **Error value** | Value with `allowed=False`; represents invalid input |
| **Category** | Test parameter; contains a set of possible values |
| **Combinatorial testing** | Test technique that systematically examines combinations of input parameters |
| **Linear expansion** | Generation strategy (base choice): base test case from the defaults, one test case per further value with exactly one deviation |
| **MC/DC** | Modified Condition/Decision Coverage; test criterion for safety-critical software |
| **Orthogonal array** | Mathematical structure for evenly distributed test sets with pair coverage; not implemented as a separate strategy in G.R.E.A.T. (6.3) |
| **Negative test** | Test case with one error value; checks that the system rejects invalid input (6.9) |
| **Oracle rule** | Rule "IF inputs … THEN result = value" that fills the expected result of every test case automatically (5.8) |
| **Pairwise testing** | Testing all possible pairs of values (T=2) |
| **Rule** | Relation between exactly two categories: prohibition, dependency or combine (chapter 5) |
| **Review (static testing)** | Checking a requirement without execution before test cases are derived from it (chapter 12) |
| **Risk weight** | Value 1–10 per value; higher = riskier |
| **Risk-based testing** | Test strategy that focuses on high-risk areas |
| **Test case** | A concrete combination of values of all categories |
| **T-Wise** | Generalization of pairwise to t-wise combinations |
| **Value** | Possible input for a category |

| **Agent chain** | Sequence of AI roles (analyst, critic, merger) that analyse a requirement in a dialogue (11.3) |
| **Rules run** | AI run that derives constraints and a decision table from the accepted values of a values run (11.6) |
| **Source (traceability)** | Link of a project element to the requirement and text passage it was transferred from (11.8) |
| **Source passage** | Passage of the requirement that an AI suggestion is based on (11.5) |
| **Values run** | AI run that suggests categories, values and sub-classes from a requirement (11.5) |
---

## 16. Frequently Asked Questions (FAQ)

**Why don't more than 1000 test cases appear with All Combinations?**
By default, a limit of 1000 test cases per generation applies. Change it in Settings or pass an explicit `limit` parameter.

**Why is my risk coverage only 30% with Pairwise?**
That is normal. Pairwise tests only ~30–50% of all possible combinations, but covers >95% of pairwise defects. The percentage refers to the All Combinations maximum.

**How do I remove a default value?**
Right-click the value with the ★ symbol → "✕ Remove default".

**Can I still change values after generation?**
No. The generated test cases are fixed. Change the values before generation or create a new generation.

**What does the ✕ symbol on a value mean?**
The value is marked as an error value (`allowed=False`). Test cases with this value are sorted to the end and marked as "Error Value: YES" in exports.

**Why don't result categories appear in generated test cases?**
Result categories (`is_result=True`) are not part of automatic generation. They are used to enter expected values manually after generation.

**How do I change the default password?**
After your first login, you are automatically redirected to the password change page. Later: sidebar → "Change Password".

**Are my requirements sent to a cloud service?**
Only if you choose a cloud provider; G.R.E.A.T. asks before every run. With a local model all data stays in your own network (11.9).

**Why can I not start an AI analysis?**
The sparkle icon only appears for editors and admins on requirements with text or sub-items. If the start dialog says that no AI provider is enabled for you, an admin has to approve a provider and assign it to you (11.2).

**I transferred a suggestion by mistake. What now?**
Delete the element in the project as usual. In the **Source** view it stays visible, struck through, so it remains traceable what was transferred.

---

## 17. API Integration (for Developers)

G.R.E.A.T. offers a **RESTful API** with OpenAPI documentation that lets you integrate the program into other tools and processes (e.g. CI/CD pipelines, test management systems, your own scripts).

### 17.1 Basics

| Property | Value |
|-------------|------|
| **Base URL** | `http://localhost:8000/api/v1` (recommended; `/api/...` remains as an equivalent alias) |
| **Login** | `/auth/*` (without `/api`) |
| **OpenAPI docs** | `http://localhost:8000/docs` (Swagger UI), `http://localhost:8000/redoc` |
| **Authentication** | API token (`Authorization: Bearer great_pat_...`) for scripts and CI; session cookie in the user interface |
| **Content-Type** | `application/json` |
| **Message language** | Header `Accept-Language: de` or `en` |

The paths in 17.3 are relative to the base URL, e.g. `/projects` = `http://localhost:8000/api/v1/projects`.

### 17.2 Authentication

**Recommended for scripts and CI: API tokens.** Under **Settings → API Tokens** you create a token (name, expiry date, scopes). The plain-text token is shown **only once**; store it as a secret in your CI (e.g. `GREAT_TOKEN`).

| Permission (scope) | Allows |
|----------------------|---------|
| `projects:read` | Read projects, categories, generations |
| `projects:write` | Change projects and models |
| `generate` | Generate test cases, fill gaps |
| `export` | Export test cases |
| `models:read` / `models:write` | Export / import model files |

The intersection of the token owner's role and the scopes always applies. If a scope is missing, the API responds with 403 `insufficient_scope`. Tokens cannot be used for user management, password changes, token management, backup/restore, AI connection, requirements analysis, reviews or story splitting. Viewers cannot create tokens with write scopes (`projects:write`, `models:write`, `generate`). Technical users (role `api_user`) cannot log in to the user interface; an admin creates their tokens.

```bash
export GREAT_URL=http://localhost:8000
export GREAT_TOKEN=great_pat_...   # from Settings → API Tokens

curl -H "Authorization: Bearer $GREAT_TOKEN" "$GREAT_URL/api/v1/projects"
```

**Alternative: login with username and password** (session cookie, e.g. for quick experiments):

```bash
curl -X POST "$GREAT_URL/auth/login" -d "username=admin&password=IHR-PASSWORT" -c cookies.txt
curl -b cookies.txt "$GREAT_URL/auth/me"
```

> **Note:** Never put the password in the URL. Requests with `?password=` are rejected; in the access log such values only appear as `***`.

### 17.3 API endpoints by category

#### Authentication (`/auth/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `POST` | `/auth/login` | Log in with username/password | — |
| `POST` | `/auth/logout` | Log out, invalidate tokens | — |
| `POST` | `/auth/refresh` | Renew the access token | — |
| `GET` | `/auth/me` | Your own user info | All |
| `POST` | `/auth/change-password` | Change password | All |
| `GET` | `/auth/first-start-hint` | Show the first-start hint | — |

#### Projects (`/projects/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/projects` | List all projects | All |
| `POST` | `/projects` | Create a new project | Writer |
| `GET` | `/projects/{pid}/categories` | Categories of a project | All |
| `POST` | `/projects/{pid}/categories` | Create a category | Writer |
| `DELETE` | `/categories/{cid}` | Delete a category | Writer |
| `PATCH` | `/categories/{cid}/rename` | Rename a category; with `version` (from the category) a state changed in the meantime is reported as 409 `version_conflict` | Writer |
| `PATCH` | `/categories/{cid}/properties` | Change category properties | Writer |
| `PATCH` | `/projects/{pid}/categories/reorder` | Sort categories | Writer |
| `DELETE` | `/projects/{pid}` | Delete a project | Writer |
| `PUT` | `/projects/{pid}` | Update a project | Writer |
| `POST` | `/projects/bulk-delete` | Delete several projects | Writer |
| `GET` | `/projects?archived=true` | Archived projects | All |
| `POST` | `/projects/{pid}/archive` | Archive a project (hidden, read-only) | Writer |
| `POST` | `/projects/{pid}/unarchive` | Restore an archived project | Writer |
| `GET` | `/projects/{pid}/archive-file` | Download the archive file (ZIP) | Writer |
| `POST` | `/projects/import-archive` | Import an archive file as a new project (multipart, field `file`) | Writer |

#### Values (`/categories/{cid}/values/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/categories/{cid}/values` | Values of a category | All |
| `POST` | `/categories/{cid}/values` | Create a value | Writer |
| `DELETE` | `/values/{vid}` | Delete a value | Writer |
| `PATCH` | `/values/{vid}/rename` | Rename a value | Writer |
| `PATCH` | `/values/{vid}/properties` | Change value properties | Writer |
| `PATCH` | `/values/{vid}/set-default` | Mark as default value | Writer |
| `PATCH` | `/values/{vid}/unset-default` | Remove the default marking | Writer |
| `POST` | `/categories/{cid}/values/bulk` | Create a value list (`values`); response `created`, `skipped` (already present) | Writer |
| `PATCH` | `/projects/{pid}/values/properties` | Risk/error value for several values (`items` with `id`, `risk_weight`, `allowed`) | Writer |
| `POST` | `/projects/{pid}/values/delete` | Delete several values (`value_ids`, `force` as for a single delete) | Writer |
| `POST` | `/categories/{cid}/bva` | BVA for a category (boundary value analysis); swapped bounds are exchanged and reported in `swapped` and `warnings` | Writer |
| `POST` | `/categories/{cid}/bva/ranges` | BVA with several ranges | Writer |
| `POST` | `/categories/{cid}/bva/preview` | BVA preview without saving (`type`, `ranges`, `points`, `options` as for `/bva/extended`); response `values` with `value`, `is_error`, `label`, `kind`, `source_range`; errors with `detail.code` and `detail.params` | Writer |

#### Rules (`/projects/{pid}/rules/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/projects/{pid}/rules` | All rules of a project | All |
| `POST` | `/projects/{pid}/rules` | Create a new rule (optionally with `name`); response with `conflict_with`, `unreachable_values`, `unsatisfiable` | Writer |
| `PUT` | `/projects/{pid}/rules/{rid}` | Edit a rule (same fields and checks as creating) | Writer |
| `DELETE` | `/projects/{pid}/rules/{rid}` | Delete a rule | Writer |

**Rule types:** `exclude` (forbidden), `dependency`, `combine`

**Logical constraints** (prefix `/api/v1/projects/{project_id}/constraints`):

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/api/v1/projects/{project_id}/constraints` | All logical constraints of a project | All |
| `POST` | `/api/v1/projects/{project_id}/constraints` | Create a constraint (`name`, `kind`: `forbid`/`implies`, `expression`) | Writer |
| `PUT` | `/api/v1/projects/{project_id}/constraints/{constraint_id}` | Change a constraint | Writer |
| `DELETE` | `/api/v1/projects/{project_id}/constraints/{constraint_id}` | Delete a constraint | Writer |
| `POST` | `/api/v1/projects/{project_id}/constraints/validate` | Check a constraint without saving | All |
| `POST` | `/api/v1/projects/{project_id}/constraints/convert-from-rule/{rule_id}` | Convert a classic rule into a logical constraint | Writer |

**Oracle rules** (prefix `/api/v1/projects/{project_id}`, chapter 5.8):

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/oracle-rules` | Oracle rules in priority order | All |
| `POST` | `/oracle-rules` | Create a rule (`name`, `condition` like `expression` or `null` = always, `result_category_id`, `result_value`) | Writer |
| `PUT` | `/oracle-rules/{oracle_rule_id}` | Change a rule | Writer |
| `DELETE` | `/oracle-rules/{oracle_rule_id}` | Delete a rule | Writer |
| `PUT` | `/oracle-rules/order` | Set the order (`ids`: all rule IDs) | Writer |
| `POST` | `/oracle-rules/from-rule/{rule_id}` | Convert a dependency rule with a result | Writer |
| `POST` | `/generations/{generation_id}/apply-oracle` | Recalculate the results of a generation (manual entries are kept) | Writer |
| `GET` | `/generations/{generation_id}/oracle-check` | Check results: `missing`, `conflict`, `manual_differs`, `stale` per test case and result category, plus invalid rules | All |

#### Generation (`/projects/{pid}/generate`, `/generations/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `POST` | `/projects/{pid}/generate` | Generate test cases; categories without values are reported by the error `category_without_values` with their names, a t strength above the number of categories by a warning | Writer |
| `POST` | `/projects/{pid}/generate?export=csv&persist=false` | Return test cases directly in an export format (csv, json, xlsx or a test management format); `persist=false` does not save a generation. With a token, the `export` scope is also required | Writer |
| `GET` | `/projects/{pid}/generations` | All generations of a project | All |
| `GET` | `/generations/{gid}/testcases` | Test cases of a generation | All |
| `PATCH` | `/testcases/{tcid}/assignments` | Change test case assignments | Writer |
| `PATCH` | `/testcases/{tcid}/name` | Rename a test case (`{"name": "..."}`; 409 for a duplicate name) | Writer |
| `POST` | `/generations/{gid}/testcases/rename` | Name all test cases (`{"prefix": "Postage test", "start": 1}`) | Writer |
| `DELETE` | `/generations/{gid}` | Delete a generation; with `?undo=true` the response contains a signed snapshot for undo | Writer |
| `POST` | `/projects/{pid}/generations/restore` | Restore a deleted generation from its snapshot (2.8) | Writer |
| `PATCH` | `/generations/{gid}/rename` | Rename a generation | Writer |
| `POST` | `/generations/{gid}/regenerate` | Regenerate stably (new generation; response with `generation_id`, `counts`, `warnings`) | Writer |
| `GET` | `/generations/{gid}/delta` | Delta of a stably regenerated generation (base, counts, removed test cases) | All |
| `GET` | `/generations/{gid}/delta/export` | Delta export (`format=csv\|json`, `scope=delta\|all`, `lang=de\|en`) | All |
| `GET` | `/generations/{gid}/model-diff` | Changes to the test model since the generation (`available`, `changed`, `changes` by area); the list of generations also contains `model_changed` | All |

**Generation strategies:**
```json
{
  "strategy": "pairwise",
  "strength": 2,
  "limit": 1000
}
```

| Strategy | Description |
|-----------|-------------|
| `all` | Complete Cartesian product |
| `pairwise` | Pairwise testing (T=2) |
| `t_wise` | T-wise combinations |
| `each` | Each Choice |
| `linear` | Linear Expansion |
| `mcdc` | Modified Condition/Decision Coverage |
| `risk_based` | Risk-based testing |

#### Export (`/generations/{gid}/export/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/generations/{gid}/export/csv` | CSV export | All |
| `GET` | `/generations/{gid}/export/json` | JSON export | All |
| `GET` | `/generations/{gid}/export/xlsx` | Excel export | All |

#### Decision table (`/decision-table/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `POST` | `/decision-table/generate` | Generate rules from the decision table | Writer |
| `GET` | `/decision-table/categories/{project_id}` | Categories for the decision table | All |
| `GET` | `/decision-table/graph/{project_id}` | Cause-effect graph | All |
| `GET` | `/decision-table/constraints/{project_id}` | List constraints | All |
| `POST` | `/decision-table/constraints` | Create a constraint | Writer |
| `DELETE` | `/decision-table/constraints/{id}` | Delete a constraint | Writer |
| `POST` | `/decision-table/collapse` | Collapsing (reduction) | Writer |
| `POST` | `/decision-table/validate` | Validation (checksum, gaps) | Writer |
| `GET` | `/decision-table/state/{project_id}` | Load saved table | All |
| `PUT` | `/decision-table/state/{project_id}` | Save table (rules, causes, effects) | Writer |
| `POST` | `/decision-table/testcases/{project_id}` | Create test cases (one per rule) | Writer |
| `GET` | `/decision-table/export/{project_id}/{csv\|xlsx\|markdown}` | Table as file | All |

#### Data classes (`/dataclasses/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/dataclasses` | All data classes | All |
| `POST` | `/dataclasses` | New data class | Writer |
| `DELETE` | `/dataclasses/{dcid}` | Delete a data class | Writer |
| `PUT` | `/dataclasses/{dcid}` | Update a data class | Writer |
| `GET` | `/dataclasses/{dcid}/values` | Values of a data class | All |
| `POST` | `/dataclasses/{dcid}/values` | Create a value | Writer |
| `DELETE` | `/dataclasses/values/{vid}` | Delete a value | Writer |
| `PUT` | `/dataclasses/{dcid}/values/reorder` | Sort values | Writer |
| `POST` | `/categories/{cid}/apply-dataclass` | Apply a data class to a category | Writer |
| `GET` | `/dataclasses/export-user` | Export data classes | All |
| `POST` | `/dataclasses/import-user` | Import data classes | Writer |

#### Users & sharing (`/users/*`, `/project/*`)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/users/` | All users | Admin |
| `POST` | `/users/` | Create a user | Admin |
| `PUT` | `/users/{user_id}` | Update a user | Admin |
| `DELETE` | `/users/{user_id}` | Delete a user | Admin |
| `GET` | `/project/{project_id}/members` | Project members | All |
| `POST` | `/project/{project_id}/members` | Add a member | Admin/Owner |

#### AI integration (`/ai/*`, user interface only, not via API token)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/ai/providers` | AI providers with permissions (without keys) | Admin |
| `POST` | `/ai/providers` | Create AI provider | Admin |
| `PUT` | `/ai/providers/{provider_id}` | Update AI provider (empty key = unchanged) | Admin |
| `DELETE` | `/ai/providers/{provider_id}` | Delete AI provider | Admin |
| `POST` | `/ai/providers/{provider_id}/test` | Test connection | Admin |
| `GET` / `PUT` | `/ai/settings` | Cost limit and monthly usage | Admin |
| `GET` | `/ai/log` | Call log (without contents) | Admin |
| `GET` / `PUT` / `DELETE` | `/ai/chain?chain=values\|rules` | Read, save, reset agent chain | Admin |
| `GET` | `/ai/chain/defaults?chain=values\|rules` | Default prompts per role | Admin |
| `POST` | `/ai/chain/trial` | Trial run of the chain with a sample text | Admin |
| `GET` / `POST` | `/ai/analyses` | List / create requirements analyses | All / Editor |
| `GET` / `PUT` / `DELETE` | `/ai/analyses/{analysis_id}` | Read, update, delete analysis with requirement tree | All / Creator or admin / Creator or admin |
| `POST` | `/ai/analyses/{analysis_id}/import/text` | Add pasted text | Editor |
| `POST` | `/ai/analyses/{analysis_id}/import/file` | Import file (txt, md, feature, docx, pdf, csv, xlsx) | Editor |
| `PUT` / `DELETE` | `/ai/analyses/{analysis_id}/requirements/{req_id}` | Update requirement / delete with sub-items | Editor |
| `POST` | `/ai/analyses/{analysis_id}/requirements/merge` | Combine requirements into a story | Editor |
| `POST` | `/ai/analyses/{analysis_id}/requirements/{req_id}/split` / `ungroup` / `move` | Split, ungroup, move | Editor |
| `GET` / `POST` | `/ai/analyses/{analysis_id}/runs` | List AI runs / start AI analysis of a requirement (202, runs in the background) | All / Editor |
| `GET` / `DELETE` | `/ai/analyses/{analysis_id}/runs/{run_id}` | Read run with text, dialogue, questions and suggestions / delete it | All / Editor |
| `POST` | `/ai/analyses/{analysis_id}/runs/{run_id}/rules` | Derive rules from the accepted values of a run (202, background) | Editor |
| `POST` | `/ai/analyses/{analysis_id}/runs/{run_id}/transfer` | Transfer accepted suggestions to a project (`dry_run`: preview only) | Editor |
| `GET` | `/projects/{project_id}/ai-traces` | Source of the transferred project elements | Project share |
| `PUT` | `/ai/analyses/{analysis_id}/suggestions/{suggestion_id}` | Accept, reject, edit a suggestion (name, kind, role); for rejected ones optionally `reject_reason` (`wrong`, `duplicate`, `irrelevant`, `no_source`) and `reject_note`. The response contains `reviewed_by_name` and `reviewed_at` | Editor |
| `GET` | `/ai/available` | AI providers usable by the signed-in user | All |

#### Reviews (`/reviews/*`, chapter 12)

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/reviews/lists?kind=badword\|check&language=de\|en` | Bad word list or checklist | All |
| `POST` | `/reviews/lists` | Create an entry (`kind`, `language`, `term`, `hint`, `active`) | Writer |
| `PUT` | `/reviews/lists/{entry_id}` | Change an entry (`term`, `hint`, `active`) | Writer |
| `DELETE` | `/reviews/lists/{entry_id}` | Delete an entry | Writer |
| `POST` | `/reviews/lists/defaults` | Add missing built-in entries (`kind`, `language`) | Writer |
| `POST` | `/reviews/scan` | Find bad words in a text (`text`, `language`); returns occurrences with position and hint | All |
| `GET` | `/reviews/sessions` | All reviews with the number of requirements | All |
| `POST` | `/reviews/sessions` | Create a review (`title`, `language`, optional `description`) | Writer |
| `GET` | `/reviews/sessions/{review_id}` | Review with requirements, type and bad word occurrences (`hits`) | All |
| `PUT` | `/reviews/sessions/{review_id}` | Change title, description, language (creator or admin) | Writer |
| `DELETE` | `/reviews/sessions/{review_id}` | Delete a review (creator or admin) | Writer |
| `POST` | `/reviews/sessions/{review_id}/import/text` | Import text (`title`, `text`, `mode`: `whole`, `paragraphs`, `auto`) | Writer |
| `POST` | `/reviews/sessions/{review_id}/import/file` | Import a file (multipart `file`, `mode`) | Writer |
| `PUT` | `/reviews/sessions/{review_id}/items/{item_id}` | Change a requirement (`title`, `key`, `text`, `item_type`: `requirement`, `user_story` or `null` = detect) | Writer |
| `DELETE` | `/reviews/sessions/{review_id}/items/{item_id}` | Remove a requirement | Writer |
| `POST` | `/reviews/sessions/{review_id}/runs` | Start an AI review (`item_ids`, empty = all; `provider_id`, `privacy_ack`); one run per requirement | Writer |
| `GET` | `/reviews/sessions/{review_id}/runs` | Runs of the review (status, findings, average rating) | All |
| `GET` | `/reviews/sessions/{review_id}/runs/{run_id}` | Run with dialogue, criteria, rating (`ratings`), findings and list suggestions | All |
| `DELETE` | `/reviews/sessions/{review_id}/runs/{run_id}` | Delete a run | Writer |
| `PUT` | `/reviews/sessions/{review_id}/findings/{finding_id}` | Review a finding (`status`, `reject_reason`, `reject_note`) | Writer |
| `POST` | `/reviews/sessions/{review_id}/runs/{run_id}/findings/review` | Review several findings (`status`, `ids`, `only_open`, `only_quoted`) | Writer |
| `POST` | `/reviews/sessions/{review_id}/runs/{run_id}/list-suggestions/{index}` | Adopt an AI list suggestion (`action`: `adopt`, optional `term`, `hint`; origin `ai`), dismiss (`dismiss`) or reopen (`reopen`) it | Writer |
| `GET` | `/reviews/sessions/{review_id}/report?format=md\|csv` | Report: rating and accepted findings per requirement | All |
| `GET`, `POST` | `/reviews/splits` | List story splits; create from text or from a requirement (`review_item_id` of a review, `requirement_id` of the analysis), optionally with given patterns (`patterns`) | All / Writer |
| `GET`, `PUT`, `DELETE` | `/reviews/splits/{split_id}` | Split with its runs; change title, text, language, patterns; delete | All / Creator or admin |
| `POST` | `/reviews/splits/{split_id}/runs` | Start splitting with the "Split" chain (`provider_id`, `privacy_ack`) | Writer |
| `GET`, `DELETE` | `/reviews/splits/{split_id}/runs/{run_id}` | Result: INVEST before, recommendation, parts with pattern, reason, INVEST and dependencies; delete run | All / Writer |
| `POST` | `/reviews/splits/{split_id}/runs/{run_id}/nodes` | Add an own part (`title`, `text`, `pattern`, optional `parent_id`); counts as accepted | Writer |
| `POST` | `/reviews/splits/{split_id}/runs/{run_id}/nodes/review` | Accept, reject or reset parts in bulk (`status`, `only_open`) | Writer |
| `PUT`, `DELETE` | `/reviews/splits/{split_id}/nodes/{node_id}` | Review a part (`status`, `reject_reason`, `reject_note`) or edit it (`title`, `text`, `pattern`, `depends_on`); delete with its small stories | Writer |
| `POST` | `/reviews/splits/{split_id}/nodes/{node_id}/move` | Move a part (`parent_id`, `position`; at most two levels) | Writer |
| `POST` | `/reviews/splits/{split_id}/runs/{run_id}/adopt` | Adopt accepted parts (`target` review/analysis, `target_id` empty = new, `title`) | Writer |
| `GET` | `/reviews/splits/{split_id}/runs/{run_id}/export` | Export (`format` md/csv/json, `scope` accepted/all) | All |

#### Miscellaneous

| Method | Endpoint | Description | Role |
|---------|----------|-------------|-------|
| `GET` | `/health` | Health check: without login only the status; version, database and uptime only for signed-in admins | — |
| `GET` | `/strategies` | Available generation strategies | — |
| `GET` | `/docs` | OpenAPI documentation (Swagger) | Admin/Editor or valid API token |
| `GET` | `/redoc` | ReDoc documentation | Admin/Editor or valid API token |

### 17.4 Roles and permissions

| Role | API access |
|-------|------------|
| **Admin** | Full access to all endpoints |
| **Editor** | Read and write access to projects, categories, values, rules, generation |
| **Viewer** | Read-only access (GET requests), export |
| **api_user** | Technical user for CI/test tools: no login to the user interface, access only via API token. An admin creates the token under Settings > API Tokens and selects the technical user as the owner. No mandatory password change. |

**Writer = Admin + Editor** (all endpoints that have `require_writer` as a dependency)

### 17.5 Example: complete workflow via the API

Create a project, add categories and values, generate and export (token with `projects:read`, `projects:write`, `generate`, `export`):

```bash
API="$GREAT_URL/api/v1"
AUTH="Authorization: Bearer $GREAT_TOKEN"

# 1. Create project (response contains "id")
curl -s -X POST "$API/projects" -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"name":"Browser-Matrix"}'

# 2. Create category (response contains "id")
curl -s -X POST "$API/projects/1/categories" -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"name":"Browser"}'

# 3. Add values
for v in Chrome Firefox Safari; do
  curl -s -X POST "$API/categories/1/values" -H "$AUTH" -H "Content-Type: application/json" \
    -d "{\"value\":\"$v\"}"
done

# 4. Generate and receive directly as CSV, without saving the generation
curl -s -X POST "$API/projects/1/generate?export=csv&persist=false" -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"strategy":"pairwise"}' -o testfaelle.csv

# 5. Or: generate, save and export later in a test management format
GEN=$(curl -s -X POST "$API/projects/1/generate" -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"strategy":"pairwise"}' | jq '.generation_id')
curl -s "$API/generations/$GEN/export/xray-csv" -H "$AUTH" -o xray.csv
```

To find a project by name: `GET /projects?name=Browser-Matrix` (exact match, case-insensitive).

### 17.6 Error handling

The API uses standard HTTP status codes:

| Code | Meaning |
|------|----------|
| `200` | Success |
| `201` | Created |
| `400` | Bad request (e.g. missing field) |
| `401` | Not authenticated |
| `403` | Not authorized |
| `404` | Not found |
| `409` | Conflict (e.g. duplicate name) |
| `422` | Validation error |
| `429` | Too many requests (rate limiting) |
| `500` | Internal server error |

Error responses contain a `detail` field with a description and, for fixed messages, a language-neutral `code` that scripts can react to:
```json
{"detail": "Projekt nicht gefunden", "code": "project_not_found"}
```
With `Accept-Language: en`, `detail` is in English (here: "Project not found"); the `code` stays the same.

### 17.7 Rate limiting

| Endpoint | Limit |
|----------|-------|
| `/auth/login` | 10 attempts/minute/IP |
| `/auth/change-password` | 10 attempts/minute/account |
| `/auth/first-start-hint` | 10 requests/minute/IP |
| API token | 600 requests/minute per token (`GREAT_TOKEN_RATE_LIMIT`) |

When the limit is exceeded: HTTP 429 with a `Retry-After` header.

### 17.8 OpenAPI specification

The complete OpenAPI specification (Swagger) is available at `http://localhost:8000/docs` (authentication required). There you can:

- Browse all endpoints
- Test requests directly in the browser
- View request/response schemas
- Download the OpenAPI specification as JSON/YAML (`/openapi.json`)

With **Authorize** you enter an API token (`great_pat_...`); all `/api` calls from the Swagger UI then send it as `Authorization: Bearer`. You can also retrieve `/openapi.json` with any valid API token.

> **Tip for CI/CD:** Download `/openapi.json` and use tools such as `openapi-generator` to generate client libraries in various programming languages.

---

*End of the user manual*

### 17.9 Integration into CI/CD

The examples create fresh test cases from a project on every run and store them as an artifact. To do this, store `GREAT_URL` and `GREAT_TOKEN` (token with `projects:read`, `generate`, `export`) as secrets.

**GitHub Actions**

```yaml
name: Testfaelle erzeugen
on: [workflow_dispatch]
jobs:
  testcases:
    runs-on: ubuntu-latest
    steps:
      - name: Projekt-ID suchen und Testfaelle exportieren
        env:
          GREAT_URL: ${{ secrets.GREAT_URL }}
          GREAT_TOKEN: ${{ secrets.GREAT_TOKEN }}
        run: |
          PID=$(curl -sf -H "Authorization: Bearer $GREAT_TOKEN" \
            "$GREAT_URL/api/v1/projects?name=Portoberechnung%20(Beispiel)" | jq '.[0].id')
          curl -sf -X POST -H "Authorization: Bearer $GREAT_TOKEN" -H "Content-Type: application/json" \
            "$GREAT_URL/api/v1/projects/$PID/generate?export=json-data-driven&persist=false" \
            -d '{"strategy":"pairwise"}' -o testcases.json
      - uses: actions/upload-artifact@v4
        with:
          name: testcases
          path: testcases.json
```

**GitLab CI**

```yaml
testcases:
  image: alpine:3.20
  script:
    - apk add --no-cache curl jq
    - PID=$(curl -sf -H "Authorization: Bearer $GREAT_TOKEN" "$GREAT_URL/api/v1/projects?name=Portoberechnung%20(Beispiel)" | jq '.[0].id')
    - >
      curl -sf -X POST -H "Authorization: Bearer $GREAT_TOKEN" -H "Content-Type: application/json"
      "$GREAT_URL/api/v1/projects/$PID/generate?export=gherkin&persist=false"
      -d '{"strategy":"pairwise"}' -o testcases.feature
  artifacts:
    paths: [testcases.feature]
```

**Jenkins (Declarative Pipeline)**

```groovy
pipeline {
  agent any
  environment {
    GREAT_URL   = 'http://great.intern:8000'
    GREAT_TOKEN = credentials('great-token')   // Secret text
  }
  stages {
    stage('Testfaelle') {
      steps {
        sh '''
          PID=$(curl -sf -H "Authorization: Bearer $GREAT_TOKEN" "$GREAT_URL/api/v1/projects?name=Portoberechnung%20(Beispiel)" | jq '.[0].id')
          curl -sf -X POST -H "Authorization: Bearer $GREAT_TOKEN" -H "Content-Type: application/json" \
            "$GREAT_URL/api/v1/projects/$PID/generate?export=robot&persist=false" \
            -d '{"strategy":"pairwise"}' -o testcases.robot
        '''
        archiveArtifacts artifacts: 'testcases.robot'
      }
    }
  }
}
```

Available formats for `export=`: `csv`, `json`, `xlsx`, `json-data-driven`, `gherkin`, `pytest`, `robot`, `markdown`, `xray-csv`, `testrail-csv`, `azuredevops-csv`.
