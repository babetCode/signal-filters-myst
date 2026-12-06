# Handoff: Writing Process, next steps

*Written 2026-12-04 and updated 2026-12-05, for a future conversation. The file being worked on is [writing-process.md](writing-process.md), in this folder. It is published as its own page through [content/writing-process.md](../content/writing-process.md), which includes it, and `content/myst.yml` lists that page in the table of contents.*

## Context

**What the file is.** It describes a writing process (Plan, then Draft, then Edit) that takes a target concept C and a reader baseline B and produces a text that teaches C from B. A worked example (Euclid's lemma) follows. It used to be the "Writing Process" section of `about.md` and now stands alone.

**The user's goals.**

- **Primary (restated 2026-12-05):** a process that lets both human and agentic authors plan, draft, edit, and verify the *structural validity* of technical teaching text. It should work in both directions:
  - *plan first:* from a target C and a baseline B to a concept DAG, then to a text (what the file describes now);
  - *text first:* from a text to its concept DAG, which can then be checked, as Lean blueprints do.
- **The earlier statement of the primary goal (2026-12-04)** still describes the plan-first direction: a precise framework that takes (B, C) and outputs
  1. an acyclic hierarchy of concepts, terms and definitions, running from C down to a foundation of primitives and members of B;
  2. a template for writing a text from that hierarchy that teaches C from B.
- **Nice-to-haves, only if they don't conflict with the primary goal:** use established terminology from existing fields instead of coining terms, and take on feedback from an outside reviewer (a friend).
- **Earlier goals, now secondary:**
  - The section passes its own checks, through its own concept DAG.
  - Self-similarity at the DAG level.
  - It works for any C and B.
  - The Mermaid charts match the text and render cleanly.

**How the user likes to work.**

- Work from the named file. Don't explore the repo or probe tooling beyond what a task needs.
- The user checks Mermaid rendering themselves with the book's build.
- For anything beyond the agreed tasks, propose and let the user decide.
- `writing-process.md` uses CRLF line endings. Preserve them when editing with a script (in Python, open the file with `newline=""`).

**What changed on 2026-12-04** (so the vocabulary below makes sense):

- **Node types.** G has three node types. *Concepts* and *terms* together are the *taught* nodes. *Given* nodes are members of B, cited proofs and linked examples, and they form the *foundation*.
- **Interface and holding.** A concept's *interface* is its definition plus its key property with that property's assumptions. A reader *holds* a concept when they know its interface. B must be closed under definitional dependency, which makes it a down-set.
- **Roles.**
  - *Definitional:* the dependency occurs in the interface.
  - *Motivational:* it occurs in the examples.
  - *Justificational:* it occurs in the proof of the key property or of the definition's obligation. Obligation proofs moved here from definitional; that was a judgment call.
- **Plan's key property.** It rests on two stated assumptions: no infinite chain of distinct nodes, and finitely many cycle fixes. It includes *Founded*: every path from C ends at a given node. Edges to nodes still in progress are *back edges*, and the draft order is a *linear extension*.
- **Fixed specifications.** Each node's specification is fixed once, from the node and B alone. This is what makes plans compose.
- **The skeleton.** Draft first lays out a *skeleton* by walking the depth-first tree. Entering a concept emits its introduction, leaving it emits its core and conclusion, and leaving a term emits its definition. The writer then fills the skeleton with prose.
- **Worked example.** It has 4 concepts, 4 terms and 3 given nodes. gcd's proof names induction, so all of B is reached (a judgment call). Counterexamples for results are not called near misses.

**What changed on 2026-12-05:**

- **Borrowed terms are linked** at their first use (Task 2, below, is done).
- **Step 1c** now says that a link which only credits a term's source does not make the node given, since T still teaches it.
- **A related-work paragraph** ends the Writing Process conclusion. It names Gagné's learning hierarchies, knowledge space theory, Ausubel's advance organizers, rhetorical structure theory, Reiter and Dale's stages of natural-language generation, and Lean blueprints, each as a parallel rather than a source.
- **Lean blueprints, settled with the user:** the user developed the concept DAG first and learned about blueprints afterward. Blueprints inspired the aim of making the concept DAG work both ways. The related-work paragraph's last sentence states that aim, which the text doesn't yet deliver.

## Open: restructure for both directions (decide before Tasks 1 and 3)

On 2026-12-05 the user asked whether supporting text-first needs only small changes or a restructure, and what process would let an agent write better teaching text. The proposal below was made in conversation and **awaits the user's decision**. Don't apply it without approval.

- **One source of truth.** Make the annotated text the source of truth, and treat G as a view extracted from it, the way a blueprint's graph is extracted from its LaTeX. Plan-first and text-first then become two ways of producing an annotated text, followed by the same verification.
- **Annotations.**
  - Each node is a labeled unit: a definition, a result, an example, or a proof (MyST's `prf:` directives are a candidate).
  - Each use of a node is a cross-reference.
  - The role follows from where the reference sits: in a statement it is definitional, in an example motivational, and in a proof justificational.
- **Separate validity from layout.**
  - The guarantee needs only an order that puts each node after its dependencies, plus the local checks. It doesn't need the nested depth-first layout.
  - The skeleton becomes a recommended default.
  - Coverage becomes: one defining unit per taught node, and the order respects G.
- **Split Edit into two kinds of checks.**
  - *Mechanical checks on the extracted G and the order:* acyclic, reachable, founded, ordered, and every dependency referenced in the part that matches its role.
  - *Judgment checks:* no unreferenced (implicit) uses, every claim justified, every step follows.
- **The caveat to keep in view.** Finding implicit uses is the hard part of text-first. It moves into extraction rather than going away. Blueprints have Lean to catch implicit uses; prose has only a careful reader.
- **An agent workflow.**
  - Plan as data, validated by a script and reviewed by a human.
  - Draft each node with only B and its dependencies' interfaces in context.
  - Extract G from the draft and diff it against the plan.
  - Verify each section with a fresh agent that must cite where every step comes from.
  - Check correctness and readability in separate passes.

**The user's answers (2026-12-05):**

- **Scope.** The process should be modular and optimized for annotated texts. Edit is the entry point for any text that changes after Draft, and its checks exist so that changes don't break anything. Edit should also accept an entirely unannotated text, with a modular step that annotates it so it can re-enter the cycle.
- **Annotations.** Each node is annotated with the nodes it depends on. How many times a dependency is used doesn't matter. So: per-node dependency lists, as blueprints use `\uses`, with no mark at each use.
- **Layout.** The user questions whether the skeleton is needed at all.
- **The problem the framework addresses.** The user pointed to Grant Sanderson's (3Blue1Brown) remarks in an interview with Dwarkesh Patel, in the chapter "Good writing requires theory of mind that AI still lacks". The points the user endorsed:
  - LLMs explain known ideas well, but reward-hack checklists: they produce polished text that hits every expected feature and is still bad.
  - Writing isn't modular the way code is, because the text is the product.
  - LLMs model readers poorly.
  - Learners depend on a human author who curates a motivated order of ideas.
  - Good exposition sometimes states something slightly wrong on purpose and corrects it later.

**Follow-up proposal (2026-12-05), awaiting the user's decision:**

- **Edit starts with a reading pass that produces annotations.** A reader holding exactly B_c lists what each unit uses and cites where each step comes from. Stored annotations, if any, are compared against that list. An unannotated text simply has nothing stored to compare.
- **Replace the skeleton with a *motivated* property.** Each node is introduced only when something the reader is already pursuing needs it, and the text has said so. The skeleton guarantees this by construction (the parent's preview), which is its real purpose; it would become one way to satisfy the property.
- **Allow provisional claims.** A deliberately simplified claim is allowed if it is marked, corrected later, and nothing's proof depends on it.
- **Scope re-checks after an edit by interface.** A change to a node's proof or examples re-checks that node. A change to its interface also re-checks its dependents.
- **Prefer checks that are hard to fake.** Favor graph checks, cited steps, and reader tests (a reader at B_c states and applies the interface) over checks for surface features like "has a hook". Caveat: an LLM reader already knows well-known material, so it isn't truly at B.

**Blueprint ideas, assessed on 2026-12-04:** annotating the text and generating the graph from it is the proposal above. Tracking a status per node (planned, drafted, passed the checks), as `\leanok` does, is useful across a whole book but not needed for one section. Machine-checking the proofs in Lean is not worth it for this book: it is far too costly, and Edit's checks concern what each step relies on, which Lean doesn't check for prose.

## Task 1: Create `writing-process/writing-process-dag.json`

**On hold until the restructure decision.** If annotations are adopted, generate this file from the annotated text instead of writing it by hand.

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
  - *Linked instead of taught:* well-founded, linear extension, down-set, post-order, and the glossary entry for "definition".
  - Terms the text defines stay taught even when they now carry a source link (step 1c).

**Open question:** one node per defined term (about 60 nodes), or something coarser that matches the old JSON?

## Task 2: Link every borrowed term and concept (done 2026-12-05)

- **The rule followed:** link each borrowed term at its first use, even when the text also defines it, with an inline Markdown link on the term. Every URL and section anchor was checked.
- **Linked:**
  - *Main text:* theorem, lemma, interface, directed acyclic graph, dependencies, reachable, circular definition, closed under, primitive, proof obligation, counterexample, near miss, base case, back edge, child, depth-first tree, post-order, Hook, parent, induction, descendant, Self-similarity.
  - *Worked example:* Euclid's lemma and the three members of B are linked where the example names them, as step 0 asks. Every other node is linked in its own table row, plus the Euclidean algorithm.
- **Judgment calls:**
  - *Proof obligation* links to Wikipedia's "Well-defined expression", since no article covers proof obligations well.
  - *Integer combination* links to "Linear combination".
  - *Near miss* links to Winston's 1970 MIT AI report through its permanent handle. The report is where the term comes from, though its abstract doesn't use the phrase.
- **Left unlinked:** everyday words (example, proof, hypothesis, inference), coined terms, and Mermaid chart labels.
- **Ideas the text names differently** are credited in the related-work paragraph (the user's choice) rather than with inline "cf." notes.

## Task 3: Style items for the user's final call

These came from the reviewer or an earlier session and were left alone on purpose. For each one, read the current text, give a recommendation (do it, do part of it, or skip it, with one line of why), and wait for the user's decision before editing. Apply only the ones the user approves. Items 5, 7, 9 and 14 overlap with the restructure proposal, so settle that first.

1. **Long sentences (reviewer's 7.1).** Break sentences that list several properties into lists. The main case is the key-property sentence in Plan's intro.
2. **Repetition (7.2).** Two arguments are repeated across the intro, Plan, Draft, Edit and the closing summary: why groundedness prevents gaps and focus prevents clutter, and why plans compose. State each once.
3. **Motivate before introducing vocabulary (5.1).** Many terms are defined before the procedure appears. Suggestion: open with a concrete problem, such as explaining the Kalman filter. What must the reader know? Which concepts are needed, in what order? Which proofs? How do you know nothing unnecessary was included? Then introduce C, B and T.
4. **Informal guarantee up front (6.1).** Before Plan, state the goal informally: every concept is introduced before it is needed, every claim is justified, and everything contributes to the target. The intro already partly does this.
5. **Separate the procedure from its proofs (6.2).** Organize each stage as inputs and output, procedure, properties, and composition. Plan is already close to this.
6. **Scope and limitations subsection (6.3, 3.3).** Collect the limitations in one place:
   - the baseline may assume too much;
   - dependencies may be overlooked;
   - planning and editing must finish;
   - the process checks the structure of each justification, not whether it is true or clear.
7. **Template wording (2.3).** Say that every concept's section does the four jobs, but they need not be four visible parts. Option: frame the core as the required part (the nucleus, in rhetorical structure theory, now cited in related work) and the jobs of the introduction and conclusion as optional (satellites).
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
- **Related work promises more than the text delivers.** Its last sentence states the aim of running the process from text to DAG, which no part of the text describes yet. Resolve it with the restructure, or trim the sentence.
- **Consequences of leaving `about.md`:**
  - The intro's "On their own, the principles above can only be judged by feel" refers to principles that appeared earlier in `about.md`. It now points at nothing.
  - The labels `about-sec-writing-process*` and the link `#about-sec-writing-process-example` still carry the old `about-` prefix.
  - The page wrapper sets the title "Writing Process", but the included file's headings start at `###`. Check the heading levels in the build.
  - `` {term}`definition` `` relies on the book's glossary. Check that it still resolves.
- **The charts haven't been rendered.** The Plan, Draft and worked-example charts all changed. The worked-example chart (11 nodes, 16 edges) is the most likely to need layout work.
