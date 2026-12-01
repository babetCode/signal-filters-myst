---
title: About
# marimo-version: 0.25.1
# css_file: notebook-styles.css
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
  
(about-sec-reductive-writing-process)=
### Reductive Writing Process

**Plan:**
- Work backwards: Start by selecting the single concept $C$ that the reader should understand at the end.
- Create a precise {term}`definition` $C_\text{def}$ of $C$.
- List the concepts $c_1, \ldots, c_n$ which $C_\text{def}$ directly depends on.
- For each $c_i$, repeat these steps recursively until a "bottom layer" is reached, where all branches lead to primitive concepts (and therefore have no $C_\text{def}$).

**Draft:**
- Using the hierarchy built in the *plan* step, start from the bottom layer and state the primitives.
- A "new layer" is the set of all concepts in the hierarchy which have not yet been introduce, and which depend *only* on concepts which *have* been introduced. Add new sections, one new layer at a time.

```mermaid
flowchart LR
    mo("Marimo<br>Notebook<br>(.py)") -->|sync_notebooks.py| md("MyST<br>Markdown<br>(.md)")
    md -->|Jupyter Book Marimo| page("Webpage<br>(.html)")
```
  
(about-publishing-architechture)=
## Publishing Architechture

By using [jupyter-book-marimo](https://github.com/marimo-team/jupyter-book-marimo) to publish content to the web, I can get the best of both worlds: interactive code in the browser without any downloads or configuration on the user end. My goal in writing this is to bridge the gap between introduction and textbook, so that it can be accessible to more readers while still using precise language.