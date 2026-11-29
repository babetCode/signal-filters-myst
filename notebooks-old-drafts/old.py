import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    # jb: include=false

    _foobar = 0

    mo.md(r"""
    > If we think about learning as a bridge, every step is needed, right? You can't skip a step to get across, you have to have every single foundational piece. And so the more general skills you have, the more gaps you can fill when someone provides incomplete information... All of us provide incomplete information, right? Otherwise, we'd literally have to start at zero and start at goooo gaga and then go all the way to coding AI, right? It's just we don't have the time to do it.
    >
    > – Alex Hormozi, $100M Virtual Implementation Workshop ([9:58](https://www.youtube.com/watch?v=eV3BTnlc_tI&list=PLCGQSFOSt3B0&t=9m58s))

    After developing some general intuition for filters, we will define zero using set theory and discussing the structure of mathematical language. Then we will use these foundations to build up to coding signal filters.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    You may dismiss this as overly constraining:

    *But words often have different meanings based on context! If I wait 5 hours at the doctor's office, we would agree this is a "long" wait. If the doctor says my new-born child will live a "long" life, then 5 hours would be quite dissapointing. Doesn't that mean the definition of "long" is actually more fluid and context based, rather than a strict set of requirements?*

    Not so fast! This just means that "5 hours" is not the correct requirement for the term "long". Something like "lasting over a greater period of time than usual" would work for both our scenarios. Furthermore, we can make requirements that have multiple ways of being satisfied, i.e. "Adjective: lasting over a greater period of time, or greater distance than usual OR Verb: to have a deep desire for something".

    In general, if a word takes on different meanings based on context, then
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A **Boolean variable**[^george-boole] represents a truth value: either **True** or **False**. In the lingo, we say that if $A$ is a boolean variable, then it **evaluates** to $T$ (true) or $F$ (false). We can create **boolean expressions** by combining boolean variables with the following **connective operators**[^connectives]:

    [^george-boole]: Named after British mathematician George Boole.

    [^connectives]: This is not an exhaustive list of all connectives, but it includes the most common ones which are useful for building our notion of set theory.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
        attrs: {class: no-icon}
    <u>**Statement**</u>
    Any finite string of symbols (most statements are meaningless, such as $a \forall)6!$").
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    all rigor in my writing must be in the form of precisely defined language. To quote Hormozi:

    > Words matter because they affect how we think. How we think affects what we do. And if words have us thinking the wrong way, then we will probably do the wrong stuff. I hate doing the wrong stuff. So to do the right stuff more and the wrong stuff less, it's best we know what words mean and use them.
    >
    > – $100M Leads
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Proofs have long been my favorite type of writing. In highschool, I would regularly spend hours on the [AoPS TeXeR](https://artofproblemsolving.com/texer), drafting proofs for my homework problems. It was often a [type 2](https://www.rei.com/blog/climb/fun-scale) experience, but something about the rigor was satisfying. It was like building a puzzle, where the pieces were made of language and the language was precisely defined.

    Here is a favorite definition, both because of its utility, and because of my penchant for self-referential ideas[^self-referential-ideas]:

    /// note | 📖 **Definition**
        attrs: {class: no-icon}
    <u>**Definition**</u>
    (Of a term) a set of requirements which are necessary and sufficient to be in the category labeled by the term.
    ///

    [^self-referential-ideas]: It's always quite beautiful when a self-referential idea can remain nevertheless usesful, rather than collapsing under the weight of its own circular reasoning.
    """)
    return


if __name__ == "__main__":
    app.run()
