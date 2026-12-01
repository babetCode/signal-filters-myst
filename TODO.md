# To Do

This file contains ideas of things to do with this project. This includes edits, revisions, formatting changes, etc.... Not all ideas here are well formulated yet, some may still be in the brainstorming stage.

---

All axioms in chapter 2 should use the prf:axiom directive:

`/// admonition \| 🧱 **Axiom (Name)**`

that way all future references to the label will show the contents of the axiom directive. all places which reference an axiom (such as "by extentionality" should link to its corresponding label)

---

//LINK - STYLEGUIDE.md:400  
> - **Appendix A's formal-logic terms** (*term*, *formula*, *model*, *theory*, *structure*, *sentence*, *operation*, and the others defined there) are linked wherever they have Appendix A's meaning, in admonitions and in prose (first use in each section), on every page: "the axioms of {term}`set theory <theory>`" (ZFC as a theory), "each a {term}`sentence` about $\in$ and $=$", "set {term}`operations <operation>`" (Appendix A's examples include $A \cup B$), "the Feferman–Lévy {term}`model`" (a model of set theory). Most uses of these words elsewhere have their everyday mathematical meanings and are not linked: "the last term", "Rodrigues' formula", "a process model", "probability theory" (a field of study), "a group operation", "the structure of the Kalman filter". Chapter 1 previews several of these words informally (*theory* in the Axiom box, *free* and *bound* variables); their links still go to Appendix A's definitions.

This should not be part of the style guide. The correct rule is just "terms are linked whenever they use their glossary defined meanings". It's really not that complicated. appendix A is not an exception to the rule, so don't write it as if this was specific to appendix A. Furthermore, a hallmark of good critical thinking is: if it feels like you are having to list exceptions to your rules, this is probably evidence that you just haven't properly formulated the correct rules. this is an example where you've overcomplicated things because you haven't gotten clear on what the ruleset actually is.

---

ch1 definition of statement: did you mean "sentence" in the formal way? if so, it should have a term directive.

ch1 definition of axiom: pretty sure it's supposed to be "sentence", not statement, also "theory" should have a term directive