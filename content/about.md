---
title: About
description: "About the book"
label: about
---
  
% About: intro
My goal for this project was to write an intuitive (and mostly rigorous) guide to Kalman filtering. I was inspired by *Kalman and Bayesian Filters in Python* [@labbe_kalman_filters], a fantastic book by Roger Labbe. However, I wanted to do a couple of things differently:

1. I found the setup slightly inconvenient for interactive reading[^ipynb-setup]. I wanted an interactive resource that worked right away in the browser, with no downloads or configuration needed.

2. While simplified language made his book more approachable, I was sometimes left wanting a more precise understanding of how the terms were defined[^introductory]. However, I did not yet have the prerequisite understanding to fully grasp formal textbooks such as *Optimal Filtering* [@anderson2005]. I wanted something to bridge this gap with more precision, but requiring less prerequisite knowledge.

Therefore, most of my decisions for structuring this book fall into three parts. The publishing architecture serves the first goal. The writing principles and the writing process serve the second. Together these aim to create a convenient expereince that the most readers can get the most out of. Only the Writing Process section assumes any background: [directed graphs](https://en.wikipedia.org/wiki/Directed_graph) (nodes, edges, paths, cycles), [recursion](https://en.wikipedia.org/wiki/Recursion_(computer_science)), and [depth-first traversal](https://en.wikipedia.org/wiki/Depth-first_search).

[^introductory]: His goal was to make a simplified, introductory text. As Labbe states in his preface: "If you are a hobbyist this book should provide everything you need. If you are serious about Kalman filters you’ll need more."

[^ipynb-setup]:
    His book is written as a collection of `.ipynb` files, so to read it you can:
    - Download the notebooks from GitHub, set up a conda environment, run a local Jupyter server, and read the book from the local server (this is the recommended way).
    - Read a copy of the files hosted on nbviewer.org (this is usually slow or inaccessible due to rate limiting).
    - Read the PDF export of the book from Labbe's Google Drive (which loses all interactivity and sometimes does not exactly match the notebook source)

    At the time of Labbe's writing, this was the best option available for reactive notebooks. However, he also notes in his documentation, "this is admittedly a somewhat cumbersome interface to a book."

(about-publishing-architechture)=
## Publishing Architecture

% Publishing Architecture: intro, core, and conclusion
By using [jupyter-book-marimo](https://github.com/marimo-team/jupyter-book-marimo) to publish content to the web, this book can run interactive code in the browser without any downloads or configuration on the user end.
  
(about-sec-writing-principles)=
## Writing Principles

% Writing Principles: intro
In my pursuit of a middle ground between introduction and textbook, I've made the following notes-to-self:

- I like textbook writing because it uses well defined language and provides a more complete understanding of material (so those who have the prerequisite knowledge can get the most out of it).
- I like accessible writing because it can be understood with minimal prerequisite knowledge and is easier to read (so more people can get something out of it).

Therefore, my favorite writing (where the most people can get the most out of it) should:

1. Use well defined language
2. Provide a complete understanding
3. Require minimal prerequisite knowledge
4. Be concise and easy to read

The four subsections below make each principle precise.

% Writing Principles: core
(about-sec-definitions)=
### Definitions

- Provide precise definitions whenever a word's intended meaning is different or more specific than its colloquial one.
- Each definition of a word is a set of requirements which are necessary and sufficient[^necessary-sufficient] to be in the category labeled by the word:

::::{admonition icon=false} 📖 **Definition**
:::{glossary}
Definition
: (Of a word or symbol) a set of requirements which are necessary and sufficient to be in the category labeled by the word or symbol.
:::
::::

- If possible, define each word before it is used and only use it with exactly that meaning afterwards. If a formally defined word must be used before the definition is given, flag it with a footnote such as

    > Used informally here; [necessary and sufficient conditions](#ch1-sec-necessary-and-sufficient-conditions) are made precise in Chapter 1.

[^necessary-sufficient]: Used informally here; [necessary and sufficient conditions](#ch1-sec-necessary-and-sufficient-conditions) are made precise in Chapter 1.
  
(about-sec-understanding)=
### Understanding

- If possible, order concepts by dependency so that nothing is used before it is introduced. If, in some scenario, the reader's understanding would improve by referencing a future concept that is not worth fully introducing, this should be made explicit, such as

    > Not every subset of $\mathbb R$ is a {term}`borel set`.
- When it helps the reader, start with a concrete example, then generalize; intuition makes formalism feel motivated rather than arbitrary.
- Justify steps rather than asserting them. Include a derivation or proof when possible and link to one when it isn't.
- Make examples interactive, so readers can change an input and see the result.
- State assumptions and say what happens when they fail; a complete understanding includes knowing where a result stops being true.
  
(about-sec-prerequisites)=
### Prerequisites

- Assume minimal knowledge from the reader; it is preferable to build all concepts from the ground up.
- When a concept is not worth building from the ground up in the book, link to an external resource that does.
  
(about-sec-concision)=
### Concision

- Establish the key concept and its purpose up-front.
- Then, only include other concepts if they are part of the organizational hierarchy which the key concept is built on.
- Do so in as few words as possible while still being clear.
- It is important that concision is achieved through proper concept selection, organization, and wording, and not through imprecision, approximation, or assumption of knowlege.
  
(about-sec-writing-process)=
### Writing Process

% Writing Process: intro
This section assumes the four principles above, [directed graphs](https://en.wikipedia.org/wiki/Directed_graph) (nodes, edges, paths, cycles), [recursion](https://en.wikipedia.org/wiki/Recursion_(computer_science)), and [depth-first traversal](https://en.wikipedia.org/wiki/Depth-first_search).

Explaining a concept means deciding what else to explain, what to prove, and in what order. Decided by feel, each choice risks a *gap* (a step the reader cannot follow) or *clutter* (material that nothing uses).

This writing process takes a concept $C$ (the *target*) and a set $B$ of concepts the reader already holds (the *baseline*), and produces a text $T$ that *teaches* $C$ from $B$. A *step* of a text is a single definition, assertion, or inference in it. The *key property* of a concept is the result that makes it worth defining, and a text *covers* a concept when it defines the concept and states its key property. $T$ teaches $C$ from $B$ when it covers $C$ and is:

- *Grounded:* every step uses only what $B$ and the earlier text provide, and every claim is proved or cites a proof, so a reader holding $B$ can follow $T$ from start to finish.
- *Focused:* every concept $T$ covers, and every result it proves, serves to state, illustrate, or justify $C$ and its key property, directly or through other concepts $T$ covers.

Groundedness rules out gaps, and focus rules out clutter. On their own, the principles above can only be judged by feel. Here, well-defined language and justified steps become conditions of groundedness, minimal prerequisites becomes a rule for choosing $B$, and concision becomes focus; readability is left to judgment. A failure traces to a particular concept, dependency, or section, so it can be repaired where it starts. And plans for separate concepts combine into the plan for a larger text (shown in Plan), so the same process serves a section, a chapter, or a book.

The process has three stages, shown below. *Plan* builds the *concept DAG* $G$: a directed acyclic graph with a node for each concept the text must cover and an edge from each concept to the concepts it depends on (its *dependencies*, made precise in Plan), together with a specification of each concept and an order to write them in. *Draft* writes $T$ from $G$, one *section* per concept (made precise in Draft). *Edit* checks $T$ and repairs the errors it finds, returning to Plan when the fault lies in $G$. $B$ is an input to all three stages.

```{mermaid}
flowchart LR
    baseline(["Baseline <i>B</i>"]) --> process
    target(["Target <i>C</i>"]) --> process
    subgraph process["The writing process"]
        direction TB
        plan["<b>Plan</b><br>the concept DAG <i>G</i>"] -->|"<i>G</i>"| draft["<b>Draft</b><br>the text <i>T</i>"]
        draft -->|"<i>T</i>"| edit["<b>Edit</b><br>any errors"]
        edit -.->|"fault in <i>G</i>"| plan
    end
    process --> output(["<i>T</i>, which teaches<br><i>C</i> from <i>B</i>"])
```

*The three stages. Both inputs feed every stage; the dashed arrow returns to Plan when Edit traces an error to $G$.*

% Writing Process: body

(about-sec-writing-process-plan)=
#### Plan the Concept DAG

% Plan the Concept DAG: intro
Before anything is written, what must $T$ contain? Each concept needs the concepts that its definition, examples, and proofs use, and those need others in turn, down to what the reader already holds. Plan answers this for any $C$ and $B$ by building the concept DAG $G$. Its key property is that $G$ is finite and acyclic, every node is reachable from $C$, the draft order (defined below) puts every concept after its dependencies, and $G$ depends only on $C$ and $B$. So each concept can be written after everything it uses, each earns its place, and plans compose: the concept DAG for any concept in $G$ is part of $G$. With the whole text on one graph, a gap shows up as a concept the text uses but $G$ lacks, clutter as a node $C$ does not reach, and a circular definition as a cycle. Plan fixes $B$, then recursively specifies a concept, lists what it depends on, and plans each dependency until it reaches $B$; finally, it orders $G$.

% Plan the Concept DAG: core
**Step 0: fix $B$.** Take $B$ as small as the intended readers allow: whatever $B$ leaves out is planned and covered. $B$ must be *closed under dependency*, since a reader cannot hold a concept without the concepts its statement uses. In a *well-defined concept space*, every concept is defined, ultimately, from *primitive* concepts that are left undefined; a primitive has no definition to cover, so $B$ must contain every primitive that $C$ relies on. Link each concept in $B$ to a resource that explains it.

**Step 1: plan a concept $c$,** starting with $c = C$. Every choice in this step is made from $c$ and $B$ alone, never from what $c$'s dependents need.

- **1a. Specify** $c$:
  - its precise {term}`definition` $c_\text{def}$. If $c_\text{def}$ names an object ("*the* largest …"), it carries a proof *obligation*: the object exists and, if "the" is used, is unique.
  - its key property $P_c$ (one result or several), with the assumptions $P_c$ requires. If $c$ is itself a result (a theorem or lemma), $c_\text{def}$ is its statement and $P_c$ is that the statement holds.
  - an example $E_c$ in which $P_c$ is visible, if the statements of $c_\text{def}$ and $P_c$ alone would leave a reader unable to name an instance of $c$ or to see what $P_c$ lets them do. Prefer the $E_c$ that best shows this within a budget of concepts outside $B$. An example may be given in $T$ or linked; a linked example's concepts do not join $G$.
  - a counterexample $E'_c$ in which an assumption of $P_c$ fails, chosen by cost alone. If $P_c$ assumes nothing beyond $c_\text{def}$, use a *near miss* (an object that meets all but one requirement of $c_\text{def}$), or omit it.
- **1b. List** the dependencies of $c$. A concept $d$ is a *dependency* of $c$ (and $c$ a *dependent* of $d$) if $d$ occurs in what step 1a chose for $c$, in one or more of three roles:
  - *Definitional:* in $c_\text{def}$, or in the proof of its obligation.
  - *Motivational:* in $E_c$ or $E'_c$, or in checking that $P_c$ holds in $E_c$ and an assumption fails in $E'_c$.
  - *Justificational:* in the proof of $P_c$. If that proof would bring in many concepts, cite it instead: $T$ states $P_c$ with its assumptions and links to a proof, and the proof's concepts do not join $G$.

  Each edge records every role its dependency plays. If $c$ uses a result about $d$ other than $d_\text{def}$ and $P_d$, that result is a dependency of its own (a *lemma*, which depends on $d$); $P_d$ never grows to suit a dependent. A name whose definition carries no obligation, and which has no key property, is a *term* rather than a concept: it gets no node, the text defines it where it is first used, and the concepts its definition uses are dependencies of $c$.
- **1c. Drop** each dependency in $B$. This is the base case.
- **1d. Handle** each remaining dependency $d$. If $d$ is *in progress* (its planning has started but not finished, so $d$ leads back to $c$), the edge $c \to d$ would close a cycle. Break the cycle at one of its edges, with the fix for that edge's role: for a definitional edge, define the two concepts jointly as one node, define one first and make the other a result about it, or move one into $B$; for a justificational edge, change the proof or cite it; for a motivational edge, choose another example. A fix changes a specification in every plan that uses it. Then restart step 1 from $c = C$, keeping the plans of concepts whose specifications did not change. Otherwise, add the edge $c \to d$, and if $d$ is not yet in $G$, plan it by step 1 with $c = d$.

**Step 2: order $G$.** Traverse $G$ depth-first from $C$, visiting each concept's dependencies in a chosen order. A concept first reached from $c$ is a *child* of $c$, and these links form the *depth-first tree*. Listing each concept when the traversal finishes it (a post-order) gives the *draft order*. Discard any concept the traversal does not reach. The visit order is a choice: a concept shared by several dependents becomes the child of whichever is visited first, and the others refer back to it.

These steps give the key property.

- *Finite:* each concept has finitely many dependencies, and every chain of dependencies reaches $B$ after finitely many steps, because definitions bottom out in primitives, which step 0 puts in $B$. So $G$ is finite ([Kőnig's lemma](https://en.wikipedia.org/wiki/K%C5%91nig%27s_lemma)), and Plan finishes, provided it makes finitely many cycle fixes.
- *Acyclic:* step 1d plans each new dependency before its dependent finishes, so a concept's planning finishes only after everything reachable from it has been planned. If $G$ had a cycle, let $x$ be its first concept to be planned. Every other concept on the cycle is reachable from $x$, so the one with the edge back to $x$ is planned while $x$ is in progress, and step 1d does not add that edge.
- *Reachable:* step 2 keeps only concepts reached from $C$.
- *Ordered:* the traversal finishes a concept only after each of its dependencies has finished, since a dependency still in progress would lead back to it, which acyclicity rules out. So the draft order puts every concept after its dependencies.
- *Depends only on $C$ and $B$:* step 1 specifies each concept from the concept and $B$ alone, so a concept's dependencies, and hence everything reachable from it, are the same in every plan that contains it. So for any concept $d$ in $G$, the concept DAG for $d$ from $B$ is the part of $G$ reachable from $d$.

% Plan the Concept DAG: conclusion
Plan outputs the *plan*: $G$ with each concept's specification and each edge's roles, the depth-first tree, and the draft order. It says what $T$ must cover, why each concept is there, and what Draft may use when it writes each one. Because $G$ depends only on $C$ and $B$, plans compose: the concept DAG for a concept $D$ is $D$'s node and edges joined to the concept DAGs of its dependencies, so chapters planned separately join into the plan for a book. The join is acyclic, since a cycle through any concept would lie in that concept's own DAG. Plan is only as complete as its dependency lists: a use the writer overlooks is invisible in $G$, which is why Edit checks every step.

```{mermaid}
flowchart TB
    input(["Target <i>C</i>"]) --> fixb
    fixb["<b>0.</b> Fix <i>B</i>: what readers hold,<br>closed under dependency,<br>with every primitive <i>C</i> uses"] -->|"<i>c</i> = <i>C</i>"| specify
    specify["<b>1a.</b> Specify <i>c</i>: <i>c</i><sub>def</sub>,<br><i>P</i><sub><i>c</i></sub> with its assumptions,<br>any examples"] --> list
    list["<b>1b.</b> List the dependencies<br>of <i>c</i> and their roles"] --> drop
    drop["<b>1c.</b> Drop the dependencies in <i>B</i>"] --> cycle
    cycle{"<b>1d.</b> Is one<br>in progress?"}
    cycle -->|"yes"| fix["Break the cycle at one edge,<br>then restart with <i>c</i> = <i>C</i>"]
    fix --> specify
    cycle -->|"no"| recurse[["Add an edge <i>c</i> → <i>d</i> for each,<br>and plan each new <i>d</i> by step 1"]]
    recurse -->|"once <i>C</i> is planned"| order
    order["<b>2.</b> Traverse <i>G</i> depth-first from <i>C</i>,<br>keep the tree and draft order,<br>discard unreached concepts"] --> output(["The plan: <i>G</i>, specifications,<br>tree, and draft order"])
```

*Plan, step by step. The double-bordered box runs step 1 on each new dependency before continuing.*

(about-sec-writing-process-draft)=
#### Draft the Text

% Draft the Text: intro
A reader should never meet a concept before the concepts it uses, and should always know why they are reading what is in front of them. Draft writes $T$ from the plan so that both hold: one *section* for each concept in $G$, nested as the depth-first tree, each opening with what its concept is for and holding the sections of its concept's children before the concept's own definition and proof. Its key property is that the section for a concept $c$ covers exactly the concepts reachable from $c$ that the reader still lacks, all before $c$'s definition and proof. The rest of this section describes the reader each section is written for and the four parts of a section, then proves the key property.

% Draft the Text: core
The section for a concept $c$ is written for a reader who holds $B_c$: $B$ together with every concept the text has covered and every term it has defined before the section begins (so $B_C = B$). It has four parts, in order, each as short as its job allows:

- *Introduction,* using only $B_c$ (flag any other term as informal). It does four jobs, which need not be separate:
  - *Hook:* show why $c$ is worth learning, stating $E_c$ informally if $T$ gives one.
  - *Concept:* state what $c$ is, as precisely as $B_c$ allows; if $c_\text{def}$ needs a dependency outside $B_c$, give an informal version here. In the section for $C$, also declare $B$ with its links.
  - *Motivation:* say what $P_c$ lets the reader do.
  - *Preview:* say which children follow and how they combine to give $c$ (vacuous if there are none).
- *Body:* the sections of $c$'s children, in draft order, each by this same template.
- *Core:* $c_\text{def}$ stated formally, with the proof of any obligation it carries, and $P_c$ stated with its assumptions and proved (or cited, if the plan cites the proof).
- *Conclusion.* It does four jobs, which again need not be separate:
  - *Purpose:* resolve $E_c$ using $c_\text{def}$ and $P_c$, or point to $E_c$ if it is linked (vacuous without $E_c$).
  - *Summary:* restate $c_\text{def}$ and $P_c$ with its assumptions, which is exactly what dependents may use.
  - *Remotivation:* say what $c$'s parent in the depth-first tree uses from $c$ (for $C$, what the reader can now do).
  - *Closing remarks:* show $E'_c$ and what happens there.

Define each term where $T$ first uses it; later sections may use it freely. Make examples interactive where possible. The nesting is logical: when headings would grow too deep, a section's core and conclusion can go under a heading of their own after its children.

Every concept reachable from $c$ is covered by the end of $c$'s body. The traversal finishes $c$ only after each of $c$'s dependencies has finished (shown in Plan), so, by induction along the draft order, only after everything reachable from $c$ has finished. A concept that finished before $c$'s section began is in $B_c$; the rest finish, and so are written, inside $c$'s body. Conversely, every concept in $c$'s body is a descendant of $c$ in the depth-first tree, so it is reachable from $c$. So the section for $c$ covers exactly the concepts reachable from $c$ that $B_c$ lacks, and its core can use every dependency of $c$.

% Draft the Text: conclusion
Draft outputs $T$: one section per concept in $G$, nested as the depth-first tree, each with an introduction, body, core, and conclusion. Edit checks $T$ against this layout and against the plan. Draft secures order, not correctness: a section can still use something $G$ does not list, and following the template does not make a step correct or clear.

```{mermaid}
flowchart TB
    input(["The plan and <i>B</i>"]) -->|"<i>c</i> = <i>C</i>"| reader
    reader["Set <i>B</i><sub><i>c</i></sub>: <i>B</i> and everything<br>covered so far"] --> intro
    intro["<b>Introduction</b>, using only <i>B</i><sub><i>c</i></sub>:<br>hook, concept, motivation, preview"] --> body
    body[["<b>Body:</b> a section for each<br>child of <i>c</i>, in draft order"]] --> core
    core["<b>Core:</b> <i>c</i><sub>def</sub> and its obligation,<br><i>P</i><sub><i>c</i></sub> with assumptions and proof"] --> concl
    concl["<b>Conclusion:</b> purpose, summary,<br>remotivation, closing remarks"] -->|"once <i>C</i> is written"| output(["The text <i>T</i>"])
```

*Draft, for the section of one concept $c$. The double-bordered box writes each child's section by these same steps before continuing.*

(about-sec-writing-process-edit)=
#### Edit Any Errors

% Edit Any Errors: intro
Draft follows the plan, yet a reader holding $B$ can still get stuck: a proof may lean on a fact that no section covers, or a section may prove something nothing uses. Edit finds such failures with six checks and repairs each *error* (a failed check) at its source. Its key property is that if no check fails, $T$ teaches $C$ from $B$ (proved in the conclusion of the writing process). The checks come first, then the repairs.

% Edit Any Errors: core
**Find errors.** Run these checks on every section; in the section for a concept $c$:

*Groundedness:* can a reader holding $B_c$ follow it?

- *Terms:* every concept and term is in $B$ or defined before it is used (or flagged as informal), and keeps exactly its defined meaning.
- *Claims:* every claim is proved in $T$ or cites a proof, and states the assumptions it needs.
- *Steps:* every step uses only $B$, terms already defined, the section's earlier steps, and the definitions and key properties of $c$'s dependencies that are already covered.

*Focus:* does everything serve $C$?

- *Use:* every dependency listed for $c$ is used in the section, in each role it was listed for.
- *Relevance:* every result the section proves is the obligation of $c_\text{def}$, $P_c$, or part of the proof of one of them or of the check of an example.
- *Coverage:* the section is for a node of $G$ that has no other section, it sits where the depth-first tree puts it, and its four parts do their jobs. Also check once that every node of $G$ has a section.

A section that passes Terms, Claims, and Steps is *self-contained*; one that passes Use and Relevance is *tight*.

**Repair errors.** Trace each error to its source. If the plan is at fault (a missing or unused dependency, a baseline that assumes too much, a cycle), fix the plan: re-run step 1 for the concepts that change and step 2 for the order, then redraft the sections that change. If a section departs from the plan, redraft it. Then check again, and repeat until no check fails.

% Edit Any Errors: conclusion
Edit outputs a text with no undefined term, unjustified claim, unfollowable step, unused dependency, irrelevant result, or missing, extra, or misplaced section. Together with Plan's key property, these six conditions are exactly the hypotheses of the guarantee proved next. Edit is only as good as its checker, and it assumes the repairs eventually stop. Whether a step uses only what it may must be judged by someone reading as if they held exactly $B_c$; a writer, who knows more, fills gaps without noticing, so a real reader at $B$ is the best test.

```{mermaid}
flowchart TB
    input(["<i>T</i>, the plan, and <i>B</i>"]) --> check
    check["Run the six checks<br><b>grounded:</b> Terms, Claims, Steps<br><b>focused:</b> Use, Relevance, Coverage"] --> errors
    errors{"Any<br>errors?"} -->|"no"| output(["<i>T</i> teaches<br><i>C</i> from <i>B</i>"])
    errors -->|"yes"| fault{"Is the plan<br>at fault?"}
    fault -->|"yes"| replan["Fix the plan and re-run<br>Plan for what changes"]
    replan --> redraft["Redraft the sections<br>that change"]
    fault -->|"no"| redraft
    redraft -->|"check again"| check
```

*Edit. The loop repeats until a pass finds no errors.*

---

% Writing Process: core
*Definition.* The writing process on $(C, B)$ runs Plan to get the plan, Draft to write $T$ from it, and Edit to check $T$ and repair its errors, in that order.

*Key property.*

1. *Guarantee.* Suppose (i) $G$ is acyclic and every node is reachable from $C$, (ii) $T$ passes Coverage, and every section is (iii) self-contained and (iv) tight. Then $T$ teaches $C$ from $B$.
2. *Self-similarity.* Each section of such a text teaches its concept $c$ from $B_c$, and the concept DAG for any concept $d$ in $G$ is the part of $G$ reachable from $d$.

Plan's key property gives (i), and Edit's checks give (ii) to (iv).

*Proof.* Grounded: every step of $T$ lies in some section, and by Steps it uses only $B$, terms defined earlier, earlier steps of its section, and the definitions and key properties of concepts already covered, all of which the earlier text provides; by Claims, every claim is proved or cites a proof. Focused: by Coverage, every concept $T$ covers is a node of $G$, so by (i) a chain $C = c_0 \to c_1 \to \cdots \to c_k$ reaches it. By Use, each $c_{i+1}$ serves to state, illustrate, or justify $c_i$ in the section for $c_i$, so $c_k$ serves $C$ through the chain; by Relevance, every result a section proves serves its concept, and so serves $C$ the same way. Coverage also gives the section for $C$, whose core states $C$'s definition and key property, so $T$ covers $C$. Self-similarity: by Draft's key property, the section for $c$ covers exactly the concepts reachable from $c$ that $B_c$ lacks, so the same argument, with $c$ in place of $C$ and $B_c$ in place of $B$, shows that the section teaches $c$ from $B_c$. The second half is the last part of Plan's key property. $\square$

% Writing Process: conclusion
To see the process run on a small example, see the [worked example](#about-sec-writing-process-example).

In summary, the writing process turns a concept and a baseline into a grounded and focused text: it plans everything the concept depends on down to the baseline, writes each concept after what it depends on, and removes six kinds of error.

With it, judgment is confined to a few named choices: each concept's specification, which proofs and examples to cite rather than give, the example budget, and the visit order. Everything that follows from those choices is checked. And because concept DAGs compose, the same steps plan, draft, and edit a section, a chapter, or a book.

The guarantee has assumptions. It serves readers who hold $B$: a reader missing part of $B$ must follow its links, or the text must be re-planned with a smaller $B$, which adds what was removed to $G$. It assumes the dependency lists are complete, which Edit can only probe by reading as someone who holds exactly $B$, and that planning and editing finish. And it concerns what each step relies on, not whether a step is correct or clearly written.

(about-sec-writing-process-example)=
### Writing Process: Worked Example

This section runs the [writing process](#about-sec-writing-process) on a small target: *Euclid's lemma*, which says that if a prime $p$ divides $ab$, then $p$ divides $a$ or $b$. The baseline is $B = \{\!$ integers with their arithmetic and order, induction, the well-ordering principle $\!\}$, where the well-ordering principle says that every nonempty set of natural numbers has a least element.

**Plan.** Step 1 finds four terms and four concepts. The terms are: $d$ *divides* $a$, written $d \mid a$, if $a = dk$ for some integer $k$; a *common divisor* of $a$ and $b$ divides both; a *prime* is an integer $p > 1$ whose only positive divisors are 1 and $p$; and an *integer combination* of $a$ and $b$ is a number $ax + by$ with integers $x$ and $y$. None carries an obligation or a key property. The concepts are:

| Concept | Specification | Dependencies |
|---|---|---|
| Euclid's lemma (a result) | The statement above, assuming $p$ is prime. Proof: if $p \nmid a$, then $\gcd(p, a) = 1$, since $p$'s only positive divisors are 1 and $p$; so by Bézout's identity $1 = px + ay$. Then $b = pbx + aby$, and $p$ divides both terms. $E'$, a near miss: 6 is not prime, and $6 \mid 4 \cdot 9$, but $6 \nmid 4$ and $6 \nmid 9$. | gcd, Bézout's identity (justificational) |
| Bézout's identity (a result) | For $a$ and $b$ not both 0, $\gcd(a, b)$ is an integer combination of $a$ and $b$. Proof: let $s$ be the least positive combination, which exists by well-ordering since $a \cdot a + b \cdot b > 0$. Dividing $a$ by $s$ leaves a remainder that is a smaller nonnegative combination, so it is 0 and $s \mid a$; likewise $s \mid b$, so $s \le \gcd(a, b)$. And $\gcd(a, b)$ divides every combination, so $\gcd(a, b) \le s$. | gcd (definitional), division with remainder (justificational) |
| gcd | $\gcd(a, b)$ is the largest common divisor of $a$ and $b$, which are not both 0. Obligation: it exists, since 1 is a common divisor and none exceeds $\max(\lvert a \rvert, \lvert b \rvert)$. $P$: every common divisor divides it, proved by repeated division with remainder (the Euclidean algorithm). $E'$, a near miss: $\gcd(0, 0)$ does not exist, since every integer divides 0. | division with remainder (justificational) |
| Division with remainder (a result) | For integers $a$ and $b > 0$, there are unique integers $q$ and $r$ with $a = qb + r$ and $0 \le r < b$. Proof: by well-ordering. $E'$, a near miss: for $b = 0$, no such $r$ exists. | none outside $B$ |

**Step 2.** Visiting gcd before Bézout's identity gives the depth-first tree below (solid edges) and the draft order: division with remainder, gcd, Bézout's identity, Euclid's lemma. Bézout's identity refers back to the two concepts covered inside the gcd section (dashed edges). Visiting Bézout's identity first, then gcd, gives the same draft order but nests each section inside the next.

```{mermaid}
flowchart TB
    lemma["Euclid's lemma"] -->|"just."| gcd["gcd"]
    lemma -->|"just."| bezout["Bézout's identity"]
    gcd -->|"just."| division["Division with<br>remainder"]
    bezout -.->|"def."| gcd
    bezout -.->|"just."| division
```

*The concept DAG, with each edge labelled by its role (definitional or justificational). Solid edges form the depth-first tree.*

**Draft.** The sections nest as the tree:

- Euclid's lemma: introduction
  - gcd: introduction
    - Division with remainder: introduction, core, conclusion
  - gcd: core, conclusion
  - Bézout's identity: introduction, core, conclusion
- Euclid's lemma: core, conclusion

The gcd section proves gcd's key property even though nothing else in $G$ uses it: a specification does not depend on its dependents, which is what lets plans compose.

**Edit.** Suppose the gcd section proves its key property in one line: by Bézout's identity, $\gcd(a, b) = ax + by$, and every common divisor of $a$ and $b$ divides $ax + by$. *Steps* flags this, because Bézout's identity is not a dependency of gcd and is not yet covered. Repairing the plan by adding the edge from gcd to Bézout's identity would close a cycle, since Bézout's identity depends on gcd, and the fix for a justificational edge is to change the proof. So the section is redrafted to use the Euclidean algorithm, as planned, and the checks pass.

