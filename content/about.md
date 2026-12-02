---
title: About
description: "About the book"
label: about
---
  
My goal for this project was to write an intuitive (and mostly rigorous) guide to Kalman filtering. I was inspired by *Kalman and Bayesian Filters in Python* [@labbe_kalman_filters], a fantastic book by Roger Labbe. However, I wanted to do a couple of things differently:

1. While simplified language made his book more appoachable, I was sometimes left wanting a more precise understanding of how the terms were defined[^introductory]. However, I did not yet have the prerequisite understanding to fully grasp formal textbooks such as BISHOP. I wanted something to bridge this gap with more precision, but requiring less prerequisite knowledge.

2. I found the setup slightly inconvenient for interactive reading[^ipynb-setup]. I wanted and interactive resource that worked right away in the browser, with no downloads or configuration needed.

Therefore, most of my decisions for structuring this book fell into two categories: writing principles and writing principles.

[^introductory]: His goal was to make a simplified, introductory text. As Labbe states in his preface: "If you are a hobbyist this book should provide everything you need. If you are serious about Kalman filters you’ll need more."

[^ipynb-setup]:
    His book is written as a collection of `.ipynb` files, so to read it you can:
    - Download the notebooks from GitHub, set up a conda environment, run a local Jupyter server, and read the book from the local server (this is the recommended way).
    - Read a copy of the files hosted on nbviewer.org (this is usually slow or inaccessible due to rate limiting).
    - Read the PDF export of the book from Labbe's Google Drive (which loses all interactivity and sometimes does not exactly match the notebook source)

    At the time of Labbe's writing, this was the best option available for reactive notebooks. However, he also notes in his documentation, "this is admittedly a somewhat cumbersome interface to a book."

    To get around this, I have also created a [fork of his book](https://github.com/babetCode/Kalman-and-Bayesian-Filters-in-Python) on GitHub which
    - Includes a `pyproject.toml` file, so that if you have [uv](https://docs.astral.sh/uv/) installed you can run the book immediately with a single command.
    - Publishes the `.ipynb` files to a [jupyter-book](https://jupyterbook.org/) so that you can read on the web without downloading (not interactive, but I prefer it to the PDF).
  
(about-sec-writing-principles)=
## Writing Principles

In my pursuit of a middle ground between introduction and textbook, I've made the following notes-to-self:

- I like textbook writing because it uses well defined language and provides a more complete understanding of material (so those who have the prerequisite knowledge can get the most out of it).
- I like accessible writing because it can be understood with minimal prerequisite knowledge and is easier to read (so more people can get something out of it).

Therefore, my favorite writing (where the most people can get the most out of it) should:

1. Use well defined language
2. Provide a complete understanding
3. Require minimal prerequisite knowledge
4. Be concise and easy to read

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

    > Not every subset of $\mathbb R$ is a {term}`borel set`."
- When possible, start with a concrete example, then generalize; intuition makes formalism feel motivated rather than arbitrary.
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
This section assumes the four principles above, directed graphs (nodes, edges, paths, cycles), recursion, and depth-first traversal.

Suppose you want to teach the greatest common divisor of two natural numbers (the largest natural number dividing both) to a reader who knows multiplication and induction. Should you explain division with remainder ($a = qb + r$ with $r < b$)? Should you prove that every common divisor divides the greatest? Without a method these are judgment calls, and a wrong call leaves a *gap* (a step the reader cannot follow) or *clutter* (an explanation nothing uses).

This writing process takes a concept $C$ (called the *target*) and a group of concepts $B$ which a reader is assumed to already understand (called the *baseline* or *prerequisite*), and produces a text $T$ that *teaches* $C$ from $B$. (Link each concept in $B$ to a resource that teaches it, for readers who lack it.) $T$ teaches $C$ from $B$ when it covers $C$ and its *key property*, the result that makes $C$ worth defining (for the greatest common divisor: every common divisor divides it), and is:

- *Sufficient:* every step, up to the definition of $C$ and its key property, uses only what $B$ and the earlier text provide, so a reader holding $B$ can follow $T$ from start to finish.
- *Necessary:* every concept $T$ teaches is used, directly or through other concepts $T$ teaches, to state, illustrate, or justify $C$ and its key property.

Sufficiency rules out gaps and necessity rules out clutter. The principles above say what good writing is, but on their own they can only be judged by feel; here each becomes a checkable condition (sufficiency covers well-defined language, complete understanding, and declared prerequisites, and necessity covers concision), and a failure traces to a particular part of the plan, so repairs are local. And each section of such a text is itself such a text, so the same process applies from a section to a whole book (shown in the conclusion).

The process has three stages. Each arrow in the chart shows what is passed on, and $B$ travels with every stage because each needs it.

*Plan* produces the *concept DAG* $G$: a directed acyclic graph with a node for each concept the text must teach and an edge from each concept to the concepts it depends on (its *dependencies*, made precise in Plan). *Draft* writes $T$ from $G$. *Edit* tests $T$ against the goal above and against $G$, and repairs the errors it finds. Plan and Draft each work through what $C$ depends on, then what those depend on, and so on down to $B$. The stages run once each, in order, though Edit may repair $G$ and redraft the parts of $T$ that change.

#### Plan the Concept DAG

% Plan the Concept DAG: intro
Before writing about the greatest common divisor, what must $T$ contain? The proof that every common divisor divides it needs division with remainder, which the reader lacks, and nothing else is missing. Plan answers this for any $C$ and $B$ by building the concept DAG $G$. A concept $d$ is a *dependency* of a concept $c$ (and $c$ a *dependent* of $d$) if the reader needs $d$ to follow $c$'s definition, its examples, or the proof of its key property. $G$ has a node for $C$ and for each concept outside $B$ that $C$ depends on, directly or through others, and an edge $c \to d$ whenever $d$ is a dependency of $c$.

Plan's key property is that $G$ is acyclic and every node is reachable from $C$ (shown below), so the concepts can be ordered with each after everything it depends on, and each earns its place. With the whole text on one graph, a gap is a concept the text uses but $G$ lacks, clutter is a node that $C$ does not reach, and a circular definition is a cycle; otherwise each would surface only on rereading. Plan is recursive: it specifies a concept, lists what it depends on, and plans each dependency, stopping at concepts in $B$. It then orders $G$ and settles its invariants.

% Plan the Concept DAG: body 1
**Step 1: plan a concept $c$,** starting with $c = C$.

- **1a. Specify** $c$:
  - its precise {term}`definition` $c_\text{def}$;
  - its key property $P_c$, the result that makes $c$ worth defining, and the assumptions $P_c$ requires;
  - an example $E_c$ in which $P_c$ is visible, and a counterexample $E'_c$ in which an assumption of $P_c$ fails. Prefer the $E_c$ that best shows what $P_c$ lets the reader do, within a budget of concepts outside $B$; if none fits, take the cheapest and state $P_c$'s significance when $c$ is introduced. Choose $E'_c$ by cost alone.
- **1b. List** the dependencies of $c$, of three kinds:
  - *Definitional:* needed to state $c_\text{def}$.
  - *Motivational:* needed to state $E_c$ and $E'_c$ and to verify that $P_c$ holds in $E_c$ and an assumption fails in $E'_c$.
  - *Justificational:* needed to prove $P_c$. If the proof would add many concepts, link to it instead: $T$ states $P_c$ with its assumptions and cites the proof, and none of the proof's concepts join $G$.

  A name that only abbreviates something expressible from $B$ and the other listed concepts is a *term*, not a concept. Define it inline where it is first used, and count what it relies on as dependencies of $c$.
- **1c. Drop** each dependency that is in $B$. This is the base case: nothing in $B$ is planned.
- **1d. Handle** each remaining dependency $d$. If $d$ is *in progress* (its planning started and has not finished because it led here), $G$ has a cycle. Fix a definitional cycle by defining the concepts jointly as one node, by defining one first and demoting the other to a theorem, or by moving one into $B$. Fix a justificational cycle by restructuring the proof or linking to it. Fix a motivational cycle by choosing a different example. Otherwise add the edge $c \to d$, and if $d$ is not yet in $G$, plan it by repeating step 1 with $c = d$.

% Plan the Concept DAG: body 2
**Step 2: order $G$.** Traverse $G$ depth-first from $C$, listing each concept after everything it depends on (a post-order). The result is the *draft order*, in which every concept follows its dependencies. Visit dependencies in whatever order puts each shared concept under the dependent that relies on it most; the others refer back to it.

% Plan the Concept DAG: body 3
**Step 3: settle the invariants.** Every node must be reachable from $C$ along edges, and each $P_d$ must include everything its dependents use from $d$. Remove any unreachable node. If some $P_d$ must grow, extend it and re-plan $d$ (step 1 with $c = d$), counting every concept that depends on $d$, directly or through others, as in progress. Repeat after any later change to the plan.

% Plan the Concept DAG: body 4
These steps give the key property. A node is added only as a dependency of a node already in $G$, so it is reachable from $C$. Step 1d stops at any dependency in progress, so no cycle is completed. Step 3 restores reachability after changes, and by counting every dependent of $d$ as in progress it keeps a re-plan from closing a cycle. An acyclic $G$ has a draft order, and step 2 finds one.

% Plan the Concept DAG: conclusion
For the greatest common divisor with $B = \{$natural numbers, multiplication, induction$\}$, step 1a gives: $c_\text{def}$, the largest natural number dividing both $a$ and $b$ (not both zero); $P$, every common divisor divides it; $E$, $\gcd(12, 18) = 6$, where 1, 2, 3, 6 all divide 6; $E'$, $\gcd(0, 0)$, which does not exist because every number divides 0. Step 1b finds one dependency, division with remainder (justificational), whose own proof needs only induction. "Divides" and "common divisor" abbreviate statements about multiplication, so they are terms. So $G$ is gcd $\to$ division with remainder, and the draft order is division with remainder, then gcd.

Plan outputs $G$ with each node's specification, in draft order: what $T$ must teach, why each concept is there, and what Draft may use when it writes each one. It is only as complete as its dependency lists: a dependency the writer overlooks is invisible in $G$, and Edit looks for exactly such omissions.

#### Draft the Text

% Draft the Text: intro
Plan says what $T$ must contain and in what order; Draft writes it, as one *section* for each node of $G$, each opening with its purpose. Because every dependency is written before the concept that needs it, a section can use whatever its dependencies establish, and because each section opens with its purpose, the reader always knows why they are reading it. A section has an introduction, a body, and a conclusion, and the body holds the sections of the dependencies not yet written, so Draft recurses through $G$ in draft order.

% Draft the Text: body 1
The section for a concept $c$ is written for a reader who holds $B_c$: $B$ together with everything written before the section begins (so $B_c = B$ for $C$). Its *core* is $c_\text{def}$ stated formally, together with $P_c$ stated with its assumptions and proved (or cited, if the plan linked the proof). The core uses $c$'s dependencies, so it comes after their sections. The section has three parts, each as short as its job allows:

- *Introduction* (using only $B_c$; flag any other term). It does four jobs, which need not be separate: if the statement of $c$ already shows why it matters and its parts mirror the body, one sentence can do all four.
  - *Hook:* state $E_c$ informally, to show why $c$ is worth learning.
  - *Concept:* state what $c$ is, as precisely as $B_c$ allows; if $c_\text{def}$ needs a dependency, give an informal version here and the formal one in the core. In the section for $C$, also declare $B$, linking each of its concepts to a resource that teaches it.
  - *Motivation:* say what $P_c$ lets the reader do.
  - *Preview:* say which dependencies are written next and how they combine to give $c$ (vacuous if there are none).
- *Body:* the sections of $c$'s dependencies not yet written, in draft order, each by this same template. If there are none, the body is the core.
- *Conclusion:* if $c$ has dependencies, it opens with the core. It then does four jobs, which again need not be separate:
  - *Purpose:* resolve $E_c$ using $c_\text{def}$ and $P_c$.
  - *Summary:* restate $c_\text{def}$ and $P_c$ with its assumptions, which is exactly what dependents may use.
  - *Remotivation:* say what depends on $c$ and what it uses (for $C$, what the reader can now do).
  - *Closing remarks:* show $E'_c$, where an assumption of $P_c$ fails, and what happens then.

% Draft the Text: body 2
Every dependency of $c$ is written before $c$'s core, either earlier in the text or inside $c$'s body (a consequence of draft order), so everything the core needs is already there when it is reached. Make examples interactive where possible.

% Draft the Text: conclusion
For the greatest common divisor, Draft writes division with remainder first. Its introduction asks whether 17 sweets can be shared equally among 5 people, and how many are left over. Its body is the core: for $b > 0$, every $a$ has a unique quotient $q$ and remainder $r < b$ with $a = qb + r$, proved by induction. Its conclusion resolves the sweets ($17 = 3 \cdot 5 + 2$) and shows that $b = 0$ fails. The gcd section wraps it: its introduction previews the dependency, and its conclusion opens with the proof of the key property, which cites it.

Draft outputs $T$: one section per node, in draft order, each following the template. Whether $T$ really has the properties it should is what Edit tests. Draft secures order, not completeness: a section can still use something $G$ does not list, and following the template does not make a step correct or well explained.

#### Edit Any Errors

% Edit Any Errors: intro
Draft followed the plan, yet a reader holding $B$ can still be stuck: suppose the proof of the greatest common divisor's key property says "by prime factorization", which no section introduces. Edit tests $T$ against the goal (sufficiency and necessity) and against $G$, and repairs each *error*, a failure of one of five checks. If no check fails, $T$ teaches $C$ from $B$ (proved in the conclusion of the writing process); a failure points to a node, an edge, or a section, so the repair is local.

% Edit Any Errors: body 1
**Find errors.** Run these five checks on $T$.

*Sufficiency:* can a reader holding $B$ follow $T$?

- *Terms:* every concept and term is in $B$ or defined before it is used (or flagged as informal), and keeps exactly its defined meaning.
- *Claims:* every claim is proved in $T$ or linked to a proof, and states the assumptions it needs.
- *Steps:* every step uses only what $B$, the section's own earlier steps, and the definitions and key properties of the concept's dependencies provide.

*Necessity:* is anything superfluous?

- *Use:* every dependency listed for a concept is used in that concept's section, in the role it was listed for.
- *Coverage:* every node of $G$ has exactly one section, in draft order, whose introduction and conclusion each do all four of their jobs, and every section is a node of $G$.

% Edit Any Errors: body 2
**Repair errors.** Trace each error to its source. If the plan is at fault (a missing or unused dependency, an overstated baseline, a cycle), edit $G$ and redraft the sections that change. If a section departs from $G$, redraft it. Then test again, and repeat until no check fails. What remains is $T$.

% Edit Any Errors: conclusion
In the example, *Terms* flags "prime factorization". Either the plan missed a concept, so $G$ gains a node, or the section departs from the plan, so the proof is redrafted using division with remainder, which is already in $G$. Redrafting is cheaper here, and the checks then pass.

Edit's payoff is a text with no undefined term, unjustified claim, unfollowable step, unused dependency, or missing or extra section. These five conditions, together with Plan's invariants, are exactly the hypotheses of the guarantee proved in the conclusion. Edit is only as good as its checker: whether a step uses only what $B$ and the dependencies provide must be judged by someone reading as if they held exactly $B$, and a writer, who knows more, fills gaps without noticing. A real reader at $B$ is the best test.

---

% Writing Process: conclusion
*Definition.* The writing process on $(C, B)$ runs Plan to get $G$, Draft to write $T$ from $G$ and $B$, and Edit to test $T$ and repair its errors, in that order.

*Key property.* Suppose (i) $G$ is acyclic and every node is reachable from $C$; (ii) each section is *complete*, using only what $B$, its own earlier steps, and the definitions and key properties of its dependencies provide, and *tight*, using each of those dependencies in its listed role; and (iii) $T$ has exactly one section per node of $G$, in draft order. Then $T$ teaches $C$ from $B$. Plan's invariants establish (i), and Edit's five checks establish (ii) and (iii).

*Proof.* Sufficient: go through the sections in draft order. The section for $c$ is complete, so it uses only what $B$ and the definitions and key properties of its dependencies provide. Each dependency's section comes earlier, because an acyclic $G$ has a draft order, and by then it has established that definition and key property. So every step uses only what $B$ and the earlier text provide. Necessary: each section is for a node reachable from $C$ (i), so a chain $C = c_0 \to c_1 \to \cdots \to c_k$ ends at it. By tightness each $c_{i+1}$ is used in the section for $c_i$ to state, illustrate, or justify $c_i$, so the last concept is used, through the others, to state, illustrate, or justify $C$ and its key property. $\square$

The same argument holds for every section. The concepts written inside the section for $c$ are exactly those reachable from $c$ that are not in $B_c$ (a property of depth-first post-order). So that section is the output of the process with target $c$ and baseline $B_c$, and it satisfies (i) to (iii) for them. Hence each section teaches its concept from $B_c$, and a finished text for $(C, B)$ can be the section for $C$ in a larger text whose plan has $C$ as a node, provided that text reaches $C$ with baseline $B$ and uses $C$ only through its definition and the key property $T$ proves. (With a different baseline, run the process again for $C$.)

Back to the opening: for the greatest common divisor, Plan found two concepts, Draft wrote division with remainder before the gcd, and Edit would catch a stray appeal to prime factorization. The plan, not taste, settles the opening judgment calls. Division with remainder is taught because the proof of the key property needs it and the baseline lacks it. The proof is included because the key property is the point.

In summary, the writing process turns a concept and a baseline into a sufficient and necessary text: it plans everything the concept depends on down to the baseline, writes it in an order that puts each concept after what it depends on, and removes five kinds of error. Because every section is itself such a text, the same steps plan a section, a chapter, or a book, and a finished book can be one node in a larger plan.

The guarantee has assumptions. It serves readers who hold $B$: a reader who lacks multiplication cannot start the gcd text, and the remedy is to re-plan with a smaller $B$, which adds multiplication to $G$. It assumes the dependency lists are complete, which Edit can only probe by reading as someone who holds exactly $B$. And it concerns what each step relies on, not whether a step is correct or clearly explained.

```{mermaid}
flowchart
    %% Dashed arrows and double-bordered boxes are recursive calls: repeat the stage's steps for the new concept.
    baseline(["Baseline<br>knowledge <i>B</i>"]) -->|"<i>B</i>"| select
    target(["Target concept <i>C</i>"]) -->|"<i>C</i>"| select
    subgraph writingprocess["<b>Writing Process</b>"]
        subgraph plan["<b>Stage 1:</b> Plan the concept DAG <i>G</i>"]
            select("Select the current<br>concept <i>c</i><br>(starting with <i>C</i>)") -->|"<i>c</i>"| specify("Specify the precise<br>definition <i>c</i><sub><i>def</i></sub> of <i>c</i>")
            %% Step 1a: specify c
            specify -->|"<i>c</i><sub><i>def</i></sub>"| property("Select the key property <i>P</i><sub><i>c</i></sub><br>and the assumptions it requires")
            property -->|"<i>P</i><sub><i>c</i></sub>"| examples("Select an example <i>E</i><sub><i>c</i></sub> where <i>P</i><sub><i>c</i></sub> is visible<br>and a counterexample <i>E′</i><sub><i>c</i></sub><br>where an assumption of <i>P</i><sub><i>c</i></sub> fails")
            %% Step 1b: list the dependencies of c
            examples -->|"<i>E</i><sub><i>c</i></sub>, <i>E′</i><sub><i>c</i></sub>"| listdeps("List the definitional, motivational,<br>and justificational<br>dependencies of <i>c</i>")
            %% Step 1c: drop the dependencies in B
            listdeps -->|"dependencies of <i>c</i>"| dropb("Drop each dependency in <i>B</i><br>(the base case)")
            %% Step 1d: handle each remaining dependency
            dropb -->|"remaining<br>dependencies"| cycle{"Is a remaining<br>dependency <i>d</i><br>in progress?"}
            cycle -->|"no"| addedges("Add the edge <i>c</i> → <i>d</i> for each<br>remaining dependency <i>d</i>")
            addedges -->|"<i>d</i>"| recurse[["Plan each <i>d</i><br>not yet in <i>G</i>"]]
            recurse -.->|"repeat with<br><i>c</i> = <i>d</i>"| select
            cycle -->|"yes: cycle"| fix("Fix the cycle")
            fix -->|"revised plan"| select
            %% Step 2: order G
            recurse -->|"<i>G</i><br>(once <i>C</i> is planned)"| postorder("Order <i>G</i> by a depth-first<br>post-order from <i>C</i><br>(the draft order)")
            %% Step 3: settle the invariants
            postorder -->|"<i>G</i>, draft order"| settle("Settle the invariants:<br>remove nodes unreachable from <i>C</i>,<br>and extend each <i>P</i><sub><i>d</i></sub> to cover<br>what its dependents use from <i>d</i>")
            settle -.->|"if <i>P</i><sub><i>d</i></sub> grew:<br>repeat with <i>c</i> = <i>d</i>"| select
        end
        settle -->|<i>G</i>| pick
        subgraph draft["<b>Stage 2:</b> Draft the text <i>T</i>"]
            pick("Select the current<br>concept <i>c</i><br>(starting with <i>C</i>)") -->|"<i>c</i>"| base("Set <i>B</i><sub><i>c</i></sub> = <i>B</i> plus<br>the text written so far")
            %% introduction
            base -->|"<i>B</i><sub><i>c</i></sub>"| intro("Write the introduction using only <i>B</i><sub><i>c</i></sub><br>(hook, concept, motivation, preview)")
            %% body
            intro -->|"introduction"| deps[["Write the section of each<br>dependency <i>d</i> of <i>c</i> not yet<br>written, in draft order"]]
            deps -.->|"repeat with<br><i>c</i> = <i>d</i>"| pick
            %% core and conclusion
            deps -->|"dependency sections"| core("Write the core: the formal<br>definition <i>c</i><sub><i>def</i></sub>, and <i>P</i><sub><i>c</i></sub> with<br>its assumptions and proof")
            core -->|"core"| concl("Write the conclusion<br>(purpose, summary, remotivation,<br>closing remarks)")
        end
        concl -->|<i>G, T</i>| check
        subgraph edit["<b>Stage 3:</b> Edit any errors"]
            %% find errors
            check("Run the five checks on <i>T</i><br>(against <i>G</i> and <i>B</i>)<br>sufficiency: Terms, Claims, Steps<br>necessity: Use, Coverage") -->|"errors"| errs{"Any errors?"}
            errs -->|"no"| done(["No errors remain"])
            %% repair errors
            errs -->|"yes"| fault{"Trace each error:<br>is the plan at fault?"}
            fault -->|"yes"| editg("Edit <i>G</i><br>(re-planning what changes)")
            editg -->|"<i>G</i>"| redraft("Redraft the sections<br>that change")
            fault -->|"no: a section<br>departs from <i>G</i>"| redraft
            redraft -->|"<i>G</i>, <i>T</i>"| check
        end
    end
    done -->|<i>G</i><sub><i>final</i></sub>| finalgraph(["Final graph <i>G</i><sub><i>final</i></sub>"])
    done -->|<i>T</i><sub><i>final</i></sub>| finaltext(["Final text <i>T</i><sub><i>final</i></sub>"])
```
  
(about-publishing-architechture)=
## Publishing Architechture

By using [jupyter-book-marimo](https://github.com/marimo-team/jupyter-book-marimo) to publish content to the web, I can get the best of both worlds: interactive code in the browser without any downloads or configuration on the user end. My goal in writing this is to bridge the gap between introduction and textbook, so that it can be accessible to more readers while still using precise language.
