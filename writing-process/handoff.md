# Handoff: Writing Process, next steps

*Written 2026-12-04 for a future conversation. The file being worked on is [writing-process.md](writing-process.md), in this folder.*

## Context

**What the file is.** It describes a writing process (Plan, then Draft, then Edit) that takes a target concept C and a reader baseline B and produces a text that teaches C from B. A worked example (Euclid's lemma) follows. It used to be the "Writing Process" section of `about.md`. The user is removing it from there, so this file will stand alone.

**The user's goals.**

- **Primary, and the user's only priority:** a precise framework that takes (B, C) and outputs:
  1. an acyclic hierarchy of concepts, terms and definitions, running from C down to a foundation of primitives and members of B;
  2. a template for writing a text from that hierarchy that teaches C from B.
- **Nice-to-haves, only if they don't conflict with the primary goal:** use established terminology from existing fields instead of coining terms, and take on feedback from an outside reviewer (a friend).
- **Earlier goals, now secondary:**
  - The section passes its own checks, through its own concept DAG.
  - Self-similarity at the DAG level.
  - It works for any C and B.
  - The Mermaid charts match the text and render cleanly.

**How the user likes to work.**

- Work from the named file. Don't explore the repo or probe tooling beyond what a task needs. Task 1 needs to read the old DAG JSON, and Task 2 needs to check link targets; both are in scope.
- The user checks Mermaid rendering themselves with the book's build.
- For anything beyond the tasks below, propose and let the user decide.

**What changed in the last session** (so the vocabulary below makes sense):

- **Node types.** G has three node types. *Concepts* and *terms* together are the *taught* nodes. *Given* nodes are members of B, cited proofs and linked examples, and they form the *foundation*.
- **Interface and holding.** A concept's *interface* is its definition plus its key property with that property's assumptions. A reader *holds* a concept when they know its interface. B must be closed under definitional dependency, which makes it a down-set.
- **Roles.**
  - *Definitional:* the dependency occurs in the interface.
  - *Motivational:* it occurs in the examples.
  - *Justificational:* it occurs in the proof of the key property or of the definition's obligation. Obligation proofs moved here from definitional; that was a judgment call.
- **Plan's key property.** It now rests on two stated assumptions: no infinite chain of distinct nodes, and finitely many cycle fixes. It also includes a new property, *Founded*: every path from C ends at a given node. Edges to nodes still in progress are called *back edges*, and the draft order is described as a *linear extension*.
- **Fixed specifications.** Each node's specification is fixed once, from the node and B alone. This is what makes plans compose.
- **The skeleton.** Draft first lays out a *skeleton* by walking the depth-first tree. Entering a concept emits its introduction, leaving it emits its core and conclusion, and leaving a term emits its definition. The writer then fills the skeleton with prose.
- **Worked example.**
  - It now has 4 concepts, 4 terms and 3 given nodes.
  - gcd's proof now names induction, so all of B is reached (a judgment call).
  - Counterexamples for results are no longer called near misses.

## Task 1: Create `writing-process/writing-process-dag.json`

This is the section's own concept DAG: the process applied to itself. The previous version lives in `content/about.json` (path from earlier notes; verify it). The user will rename that file to `about-dag.json` and reuse it for `about.md`, so don't rename or edit it.

1. Read the old JSON for its schema and its writing-process nodes. Keep the schema unless the new node types need a field, such as `type: concept | term | given` or per-edge `roles`. If they do, propose the change before writing.
2. Build the DAG from the current text:
   - The target C is the writing process; its definition and key property are in the "Writing Process: core" part.
   - B is the set of prerequisites declared in the first line: directed graphs, recursion and depth-first traversal.
3. Run the section's own checks against the DAG. Report each failure as a finding with a proposed fix. Don't rewrite the section to make it pass without the user's approval.

**Candidate inventory** (a starting point; re-derive it from the text):

- **Concepts** (each has a stated key property): Plan, Draft, Edit, the writing process.
- **Terms**, by part of the text:
  - *Intro:* target, baseline, concept, step, key property, interface, hold, cover, teach, grounded, focused, gap, clutter.
  - *Plan:* concept DAG, the node types (concept, term, given, taught), foundation, dependency and dependent, the three roles, obligation, example, counterexample, near miss, lemma, closed under definitional dependency, primitive, in progress, back edge, child, depth-first tree, draft order, plan.
  - *Draft:* section, B_c, the four parts and their jobs, skeleton.
  - *Edit:* error, the six checks, self-contained, tight.
- **Given:**
  - *Declared in B:* directed graphs, recursion, depth-first traversal.
  - *Cited:* Kőnig's lemma.
  - *Linked:* well-founded, linear extension, down-set, and the glossary entry for "definition".

**Questions for the user before building:**

- **Granularity.** One node per defined term (about 60 nodes), or something coarser that matches the old JSON?
- **Do source links make a node given?** Task 2 adds links that only credit where a term comes from. Recommended answer: no. A node is given only when the text links to it *instead of* teaching it, so a term the text defines stays taught even with a source link. If the user agrees, add a sentence saying so to step 1c.

**A failure to expect:** "post-order" is used in Step 2 but is neither defined nor linked.

## Task 2: Link every borrowed term and concept

The user's rule: link each borrowed term at its first use, even when the text also defines it, so readers can see where the convention comes from. Verify every URL and anchor before adding it. Follow the file's existing style, an inline Markdown link on the term.

**Inventory** (status as of this handoff; extend it as you read):

| Term or idea | Where it appears | Candidate source | Status |
|---|---|---|---|
| directed graph, recursion, depth-first traversal | first line | Wikipedia | linked |
| Kőnig's lemma | Plan, *Finite* | Wikipedia | linked |
| well-founded | Plan, just before the properties | Wikipedia: Well-founded relation | linked |
| linear extension | Plan, *Ordered* | Wikipedia: Linear extension | linked |
| down-set | Step 0 | Wikipedia: Upper set (covers lower sets) | linked |
| directed acyclic graph | intro ("concept DAG") | Wikipedia: Directed acyclic graph | needs link |
| post-order, depth-first tree, back edge | Step 2, step 1d | Wikipedia: Depth-first search (check the anchors) | needs link |
| primitive notion | Step 0 | Wikipedia: Primitive notion | needs link |
| proof obligation, well-definedness | step 1a | Wikipedia: Well-defined expression; "proof obligation" comes from formal methods | needs link |
| lemma | step 1b | Wikipedia: Lemma (mathematics) | needs link |
| near miss | step 1a | Patrick Winston's 1970 thesis on learning from near misses (find a stable source) | needs link |
| interface | intro | modular programming and information hiding (Parnas) | needs link |
| holding a concept, B_c | intro, Step 0, Draft | knowledge space theory (Doignon and Falmagne), "knowledge state"; Wikipedia: Knowledge space | user's call |
| prerequisite analysis | Plan as a whole | Gagné's learning hierarchies | user's call |
| the Preview job | Draft template | Ausubel's advance organizer | user's call |
| the core vs. the introduction and conclusion | Draft template | rhetorical structure theory (nucleus and satellite) | user's call |
| Plan, skeleton, prose | the stages | the natural-language-generation pipeline: content determination, document structuring, realization (Reiter and Dale) | user's call |
| the concept DAG as a whole | Plan | Lean blueprint (Patrick Massot's `leanblueprint`) | see below |

In the "user's call" rows, the text gives its own name to an idea that exists elsewhere. Crediting those means either writing "cf. …" next to the term or adding a short related-work paragraph. Offer both and let the user choose.

### The Lean blueprint claim

The user wanted to say the whole process is "largely based on" Lean blueprints. Nothing in the last session suggested the framework was derived from blueprints. The parallel came up afterward, as precedent for typed nodes. Ask the user whether they actually started from blueprints. If not, describe it as a close parallel rather than a source, for example: "The concept DAG is the same kind of object as a Lean blueprint's dependency graph." Even with blueprints as the inspiration, "largely" overstates it.

- **What the two share:**
  - A graph whose nodes are definitions and results.
  - Statement dependencies kept apart from proof dependencies, roughly definitional vs. justificational.
  - A marker for results already available elsewhere: `\mathlibok` is roughly a given node.
- **What blueprints lack:** a reader baseline, motivational dependencies, a section template, focus checks, nesting by a depth-first tree, and the guarantee.
- **Opposite direction:** a blueprint derives its graph from annotations in the text, while this process derives the text from the graph.

Check these details against the leanblueprint README before citing them.

The user also asked how the process could be made more like a blueprint, and whether that would be a good idea. The last session's assessment, to confirm with the user:

1. **Annotate the text and generate the graph from it**, the way blueprints use `\uses`, but split by role. Give each node a label in the Markdown and record its dependencies there. Then generate `writing-process-dag.json` and the Mermaid charts from those annotations. Probably worth it: the JSON and the text could no longer drift apart, and Edit's Use check becomes mechanical. It costs a small MyST plugin or script.
2. **Track a status per node**, the way blueprints use `\leanok`: planned, drafted, passed the checks. Useful across a whole book, not needed for one section.
3. **Machine-check the proofs in Lean.** Not a good idea for this book. It's far too costly for a textbook on signal filters. Edit's checks are about what each step relies on, which Lean doesn't check for prose.

## Task 3: Style items for the user's final call

These came from the reviewer or the last session and were left alone on purpose. For each one, read the current text, give a recommendation (do it, do part of it, or skip it, with one line of why), and wait for the user's decision before editing. Apply only the ones the user approves.

1. **Long sentences (reviewer's 7.1).** Break sentences that list several properties into lists. The main case is the key-property sentence in Plan's intro, which got longer in the last session.
2. **Repetition (7.2).** Two arguments are repeated across the intro, Plan, Draft, Edit and the closing summary: why groundedness prevents gaps and focus prevents clutter, and why plans compose. State each once.
3. **Motivate before introducing vocabulary (5.1).** Many terms are defined before the procedure appears. Suggestion: open with a concrete problem, such as explaining the Kalman filter. What must the reader know? Which concepts are needed, in what order? Which proofs? How do you know nothing unnecessary was included? Then introduce C, B and T.
4. **Informal guarantee up front (6.1).** Before Plan, state the goal informally: every concept is introduced before it is needed, every claim is justified, and everything contributes to the target. The intro already partly does this.
5. **Separate the procedure from its proofs (6.2).** Organize each stage as inputs and output, procedure, properties, and composition. Plan is already close to this.
6. **Scope and limitations subsection (6.3, 3.3).** Collect the limitations in one place:
   - the baseline may assume too much;
   - dependencies may be overlooked;
   - planning and editing must finish;
   - the process checks the structure of each justification, not whether it is true or clear.
7. **Template wording (2.3).** Say that every concept's section does the four jobs, but they need not be four visible parts. Option: frame the core as the required part (the nucleus, in rhetorical structure theory) and the jobs of the introduction and conclusion as optional (satellites).
8. **One more sentence in Draft's proof (2.1).** Add: "Any dependency of c that is not a descendant of c in the depth-first tree must already have been visited and covered before the section for c begins." Alternatively, cite the white-path theorem.
9. **G need not be a tree (the reviewer's note on Step 2).** Say explicitly that G is a DAG, and that the depth-first tree is the presentation hierarchy drawn from it.
10. **Specifications ignore their dependents (4.1).** Emphasize this in Plan's intro and name the cost: material that is unused locally, like gcd's key property in the example.
11. **Diagnosis in the Edit example (4.2).** Name the error explicitly: "a justificational dependency was omitted from the plan." Then say why the repair changes the proof instead of adding the edge: the edge would be a back edge.
12. **Math details in the worked example (4.3):**
    - Define a common divisor as positive.
    - Spell out why gcd exists: since a or b is nonzero, the positive common divisors are bounded, so there are finitely many; 1 is one of them, so a largest exists.
    - Division with remainder's proof cites well-ordering without showing that the set of nonnegative remainders is nonempty. Show it, or link a proof.
13. **More examples of definition vs. key property (5.4).** For example, a Kalman filter's definition vs. its optimality, or a covariance matrix vs. the properties that make it useful.
14. **A formal input/output statement.** The reviewer suggested framing the process as F(C, B) = (G, T) with explicit property lists. The intro and the key properties already cover this content, so it's a question of presentation.
15. **Typo.** The first line reads "This section assumes, [directed graphs]…", with a stray comma.

## Other open items (not style)

- **Bézout's identity has no counterexample.** Step 1a calls for one in which an assumption fails (here, a = b = 0). Add one, or say why it's omitted.
- **Consequences of leaving `about.md`:**
  - The intro's "On their own, the principles above can only be judged by feel" refers to principles that appeared earlier in `about.md`. It will point at nothing.
  - The labels `about-sec-writing-process*` and the link `#about-sec-writing-process-example` still carry the old `about-` prefix.
  - Headings start at `###`. A standalone file probably needs a top-level heading.
  - `` {term}`definition` `` relies on the book's glossary. Check that it still resolves.
- **The charts haven't been rendered.** The Plan, Draft and worked-example charts all changed. The worked-example chart (11 nodes, 16 edges) is the most likely to need layout work.
