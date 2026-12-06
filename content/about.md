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
  