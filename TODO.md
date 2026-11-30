# To Do

This file contains ideas of things to do with this project. This includes edits, revisions, formatting changes, etc.... Not all ideas here are well formulated yet, some are more of a brainstorm of thing that may improve the quality of the project (or may not).

## Chapter Notes

Notes I've taken while reading through the chapter and finding places that potentially could be improved. I'm still working through them and have not proof-read all the chapters yet.

### Introduction

The introduction would probably be a good place to define "gain", since $\alpha$ and $\beta$ are gain terms.

//LINK - notebooks/introduction.py:133  
The use of "domain" in the definition of "function" should have a term directive. In general, every first instance of a glossary defined term within an admonition of any kind (prerequisites, key idea, tip, definition, proof, theorem, lemma, etc...) should be a term directive. Similarly, the use of "relation" in the definition of function should be a directive and there are many other instances of glossary terms being used in admonitions without the proper term directive which need to be fixed. This allows for the core feature of mystmd that this book is build around: rabbit-hole links. This allows a reader to hover over the defintion of "signal", the within the pop-up hover over the definition of "function", then within that popup hover on the definition of "relation", then within that popup hover on the definiton of "ordered pair", then within that popup hover on the definitions of "singleton" and "axiom of pairing". In general, rabbit hole links allow the reader to see the layers of abstraction for every concept, all the way down to the axioms. This is the ultimate adherence to the guiding principle "assume minimal prerequisite knowlege", becasue even if the reader starts at the most advanced chapter, whenever they encouter an unfalimiar concept they can go however deep they need to go down the rabbit-hole until they understand the concepts it's built on and then keep reading.

//LINK - notebooks/introduction.py:1473  
The purpose of Part 1 should be to show that setting the gain equal to $\alpha = \frac{\sigma_{\hat x^-}^2}{\sigma_{\hat x^-}^2 + \sigma_{z}^2}$ is the optimal value for minimizing the variance (and therefore expected noise) of $\operatorname{Var}(\hat x^- + \alpha(z - \hat x^-))$. However, the wording here is making it sound like the purpose is to show that $\alpha = \frac 1k$ is the optimal gain (is this even still true when we stop using first measurement initialization? Am I just misinterpereting something here or do we need to double check the chapters in this section to make sure the purpose of part 1 is being made clear?).

### Chapter 2

### Chapter 3

### Chapter 4

