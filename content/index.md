---
title: Home
# marimo-version: 0.25.1
# css_file: notebook-styles.css
description: "An interactive, proof-based guide to signal filtering, from the exponential moving average to Kalman filters and foot-mounted inertial navigation."
label: index
abbreviations:
  hover over terms: like this
---


It's impossible to measure anything in the real world with 100% precision. Whether it's a bathroom scale measuring your weight, a car speedometer measuring wheel rotation, a pacemaker measuring heart beats, or an airplane measuring flight trajectory, there will always be some uncertainty. Signal filters are used to reduce this uncertainty and make better estimates of the true values we are trying to measure.

Humans generally have intuition on handling imperfect data: when making hard decisions, they consult multiple people (a type of social measurement) and decide based on a combination of the input received and their understanding of the situation. They understand that some input is more trustworthy and should be more heavily considered than others. Moreover, most people understand that getting more input can lead to better understanding even if no single piece of input is perfect.

By combining multiple measurements and knowledge about what's being measured, signal filters can follow a somewhat analogous process to estimate some unknown quantity. To see what this might look like, you can skip ahead to the [Introduction](#intro) where we walk through some examples.
  
## How This Book Is Organized

The [Introduction](#intro) builds one idea through a sequence of simple examples: a filter forms a *prediction* of the true value, compares it with a new *measurement*, and moves its estimate toward the measurement by some weight, called $\alpha$. Every filter we build in this book, up to and including the Kalman filter, has that shape. The rest of the book is organized into six parts, each answering one question about it:

| Part | Chapters | Question it answers |
|:---|:---|:---|
| Part I: Choosing Alpha | [1](#ch1)–[8](#ch8) | Given how noisy a prediction and a measurement are, how much weight should each get? |
| Part II: The Scalar Kalman Filter | [9](#ch9)–[11](#ch11) | How noisy are the prediction and the measurement, how should we predict, and what if the sensor measures something other than what we want to know? |
| Part III: State Vectors | [12](#ch12)–[14](#ch14) | What if what we want to know can't be represented by a single number? |
| Part IV: Nonlinearity | [15](#ch15)–[16](#ch16) | What if it changes, or is measured, in nonlinear ways? |
| Part V: Orientation | [17](#ch17)–[19](#ch19) | How do we represent and estimate which way something is pointing, without singularities? |
| Part VI: Inertial Navigation for Gait | [20](#ch20)–[21](#ch21) | How can a motion sensor strapped to a shoe measure how someone walks? |

Part I is the longest, because its answer ([Chapter 7](#ch7)) is a statement about probabilities, and we want to prove it rather than ask you to take it on faith. So Part I first builds the mathematics that statement depends on, in dependency order: logic ([Chapter 1](#ch1)), sets ([Chapters 2](#ch2) and [3](#ch3)), and probability ([Chapters 4](#ch4)–[6](#ch6)). If you are already comfortable with this material, skim it and start at Chapter 7. Every chapter after the Introduction opens with a **Prerequisites** box listing exactly what it uses, with links, so you can always find your way back.
  
(index-sec-optional-appendices)=
### Optional Appendices

The appendices build foundational material from the ground up that many readers will already know. You don't need to read them front to back: read a section when a Prerequisites box points to it and the material is new to you.

| Appendix | What it covers | When to read it |
|:---|:---|:---|
| [Appendix A: Formal Logic](#appa) | Formal syntax, semantics, and proofs | Any time after Chapter 2, if you are curious; it deepens Chapters 1–2, and nothing on the main path depends on it |
| [Appendix B: Constructing the Number Systems](#appb) | The integers, rational numbers, and real numbers, built from the natural numbers | Before or alongside Chapter 3, which uses its main result |
| [Appendix C: Calculus](#appc) | Limits, series, derivatives, integrals, and differential equations | Sequences and series before Chapter 4; integrals before Chapter 5; differential equations for Chapter 10; Jacobians for Chapter 15 |
| [Appendix D: Linear Algebra](#appd) | Vectors, matrices, eigenvalues, and derivatives with respect to matrices | Before Part III |
  
:::{tip icon=false} **Tips for reading online**
As you have likely already figured out if you are reading this on a computer with a cursor, you can hover over terms with a dotted underline to view information about them. The information may be a {term}`definition` or a [Wikipedia](https://en.wikipedia.org/wiki/Wikipedia) preview. If they are blue, you may also click on these terms to navigate to the source link as normal.
:::
  
(index-sec-feedback)=
## Feedback

If you have any questions, comments, or think you've found an error in this book, I'd love to know!

[adrienbabet1@gmail.com](mailto:adrienbabet1@gmail.com)