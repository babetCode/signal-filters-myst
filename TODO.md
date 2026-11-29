# To Do

This file contains ideas of things to do with this project. This includes edits, revisions, formatting changes, etc.... Not all ideas here are well formulated yet, some are more of a brainstorm of thing that may improve the quality of the project (or may not).

## Chapter Notes

Notes I've taken while reading through the chapter and finding places that potentially could be improved. I'm still working through them and have not proof-read all the chapters yet.

### Introduction

//LINK - notebooks/introduction.py:1189
This equation is too wide for the page and should be formatted using the align environment, like:

$$\begin{align*}
e_k &= \hat x_k^- + \alpha(x_k - \hat x_k^-) - x_k \\
&= (1-\alpha)(\hat x_k^- - x_k) \\
&= (1-\alpha)(\hat x_{k-1} + \Delta x - x_{k-1} - c) \\
&= (1-\alpha)(e_{k-1} + d). \\
\end{align*}$$

//LINK - notebooks/introduction.py:1255
The docstring and the delta_x_hat comment are both too wide for the page, and should be broken into multiple lines to prevent horizontal scrolling

### Chapter 1

//LINK - notebooks/ch1_language_of_logic.py:229
Too wide for the page, causes horizontal scrolling

//LINK - notebooks/ch1_language_of_logic.py:240
Too wide for the page

//LINK - notebooks/ch1_language_of_logic.py:251
Too wide for the page

//LINK - notebooks/ch1_language_of_logic.py:494
Generated markdown does not adapt to darkmode and becomes impossible to read

//LINK - notebooks/ch1_language_of_logic.py:593
Too wide for the page

//LINK - notebooks/ch1_language_of_logic.py:612
Too wide for the page

### Chapter 2

### Chapter 3

### Chapter 4

## Tooling

### marimo: inconsistent escaping of `"""` in markdown cells

Inspect this bug and decide whether it's worth reporting to marimo, or whether a newer version has already fixed it (found in marimo 0.25.1).

- The marimo editor saves `"""` typed inside a markdown cell as `"\"\"` in the `.py` file.
- `marimo check` compares markdown cells with `format_markdown` in `marimo/_ast/codegen.py`, which replaces every `""` with `"\"` and so expects `"\""`. As a result, every fenced code copy containing a docstring gets `warning[markdown-indentation]` (MF007), and `marimo check --fix` rewrites `"\"\"` to `"\""`.
- In an `r"""` string, the same replacement is wrong: `"\""` keeps its backslash and shows on the page.
- The workaround is documented in STYLEGUIDE §3 (format of a fenced copy) and §11 (MF007 exception). If marimo fixes this, remove the §11 exception.
