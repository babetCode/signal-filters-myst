(about-sec-writing-process)=
### Writing Process

% Writing Process: intro
This section assumes, [directed graphs](https://en.wikipedia.org/wiki/Directed_graph) (nodes, edges, paths, cycles), [recursion](https://en.wikipedia.org/wiki/Recursion_(computer_science)), and [depth-first traversal](https://en.wikipedia.org/wiki/Depth-first_search).

Explaining a concept means deciding what else to explain, what to prove, and in what order. Decided by feel, each choice risks a *gap* (a step the reader cannot follow) or *clutter* (material about something the concept does not need).

This writing process takes a concept $C$ (the *target*) and a set $B$ of concepts the reader already holds (the *baseline*), and produces a text $T$ that *teaches* $C$ from $B$. A *concept* may be an object or a result (a [theorem](https://en.wikipedia.org/wiki/Theorem) or [lemma](https://en.wikipedia.org/wiki/Lemma_(mathematics))). A *step* of a text is a single definition, assertion, or inference in it. The *key property* of a concept is the result that makes it worth defining; together with the concept's definition and the assumptions the key property needs, it forms the concept's [*interface*](https://en.wikipedia.org/wiki/Interface_(computing)#Software_interfaces). A reader *holds* a concept when they know its interface, whether or not they know its proofs, and a text *covers* a concept when it defines the concept and states its key property. $T$ teaches $C$ from $B$ when it covers $C$ and is:

- *Grounded:* every step uses only what $B$ and the earlier text provide, and every claim is proved or cites a proof, so a reader who holds $B$ and accepts the proofs $T$ cites can follow $T$ from start to finish.
- *Focused:* every concept and term $T$ covers, and every result it proves, serves to state, illustrate, or justify $C$ and its key property, directly or through others $T$ covers.

Groundedness rules out gaps, and focus rules out clutter. On their own, the principles above can only be judged by feel. Here, well-defined language and justified steps become conditions of groundedness, minimal prerequisites becomes a rule for choosing $B$, and concision becomes focus; readability is left to judgment. A failure traces to a particular concept, dependency, or section, so it can be repaired where it starts. And plans for separate concepts combine into the plan for a larger text (shown in Plan), so the same process serves a section, a chapter, or a book.

The process has three stages, shown below. *Plan* builds the *concept DAG* $G$: a [directed acyclic graph](https://en.wikipedia.org/wiki/Directed_acyclic_graph) with a node for each concept and term the text must cover and for each outside source it relies on, and an edge from each node to the nodes it depends on (its [*dependencies*](https://en.wikipedia.org/wiki/Dependency_graph), made precise in Plan), together with a specification of each node and an order to write them in. *Draft* lays out a *skeleton* of $T$ from $G$, one *section* per concept and term, and fills it with prose (made precise in Draft). *Edit* checks $T$ and repairs the errors it finds, returning to Plan when the fault lies in $G$. $B$ is an input to all three stages.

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
Before anything is written, what must $T$ contain? Each concept needs the concepts and terms that its definition, key property, examples, and proofs use, and those need others in turn, down to what the reader already holds. Plan answers this for any $C$ and $B$ by building the concept DAG $G$, whose nodes have three types: *concepts* and *terms*, which $T$ covers (the *taught* nodes), and *given* nodes, which $T$ links to instead. The given nodes form the *foundation*: the members of $B$ that $T$ relies on, and the proofs and examples it cites. Plan's key property is that, under two assumptions stated below, it finishes with a $G$ that is finite and acyclic, in which every node is [reachable](https://en.wikipedia.org/wiki/Reachability) from $C$ and every path from $C$ extends to one that ends in the foundation; the draft order (defined below) puts every node after its dependencies, and $G$ depends only on $C$ and $B$. So each node can be written after everything it uses, each earns its place, the foundation lists exactly what $T$ takes from outside itself, and plans compose: the concept DAG for any node in $G$ is part of $G$. With the whole text on one graph, a gap shows up as a concept or term the text uses but $G$ lacks, clutter as a node $C$ does not reach, and a [circular definition](https://en.wikipedia.org/wiki/Circular_definition) as a cycle. Plan fixes $B$, then recursively specifies a node, lists what it depends on, and plans each dependency until it reaches a given node; finally, it orders $G$.

% Plan the Concept DAG: core
**Step 0: fix $B$.** Take $B$ as small as the intended readers allow: whatever $B$ leaves out is planned and covered. Since holding a concept means knowing its interface, $B$ must be *[closed under](https://en.wikipedia.org/wiki/Closure_(mathematics)) definitional dependency* (defined in step 1b): with each member, it contains every concept and term that member's interface uses, which makes $B$ a [down-set](https://en.wikipedia.org/wiki/Upper_set) under definitional dependency. It need not contain what its members' proofs use. Every concept is defined, ultimately, from [*primitive*](https://en.wikipedia.org/wiki/Primitive_notion) concepts that are left undefined; a primitive has no definition to cover, so $B$ must contain every primitive that $C$ relies on. Link each member of $B$ to a resource that explains it.

**Step 1: plan a node $c$,** starting with $c = C$. Make each choice in this step once, from $c$ and $B$ alone, never from what $c$'s dependents need, so that a node has the same specification in every plan that contains it.

- **1a. Specify** $c$. Give its precise {term}`definition` $c_\text{def}$. If $c_\text{def}$ names an object ("*the* largest …"), it carries a [proof *obligation*](https://en.wikipedia.org/wiki/Well-defined_expression): the object exists and, if "the" is used, is unique. If $c_\text{def}$ carries no obligation and no key property is worth stating, $c$ is a *term*: its specification is $c_\text{def}$ alone, its interface is its definition, and a text covers it by defining it. The type is a choice in the specification, not a fact about the object. Otherwise $c$ is a concept, and its specification also has:
  - its key property $P_c$ (one result or several), with the assumptions $P_c$ requires. If $c$ is itself a result (a theorem or lemma), $c_\text{def}$ is its statement, its hypotheses are the assumptions, and $P_c$ is that the statement holds.
  - an example $E_c$ in which $P_c$ is visible, if the statements of $c_\text{def}$ and $P_c$ alone would leave a reader unable to name an instance of $c$ or to see what $P_c$ lets them do. Prefer the $E_c$ that best shows this within a budget of concepts outside $B$. An example may be given in $T$ or linked; a linked example is a given node (step 1c), and its concepts do not join $G$.
  - a [counterexample](https://en.wikipedia.org/wiki/Counterexample) $E'_c$ in which an assumption of $P_c$ fails, chosen by cost alone. If $P_c$ assumes nothing beyond $c_\text{def}$, use a [*near miss*](https://hdl.handle.net/1721.1/6884) (an object that meets all but one requirement of $c_\text{def}$), or omit it.
- **1b. List** the dependencies of $c$. A node $d$ is a *dependency* of $c$ (and $c$ a *dependent* of $d$) if $d$ occurs in what step 1a chose for $c$, in one or more of three roles, each named for how $d$ serves $c$:
  - *Definitional,* stating $c$: in $c$'s interface, that is, in $c_\text{def}$ or in the statement of $P_c$ or its assumptions.
  - *Motivational,* illustrating $c$: in $E_c$ or $E'_c$, or in checking that $P_c$ holds in $E_c$ and an assumption fails in $E'_c$.
  - *Justificational,* justifying $c$: in the proof of $P_c$ or of $c_\text{def}$'s obligation. If that proof would bring in many concepts, cite it instead: $T$ states the result with its assumptions and links to a proof, which is a given node (step 1c), and the proof's concepts do not join $G$.

  Each edge records every role its dependency plays. If $c$ uses a result about $d$ beyond $d$'s interface, that result is a dependency of its own (a *lemma*, which depends on $d$); $P_d$ never grows to suit a dependent.
- **1c. Mark** as *given* each dependency in $B$, and each cited proof or linked example. A given node keeps its edge from $c$ but is not planned, since $T$ links to it rather than teaching it. This is the [base case](https://en.wikipedia.org/wiki/Recursion_(computer_science)#Base_case). A link that only credits a term's source does not make it given, since $T$ still teaches it.
- **1d. Handle** each remaining dependency $d$. If $d$ is *in progress* (its planning has started but not finished, so $d$ leads back to $c$), the edge $c \to d$ is a [*back edge*](https://en.wikipedia.org/wiki/Depth-first_search#Output_of_a_depth-first_search): it would close a cycle. Break the cycle at one of its edges, with the fix for that edge's role: for a definitional edge, define the two nodes jointly as one node, define one first and make the other a result about it, or move one into $B$; for a justificational edge, change the proof or cite it; for a motivational edge, choose another example. A fix changes a specification in every plan that uses it. Then restart step 1 from $c = C$, keeping the plans of nodes whose specifications did not change. Otherwise, add the edge $c \to d$, and if $d$ is not yet in $G$, plan it by step 1 with $c = d$.

**Step 2: order $G$.** Traverse $G$ depth-first from $C$, visiting each node's dependencies in a chosen order. A taught node first reached from $c$ is a [*child*](https://en.wikipedia.org/wiki/Tree_(abstract_data_type)#Terminology) of $c$, and these links form the [*depth-first tree*](https://en.wikipedia.org/wiki/Depth-first_search#Output_of_a_depth-first_search). Listing each taught node when the traversal finishes it (a [post-order](https://en.wikipedia.org/wiki/Depth-first_search#Vertex_orderings)) gives the *draft order*. Discard any node the traversal does not reach. The visit order is a choice: a node shared by several dependents becomes the child of whichever is visited first, and the others refer back to it.

These steps give the key property under two assumptions: Plan makes finitely many cycle fixes, and there is no infinite chain $c_0 \to c_1 \to \cdots$ of distinct nodes. On an acyclic graph, the second says that dependency is [well-founded](https://en.wikipedia.org/wiki/Well-founded_relation). It does not follow from definitions bottoming out in primitives, since examples, proofs, and key properties can each bring in new concepts; it constrains the choices in step 1a, and citing proofs and linking examples are the usual ways to cut a long chain.

- *Finite:* each node has finitely many dependencies, and every chain of distinct nodes is finite, so only finitely many nodes are reachable from $C$ ([Kőnig's lemma](https://en.wikipedia.org/wiki/K%C5%91nig%27s_lemma)). So each pass of step 1 finishes, and with finitely many cycle fixes, so does Plan.
- *Acyclic:* step 1d plans each new dependency before its dependent finishes, so a node's planning finishes only after everything reachable from it has been planned. If $G$ had a cycle, let $x$ be its first node to be planned. Every other node on the cycle is reachable from $x$, so the one with the edge back to $x$ is planned while $x$ is in progress; that edge is a back edge, which step 1d does not add.
- *Reachable:* step 2 keeps only nodes reached from $C$.
- *Founded:* $G$ is finite and acyclic, so every path from $C$ extends to one that ends at a node with no dependencies. Every taught node has at least one dependency, since its definition uses some concept, term, or primitive, and the primitives are in $B$; so the path ends at a given node, in the foundation.
- *Ordered:* the traversal finishes a node only after each of its dependencies has finished, since a dependency still in progress would lead back to it, which acyclicity rules out. So the draft order puts every node after its dependencies: it is a [linear extension](https://en.wikipedia.org/wiki/Linear_extension) of the dependency order.
- *Depends only on $C$ and $B$:* step 1 fixes each node's specification once, from the node and $B$ alone, so a node's dependencies, and hence everything reachable from it, are the same in every plan that contains it. So for any node $d$ in $G$, the concept DAG for $d$ from $B$ is the part of $G$ reachable from $d$.

% Plan the Concept DAG: conclusion
Plan outputs the *plan*: $G$ with each node's type and specification and each edge's roles, the depth-first tree, and the draft order. It says what $T$ must cover, why each node is there, what Draft may use when it writes each one, and, in the foundation, what $T$ takes from outside itself. Because $G$ depends only on $C$ and $B$, plans compose: the concept DAG for a node $D$ is $D$'s node and edges joined to the concept DAGs of its dependencies, so chapters planned separately join into the plan for a book. The join is acyclic, since a cycle through any node would lie in that node's own DAG. Plan is only as complete as its dependency lists: a use the writer overlooks is invisible in $G$, which is why Edit checks every step.

```{mermaid}
flowchart TB
    input(["Target <i>C</i>"]) --> fixb
    fixb["<b>0.</b> Fix <i>B</i>: what readers hold,<br>closed under definitional<br>dependency, with every<br>primitive <i>C</i> uses"] -->|"<i>c</i> = <i>C</i>"| specify
    specify["<b>1a.</b> Specify <i>c</i>: <i>c</i><sub>def</sub>, and for a concept,<br><i>P</i><sub><i>c</i></sub> with its assumptions<br>and any examples"] --> list
    list["<b>1b.</b> List the dependencies<br>of <i>c</i> and their roles"] --> mark
    mark["<b>1c.</b> Mark those in <i>B</i>, and any<br>cited proof or linked example,<br>as given"] --> cycle
    cycle{"<b>1d.</b> Is one<br>in progress?"}
    cycle -->|"yes"| fix["Break the cycle at one edge,<br>then restart with <i>c</i> = <i>C</i>"]
    fix --> specify
    cycle -->|"no"| recurse[["Add an edge <i>c</i> → <i>d</i> for each,<br>and plan each new <i>d</i> by step 1"]]
    recurse -->|"once <i>C</i> is planned"| order
    order["<b>2.</b> Traverse <i>G</i> depth-first from <i>C</i>,<br>keep the tree and draft order,<br>discard unreached nodes"] --> output(["The plan: <i>G</i>, specifications,<br>tree, and draft order"])
```

*Plan, step by step. The double-bordered box runs step 1 on each new dependency before continuing.*

(about-sec-writing-process-draft)=
#### Draft the Text

% Draft the Text: intro
A reader should never meet a concept before the concepts it uses, and should always know why they are reading what is in front of them. Draft writes $T$ from the plan so that both hold, in two steps. It first lays out the *skeleton* of $T$, which follows from the plan alone: one *section* for each taught node, nested as the depth-first tree, with each concept's section opening with what the concept is for, every section holding the sections of its node's children before the node's own definition, and each part of a section listing what the plan puts in it. The writer then fills the skeleton with prose. Draft's key property is that the section for a node $c$ covers exactly the taught nodes reachable from $c$ that the reader still lacks, all before $c$'s definition. The rest of this section describes the reader each section is written for, the parts of a section, and the skeleton, then proves the key property.

% Draft the Text: core
The section for a taught node $c$ is written for a reader who holds $B_c$: $B$ together with every node the text has covered before the section begins (so $B_C = B$). A term's section is the sections of its children, in draft order, followed by its definition; it needs nothing more, since a term has no key property to motivate or prove. A concept's section has four parts, in order, each as short as its job allows:

- *Introduction,* using only $B_c$ (flag any other concept or term as informal). It does four jobs, which need not be separate:
  - *[Hook](https://en.wikipedia.org/wiki/Narrative_hook):* show why $c$ is worth learning, stating $E_c$ informally if $T$ gives one.
  - *Concept:* state what $c$ is, as precisely as $B_c$ allows; if $c_\text{def}$ needs a dependency outside $B_c$, give an informal version here. In the section for $C$, also declare the members of $B$ that $G$ reaches, with their links.
  - *Motivation:* say what $P_c$ lets the reader do.
  - *Preview:* say which children follow and how they combine to give $c$ (vacuous if there are none).
- *Body:* the sections of $c$'s children, in draft order, each by the template for its type.
- *Core:* $c_\text{def}$ stated formally, with the proof of any obligation it carries, and $P_c$ stated with its assumptions and proved (or cited, if the plan cites the proof).
- *Conclusion.* It does four jobs, which again need not be separate:
  - *Purpose:* resolve $E_c$ using $c_\text{def}$ and $P_c$, or point to $E_c$ if it is linked (vacuous without $E_c$).
  - *Summary:* restate $c$'s interface, $c_\text{def}$ and $P_c$ with its assumptions, which is exactly what dependents may use.
  - *Remotivation:* say what $c$'s [parent](https://en.wikipedia.org/wiki/Tree_(abstract_data_type)#Terminology) in the depth-first tree uses from $c$ (for $C$, what the reader can now do).
  - *Closing remarks:* show $E'_c$ and what happens there.

Make examples interactive where possible. The nesting is logical: when headings would grow too deep, a section's core and conclusion can go under a heading of their own after its children, and a term's definition needs no heading.

The *skeleton* of $T$ is the depth-first tree written out in this layout. Walk the tree from $C$: on entering a concept, emit its introduction; on leaving it, emit its core and conclusion; on leaving a term, emit its definition. Fill each part with what the plan gives it: the parts of the specification it states, the dependencies it uses with their roles, and, for the remotivation, the node's parent. The plan thus fixes the order and content of every section, and only the prose is left to the writer.

Every taught node reachable from $c$ is covered before $c$'s definition. The traversal finishes $c$ only after each of $c$'s dependencies has finished (shown in Plan), so, by [induction](https://en.wikipedia.org/wiki/Mathematical_induction) along the draft order, only after everything reachable from $c$ has finished. A taught node that finished before $c$'s section began is in $B_c$; the rest finish while $c$ is in progress, and so are written in the sections of $c$'s children, before $c$'s definition. Conversely, every section inside $c$'s is for a [descendant](https://en.wikipedia.org/wiki/Tree_(abstract_data_type)#Terminology) of $c$ in the depth-first tree, which is reachable from $c$. So the section for $c$ covers exactly the taught nodes reachable from $c$ that $B_c$ lacks, and its definition and proofs can use every dependency of $c$.

% Draft the Text: conclusion
Draft outputs the skeleton and $T$: one section per taught node of $G$, nested as the depth-first tree, each concept's with an introduction, body, core, and conclusion. Edit checks $T$ against the skeleton and the plan. Draft secures order, not correctness: a section can still use something $G$ does not list, and following the template does not make a step correct or clear.

```{mermaid}
flowchart TB
    input(["The plan and <i>B</i>"]) --> skeleton
    skeleton["<b>Skeleton:</b> walk the depth-first tree,<br>laying out a section for each taught node"] -->|"<i>c</i> = <i>C</i>"| reader
    reader["Set <i>B</i><sub><i>c</i></sub>: <i>B</i> and everything<br>covered so far"] --> isterm
    isterm{"Is <i>c</i><br>a term?"}
    isterm -->|"yes"| termsec[["A section for each child<br>of <i>c</i>, then <i>c</i><sub>def</sub>"]]
    isterm -->|"no"| intro
    intro["<b>Introduction</b>, using only <i>B</i><sub><i>c</i></sub>:<br>hook, concept, motivation, preview"] --> body
    body[["<b>Body:</b> a section for each<br>child of <i>c</i>, in draft order"]] --> core
    core["<b>Core:</b> <i>c</i><sub>def</sub> and its obligation,<br><i>P</i><sub><i>c</i></sub> with assumptions and proof"] --> concl
    concl["<b>Conclusion:</b> purpose, summary,<br>remotivation, closing remarks"] -->|"once <i>C</i> is written"| output(["The text <i>T</i>"])
```

*Draft, for the section of one taught node $c$. The double-bordered boxes write each child's section by these same steps before continuing; a term's section ends with its definition.*

(about-sec-writing-process-edit)=
#### Edit Any Errors

% Edit Any Errors: intro
Draft follows the plan, yet a reader holding $B$ can still get stuck: a proof may lean on a fact that no section covers, or a section may prove a result its concept does not need. Edit finds such failures with six checks and repairs each *error* (a failed check) at its source. Its key property is that if no check fails, $T$ teaches $C$ from $B$ (proved in the conclusion of the writing process). The checks come first, then the repairs.

% Edit Any Errors: core
**Find errors.** Run these checks on every section; in the section for a node $c$:

*Groundedness:* can a reader holding $B_c$ follow it?

- *Terms:* every concept and term is in $B$ or defined before it is used (or flagged as informal), and keeps exactly its defined meaning.
- *Claims:* every claim is proved in $T$ or cites a proof, and states the assumptions it needs.
- *Steps:* every step uses only $B$, the section's earlier steps, and the interfaces of $c$'s dependencies that are already covered.

*Focus:* does everything serve $C$?

- *Use:* every dependency listed for $c$ is used in the section, in each role it was listed for.
- *Relevance:* every result the section proves is the obligation of $c_\text{def}$, $P_c$, or part of the proof of one of them or of the check of an example.
- *Coverage:* the section is for a taught node of $G$ that has no other section, it sits where the skeleton puts it, and its parts do their jobs. Also check once that every taught node of $G$ has a section.

A section that passes Terms, Claims, and Steps is *self-contained*; one that passes Use and Relevance is *tight*.

**Repair errors.** Trace each error to its source. If the plan is at fault (a missing or unused dependency, a baseline that assumes too much, a cycle), fix the plan: re-run step 1 for the nodes that change and step 2 for the order, then redraft the sections that change. If a section departs from the plan, redraft it. Then check again, and repeat until no check fails.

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
2. *[Self-similarity](https://en.wikipedia.org/wiki/Self-similarity).* Each section of such a text teaches its node $c$ from $B_c$, and the concept DAG for any node $d$ in $G$ is the part of $G$ reachable from $d$.

Plan's key property gives (i), and Edit's checks give (ii) to (iv).

*Proof.* Grounded: every step of $T$ lies in some section, and by Steps it uses only $B$, earlier steps of its section, and the interfaces of nodes already covered, all of which $B$ and the earlier text provide; by Claims, every claim is proved or cites a proof. Focused: by Coverage, every concept and term $T$ covers is a taught node of $G$, so by (i) a chain $C = c_0 \to c_1 \to \cdots \to c_k$ reaches it. By Use, each $c_{i+1}$ is used in the section for $c_i$ in a role it was listed for, so it states, illustrates, or justifies $c_i$ (step 1b), and $c_k$ serves $C$ through the chain; by Relevance, every result a section proves serves its concept, and so serves $C$ the same way. Coverage also gives the section for $C$, whose core states $C$'s definition and key property, so $T$ covers $C$. Self-similarity: by Draft's key property, the section for $c$ covers exactly the taught nodes reachable from $c$ that $B_c$ lacks, so the same argument, with $c$ in place of $C$ and $B_c$ in place of $B$, shows that the section teaches $c$ from $B_c$. The second half is the last part of Plan's key property. $\square$

% Writing Process: conclusion
To see the process run on a small example, see the [worked example](#about-sec-writing-process-example).

In summary, the writing process turns a concept and a baseline into a grounded and focused text: it plans everything the concept depends on down to the baseline, writes each concept after what it depends on, and removes six kinds of error.

With it, judgment is confined to a few named choices: each node's specification (including its type), which proofs and examples to cite rather than give, the example budget, and the visit order. Everything that follows from those choices is checked. And because concept DAGs compose, the same steps plan, draft, and edit a section, a chapter, or a book.

The guarantee has assumptions. It serves readers who hold $B$ and accept the proofs $T$ cites: a reader missing part of $B$ must follow its links, or the text must be re-planned with a smaller $B$, which adds what was removed to $G$. It assumes the dependency lists are complete, which Edit can only probe by reading as someone who holds exactly $B$, and that planning and editing finish; planning finishes when no chain of distinct dependencies is infinite and finitely many cycle fixes suffice. And it concerns what each step relies on, not whether a step is correct or clearly written.

**Related work.** Several parts of the process have close parallels elsewhere. Plan's recursive search for what a target needs resembles Robert Gagné's [learning hierarchies](https://doi.org/10.1080/00461526809528968), which break a capability down into the capabilities it presupposes. The reader's holdings, $B$ and each $B_c$, are *knowledge states* in the sense of [knowledge space theory](https://en.wikipedia.org/wiki/Knowledge_space). The Preview job is an [advance organizer](https://en.wikipedia.org/wiki/David_Ausubel#Advance_organizers) in David Ausubel's sense. A section's core relates to its introduction and conclusion as a nucleus to its satellites in [rhetorical structure theory](https://en.wikipedia.org/wiki/Rhetorical_structure_theory#Nuclearity_in_discourse). Plan, the skeleton, and the prose roughly match the content determination, document structuring, and realization [stages of natural-language generation](https://en.wikipedia.org/wiki/Natural_language_generation#Stages) described by Reiter and Dale. And the concept DAG is the same kind of object as the dependency graph of a [Lean blueprint](https://github.com/PatrickMassot/leanblueprint), whose nodes are definitions and results and which keeps a statement's dependencies apart from its proof's, much as the roles here separate definitional from justificational dependencies. The concept DAG was developed independently, but blueprints, which build the graph in the opposite direction (from annotations in a text), inspired the aim of making it work both ways: from a concept DAG to a text, and from a text to its concept DAG.

(about-sec-writing-process-example)=
### Writing Process: Worked Example

This section runs the [writing process](#about-sec-writing-process) on a small target: [*Euclid's lemma*](https://en.wikipedia.org/wiki/Euclid%27s_lemma), which says that if a prime $p$ divides $ab$, then $p$ divides $a$ or $b$. The baseline is $B = \{\!$ [integers](https://en.wikipedia.org/wiki/Integer) with their arithmetic and order, [induction](https://en.wikipedia.org/wiki/Mathematical_induction), the [well-ordering principle](https://en.wikipedia.org/wiki/Well-ordering_principle) $\!\}$, where the well-ordering principle says that every nonempty set of natural numbers has a least element.

**Plan.** Step 1 finds four concepts and four terms, and reaches all three members of $B$ as given nodes. Every node depends on the given node *integers* (definitional), which the table and chart leave out; each other dependency is listed with its roles: definitional (def.), motivational (mot.), or justificational (just.).

| Node | Specification | Dependencies |
|---|---|---|
| Euclid's lemma (a result) | The statement above, whose hypothesis is that $p$ is prime. Proof: if $p \nmid a$, then $\gcd(p, a) = 1$, since $p$'s only positive divisors are 1 and $p$; so by Bézout's identity $1 = px + ay$. Then $b = pbx + aby$, and $p$ divides both terms. $E'$, where the hypothesis fails: 6 is not prime, and $6 \mid 4 \cdot 9$, but $6 \nmid 4$ and $6 \nmid 9$. | prime, divides (def., mot., just.); gcd, Bézout's identity (just.) |
| [Bézout's identity](https://en.wikipedia.org/wiki/B%C3%A9zout%27s_identity) (a result) | For $a$ and $b$ not both 0, $\gcd(a, b)$ is an integer combination of $a$ and $b$. Proof: let $s$ be the least positive combination, which exists by well-ordering since $a \cdot a + b \cdot b > 0$. Dividing $a$ by $s$ leaves a remainder that is a smaller nonnegative combination, so it is 0 and $s \mid a$; likewise $s \mid b$, so $s \le \gcd(a, b)$. And $\gcd(a, b)$ divides every combination, so $\gcd(a, b) \le s$. | gcd, integer combination (def., just.); divides, division with remainder (just.); well-ordering (given; just.) |
| [gcd](https://en.wikipedia.org/wiki/Greatest_common_divisor) | $\gcd(a, b)$ is the largest common divisor of $a$ and $b$, which are not both 0. Obligation: it exists, since 1 is a common divisor and none exceeds $\max(\lvert a \rvert, \lvert b \rvert)$. $P$: every common divisor divides it, proved by repeated division with remainder (the [Euclidean algorithm](https://en.wikipedia.org/wiki/Euclidean_algorithm)) and induction on its steps. $E'$, a near miss: $\gcd(0, 0)$ does not exist, since every integer divides 0. | common divisor (def., just.); divides (def., mot., just.); division with remainder (just.); induction (given; just.) |
| [Division with remainder](https://en.wikipedia.org/wiki/Euclidean_division) (a result) | For integers $a$ and $b > 0$, there are unique integers $q$ and $r$ with $a = qb + r$ and $0 \le r < b$. Proof: by well-ordering. $E'$, where the hypothesis $b > 0$ fails: for $b = 0$, no such $r$ exists. | well-ordering (given; just.) |
| [prime](https://en.wikipedia.org/wiki/Prime_number) (a term) | An integer $p > 1$ whose only positive divisors are 1 and $p$. | divides (def.) |
| [common divisor](https://en.wikipedia.org/wiki/Greatest_common_divisor#Definition) (a term) | A common divisor of $a$ and $b$ divides both. | divides (def.) |
| [integer combination](https://en.wikipedia.org/wiki/Linear_combination) (a term) | A number $ax + by$ with integers $x$ and $y$. | none besides integers |
| [divides](https://en.wikipedia.org/wiki/Divisor) (a term) | $d$ divides $a$, written $d \mid a$, if $a = dk$ for some integer $k$. | none besides integers |

**Step 2.** Visiting the dependencies of Euclid's lemma in the order divides, prime, gcd, Bézout's identity, and those of gcd in the order common divisor, divides, division with remainder, gives the depth-first tree below (solid edges) and the draft order: divides, prime, common divisor, division with remainder, gcd, integer combination, Bézout's identity, Euclid's lemma. Each dashed edge between taught nodes points to one covered earlier, which the section refers back to. Visiting gcd first instead would nest divides inside common divisor, inside the gcd section.

```{mermaid}
flowchart TB
    lemma["Euclid's lemma"] --> divides("divides")
    lemma --> prime("prime")
    lemma --> gcd["gcd"]
    lemma --> bezout["Bézout's identity"]
    gcd --> common("common divisor")
    gcd --> division["Division with<br>remainder"]
    bezout --> combination("integer<br>combination")
    prime -.-> divides
    common -.-> divides
    gcd -.-> divides
    bezout -.-> divides
    bezout -.-> gcd
    bezout -.-> division
    subgraph given["Given, from <i>B</i>"]
        integers(["integers"])
        induction(["induction"])
        wellordering(["well-ordering"])
    end
    gcd -.-> induction
    division -.-> wellordering
    bezout -.-> wellordering
```

*The concept DAG. Rectangles are concepts, rounded boxes are terms, and the given nodes are grouped together; every node also depends on integers, whose edges are left out. Solid edges form the depth-first tree, and each edge's roles are in the table.*

**Draft.** The skeleton nests as the tree, and each term's section is just its definition:

- Euclid's lemma: introduction
  - divides: definition
  - prime: definition
  - gcd: introduction
    - common divisor: definition
    - Division with remainder: introduction, core, conclusion
  - gcd: core, conclusion
  - Bézout's identity: introduction
    - integer combination: definition
  - Bézout's identity: core, conclusion
- Euclid's lemma: core, conclusion

The gcd section proves gcd's key property even though nothing else in $G$ uses it: a specification does not depend on its dependents, which is what lets plans compose.

**Edit.** Suppose the gcd section proves its key property in one line: by Bézout's identity, $\gcd(a, b) = ax + by$, and every common divisor of $a$ and $b$ divides $ax + by$. *Steps* flags this, because Bézout's identity is not a dependency of gcd and is not yet covered. Repairing the plan by adding the edge from gcd to Bézout's identity would close a cycle, since Bézout's identity depends on gcd, and the fix for a justificational edge is to change the proof. So the section is redrafted to use the Euclidean algorithm, as planned, and the checks pass.
