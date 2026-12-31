# /// script
# dependencies = [
#     "marimo>=0.25.1",
#     "matplotlib==3.11.2",
#     "numpy==2.5.3",
# ]
# ///

import marimo

__generated_with = "0.26.1"
app = marimo.App(
    app_title="22. Wavelet Transforms",
    css_file="notebook-styles.css",
)


@app.cell
def frontmatter(mo):
    mo.md(r"""
    <!-- jb-frontmatter
    subtitle: "Filtering by Timescale"
    description: "Wavelet transforms as banks of band-pass filters, used to recreate two studies of rhythms in mouse body temperature and activity."
    label: ch22
    -->
    """)


@app.cell
def imports():
    # jb: include=false
    import marimo as mo
    import numpy as np
    import matplotlib.pyplot as plt
    from textwrap import dedent
    from pathlib import Path
    from io import StringIO
    from itertools import combinations
    from functools import lru_cache
    from math import comb
    from urllib.request import urlopen
    from matplotlib.colors import is_color_like, to_hex, to_rgba

    return (
        Path,
        StringIO,
        comb,
        combinations,
        dedent,
        is_color_like,
        lru_cache,
        mo,
        np,
        plt,
        to_hex,
        to_rgba,
        urlopen,
    )


@app.cell
def display_settings(
    Path,
    dedent,
    is_color_like,
    mo,
    np,
    plt,
    to_hex,
    to_rgba,
):
    # jb: include=false
    plt.style.use("default")
    IMAGES_DIR = Path(__file__).parent.parent / "notebooks" / "public"
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    def graphic(x):
        return mo.Html(dedent(f'''\
            <div class="graphic">
                {mo.as_html(x)}
            </div>
            '''))

    # A figure whose colormap carries the data is drawn twice instead, once
    # per theme (STYLEGUIDE.md, "Figures in Dark Mode").
    def css_dark(color):
        """Return the color that the dark-mode filter on `.graphic` turns `color` into."""
        _hue_180 = np.array([[-0.574, 1.430, 0.144], [0.426, 0.430, 0.144], [0.426, 1.430, -0.856]])
        _rgba = to_rgba(color)
        return to_hex((*np.clip(_hue_180 @ (1 - np.array(_rgba[:3])), 0, 1), _rgba[3]), keep_alpha=True)

    _cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    DARK_STYLE = {_k: css_dark(_v) for _k, _v in plt.rcParams.items()
                  if _k.endswith("color") and is_color_like(_v) and to_rgba(_v)[3] > 0}
    DARK_STYLE["axes.prop_cycle"] = plt.cycler(color=[css_dark(_c) for _c in _cycle])

    def themed_graphic(draw):
        """Show the figure `draw()` returns, drawn once per theme; the page's CSS shows one."""
        _parts = []
        for _theme, _style in [("light", {}), ("dark", DARK_STYLE)]:
            with plt.style.context(_style):
                _fig = draw()
                _parts.append(f'<div class="{_theme}-only">{mo.as_html(_fig).text}</div>')
            plt.close(_fig)
        return mo.Html("".join(_parts))

    def save_themed(draw, name):
        """Save the figure `draw()` returns as public/<name>.svg and, drawn in DARK_STYLE, as public/<name>_dark.svg."""
        for _suffix, _style in [("", {}), ("_dark", DARK_STYLE)]:
            with plt.style.context(_style):
                _fig = draw()
                _fig.savefig(IMAGES_DIR / f"{name}{_suffix}.svg", dpi=150, bbox_inches="tight")
            plt.close(_fig)

    return IMAGES_DIR, graphic, save_themed, themed_graphic


@app.cell
def plot_helpers(np):
    # jb: include=false
    SEX_COLOR = {"female": "C0", "male": "C3"}
    UNIT = {"CBT": r"$^\circ$C", "LA": "counts/min"}
    SIGNAL_NAME = {"CBT": "core body temperature", "LA": "locomotor activity"}

    def shade_dark(ax, n_days):
        """Shade the dark phase (the first 12 h) of every day; the x-axis is in days."""
        for _d in range(int(np.ceil(n_days))):
            # Translucent mid-gray: 0.88 on a white figure and 0.12 on a black one.
            ax.axvspan(_d, _d + 0.5, color="0.5", alpha=0.24, lw=0, zorder=0)

    def finish(ax):
        ax.grid(visible=True, alpha=0.9, linewidth=0.4)

    def fmt_p(p):
        return f"{p:.2g}"

    return SEX_COLOR, UNIT, finish, fmt_p, shade_dark


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// important | 🔗 **Prerequisites**
    - [Introduction](#intro): {term}`signals <signal>`, {term}`filters <filter>`, and the {term}`exponential moving average`.
    - [Chapter 4](#ch4-thm-discrete-probability-measures): {term}`probability measures <probability measure>` on a {term}`finite` {term}`sample space`, for the rank-sum and sign tests.
    - [Chapter 6](#ch6): the {term}`sample mean` and the {term}`standard deviation`.
    - [Appendix C](#appc): the [Finite Geometric Sum lemma](#appc-lem-finite-geometric-sum), [sine and cosine](#appc-sec-sine-and-cosine), [the exponential function](#appc-sec-exponential-and-logarithm), [monotonicity from the sign of the derivative](#appc-cor-monotonicity-and-constant-functions), [Riemann sums](#appc-sec-the-riemann-integral), [integration by substitution](#appc-thm-integration-by-substitution), and [improper integrals](#appc-sec-improper-integrals) with [the comparison test](#appc-thm-comparison-test-for-integrals).
    - [Appendix D: Complex numbers (just enough)](#appd-sec-complex-numbers-just-enough): complex numbers and their conjugates.
    - [Chapter 19](#ch19-sec-the-complementary-filter) (optional; only for the comparison with low-pass and high-pass filters).
    ///
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The filters of the main path estimate the value of a signal at each moment. This special-topics chapter asks a different question of a signal: how strong is each of its rhythms, and when? A mouse's core body temperature rises every night and falls every day; it also rises and falls every one to three hours; and in females it changes over the four days of the reproductive cycle. A moving average blurs these rhythms together. A *wavelet transform* separates them. It is a bank of band-pass filters, one for each period, and each filter keeps the part of the signal that oscillates near its period and reports that part's amplitude at every moment. We build the transform from the discrete Fourier transform and prove what its outputs mean. Then we use it to recreate two studies of sex differences in mouse temperature and activity [@smarr2017; @smarr2022]. The special-topics chapters that follow use its transforms and tests.

    /// attention | 🗝️ **Key Idea**
    A wavelet coefficient at period $P$ is the output of a band-pass filter centered on period $P$. Its modulus is the amplitude, at that moment, of the part of the {term}`signal` whose period is near $P$, in the signal's own units.
    ///
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-the-mouse-records -->
    ## The Mouse Records

    @smarr2017 implanted 13 female and 13 male BALB/c mice with transmitters in the abdominal cavity that recorded core body temperature (CBT, in $^\circ$C) and locomotor activity (LA, in counts per minute) once a minute. The mice were housed alone under 12 h of light and 12 h of darkness each day, with lights off at 18:00. Mice are nocturnal: they are active and warm in the dark and rest in the light. The authors aligned each female's record to *estrus*, the day of the estrous cycle[^estrous] around ovulation, which they recognized by an extended period of high CBT, and analyzed 12 days per animal: three four-day cycles. @smarr2022 reanalyzed the same records with new measures of variability.

    Chronobiologists call a rhythm with a period near 24 h *circadian* (from the Latin *circa diem*, "about a day"), a rhythm with a shorter period *ultradian*, and one with a longer period *infradian*; the estrous cycle is infradian. Both studies measure rhythm strength in two bands of periods, which we adopt: the *circadian band* from 23 h to 25 h and the *ultradian band* from 1 h to 3 h.

    Both papers cleaned the records before analysis [@smarr2017]. CBT values below 35 $^\circ$C were set to 35 $^\circ$C, to remove a few device malfunctions. CBT values more than three {term}`standard deviations <standard deviation>` from the mean were moved to three standard deviations from it. LA values were corrected the same way, but only from above, so that counts of 0 stay 0.

    The data files distributed with this book (in `static/smarr/`) are in the papers' format but smaller: eight days (11,520 minutes) of cleaned records from 14 females and 6 males, one column per animal. Because they are not the published data set, our numbers will differ from the papers'. Each record starts at lights-off on day 1: every one of the 20 animals is more active in the first 12 h of the day than in the last 12 h (population means of 33.0 and 10.0 counts/min for the females, 39.6 and 12.8 for the males). The females' records are aligned to estrus: in each of the two four-day cycles, 13 of the 14 females have their highest daily mean CBT on the cycle's first day (day 1 or day 5). The files also show the marks of the cleaning. No CBT value is below 35 $^\circ$C, and every male's CBT sits at exactly 35.00 $^\circ$C for between 6 and 27 minutes. In 18 of the 20 animals the largest LA value is not a whole number (for example 137.58 counts/min), which a count can only be after clipping at three standard deviations. We use the files as they are.

    [^estrous]: The estrous cycle is the reproductive cycle of female mammals that do not menstruate ([Wikipedia: Estrous cycle](https://en.wikipedia.org/wiki/Estrous_cycle)). The females in these studies had four-day cycles [@smarr2017].

    The code below reads the four files into arrays with one row per animal and one column per minute. It reads the repository's copy of each file. In the browser, where the repository is not available, it downloads the same file from the book's GitHub repository.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    DATA_URL = ("https://raw.githubusercontent.com/"
                "babetCode/signal-filters-myst/main/static/smarr/")
    FILES = {
        ("female", "CBT"): "micedata-FemTemp.csv",
        ("female", "LA"): "micedata-FemAct.csv",
        ("male", "CBT"): "micedata-MaleTemp.csv",
        ("male", "LA"): "micedata-MaleAct.csv",
    }
    MINUTES_PER_DAY = 1440
    N_DAYS = 8


    def read_data_file(name):
        "\"\"Return the text of a data file.

        Reads the repository's copy, or else (in the browser) GitHub's.
        "\"\"
        try:
            path = Path(__file__).parent.parent / "static" / "smarr" / name
            return path.read_text()
        except (TypeError, OSError):
            with urlopen(DATA_URL + name) as response:
                return response.read().decode()


    def load_records(name):
        "\"\"Return a file's records: one row per animal, one column per minute."\"\"
        text = read_data_file(name)
        table = np.loadtxt(StringIO(text), delimiter=",", skiprows=1)
        return table[:, 1:].T                   # drop the time column


    records = {key: load_records(name) for key, name in FILES.items()}
    ```
    """)


@app.cell
def data(Path, StringIO, np, urlopen):
    # jb: include=false
    DATA_URL = ("https://raw.githubusercontent.com/"
                "babetCode/signal-filters-myst/main/static/smarr/")
    FILES = {
        ("female", "CBT"): "micedata-FemTemp.csv",
        ("female", "LA"): "micedata-FemAct.csv",
        ("male", "CBT"): "micedata-MaleTemp.csv",
        ("male", "LA"): "micedata-MaleAct.csv",
    }
    MINUTES_PER_DAY = 1440
    N_DAYS = 8


    def read_data_file(name):
        """Return the text of a data file.

        Reads the repository's copy, or else (in the browser) GitHub's.
        """
        try:
            path = Path(__file__).parent.parent / "static" / "smarr" / name
            return path.read_text()
        except (TypeError, OSError):
            with urlopen(DATA_URL + name) as response:
                return response.read().decode()


    def load_records(name):
        """Return a file's records: one row per animal, one column per minute."""
        text = read_data_file(name)
        table = np.loadtxt(StringIO(text), delimiter=",", skiprows=1)
        return table[:, 1:].T                   # drop the time column


    records = {key: load_records(name) for key, name in FILES.items()}
    return MINUTES_PER_DAY, N_DAYS, records


@app.cell
def animals(records):
    # jb: include=false
    ANIMALS = [f"female {i + 1}" for i in range(records["female", "CBT"].shape[0])] + [
        f"male {i + 1}" for i in range(records["male", "CBT"].shape[0])
    ]

    def animal_record(animal, signal):
        """Return one animal's record of one signal."""
        _sex, _number = animal.split()
        return records[_sex, signal][int(_number) - 1]

    return ANIMALS, animal_record


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The figure shows a typical female, female 2, and the first male in the file, male 1, over the eight days, with activity drawn as 10-minute means for legibility. Dark phases are shaded gray. Both temperature and activity are high in every dark phase. Female 2's daily mean temperature is highest on days 1 and 5, her estrus days. Within each phase, both signals rise and fall again every few hours.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch22_raw_records.svg" class="graphic" alt="Four panels over eight days, with the dark phase of each day shaded. Top row: core body temperature of female 2 and male 1, rising to about 38 to 39 degrees Celsius in every dark phase and falling to about 36 degrees in every light phase, with smaller rises and falls every few hours. Bottom row: their locomotor activity as 10-minute means, in bursts of tens of counts per minute during the dark phases and mostly near zero in the light phases." />
    """)


@app.cell
def make_raw_fig(
    IMAGES_DIR,
    MINUTES_PER_DAY,
    SEX_COLOR,
    UNIT,
    animal_record,
    finish,
    np,
    plt,
    shade_dark,
):
    # jb: include=false
    _fig, _axes = plt.subplots(2, 2, figsize=(9, 5.2), sharex=True)
    for _col, _animal in enumerate(["female 2", "male 1"]):
        for _row, _signal in enumerate(["CBT", "LA"]):
            _ax = _axes[_row, _col]
            _z = animal_record(_animal, _signal)
            _t = np.arange(_z.size) / MINUTES_PER_DAY
            if _signal == "LA":                 # 10-minute means, for legibility
                _z = _z.reshape(-1, 10).mean(axis=1)
                _t = (np.arange(_z.size) + 0.5) * 10 / MINUTES_PER_DAY
            shade_dark(_ax, 8)
            _ax.plot(_t, _z, color=SEX_COLOR[_animal.split()[0]], lw=0.4, rasterized=True)
            _ax.set_xlim(0, 8)
            _ax.set_ylabel(f"{_signal} ({UNIT[_signal]})")
            finish(_ax)
        _axes[0, _col].set_title(_animal, style="italic")
        _axes[1, _col].set_xlabel("time (days)")
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch22_raw_records.svg", dpi=150)
    plt.close(_fig)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-a-first-look -->
    ### A First Look

    @smarr2017 began with two summaries that need no filtering. The first is the *mean four-day window*: average each animal's four-day cycles minute by minute (here two cycles; in the paper three), then average these windows over the animals of each sex. The second is the *daily range*: the maximum minus the minimum of a record within one day, for each animal and each day. The figure shows the mean four-day windows. The females' temperature stays high longest on day 1, the estrus day, and their daily mean temperature and activity are highest on that day. The males, which have no estrous cycle, repeat nearly the same day four times. The males are also cooler in the light phase than the females.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch22_four_day_means.svg" class="graphic" alt="Two panels over four days, with dark phases shaded. Top: mean core body temperature of the females and of the males. Both rise in every dark phase; the females' curve is highest on day 1, and the males' curve dips lower than the females' in every light phase. Bottom: mean locomotor activity, high in every dark phase for both sexes, with the females most active on the night of day 1." />
    """)


@app.cell
def make_four_day_fig(
    IMAGES_DIR,
    MINUTES_PER_DAY,
    SEX_COLOR,
    UNIT,
    finish,
    np,
    plt,
    records,
    shade_dark,
):
    # jb: include=false
    _fig, _axes = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True)
    for _row, _signal in enumerate(["CBT", "LA"]):
        _ax = _axes[_row]
        shade_dark(_ax, 4)
        for _sex in ("male", "female"):         # females drawn on top
            _z = records[_sex, _signal]
            _window = _z.reshape(_z.shape[0], -1, 4 * MINUTES_PER_DAY).mean(axis=1).mean(axis=0)
            _t = np.arange(_window.size) / MINUTES_PER_DAY
            _ax.plot(_t, _window, color=SEX_COLOR[_sex], lw=0.7, label=f"{_sex}s", rasterized=True)
        _ax.set_xlim(0, 4)
        _ax.set_ylabel(f"{_signal} ({UNIT[_signal]})")
        _ax.legend(fontsize=9, loc="upper right")
        finish(_ax)
    _axes[0].set_title("Mean four-day windows", style="italic")
    _axes[1].set_xlabel("time in the four-day window (days)")
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch22_four_day_means.svg", dpi=150)
    plt.close(_fig)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-comparing-two-groups -->
    ### Comparing Two Groups

    The males' daily ranges look larger. Is the difference a property of the sexes, or of which animals happened to be measured? Both papers answer questions of this kind with a test that uses only the order of the values, not their sizes.

    /// note | 📖 **Definition**
    <u>**Rank-sum test**</u>

    Let $a_1, \ldots, a_{n_a}$ and $b_1, \ldots, b_{n_b}$ be the values of a measure in two groups, and $n := n_a + n_b$. Rank the $n$ values together from the smallest (rank $1$) to the largest (rank $n$), giving tied values the mean of the ranks they occupy, and let $R$ be the sum of the ranks of group $b$. A *labeling* is a choice of $n_b$ of the $n$ values; there are $\binom{n}{n_b}$ labelings, and $R(\ell)$ denotes the sum of the ranks of the values chosen by the labeling $\ell$. The *p-value* of the rank-sum test is the fraction of labelings $\ell$ with $|R(\ell) - c| \ge |R - c|$, where $c := n_b(n + 1)/2$.
    ///

    The number $c$ is the mean of $R(\ell)$ over all labelings. Each value is chosen by a fraction $n_b/n$ of the labelings, and the ranks add up to $1 + 2 + \cdots + n = n(n+1)/2$ (replacing tied ranks by their mean does not change the sum), so the mean is $\frac{n_b}{n}\cdot\frac{n(n+1)}{2} = c$.

    The p-value is a probability. Suppose that the measure has nothing to do with the groups, in the sense that each labeling is equally likely to be the one that names group $b$ (the hypothesis of *exchangeable labels*). The uniform probability measure on the finite set of labelings ([Chapter 4](#ch4-thm-discrete-probability-measures)) then gives each labeling probability $1/\binom{n}{n_b}$, and the p-value is the probability, under that hypothesis, that the rank sum of group $b$ is at least as far from its mean as the one observed. A small p-value says that the observed separation of the groups would be rare if the labels were exchangeable. This is the Wilcoxon rank-sum test [@wilcoxon1945], equivalent to the Mann–Whitney test [@mann1947], which both papers use. With 14 females and 6 males there are $\binom{20}{6} = 38{,}760$ labelings, few enough to list them all and compute the p-value exactly. The smallest possible p-value is then $2/38{,}760 \approx 0.00005$.

    Because the test sees only ranks, it gives the same p-value for every strictly increasing transformation of the measure, such as a change of units or squaring a positive quantity. We return to this point when comparing wavelet amplitudes, which the papers report as "power".

    The code lists the labelings once for each pair $(n, n_b)$ and computes the p-value. It also computes the p-value of the sign test, used in [Circadian and Ultradian Bands](#ch22-sec-circadian-and-ultradian-bands).
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    @lru_cache
    def labelings(n, n_b):
        "\"\"Return every choice of n_b of the indices 0, ..., n - 1, one per row."\"\"
        return np.array(list(combinations(range(n), n_b)))


    def rank_sum_p(a, b):
        "\"\"Return the exact p-value of the rank-sum test for groups a and b."\"\"
        values = np.concatenate([a, b])
        n, n_b = len(values), len(b)
        below = (values[None, :] < values[:, None]).sum(axis=1)
        tied = (values[None, :] == values[:, None]).sum(axis=1)
        # tied values share the mean of their ranks
        ranks = 1 + below + (tied - 1) / 2
        c = n_b * (n + 1) / 2                   # the mean of R over all labelings
        R_all = ranks[labelings(n, n_b)].sum(axis=1)
        R = ranks[n - n_b:].sum()               # the rank sum of group b
        return np.mean(np.abs(R_all - c) >= abs(R - c))


    def sign_test_p(count, n):
        "\"\"Return the sign-test p-value for count successes in n trials."\"\"
        extreme = [j for j in range(n + 1) if abs(j - n / 2) >= abs(count - n / 2)]
        return sum(comb(n, j) for j in extreme) / 2**n
    ```
    """)


@app.cell
def rank_tests(comb, combinations, lru_cache, np):
    # jb: include=false
    @lru_cache
    def labelings(n, n_b):
        """Return every choice of n_b of the indices 0, ..., n - 1, one per row."""
        return np.array(list(combinations(range(n), n_b)))


    def rank_sum_p(a, b):
        """Return the exact p-value of the rank-sum test for groups a and b."""
        values = np.concatenate([a, b])
        n, n_b = len(values), len(b)
        below = (values[None, :] < values[:, None]).sum(axis=1)
        tied = (values[None, :] == values[:, None]).sum(axis=1)
        # tied values share the mean of their ranks
        ranks = 1 + below + (tied - 1) / 2
        c = n_b * (n + 1) / 2                   # the mean of R over all labelings
        R_all = ranks[labelings(n, n_b)].sum(axis=1)
        R = ranks[n - n_b:].sum()               # the rank sum of group b
        return np.mean(np.abs(R_all - c) >= abs(R - c))


    def sign_test_p(count, n):
        """Return the sign-test p-value for count successes in n trials."""
        extreme = [j for j in range(n + 1) if abs(j - n / 2) >= abs(count - n / 2)]
        return sum(comb(n, j) for j in extreme) / 2**n

    return rank_sum_p, sign_test_p


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The table compares the daily ranges. For each animal we average its eight daily ranges, which gives one number per animal, and we compare the 14 female numbers with the 6 male numbers. (Comparing all animal-days instead would treat the eight days of one animal as eight independent animals.) The *inter-animal range* is the largest of these per-animal numbers minus the smallest, within each sex.
    """)


@app.cell(hide_code=True)
def _(MINUTES_PER_DAY, N_DAYS, UNIT, fmt_p, mo, np, rank_sum_p, records):
    _rows = []
    for _signal in ("CBT", "LA"):
        _r = {
            _s: np.ptp(records[_s, _signal].reshape(-1, N_DAYS, MINUTES_PER_DAY), axis=2).mean(axis=1)
            for _s in ("female", "male")
        }
        _rows.append(
            f"| {_signal} ({UNIT[_signal]}) | {np.median(_r['female']):.3g} | {np.median(_r['male']):.3g} "
            f"| {fmt_p(rank_sum_p(_r['female'], _r['male']))} "
            f"| {np.ptp(_r['female']):.3g} | {np.ptp(_r['male']):.3g} |"
        )
    mo.md(
        "| signal | median daily range, females | median daily range, males | rank-sum p-value "
        "| inter-animal range, females | inter-animal range, males |\n"
        "|:---|:---:|:---:|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The males' daily range is larger for both signals, and with p-values near 0.001 the difference would be rare under exchangeable labels. That agrees with @smarr2017, who found larger within-animal daily ranges in males for both CBT and LA. The paper also reports a larger inter-animal range of CBT in males (2.12 $^\circ$C against 0.75 $^\circ$C). Our six males do not reproduce that difference, which is not surprising: a range over six animals depends heavily on which six they are.

    Daily range and four-day means are blunt tools. The daily range cannot tell a large daily rhythm from a single burst of activity, and the four-day mean hides how each animal's rhythms change from moment to moment. A question such as "how strong is the 1–3 h rhythm during the dark phase on the estrus day?" needs a filter that keeps only the part of the signal that oscillates with a period between 1 h and 3 h, and that reports how large that part is at each moment. The rest of the chapter builds that filter.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-sinusoids-and-the-discrete-fourier-transform -->
    ## Sinusoids and the Discrete Fourier Transform

    Throughout this chapter a *record* is a finite sequence $z_0, z_1, \ldots, z_{N-1}$ of real numbers sampled every $\Delta t$; for the mouse records $\Delta t = 1$ min and $N = 11{,}520$. We number the samples from $0$, unlike the filters of the main path (which start at $k = 1$), because the formulas below are simpler that way. We measure periods in samples, which here are minutes, and convert them to hours for display.

    <!-- label: ch22-sec-sinusoids-and-complex-exponentials -->
    ### Sinusoids and Complex Exponentials

    /// note | 📖 **Definition**
    <u>**Sinusoid**</u>

    A sinusoid is a {term}`sequence` of the form $z_k = A\cos(2\pi k/P + \varphi)$, $k \in \mathbb Z$, with *amplitude* $A > 0$, *period* $P > 0$ (in samples), and *phase* $\varphi \in \mathbb R$. Its *angular frequency* is $\omega := 2\pi/P$, in radians per sample.
    ///

    Sinusoids are easiest to compute with when written in terms of complex numbers ([Appendix D](#appd-sec-complex-numbers-just-enough)). For $z = a + bi \in \mathbb C$ with $a, b \in \mathbb R$, write $\operatorname{Re} z := a$ and $\operatorname{Im} z := b$ for its real and imaginary parts, and $|z| := \sqrt{z\bar z} = \sqrt{a^2 + b^2}$ for its *modulus*. Since $\overline{zw} = \bar z\,\bar w$, the modulus is multiplicative: $|zw|^2 = zw\,\bar z\,\bar w = |z|^2|w|^2$.

    /// note | 📖 **Definition**
    <u>**Complex exponential**</u>

    For $\theta \in \mathbb R$, the complex exponential of $i\theta$ is $e^{i\theta} := \cos\theta + i\sin\theta$.
    ///

    The notation is chosen because the exponential series of [Appendix C](#appc-sec-exponential-and-logarithm), extended to complex arguments, gives exactly $\cos\theta + i\sin\theta$ at $i\theta$ ([Wikipedia: Euler's formula](https://en.wikipedia.org/wiki/Euler%27s_formula)). We use only the definition and the properties below.

    /// admonition | 📐 **Lemma (Properties of the Complex Exponential)**
        attrs: {class: lemma, id: ch22-lem-properties-of-the-complex-exponential}
    For all $\theta, \theta' \in \mathbb R$:
    1. $|e^{i\theta}| = 1$ and $\overline{e^{i\theta}} = e^{-i\theta}$.
    2. $e^{i(\theta + \theta')} = e^{i\theta}e^{i\theta'}$.
    3. $e^{i\theta} = 1$ if and only if $\theta = 2\pi n$ for some $n \in \mathbb Z$.
    4. $\cos\theta = \frac12\big(e^{i\theta} + e^{-i\theta}\big)$.
    5. For every $z \in \mathbb C$ with $z \ne 0$ there is a $\theta \in [0, 2\pi)$ with $z = |z|e^{i\theta}$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof dropdown}
    1. $|e^{i\theta}|^2 = \cos^2\theta + \sin^2\theta = 1$, and $\overline{e^{i\theta}} = \cos\theta - i\sin\theta = \cos(-\theta) + i\sin(-\theta)$, both by the [Properties of Sine and Cosine theorem](#appc-thm-properties-of-sine-and-cosine).
    2. Multiplying out, $(\cos\theta + i\sin\theta)(\cos\theta' + i\sin\theta') = (\cos\theta\cos\theta' - \sin\theta\sin\theta') + i(\sin\theta\cos\theta' + \cos\theta\sin\theta')$. The angle-addition formulas, which follow from the {term}`series` {term}`definitions <definition>` [@rudin1976, Ch. 8], identify the two parts as $\cos(\theta + \theta')$ and $\sin(\theta + \theta')$.
    3. Let $n$ be the {term}`integer <integers>` with $\theta - 2\pi n \in [0, 2\pi)$. Sine and cosine have period $2\pi$, and $\vartheta \mapsto (\cos\vartheta, \sin\vartheta)$ maps $[0, 2\pi)$ bijectively onto the unit circle (both cited in [Appendix C: Sine and Cosine](#appc-sec-sine-and-cosine)). So $e^{i\theta} = 1$, that is, $(\cos(\theta - 2\pi n), \sin(\theta - 2\pi n)) = (1, 0) = (\cos 0, \sin 0)$, holds exactly when $\theta - 2\pi n = 0$.
    4. Add $e^{i\theta} = \cos\theta + i\sin\theta$ and $e^{-i\theta} = \cos\theta - i\sin\theta$ (part 1) and divide by $2$.
    5. $w := z/|z|$ has $|w| = 1$, so $(\operatorname{Re} w, \operatorname{Im} w)$ lies on the unit circle, and the bijection in part 3 gives $\theta \in [0, 2\pi)$ with $w = \cos\theta + i\sin\theta$. $\blacksquare$
    ///

    By part 4, a sinusoid is the sum of two complex exponentials with angular frequencies $+\omega$ and $-\omega$:
    $$A\cos(\omega k + \varphi) = \tfrac{A}{2}e^{i\varphi}e^{i\omega k} + \tfrac{A}{2}e^{-i\varphi}e^{-i\omega k}.$$
    Complex exponentials are convenient because, by part 2, shifting time by $j$ samples multiplies $e^{i\omega k}$ by the constant $e^{-i\omega j}$.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-the-discrete-fourier-transform -->
    ### The Discrete Fourier Transform

    /// note | 📖 **Definition**
    <u>**Discrete Fourier transform**</u>

    The discrete Fourier transform (DFT) of a {term}`sequence` $z_0, \ldots, z_{N-1}$ of complex numbers is the sequence $Z_0, \ldots, Z_{N-1}$ with
    $$Z_m := \sum_{k=0}^{N-1} z_k\,e^{-2\pi i mk/N}.$$
    For $1 \le m \le N - 1$, the number $N/m$ is the *period of component $m$*.
    ///

    We write the DFT of a sequence with the corresponding capital letter ($z \mapsto Z$, $h \mapsto H$). The DFT is linear: the DFT of $az + bz'$ is $aZ + bZ'$. Its usefulness rests on the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials).

    /// admonition | 📐 **Lemma (Orthogonality of Complex Exponentials)**
        attrs: {class: lemma, id: ch22-lem-orthogonality-of-complex-exponentials}
    For every {term}`integer <integers>` $N \ge 1$ and all integers $m, m'$,
    $$\sum_{k=0}^{N-1} e^{2\pi i(m - m')k/N} = \begin{cases} N & \text{if } N \text{ divides } m - m', \\ 0 & \text{otherwise.}\end{cases}$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Let $q := e^{2\pi i(m-m')/N}$, so that the $k$-th term is $q^k$ (part 2 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential), by induction on $k$). If $N$ divides $m - m'$, then $q = 1$ by part 3, so every term is $1$ and the sum is $N$. Otherwise $q \ne 1$ by part 3, while $q^N = e^{2\pi i(m - m')} = 1$. The {term}`proof` of the [Finite Geometric Sum lemma](#appc-lem-finite-geometric-sum) uses only the {term}`field` {term}`axioms <axiom>`, so it holds verbatim over $\mathbb C$ and gives $\sum_{k=0}^{N-1}q^k = \frac{1 - q^N}{1 - q} = 0$. $\blacksquare$
    ///

    /// admonition | 📐 **Theorem (DFT Inversion)**
        attrs: {class: theorem, id: ch22-thm-dft-inversion}
    Every {term}`sequence` $z_0, \ldots, z_{N-1}$ is recovered from its DFT by
    $$z_k = \frac1N\sum_{m=0}^{N-1} Z_m\,e^{2\pi i mk/N}, \qquad k = 0, \ldots, N - 1.$$
    Conversely, for every sequence $Y_0, \ldots, Y_{N-1}$, the sequence $y_k := \frac1N\sum_m Y_m e^{2\pi i mk/N}$ has DFT $Y$. So the DFT is a bijection of $\mathbb C^N$ onto itself, and this formula, the *inverse DFT*, is its inverse.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Substitute the {term}`definition` of $Z_m$ and exchange the two finite sums:
    $$\frac1N\sum_{m=0}^{N-1}\sum_{j=0}^{N-1} z_j e^{-2\pi i mj/N}e^{2\pi i mk/N} = \frac1N\sum_{j=0}^{N-1} z_j \sum_{m=0}^{N-1} e^{2\pi i(k - j)m/N} = z_k,$$
    because by the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials) the inner sum is $N$ for $j = k$ and $0$ for every other $j \in \{0, \ldots, N-1\}$. The converse is the same computation with the roles of the two exponentials exchanged: $\sum_k y_k e^{-2\pi i m'k/N} = \frac1N\sum_m Y_m\sum_k e^{2\pi i(m - m')k/N} = Y_{m'}$. $\blacksquare$
    ///

    /// admonition | 📐 **Lemma (Real Records)**
        attrs: {class: lemma, id: ch22-lem-real-records}
    A {term}`sequence` $z_0, \ldots, z_{N-1}$ is real (every $z_k \in \mathbb R$) if and only if its DFT satisfies $Z_{(N - m) \bmod N} = \overline{Z_m}$ for every $m$. In particular, for a real record $Z_0 = \sum_k z_k = N\bar z$ is real, where $\bar z$ is the {term}`sample mean` of the record.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By part 3 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential), $e^{2\pi i Nk/N} = 1$, so $e^{2\pi i mk/N} = e^{-2\pi i(N - m)k/N}$. If $z$ is real, then by part 1, $\overline{Z_m} = \sum_k z_k e^{2\pi i mk/N} = \sum_k z_k e^{-2\pi i (N - m)k/N} = Z_{(N-m) \bmod N}$. Conversely, if the DFT has this symmetry, then by [DFT Inversion](#ch22-thm-dft-inversion), $\overline{z_k} = \frac1N\sum_m \overline{Z_m}e^{-2\pi i mk/N} = \frac1N\sum_m Z_{(N - m)\bmod N}e^{2\pi i ((N - m) \bmod N)k/N} = z_k$, since $m \mapsto (N - m) \bmod N$ permutes $\{0, \ldots, N-1\}$. So every $z_k$ is real. $\blacksquare$
    ///

    The [Real Records Are Sums of Sinusoids theorem](#ch22-thm-real-records-are-sums-of-sinusoids) says what the DFT of a real record means: it writes the record as a sum of sinusoids, one for each period $N/m$, and $Z_m$ gives that sinusoid's amplitude and phase.

    /// admonition | 📐 **Theorem (Real Records Are Sums of Sinusoids)**
        attrs: {class: theorem, id: ch22-thm-real-records-are-sums-of-sinusoids}
    Let $z_0, \ldots, z_{N-1}$ be real with $N$ even. For $0 < m < N/2$ let $A_m := 2|Z_m|/N$, and let $\varphi_m$ satisfy $Z_m = |Z_m|e^{i\varphi_m}$ (part 5 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential); every $\varphi_m$ does if $Z_m = 0$). Then for every $k$,
    $$z_k = \bar z + \sum_{0 < m < N/2} A_m\cos\!\big(2\pi mk/N + \varphi_m\big) + \frac{Z_{N/2}}{N}(-1)^k.$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    In [DFT Inversion](#ch22-thm-dft-inversion), the term $m = 0$ is $Z_0/N = \bar z$, and the term $m = N/2$ is $\frac1N Z_{N/2}e^{i\pi k} = \frac1N Z_{N/2}(-1)^k$. Pair each remaining $m$ with $0 < m < N/2$ with $N - m$. By the [Real Records lemma](#ch22-lem-real-records) and the identity $e^{2\pi i(N-m)k/N} = e^{-2\pi i mk/N}$ from its {term}`proof`, the term for $N - m$ is the conjugate of the term for $m$, so the pair adds up to $\frac2N\operatorname{Re}\big(Z_m e^{2\pi i mk/N}\big) = \frac2N|Z_m|\operatorname{Re} e^{i(2\pi mk/N + \varphi_m)} = A_m\cos(2\pi mk/N + \varphi_m)$, by part 2. $\blacksquare$
    ///

    We call $A_m$ the *amplitude of component $m$*, and the plot of $A_m$ against the period $N/m$ the *amplitude spectrum* of the record. For a record that is itself a sinusoid with a whole number of cycles, the spectrum has a single peak at the sinusoid's period, of height equal to its amplitude.

    /// admonition | 📐 **Lemma (DFT of a Sinusoid)**
        attrs: {class: lemma, id: ch22-lem-dft-of-a-sinusoid}
    Let $m$ be an {term}`integer <integers>` with $0 < m < N/2$, and $z_k = A\cos(2\pi mk/N + \varphi)$. Then $Z_m = \frac{AN}{2}e^{i\varphi}$, $Z_{N-m} = \frac{AN}{2}e^{-i\varphi}$, and $Z_{m'} = 0$ for every other $m' \in \{0, \ldots, N - 1\}$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By part 4 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential) and $e^{-2\pi i mk/N} = e^{2\pi i(N-m)k/N}$, $z_k = \frac A2 e^{i\varphi}e^{2\pi i mk/N} + \frac A2 e^{-i\varphi}e^{2\pi i(N-m)k/N}$. So $Z_{m'} = \frac A2 e^{i\varphi}\sum_k e^{2\pi i(m - m')k/N} + \frac A2 e^{-i\varphi}\sum_k e^{2\pi i(N - m - m')k/N}$. By the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials), for $0 \le m' < N$ the first sum is $N$ exactly when $m' = m$, the second exactly when $m' = N - m$, and both are $0$ otherwise; and $m \ne N - m$ because $m < N/2$. $\blacksquare$
    ///

    Finally, the DFT keeps track of the size of a record, by the [Parseval theorem](#ch22-thm-parseval) below. For a real record we write $\operatorname{var}(z) := \frac1N\sum_k (z_k - \bar z)^2$ for its *variance*, the mean squared deviation from its mean; it is the {term}`sample variance` of Chapter 9 with $\frac1N$ in place of $\frac1{N-1}$, which is the natural choice for describing a fixed record rather than estimating a noise level.

    /// admonition | 📐 **Theorem (Parseval)**
        attrs: {class: theorem, id: ch22-thm-parseval}
    For every {term}`sequence` $z_0, \ldots, z_{N-1}$, $\sum_k |z_k|^2 = \frac1N\sum_m |Z_m|^2$. For a real record,
    $$\operatorname{var}(z) = \frac{1}{N^2}\sum_{m=1}^{N-1}|Z_m|^2.$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    $\sum_m |Z_m|^2 = \sum_m Z_m\overline{Z_m} = \sum_m\sum_k\sum_j z_k\overline{z_j}\,e^{-2\pi i m(k - j)/N} = \sum_k\sum_j z_k\overline{z_j}\sum_m e^{2\pi i m(j - k)/N} = N\sum_k |z_k|^2$, by the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials). For the second formula, apply the first to $z_k - \bar z$. Its DFT is $Z_m$ for $m \ne 0$, because the DFT of a constant $c$ is $cN$ at $m = 0$ and $0$ elsewhere (Orthogonality again), and it is $0$ at $m = 0$. Divide by $N$. $\blacksquare$
    ///

    Computing all $N$ coefficients from the definition takes about $N^2$ multiplications. The *fast Fourier transform* (FFT) computes the same numbers with about $N\log_2 N$ [@cooley1965], and `np.fft.fft` and `np.fft.ifft` implement the DFT and the inverse DFT with exactly the conventions above. For $N = 11{,}520$, the FFT takes a fraction of a millisecond.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-interactive-what-a-spectrum-cannot-tell -->
    ### Interactive: What a Spectrum Cannot Tell

    The amplitude spectrum says how strong each period is in the record as a whole. It does not say when. The test record below is eight days of a synthetic temperature: $37\ ^\circ\text{C}$ plus a daily cosine of amplitude $0.8\ ^\circ\text{C}$ that peaks 3 h after lights-off, a 2 h rhythm of amplitude $0.3\ ^\circ\text{C}$, and white noise with standard deviation $0.05\ ^\circ\text{C}$ (from a generator seeded with 22). The buttons choose when the 2 h rhythm is switched on. The top panel shows the record, with dark phases shaded; the bottom panel shows its amplitude spectrum $A_m$ against the period $N/m$. Compare "every dark phase" with "every light phase" and with "days 1 to 4 only".
    """)


@app.cell
def test_records(MINUTES_PER_DAY, N_DAYS, np):
    # jb: include=false
    TEST_CASES = ["every dark phase", "every light phase", "days 1 to 4 only", "the whole record", "never"]

    def test_record(case, seed=22):
        """Return the synthetic test record with the 2 h rhythm switched on during `case`."""
        _k = np.arange(N_DAYS * MINUTES_PER_DAY)
        _hour_of_day = (_k % MINUTES_PER_DAY) / 60
        _on = {
            "every dark phase": _hour_of_day < 12,
            "every light phase": _hour_of_day >= 12,
            "days 1 to 4 only": _k < 4 * MINUTES_PER_DAY,
            "the whole record": np.ones(_k.size, dtype=bool),
            "never": np.zeros(_k.size, dtype=bool),
        }[case]
        _rng = np.random.default_rng(seed)
        return (37.0 + 0.8 * np.cos(2 * np.pi * (_k - 180) / MINUTES_PER_DAY)
                + 0.3 * _on * np.cos(2 * np.pi * _k / 120) + 0.05 * _rng.normal(size=_k.size))

    return TEST_CASES, test_record


@app.cell(hide_code=True)
def _(TEST_CASES, mo):
    spectrum_case = mo.ui.radio(options=TEST_CASES, value="every dark phase", label="2 h rhythm switched on during:")
    return (spectrum_case,)


@app.cell(hide_code=True)
def _(
    MINUTES_PER_DAY,
    finish,
    graphic,
    mo,
    np,
    plt,
    shade_dark,
    spectrum_case,
    test_record,
):
    _z = test_record(spectrum_case.value)
    _N = _z.size
    _Z = np.fft.fft(_z)
    _m = np.arange(1, _N // 2)
    _A = 2 * np.abs(_Z[_m]) / _N
    _period_h = _N / _m / 60

    _fig, (_a1, _a2) = plt.subplots(2, 1, figsize=(8.5, 5.6), gridspec_kw=dict(height_ratios=[2, 3]))
    shade_dark(_a1, 8)
    _a1.plot(np.arange(_N) / MINUTES_PER_DAY, _z, color="C0", lw=0.4)
    _a1.set_xlim(0, 8)
    _a1.set_xlabel("time (days)")
    _a1.set_ylabel(r"$z_k$ ($^\circ$C)")
    _a2.vlines(_period_h, 0, _A, color="C0", lw=1.0)
    _a2.set_xscale("log")
    _a2.set_xlim(0.5, 48)
    _a2.set_ylim(0, 0.35)
    _a2.set_xticks([0.5, 1, 2, 3, 6, 12, 24, 48], ["0.5", "1", "2", "3", "6", "12", "24", "48"])
    _a2.set_xlabel(r"period $N/m$ (h)")
    _a2.set_ylabel(r"amplitude $A_m$ ($^\circ$C)")
    _a2.set_title(f"2 h rhythm on during: {spectrum_case.value}", style="italic")
    for _a in (_a1, _a2):
        finish(_a)
    _fig.tight_layout()
    _txt = mo.md(
        rf"Amplitude at the 2 h component ($m = {_N // 120}$): $A_m = {_A[_N // 120 - 1]:.3f}\ ^\circ$C. "
        rf"Daily component ($m = 8$): $A_m = {_A[7]:.3f}\ ^\circ$C."
    )
    _out = mo.vstack([spectrum_case, graphic(_fig), _txt])
    plt.close(_fig)
    _out


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    When the 2 h rhythm is on for half of the record, its component has amplitude $0.15\ ^\circ$C, half of $0.3\ ^\circ$C, whichever half that is. The spectrum reports the rhythm's strength averaged over the whole record. Switching the rhythm on and off adds small side peaks near 2 h, whose pattern differs between the cases, but reading *when* the rhythm was on from them would mean undoing the transform. To see when, we need filters that look at only a short stretch of the record at a time.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-filters-in-the-frequency-domain -->
    ## Filters in the Frequency Domain

    The {term}`exponential moving average` gives the measurement $j$ steps back the weight $\alpha(1-\alpha)^j$ ([Appendix C: Series](#appc-sec-series)): its output is a weighted sum of the input with weights that depend only on how far back each input lies. On a finite record, the natural version of such a filter wraps around the end of the record, as if the record repeated forever.

    /// note | 📖 **Definition**
    <u>**Circular convolution**</u>

    The circular convolution of two {term}`sequences <sequence>` $h_0, \ldots, h_{N-1}$ and $z_0, \ldots, z_{N-1}$ is the sequence
    $$(h \circledast z)_k := \sum_{j=0}^{N-1} h_j\,z_{(k - j) \bmod N}, \qquad k = 0, \ldots, N-1.$$
    The filter $z \mapsto h \circledast z$ is the *circular convolution filter with kernel $h$*.
    ///

    This is the discrete convolution of [Chapter 5](#ch5-thm-discrete-convolution) with the indices wrapped around: $h_j$ is the weight given to the input $j$ samples back.

    /// admonition | 📐 **Theorem (Convolution Theorem)**
        attrs: {class: theorem, id: ch22-thm-convolution-theorem}
    For all {term}`sequences <sequence>` $h$ and $z$ of length $N$, the DFT of $h \circledast z$ is the product of the DFTs: $(h \circledast z)^\wedge_m = H_m Z_m$ for every $m$, where $(\cdot)^\wedge$ denotes the DFT.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Write $l(k, j) := (k - j) \bmod N$. Since $k - j - l(k, j)$ is a multiple of $N$, part 3 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential) gives $e^{-2\pi i m(k-j)/N} = e^{-2\pi i m\,l(k, j)/N}$, and part 2 gives $e^{-2\pi i mk/N} = e^{-2\pi i mj/N}e^{-2\pi i m\,l(k, j)/N}$. So
    $$\begin{aligned}
    \sum_k (h \circledast z)_k e^{-2\pi i mk/N} &= \sum_j h_j e^{-2\pi i mj/N}\sum_k z_{l(k, j)}e^{-2\pi i m\,l(k, j)/N}\\
    &= H_m Z_m,
    \end{aligned}$$
    because for each fixed $j$, $l(k, j)$ runs through $0, \ldots, N-1$ exactly once as $k$ does. $\blacksquare$
    ///

    So a circular convolution filter acts on each DFT component separately, multiplying it by a fixed number.

    /// note | 📖 **Definition**
    <u>**Frequency response**</u>

    The frequency response of the {term}`circular convolution` filter with kernel $h$ is the DFT $H_0, \ldots, H_{N-1}$ of its kernel. The number $|H_m|$ is the filter's *gain* for component $m$, that is, at the period $N/m$.
    ///

    /// admonition | 📐 **Corollary (A Sinusoid Through a Filter)**
        attrs: {class: corollary, id: ch22-cor-a-sinusoid-through-a-filter}
    Suppose a filter's {term}`frequency response` is real and symmetric: $H_m \in \mathbb R$ and $H_{(N-m) \bmod N} = H_m$ for every $m$. Then its kernel is real, and for every {term}`integer <integers>` $m$ with $0 < m < N/2$ it maps the {term}`sinusoid` $z_k = A\cos(2\pi mk/N + \varphi)$ to $(h \circledast z)_k = H_m A\cos(2\pi mk/N + \varphi)$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    $H$ has the symmetry of the [Real Records lemma](#ch22-lem-real-records) ($\overline{H_m} = H_m = H_{(N-m)\bmod N}$), so $h$ is real. By the [DFT of a Sinusoid lemma](#ch22-lem-dft-of-a-sinusoid) and the [Convolution Theorem](#ch22-thm-convolution-theorem), the output has DFT $H_m\frac{AN}{2}e^{i\varphi}$ at $m$, $H_m\frac{AN}{2}e^{-i\varphi}$ at $N - m$, and $0$ elsewhere. [DFT Inversion](#ch22-thm-dft-inversion) and part 4 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential) give $(h \circledast z)_k = \frac{H_m A}{2}\big(e^{i(2\pi mk/N + \varphi)} + e^{-i(2\pi mk/N + \varphi)}\big) = H_m A\cos(2\pi mk/N + \varphi)$. $\blacksquare$
    ///

    A filter with a real, symmetric frequency response therefore scales each DFT component of a real record by its gain without shifting it in time. A low-pass filter in the sense of [Chapter 19](#ch19-sec-the-complementary-filter) has gain near $1$ at long periods and near $0$ at short ones. We call a filter *band-pass* for a band of periods when its gain is near $1$ for the components whose periods lie in the band and near $0$ for the others. "Near" is not made precise; for every filter below we compute the frequency response itself. Filtering through the DFT costs two FFTs and one multiplication: transform the record, multiply by $H$, and invert.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-wavelets -->
    ## Wavelets

    Every DFT coefficient is a sum over the whole record, which is why the spectrum cannot say when a rhythm is present. A circular convolution filter's output at time $k$, on the other hand, depends only on the inputs near $k$ when its kernel is short. A band-pass filter with a short kernel is what we need. Its kernel is a brief oscillation, a *wavelet*. Its frequency response must be smooth and concentrated near one period, because the sharper the response, the longer the kernel [@lilly2009]. Both papers use *generalized Morse wavelets*, which are defined by their frequency response [@lilly2012].

    <!-- label: ch22-sec-morse-wavelets -->
    ### Morse Wavelets

    /// note | 📖 **Definition**
    <u>**Morse wavelet**</u>

    For parameters $\beta > 0$ and $\gamma > 0$, the generalized Morse wavelet is the {term}`function` $\Psi_{\beta,\gamma} : \mathbb R \to [0, \infty)$ with
    $$\begin{aligned}
    \Psi_{\beta,\gamma}(\omega) &:= \begin{cases} a_{\beta,\gamma}\,\omega^\beta e^{-\omega^\gamma} & \text{for } \omega > 0, \\ 0 & \text{for } \omega \le 0,\end{cases}\\
    a_{\beta,\gamma} &:= 2\Big(\frac{e\gamma}{\beta}\Big)^{\beta/\gamma}.
    \end{aligned}$$
    ///

    The parameters $\beta$ and $\gamma$ are unrelated to the alpha–beta filter's gain $\beta$; in this chapter they always mean the Morse parameters, and we write $\Psi$ for $\Psi_{\beta,\gamma}$. The function $\Psi$ describes the wavelet in the frequency domain; the wavelet in time is the kernel it produces, which the interactive below draws. Because $\Psi$ vanishes for $\omega \le 0$, the wavelet is called *analytic*. The constant $a_{\beta,\gamma}$ fixes the peak value at $2$, a choice called *bandpass normalization* [@lilly2009], which the [Amplitude Recovery theorem](#ch22-thm-amplitude-recovery) below explains.

    /// admonition | 📐 **Lemma (Peak of the Morse Wavelet)**
        attrs: {class: lemma, id: ch22-lem-peak-of-the-morse-wavelet}
    Let $\omega_p := (\beta/\gamma)^{1/\gamma}$. Then $\Psi$ is strictly increasing on $(0, \omega_p]$ and strictly decreasing on $[\omega_p, \infty)$, and $\Psi(\omega_p) = 2$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    For $\omega > 0$, $\Psi(\omega) > 0$ and $\ln\Psi(\omega) = \ln a_{\beta,\gamma} + \beta\ln\omega - \omega^\gamma$, whose {term}`derivative` is $\frac\beta\omega - \gamma\omega^{\gamma-1} = \frac{\beta - \gamma\omega^\gamma}{\omega}$. It is positive for $\omega < \omega_p$ and negative for $\omega > \omega_p$, so $\ln\Psi$, and with it $\Psi = \exp(\ln\Psi)$, is strictly increasing on $(0, \omega_p]$ and strictly decreasing on $[\omega_p, \infty)$ ([Appendix C](#appc-cor-monotonicity-and-constant-functions)). Finally, $\omega_p^\beta = (\beta/\gamma)^{\beta/\gamma}$ and $\omega_p^\gamma = \beta/\gamma$, so $\Psi(\omega_p) = 2\big(\frac{e\gamma}{\beta}\big)^{\beta/\gamma}\big(\frac\beta\gamma\big)^{\beta/\gamma}e^{-\beta/\gamma} = 2$. $\blacksquare$
    ///

    To detect a rhythm of period $P$ (in samples), we stretch $\Psi$ so that its peak falls on the angular frequency $2\pi/P$: component $m$, whose period is $P_m := N/m$ and whose angular frequency is $2\pi m/N$, gets the response
    $$\Psi\Big(\omega_p\frac{P}{2\pi}\cdot\frac{2\pi m}{N}\Big) = \Psi\Big(\omega_p\frac{Pm}{N}\Big) = \Psi\Big(\omega_p\frac{P}{P_m}\Big).$$
    By the [Peak lemma](#ch22-lem-peak-of-the-morse-wavelet), this response is $2$ when $P_m = P$ and falls off as $P_m$ moves away from $P$ in either direction. It depends only on the ratio $P/P_m$, so the responses for different $P$ are shifted copies of one another on a logarithmic period axis: the response for 24 h is as wide, in ratio terms, as the response for 2 h. With the papers' $\beta = 5$ and $\gamma = 3$, half of the peak response is reached at periods $0.77P$ and $1.43P$.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-interactive-shaping-the-morse-wavelet -->
    ### Interactive: Shaping the Morse Wavelet

    The left panel shows the wavelet in time: the kernel produced by the response $\Psi(\omega_p P/P_m)$ for a record of eight days, scaled so that its modulus peaks at $1$. Its real part (solid), imaginary part (dashed), and modulus (gray envelope) are drawn against time from the kernel's center, in hours. The right panel shows the gain $\frac12\Psi(\omega_p P/P')$ against the period $P'$ of an input component; the factor $\frac12$ is explained by the [Band-Pass Filter Outputs theorem](#ch22-thm-wavelet-coefficients-are-band-pass-filter-outputs) below. The sliders set $\beta$, $\gamma$, and the period $P$. Raise $\beta$ or $\gamma$ and watch the time-bandwidth trade-off: more oscillations fit under the envelope and the gain curve narrows, so the filter tells periods apart better but tells moments apart worse. Changing $P$ only stretches both panels.
    """)


@app.cell(hide_code=True)
def _(mo):
    shape_beta = mo.ui.slider(1.0, 20.0, 0.5, value=5.0, label=r"$\beta$", show_value=True)
    shape_gamma = mo.ui.slider(1.0, 6.0, 0.5, value=3.0, label=r"$\gamma$", show_value=True)
    shape_period = mo.ui.slider(steps=[1, 2, 3, 6, 12, 24], value=2, label="period $P$ (h)", show_value=True)
    return shape_beta, shape_gamma, shape_period


@app.cell(hide_code=True)
def _(
    MINUTES_PER_DAY,
    N_DAYS,
    finish,
    graphic,
    kernel_of,
    mo,
    morse_response,
    np,
    plt,
    shape_beta,
    shape_gamma,
    shape_period,
):
    _beta, _gamma, _P_h = float(shape_beta.value), float(shape_gamma.value), float(shape_period.value)
    _N = N_DAYS * MINUTES_PER_DAY
    _psi = np.fft.fftshift(kernel_of(60 * _P_h, _N, _beta, _gamma))
    _psi = _psi / np.abs(_psi).max()
    _t_h = (np.arange(_N) - _N // 2) / 60
    _halfwidth_h = np.abs(_t_h[np.abs(_psi) >= np.exp(-2)]).max()
    _window = min(4 * _P_h, _N / 120)

    _fig, (_a1, _a2) = plt.subplots(1, 2, figsize=(9.5, 3.8))
    _sel = np.abs(_t_h) <= _window
    _a1.fill_between(_t_h[_sel], -np.abs(_psi[_sel]), np.abs(_psi[_sel]), color="0.85", lw=0, label="modulus")
    _a1.plot(_t_h[_sel], _psi[_sel].real, color="C0", lw=1.2, label="real part")
    _a1.plot(_t_h[_sel], _psi[_sel].imag, color="C0", lw=1.0, ls="--", label="imaginary part")
    _a1.set_xlabel("time from the kernel's center (h)")
    _a1.set_ylabel("kernel (scaled)")
    _a1.set_title(rf"wavelet in time, $P = {_P_h:g}$ h", style="italic")
    _a1.legend(fontsize=8, loc="upper right")
    _Pp = np.exp(np.linspace(np.log(_P_h / 8), np.log(_P_h * 8), 600))
    _omega_p = (_beta / _gamma) ** (1 / _gamma)
    _gain = 0.5 * morse_response(_omega_p * _P_h / _Pp, _beta, _gamma)
    _a2.plot(_Pp, _gain, color="C1", lw=1.5)
    _a2.axvline(_P_h, color="k", lw=0.8, ls=":")
    _a2.set_xscale("log")
    _a2.set_ylim(0, 1.05)
    _a2.set_xlabel("period $P'$ of an input component (h)")
    _a2.set_ylabel(r"gain $\frac{1}{2}\Psi(\omega_p P/P')$")
    _a2.set_title("frequency response", style="italic")
    for _a in (_a1, _a2):
        finish(_a)
    _fig.tight_layout()
    _half = _Pp[_gain >= 0.5]
    _txt = mo.md(
        rf"Time-bandwidth product $\beta\gamma = {_beta * _gamma:g}$. "
        rf"The envelope stays above $e^{{-2}}$ of its peak within ${_halfwidth_h:.2f}$ h $= {_halfwidth_h / _P_h:.2f}P$ of the center; "
        rf"the gain is at least $\frac12$ for periods from ${_half.min():.3g}$ h to ${_half.max():.3g}$ h."
    )
    _out = mo.vstack([mo.hstack([shape_beta, shape_gamma, shape_period], justify="start", wrap=True), graphic(_fig), _txt])
    plt.close(_fig)
    _out


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    With $\beta = 5$ and $\gamma = 3$ there are about two and a half oscillations under the envelope, and the envelope lasts about $1.25P$ on either side of its center. @smarr2017 report that other choices with $\beta$ from 3 to 8 and $\gamma$ from 2 to 5 did not change their findings.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-the-wavelet-transform -->
    ### The Wavelet Transform

    /// note | 📖 **Definition**
    <u>**Wavelet transform**</u>

    Let $z_0, \ldots, z_{N-1}$ be a real record with DFT $Z$, let $\Psi$ be a {term}`Morse wavelet <morse wavelet>` with peak $\omega_p$, and let $P > 0$ be a period in samples. The *wavelet coefficients* of $z$ at period $P$ are, for $k = 0, \ldots, N-1$,
    $$W_P[k] := \frac1N\sum_{0 < m < N/2}\Psi\Big(\omega_p\frac{Pm}{N}\Big)Z_m\,e^{2\pi i mk/N}.$$
    The wavelet transform of $z$ on a set of periods is the family of {term}`sequences <sequence>` $W_P$, one for each period $P$ in the set.
    ///

    By [DFT Inversion](#ch22-thm-dft-inversion), $W_P$ is the inverse DFT of the sequence that equals $\Psi(\omega_p Pm/N)Z_m$ for $0 < m < N/2$ and $0$ for the other $m$, so the [Convolution Theorem](#ch22-thm-convolution-theorem) makes it a circular convolution of $z$ with a complex kernel. That kernel is the wavelet in time drawn above. The coefficient $W_P[k]$ is complex. The [Band-Pass Filter Outputs theorem](#ch22-thm-wavelet-coefficients-are-band-pass-filter-outputs) says what its real part means, and the [Amplitude Recovery theorem](#ch22-thm-amplitude-recovery) what its modulus means.

    /// admonition | 📐 **Theorem (Wavelet Coefficients Are Band-Pass Filter Outputs)**
        attrs: {class: theorem, id: ch22-thm-wavelet-coefficients-are-band-pass-filter-outputs}
    For every real record $z$ and every period $P > 0$, $\operatorname{Re} W_P = g \circledast z$ for a real kernel $g$ whose {term}`frequency response` is real and symmetric, with
    $$\begin{aligned}
    G_m = G_{N-m} &= \tfrac12\Psi\Big(\omega_p\frac{P}{P_m}\Big) \text{ for } 0 < m < N/2,\\
    G_0 &= 0, \qquad G_{N/2} = 0 \text{ (if } N \text{ is even)}.
    \end{aligned}$$
    The gain $G_m$ is at most $1$; it equals $1$ exactly when the period $P_m = N/m$ equals $P$; and it decreases strictly as $P_m$ moves away from $P$ in either direction.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Write $\Psi_m := \Psi(\omega_p Pm/N)$, which is real. By part 1 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential), the [Real Records lemma](#ch22-lem-real-records), and $e^{-2\pi i mk/N} = e^{2\pi i(N-m)k/N}$,
    $$\begin{aligned}
    \overline{W_P[k]} &= \frac1N\sum_{0<m<N/2}\Psi_m\overline{Z_m}\,e^{-2\pi i mk/N}\\
    &= \frac1N\sum_{0 < m < N/2}\Psi_m Z_{N-m}\,e^{2\pi i(N-m)k/N}\\
    &= \frac1N\sum_{N/2 < m' < N}\Psi_{N-m'}Z_{m'}e^{2\pi i m'k/N},
    \end{aligned}$$
    with $m' := N - m$. Adding $W_P[k]$ and dividing by $2$ gives $\operatorname{Re} W_P[k] = \frac1N\sum_{m=0}^{N-1}G_m Z_m e^{2\pi i mk/N}$ with $G$ as stated. Let $g$ be the inverse DFT of $G$; by [DFT Inversion](#ch22-thm-dft-inversion) its DFT is $G$. By the [Convolution Theorem](#ch22-thm-convolution-theorem) the DFT of $g \circledast z$ is $G_mZ_m$, so by [DFT Inversion](#ch22-thm-dft-inversion) $g \circledast z = \operatorname{Re} W_P$. $G$ is real and symmetric, so $g$ is real by the [Real Records lemma](#ch22-lem-real-records). The {term}`statements <statement>` about the gain follow from the [Peak lemma](#ch22-lem-peak-of-the-morse-wavelet): $\Psi \le 2$ with equality only at $\omega_p$, that is, only when $P/P_m = 1$. As $P_m$ grows beyond $P$, the argument $\omega_p P/P_m$ decreases from $\omega_p$, where $\Psi$ is increasing; as $P_m$ shrinks below $P$, the argument grows beyond $\omega_p$, where $\Psi$ is decreasing. $\blacksquare$
    ///

    So $\operatorname{Re} W_P$ is the record passed through a band-pass filter centered on period $P$, and its gain is exactly $1$ at period $P$. The modulus $|W_P[k]|$ measures how large that filtered signal is at time $k$, as the [Amplitude Recovery theorem](#ch22-thm-amplitude-recovery) shows for a single sinusoid.

    /// admonition | 📐 **Theorem (Amplitude Recovery)**
        attrs: {class: theorem, id: ch22-thm-amplitude-recovery}
    Let $z_k = c + A\cos(2\pi mk/N + \varphi)$ with a constant $c$, an amplitude $A > 0$, and an {term}`integer <integers>` $m$ with $0 < m < N/2$. Then for every $P > 0$ and every $k$,
    $$\begin{aligned}
    W_P[k] &= \frac A2\Psi\Big(\omega_p\frac{Pm}{N}\Big)e^{i(2\pi mk/N + \varphi)}, \qquad\text{so}\\
    |W_P[k]| &= \frac A2\Psi\Big(\omega_p\frac{P}{P_m}\Big).
    \end{aligned}$$
    In particular, at the matching period $P = P_m = N/m$, $|W_P[k]| = A$ and $\operatorname{Re} W_P[k] = A\cos(2\pi mk/N + \varphi)$ for every $k$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    The DFT of the constant $c$ is $cN$ at $m' = 0$ and $0$ elsewhere (by the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials)), and $m' = 0$ is excluded from the sum defining $W_P$. By the [DFT of a Sinusoid lemma](#ch22-lem-dft-of-a-sinusoid), the only component with $0 < m' < N/2$ is $Z_m = \frac{AN}{2}e^{i\varphi}$. So $W_P[k] = \frac1N\Psi(\omega_p Pm/N)\frac{AN}2 e^{i\varphi}e^{2\pi i mk/N}$, which is the stated formula by part 2 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential). Its modulus follows from $|e^{i\theta}| = 1$ and the multiplicativity of the modulus. At $P = P_m$, $\Psi(\omega_p) = 2$ by the [Peak lemma](#ch22-lem-peak-of-the-morse-wavelet). $\blacksquare$
    ///

    The bandpass normalization is what makes the wavelet coefficients come out in the units of the signal. For a rhythm of period near $P$, $|W_P[k]|$ estimates the rhythm's amplitude at time $k$ in $^\circ$C or counts/min, and $\operatorname{Re} W_P[k]$ estimates the rhythm itself.

    /// tip | **Wavelet Transforms in Other Texts**
    Most texts define the continuous {term}`wavelet transform` of a {term}`function` of time as the integral of the function against shifted and stretched copies of a wavelet $\psi$, indexed by a *scale* $s$ rather than a period. For a {term}`Morse wavelet <morse wavelet>` the two are related by $s = \omega_pP/(2\pi)$, and the peak of the stretched response $\Psi(s\omega)$ falls at the period $P$ [@lilly2009]. Our {term}`definition` is the discrete version of that integral: a sum over the samples of a record that repeats every $N$ samples, evaluated at the sample times. By the [Convolution Theorem](#ch22-thm-convolution-theorem) the sum can be computed through the DFT, which is the standard method [@torrence1998].
    ///

    The code computes the transform exactly as defined. It uses the grid of periods introduced in [The Scalogram](#ch22-sec-the-scalogram-and-the-cone-of-influence) below: $P_j = 2^{j/16}$ h for $j = 0, \ldots, 84$.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    BETA, GAMMA = 5.0, 3.0  # the Morse parameters of both papers
    VOICES = 16  # grid periods per doubling of the period
    # the grid P_j = 2^(j/16) h, from 1 h to 38 h
    PERIODS_H = 2.0 ** (np.arange(85) / VOICES)


    def morse_response(omega, beta=BETA, gamma=GAMMA):
        "\"\"Return the frequency-domain generalized Morse wavelet Psi(omega)."\"\"
        a = 2 * (np.e * gamma / beta) ** (beta / gamma)
        w = np.maximum(omega, 0.0)
        return np.where(omega > 0, a * w**beta * np.exp(-(w**gamma)), 0.0)


    def wavelet_transform(z, periods, beta=BETA, gamma=GAMMA):
        "\"\"Return W[..., j, k], the coefficients W_P[k] of the records z.

        Here P = periods[j], in samples.
        "\"\"
        N = z.shape[-1]
        m = np.arange(N)
        inside = (m > 0) & (2 * m < N)          # the components 0 < m < N/2
        omega_p = (beta / gamma) ** (1 / gamma)
        Z = np.fft.fft(z, axis=-1)
        W = []
        for P in periods:
            Psi = morse_response(omega_p * P * m / N, beta, gamma)
            W.append(np.fft.ifft(np.where(inside, Psi, 0.0) * Z))
        return np.stack(W, axis=-2)
    ```
    """)


@app.cell
def wavelets(np):
    # jb: include=false
    BETA, GAMMA = 5.0, 3.0  # the Morse parameters of both papers
    VOICES = 16  # grid periods per doubling of the period
    # the grid P_j = 2^(j/16) h, from 1 h to 38 h
    PERIODS_H = 2.0 ** (np.arange(85) / VOICES)


    def morse_response(omega, beta=BETA, gamma=GAMMA):
        """Return the frequency-domain generalized Morse wavelet Psi(omega)."""
        a = 2 * (np.e * gamma / beta) ** (beta / gamma)
        w = np.maximum(omega, 0.0)
        return np.where(omega > 0, a * w**beta * np.exp(-(w**gamma)), 0.0)


    def wavelet_transform(z, periods, beta=BETA, gamma=GAMMA):
        """Return W[..., j, k], the coefficients W_P[k] of the records z.

        Here P = periods[j], in samples.
        """
        N = z.shape[-1]
        m = np.arange(N)
        inside = (m > 0) & (2 * m < N)          # the components 0 < m < N/2
        omega_p = (beta / gamma) ** (1 / gamma)
        Z = np.fft.fft(z, axis=-1)
        W = []
        for P in periods:
            Psi = morse_response(omega_p * P * m / N, beta, gamma)
            W.append(np.fft.ifft(np.where(inside, Psi, 0.0) * Z))
        return np.stack(W, axis=-2)

    return BETA, GAMMA, PERIODS_H, VOICES, morse_response, wavelet_transform


@app.cell
def kernels(
    BETA,
    GAMMA,
    MINUTES_PER_DAY,
    N_DAYS,
    PERIODS_H,
    morse_response,
    np,
):
    # jb: include=false
    def kernel_of(P, N, beta=BETA, gamma=GAMMA):
        """Return the complex kernel of W_P (P in samples) for records of length N, centered at index 0."""
        _m = np.arange(N)
        _inside = (_m > 0) & (2 * _m < N)
        _omega_p = (beta / gamma) ** (1 / gamma)
        return np.fft.ifft(np.where(_inside, morse_response(_omega_p * P * _m / N, beta, gamma), 0.0))

    def coi_halfwidth(P, N):
        """Return w_P in samples: the largest circular distance at which |kernel| >= exp(-2) max |kernel|."""
        _mod = np.abs(kernel_of(P, N))
        _dist = np.minimum(np.arange(N), N - np.arange(N))
        return _dist[_mod >= np.exp(-2) * _mod.max()].max()

    COI_DAYS = np.array([coi_halfwidth(60 * _P, N_DAYS * MINUTES_PER_DAY) for _P in PERIODS_H]) / MINUTES_PER_DAY
    return COI_DAYS, kernel_of


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Editable code:** the output below is produced by the code in the editor that follows it. Edit the code and re-run the cell to see how the output changes.
    """)


@app.cell
def _(mo, np, wavelet_transform):
    # jb: editor=true server-output=false
    # Check the Amplitude Recovery theorem on a sinusoid with a whole number
    # of cycles.
    N = 8 * 1440                            # eight days of minutes
    A, period_h, phase = 0.5, 2.0, 1.0      # amplitude, period (h), phase (rad)
    m = round(N / (60 * period_h))          # the nearest DFT component
    k = np.arange(N)
    z = 37.0 + A * np.cos(2 * np.pi * m * k / N + phase)
    W = wavelet_transform(z, [N / m])[0]    # the matching period P = N/m
    mo.md(f"min |W| = {np.abs(W).min():.6f}, "
          f"max |W| = {np.abs(W).max():.6f}, A = {A}")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **A whole number of cycles.** The [Amplitude Recovery theorem](#ch22-thm-amplitude-recovery) is exact for periods $N/m$. A rhythm whose period does not divide the record into whole cycles spreads over neighboring DFT components, and $|W_P|$ then ripples slightly, most near the ends of the record. (In the editable code, try `m = N / (60 * period_h) + 0.5`.)
    - **Finite resolution in period.** The gain falls off gradually, from $1$ at $P$ to $\frac12$ at $0.77P$ and $1.43P$. A rhythm with period $P'$ near $P$ contributes about $\frac A2\Psi(\omega_pP/P')$ to $|W_P|$, so two rhythms whose periods differ by less than this width are not separated, and a single rhythm also shows up at neighboring periods.
    - **Finite resolution in time.** The kernel lasts about $1.25P$ on either side of its center. A rhythm whose amplitude changes slowly compared with that duration has $|W_P[k]|$ close to its current amplitude; faster changes are smeared over the kernel's duration.
    - **Rhythms that are not {term}`sinusoids <sinusoid>`.** A rhythm that repeats every 24 h but is not a cosine, such as a sharp rise at lights-off, is a sum of components with periods 24 h, 12 h, 8 h, 6 h, and so on (24 h divided by each whole number), by the [Real Records Are Sums of Sinusoids theorem](#ch22-thm-real-records-are-sums-of-sinusoids). Its {term}`wavelet transform` shows amplitude at all of those periods, down into the 1–3 h band.
    - **The record repeats.** The DFT treats the record as one period of a {term}`signal` that repeats forever, so near the start and the end the coefficients mix the two ends of the record. The {term}`cone of influence` below marks where.
    ///
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-the-scalogram-and-the-cone-of-influence -->
    ### The Scalogram and the Cone of Influence

    /// note | 📖 **Definition**
    <u>**Scalogram**</u>

    The scalogram of a record $z$ on a grid of periods $P_0 < P_1 < \cdots < P_J$ is the array of moduli $|W_{P_j}[k]|$, for $j = 0, \ldots, J$ and $k = 0, \ldots, N-1$, usually drawn as an image with time across and period up.
    ///

    We use the grid $P_j = 2^{j/V}$ h for $j = 0, \ldots, 84$, with $V = 16$ grid periods per doubling of the period (*voices per octave*). It runs from 1 h to $2^{84/16} \approx 38$ h, matching the 1–39 h analyzed by @smarr2017. Equal spacing in $\ln P$ suits the responses, which are shifted copies of one another on a logarithmic period axis.

    Each kernel wraps around the ends of the record. A coefficient near the start of the record therefore depends on samples near its end, and the longer the period, the further into the record this reaches. We mark the affected coefficients, following the idea of @torrence1998.

    /// note | 📖 **Definition**
    <u>**Cone of influence**</u>

    For a period $P$, let $w_P$ be the largest circular distance $\min(k, N - k)$ from index $0$ at which the kernel of $W_P$ has modulus at least $e^{-2}$ times its maximum. The cone of influence of the {term}`scalogram` is the set of pairs $(k, P_j)$ with $k < w_{P_j}$ or $k \ge N - w_{P_j}$.
    ///

    For $\beta = 5$ and $\gamma = 3$, $w_P \approx 1.25P$, so the cone of influence covers 1.25 h at each end of the record for $P = 1$ h and 30 h for $P = 24$ h. Inside the cone, a coefficient rests on the assumption that the record repeats. For the mouse records that assumption is milder than it sounds. The wrap-around joins the end of day 8, the end of a light phase, to the start of day 1, a lights-off, which is where day 9 would have begun. For the females, day 9 would also have been the next estrus, because the records span exactly two four-day cycles. Still, the animals did not literally repeat their first day, so we shade the cone of influence in every scalogram.

    The figure shows the scalograms of two of the test records from [What a Spectrum Cannot Tell](#ch22-sec-interactive-what-a-spectrum-cannot-tell). Their spectra had the same peak at 2 h. Their scalograms differ: the 2 h band lights up in every dark phase in the first and on the first four days in the second. The daily rhythm appears as the band at 24 h, and the cone of influence is shaded white at both ends. The color scale is shared and stops at $0.4\ ^\circ$C, so the daily band, whose amplitude is $0.8\ ^\circ$C, is saturated.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch22_test_scalograms.svg" class="light-only" alt="Two scalograms over eight days, period on a logarithmic axis from 1 to 38 hours. Left, for the test record whose 2-hour rhythm is on in every dark phase: a band at 2 hours appears in each dark phase and vanishes in each light phase. Right, for the record whose 2-hour rhythm is on during days 1 to 4 only: the band at 2 hours is present for the first four days and absent afterwards. Both show a strong band at 24 hours, and white shading near both ends that widens with the period." />
    <img src="public/ch22_test_scalograms_dark.svg" class="dark-only" alt="Two scalograms over eight days, period on a logarithmic axis from 1 to 38 hours. Left, for the test record whose 2-hour rhythm is on in every dark phase: a band at 2 hours appears in each dark phase and vanishes in each light phase. Right, for the record whose 2-hour rhythm is on during days 1 to 4 only: the band at 2 hours is present for the first four days and absent afterwards. Both show a strong band at 24 hours, and white shading near both ends that widens with the period." />
    """)


@app.cell
def scalogram_drawing(COI_DAYS, PERIODS_H, np):
    # jb: include=false
    def draw_scalogram(ax, amplitude, n_days, vmax=None):
        """Draw a scalogram (periods PERIODS_H by time) with the cone of influence shaded; return the image."""
        _y = np.log2(PERIODS_H)
        _dy = _y[1] - _y[0]
        _im = ax.imshow(amplitude, aspect="auto", origin="lower", cmap="viridis", vmin=0, vmax=vmax,
                        extent=[0, n_days, _y[0] - _dy / 2, _y[-1] + _dy / 2], interpolation="nearest")
        ax.fill_betweenx(_y, 0, COI_DAYS, color="white", alpha=0.55, lw=0)
        ax.fill_betweenx(_y, n_days - COI_DAYS, n_days, color="white", alpha=0.55, lw=0)
        _ticks = [1, 2, 3, 6, 12, 24]
        ax.set_yticks(np.log2(_ticks), [str(_t) for _t in _ticks])
        ax.set_ylabel("period $P$ (h)")
        return _im

    return (draw_scalogram,)


@app.cell
def make_test_scalogram_fig(
    PERIODS_H,
    draw_scalogram,
    np,
    plt,
    save_themed,
    test_record,
    wavelet_transform,
):
    # jb: include=false
    _cases = ["every dark phase", "days 1 to 4 only"]
    _scalograms = [np.abs(wavelet_transform(test_record(_case), 60 * PERIODS_H)) for _case in _cases]

    def _draw():
        _fig, _axes = plt.subplots(1, 2, figsize=(9.5, 3.8), sharey=True)
        for _ax, _case, _A in zip(_axes, _cases, _scalograms):
            _im = draw_scalogram(_ax, _A, 8, vmax=0.4)
            _ax.set_title(f"2 h rhythm on during: {_case}", style="italic", fontsize=10)
            _ax.set_xlabel("time (days)")
        _axes[1].set_ylabel("")
        _cb = _fig.colorbar(_im, ax=_axes, shrink=0.9, pad=0.02)
        _cb.set_label(r"$|W_P[k]|$ ($^\circ$C)")
        return _fig

    save_themed(_draw, "ch22_test_scalograms")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-interactive-the-scalogram-of-one-mouse -->
    ### Interactive: The Scalogram of One Mouse

    Choose an animal and a signal. The top panel shows the record, with dark phases shaded; the bottom panel shows its scalogram on the grid above, with the cone of influence shaded white and the ultradian (1–3 h) and circadian (23–25 h) bands marked by dashed lines. The colors are scaled to the 99th percentile of the scalogram, which is printed below. Look for three things: the band at 24 h, the 1–3 h band switching on and off within each day, and, in females, a quieter 1–3 h band on days 1 and 5. Then compare a female with a male.
    """)


@app.cell(hide_code=True)
def _(ANIMALS, mo):
    scal_animal = mo.ui.dropdown(options=ANIMALS, value="female 2", label="animal")
    scal_signal = mo.ui.radio(options={"core body temperature (CBT)": "CBT", "locomotor activity (LA)": "LA"},
                              value="core body temperature (CBT)", label="signal")
    return scal_animal, scal_signal


@app.cell(hide_code=True)
def _(
    MINUTES_PER_DAY,
    PERIODS_H,
    SEX_COLOR,
    UNIT,
    animal_record,
    draw_scalogram,
    finish,
    mo,
    np,
    plt,
    scal_animal,
    scal_signal,
    shade_dark,
    themed_graphic,
    wavelet_transform,
):
    _z = animal_record(scal_animal.value, scal_signal.value)
    _unit = UNIT[scal_signal.value]
    _A = np.abs(wavelet_transform(_z, 60 * PERIODS_H))
    _vmax = np.percentile(_A, 99)

    def _draw():
        _fig, (_a1, _a2) = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True, gridspec_kw=dict(height_ratios=[1, 2]))
        shade_dark(_a1, 8)
        _a1.plot(np.arange(_z.size) / MINUTES_PER_DAY, _z, color=SEX_COLOR[scal_animal.value.split()[0]], lw=0.4)
        _a1.set_ylabel(f"{scal_signal.value} ({_unit})")
        _a1.set_title(scal_animal.value, style="italic")
        finish(_a1)
        _im = draw_scalogram(_a2, _A, 8, vmax=_vmax)
        for _P in (1, 3, 23, 25):
            _a2.axhline(np.log2(_P), color="white", lw=0.8, ls="--")
        _a2.set_xlabel("time (days)")
        _a2.set_xlim(0, 8)
        _cb = _fig.colorbar(_im, ax=[_a1, _a2], shrink=0.6, pad=0.02, anchor=(0, 0))
        _cb.set_label(rf"$|W_P[k]|$ ({_unit})")
        return _fig

    _txt = mo.md(f"Color scale: 0 to {_vmax:.3g} {_unit} (the 99th percentile of this scalogram).")
    mo.vstack([mo.hstack([scal_animal, scal_signal], justify="start", wrap=True), themed_graphic(_draw), _txt])


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-filtering-by-timescale -->
    ## Filtering by Timescale

    Each $\operatorname{Re} W_P$ is the output of a band-pass filter. Summing these outputs over a band of grid periods gives a filter for the whole band, and summing over all periods gives back the record, up to its mean and its slowest and fastest components. The integral in the [Scale Integral lemma](#ch22-lem-scale-integral) sets the normalization.

    /// admonition | 📐 **Lemma (Scale Integral)**
        attrs: {class: lemma, id: ch22-lem-scale-integral}
    Let $\beta \ge 1$ and $\gamma > 0$. The {term}`improper integral` $C_\Psi := \int_0^\infty \frac{\Psi(\xi)}{\xi}\,d\xi$ converges and is positive, and for every $\omega > 0$,
    $$\lim_{U \to \infty}\int_{-U}^{U}\Psi(e^u\omega)\,du = C_\Psi.$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    For $\xi > 0$ the integrand is $a_{\beta,\gamma}\,\xi^{\beta - 1}e^{-\xi^\gamma} > 0$. On $[0, 1]$ it extends continuously to $\xi = 0$ (with value $0$ if $\beta > 1$ and $a_{\beta,\gamma}$ if $\beta = 1$), so it is integrable there ([Appendix C](#appc-thm-continuous-functions-are-integrable)). On $[1, \infty)$, choose an {term}`integer <integers>` $n$ with $\gamma n \ge \beta + 1$. Every term of the exponential {term}`series` is nonnegative, so $e^t \ge t^n/n!$ for $t \ge 0$, and with $t = \xi^\gamma$ the integrand is at most $a_{\beta,\gamma}\,n!\,\xi^{\beta - 1 - \gamma n} \le a_{\beta,\gamma}\,n!\,\xi^{-2}$. Since $\int_1^\infty \xi^{-2}\,d\xi = 1$, the [comparison test for integrals](#appc-thm-comparison-test-for-integrals) gives convergence. For the limit, substitute $\xi = e^u\omega$, which is {term}`differentiable` and increasing with $d\xi = \xi\,du$ ([integration by substitution](#appc-thm-integration-by-substitution)): $\int_{-U}^{U}\Psi(e^u\omega)\,du = \int_{e^{-U}\omega}^{e^U\omega}\frac{\Psi(\xi)}{\xi}\,d\xi$, which tends to $C_\Psi$ as $U \to \infty$. $\blacksquare$
    ///

    For $\beta = 5$ and $\gamma = 3$, a Riemann sum gives $C_\Psi = 1.3600$.[^gamma-function] On the grid $P_j = 2^{j/V}$ h, the numbers $u_j := \ln P_j$ are equally spaced by $\Delta := (\ln 2)/V$, and the response of $W_{P_j}$ to component $m$ is $\Psi(\omega_p P_j/P_m) = \Psi(e^{u_j}\omega_p/P_m)$ (with periods in the same units). So $\Delta\sum_j\Psi(\omega_pP_j/P_m)$ is a Riemann sum ([Appendix C](#appc-sec-the-riemann-integral)) for $\int\Psi(e^u\omega_p/P_m)\,du$ over the range of the $u_j$. When that range extends well beyond $\ln P_m$ on both sides, the [Scale Integral lemma](#ch22-lem-scale-integral) makes the sum close to $C_\Psi$.

    [^gamma-function]: In terms of the gamma function, $C_\Psi = \frac{a_{\beta,\gamma}}{\gamma}\Gamma(\beta/\gamma)$, which agrees with the Riemann sum to ten digits; we do not need the gamma function.

    /// admonition | 📐 **Theorem (Wavelet Band Filter)**
        attrs: {class: theorem, id: ch22-thm-wavelet-band-filter}
    Let $\mathcal J$ be a set of indices of grid periods, and let $\Delta := (\ln 2)/V$. For every real record $z$, the {term}`sequence`
    $$y_k := \frac{2\Delta}{C_\Psi}\sum_{j \in \mathcal J}\operatorname{Re} W_{P_j}[k]$$
    is the output of a {term}`circular convolution` filter whose {term}`frequency response` is real and symmetric, with
    $$\begin{aligned}
    G^{\mathcal J}_m = G^{\mathcal J}_{N-m} &= \frac{\Delta}{C_\Psi}\sum_{j \in \mathcal J}\Psi\Big(\omega_p\frac{P_j}{P_m}\Big)\\
    &\qquad \text{for } 0 < m < N/2,\\
    G^{\mathcal J}_0 &= 0, \qquad G^{\mathcal J}_{N/2} = 0 \text{ (if } N \text{ is even)}.
    \end{aligned}$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By the [Band-Pass Filter Outputs theorem](#ch22-thm-wavelet-coefficients-are-band-pass-filter-outputs), $\operatorname{Re} W_{P_j} = g^{(j)} \circledast z$ with real kernels $g^{(j)}$ whose responses are $\frac12\Psi(\omega_pP_j/P_m)$ for $0 < m < N/2$, extended symmetrically and with $0$ at $m = 0$ and $m = N/2$. {term}`Circular convolution <circular convolution>` is linear in the kernel, $(cg + c'g') \circledast z = c(g \circledast z) + c'(g' \circledast z)$, and so is the DFT. Therefore $y = g \circledast z$ with $g := \frac{2\Delta}{C_\Psi}\sum_{j \in \mathcal J}g^{(j)}$, whose response is $\frac{2\Delta}{C_\Psi}\sum_{j\in\mathcal J}\frac12\Psi(\omega_pP_j/P_m)$. $\blacksquare$
    ///

    By the Riemann-sum argument, $G^{\mathcal J}_m$ is close to $1$ for components whose period lies well inside the band of periods $\{P_j : j \in \mathcal J\}$, and close to $0$ for components far outside it. With every grid period included, $G_m$ is above $0.96$ for all periods from 2 h to 24 h, so $y$ is the record without its mean and without its components slower than about 38 h or faster than about 1 h: an approximate *reconstruction* of the record from its wavelet transform. A band narrower than the response of a single wavelet cannot be isolated this way. The circadian band from 23 h to 25 h contains only two grid periods, and its band filter has a gain of at most 0.13, because the response of a single wavelet (half gain from $0.77P$ to $1.43P$) is far wider than the band. The code computes $C_\Psi$ and applies the band filter.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def in_band(band_h):
        "\"\"Return the indices j of the grid periods P_j inside band_h (hours)."\"\"
        return np.flatnonzero((PERIODS_H >= band_h[0]) & (PERIODS_H <= band_h[1]))


    def scale_integral(beta=BETA, gamma=GAMMA, du=1e-4):
        "\"\"Return C_Psi, the integral of Psi(e^u) over u, by a Riemann sum."\"\"
        # Psi(e^u) is negligible outside this range
        u = np.arange(-15.0, 5.0, du)
        return np.sum(morse_response(np.exp(u), beta, gamma)) * du


    def band_filter(z, band_h):
        "\"\"Return y, the record z passed through the wavelet band filter.

        The band band_h is in hours.
        "\"\"
        W = wavelet_transform(z, 60 * PERIODS_H[in_band(band_h)])
        delta = np.log(2) / VOICES
        return 2 * delta / scale_integral() * W.real.sum(axis=-2)
    ```
    """)


@app.cell
def band_filters(
    BETA,
    GAMMA,
    PERIODS_H,
    VOICES,
    morse_response,
    np,
    wavelet_transform,
):
    # jb: include=false
    def in_band(band_h):
        """Return the indices j of the grid periods P_j inside band_h (hours)."""
        return np.flatnonzero((PERIODS_H >= band_h[0]) & (PERIODS_H <= band_h[1]))


    def scale_integral(beta=BETA, gamma=GAMMA, du=1e-4):
        """Return C_Psi, the integral of Psi(e^u) over u, by a Riemann sum."""
        # Psi(e^u) is negligible outside this range
        u = np.arange(-15.0, 5.0, du)
        return np.sum(morse_response(np.exp(u), beta, gamma)) * du


    def band_filter(z, band_h):
        """Return y, the record z passed through the wavelet band filter.

        The band band_h is in hours.
        """
        W = wavelet_transform(z, 60 * PERIODS_H[in_band(band_h)])
        delta = np.log(2) / VOICES
        return 2 * delta / scale_integral() * W.real.sum(axis=-2)

    return band_filter, in_band, scale_integral


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-interactive-a-wavelet-band-filter -->
    ### Interactive: A Wavelet Band Filter

    Choose an animal, a signal, and a band of periods. The top panel shows the band filter's gain $G^{\mathcal J}$ against the period of an input component, computed from the formula in the [Wavelet Band Filter theorem](#ch22-thm-wavelet-band-filter), with the chosen band shaded. The bottom panel shows the record minus its mean (gray) and the filter's output $y$ (orange), over the eight days with dark phases shaded. Start with the ultradian band, 1–3 h, and watch the output's amplitude change with the time of day. Then try 16–38 h, which leaves the daily rhythm, and 1–38 h, which reconstructs nearly the whole record. Finally try 23–25 h, the papers' circadian band, and see its gain stay far below $1$.
    """)


@app.cell(hide_code=True)
def _(ANIMALS, mo):
    filt_animal = mo.ui.dropdown(options=ANIMALS, value="female 2", label="animal")
    filt_signal = mo.ui.radio(options={"core body temperature (CBT)": "CBT", "locomotor activity (LA)": "LA"},
                              value="core body temperature (CBT)", label="signal")
    filt_band = mo.ui.range_slider(steps=[1, 1.5, 2, 3, 4, 6, 8, 12, 16, 20, 23, 25, 30, 38], value=[1, 3],
                                   label="band of periods (h)", show_value=True)
    return filt_animal, filt_band, filt_signal


@app.cell(hide_code=True)
def _(
    BETA,
    GAMMA,
    MINUTES_PER_DAY,
    PERIODS_H,
    UNIT,
    VOICES,
    animal_record,
    band_filter,
    filt_animal,
    filt_band,
    filt_signal,
    finish,
    graphic,
    in_band,
    mo,
    morse_response,
    np,
    plt,
    scale_integral,
    shade_dark,
):
    _band = (float(filt_band.value[0]), float(filt_band.value[1]))
    _z = animal_record(filt_animal.value, filt_signal.value)
    _unit = UNIT[filt_signal.value]
    _j = in_band(_band)
    _omega_p = (BETA / GAMMA) ** (1 / GAMMA)
    _Pp = np.exp(np.linspace(np.log(0.25), np.log(200), 800))
    _G = np.log(2) / VOICES / scale_integral() * morse_response(
        _omega_p * PERIODS_H[_j][None, :] / _Pp[:, None]).sum(axis=1)

    _fig, (_a1, _a2) = plt.subplots(2, 1, figsize=(9, 6.0), gridspec_kw=dict(height_ratios=[2, 3]))
    _a1.axvspan(_band[0], _band[1], color="C1", alpha=0.2, lw=0)
    _a1.plot(_Pp, _G, color="C1", lw=1.5)
    _a1.set_xscale("log")
    _a1.set_xlim(0.25, 200)
    _a1.set_ylim(0, 1.1)
    _a1.set_xticks([0.25, 0.5, 1, 2, 3, 6, 12, 24, 48, 96, 192],
                   ["0.25", "0.5", "1", "2", "3", "6", "12", "24", "48", "96", "192"])
    _a1.set_xlabel("period of an input component (h)")
    _a1.set_ylabel(r"gain $G^{\mathcal{J}}$")
    _a1.set_title(f"band {_band[0]:g}-{_band[1]:g} h: {_j.size} grid periods", style="italic")
    if _j.size:
        _y = band_filter(_z, _band)
    else:
        _y = np.zeros_like(_z)
    _t = np.arange(_z.size) / MINUTES_PER_DAY
    shade_dark(_a2, 8)
    _a2.plot(_t, _z - _z.mean(), color="0.6", lw=0.4, label="record minus its mean")
    _a2.plot(_t, _y, color="C1", lw=0.6, label="band filter output $y$")
    _a2.set_xlim(0, 8)
    _a2.set_xlabel("time (days)")
    _a2.set_ylabel(f"{filt_signal.value} ({_unit})")
    _a2.legend(fontsize=8, loc="upper right", ncol=2)
    for _a in (_a1, _a2):
        finish(_a)
    _fig.tight_layout()
    _share = np.var(_y) / np.var(_z)
    _txt = mo.md(
        f"Largest gain: {_G.max():.2f}. The output's variance is {100 * _share:.1f}% of the record's."
        if _j.size else "The band contains no grid period."
    )
    _out = mo.vstack([mo.hstack([filt_animal, filt_signal], justify="start", wrap=True), filt_band, graphic(_fig), _txt])
    plt.close(_fig)
    _out


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-recreating-the-2017-analysis -->
    ## Recreating the 2017 Analysis

    @smarr2017 computed Morse wavelet transforms with $\beta = 5$ and $\gamma = 3$ on 14-day windows (the 12 analyzed days plus one buffer day at each end, to keep edge effects out of the analyzed days), over periods from 1 h to 39 h. They summarized each scalogram in the two bands of [The Mouse Records](#ch22-sec-the-mouse-records) by taking, at every minute, the largest value in the band.

    /// note | 📖 **Definition**
    <u>**Band amplitude**</u>

    The band amplitude of a record for a band $[P_{\text{lo}}, P_{\text{hi}}]$ of periods is the {term}`sequence` defined, for $k = 0, \ldots, N-1$, by
    $$A_{\text{band}}[k] := \max\big\{|W_{P_j}[k]| : P_{\text{lo}} \le P_j \le P_{\text{hi}}\big\},$$
    the largest {term}`scalogram` value at time $k$ among the grid periods in the band.
    ///

    The papers call this quantity "power" and do not state whether it is $|W|$ or $|W|^2$. The two choices give band maxima that are squares of each other, a strictly increasing transformation, so every rank-sum p-value is the same either way ([Comparing Two Groups](#ch22-sec-comparing-two-groups)). We report $|W|$, which by the [Amplitude Recovery theorem](#ch22-thm-amplitude-recovery) is in the units of the signal. Our records have no buffer days, so near the two ends we rely on the wrap-around discussed with the cone of influence.

    The code computes, for each sex and signal, everything the following sections use: the mean scalogram over the animals, each animal's scalogram averaged over time, and each animal's two band amplitudes. It transforms one period at a time to keep the memory small.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    # the bands of both papers, in hours
    ULTRADIAN_H = (1.0, 3.0)
    CIRCADIAN_H = (23.0, 25.0)


    def summarize(z):
        "\"\"Return summaries of the records z.

        These are the mean scalogram, the time-averaged scalograms, and the
        band amplitudes.
        "\"\"
        n_animals, N = z.shape
        mean_scalogram = np.zeros((len(PERIODS_H), N))
        time_averaged = np.zeros((n_animals, len(PERIODS_H)))
        bands = {"ultradian": np.zeros((n_animals, N)),
                 "circadian": np.zeros((n_animals, N))}
        band_limits = {"ultradian": ULTRADIAN_H, "circadian": CIRCADIAN_H}
        for j, P_h in enumerate(PERIODS_H):
            amplitude = np.abs(wavelet_transform(z, [60 * P_h])[:, 0, :])
            mean_scalogram[j] = amplitude.mean(axis=0)
            time_averaged[:, j] = amplitude.mean(axis=1)
            for name, (lo, hi) in band_limits.items():
                if lo <= P_h <= hi:
                    bands[name] = np.maximum(bands[name], amplitude)
        return dict(mean_scalogram=mean_scalogram, time_averaged=time_averaged,
                    **bands)


    summaries = {key: summarize(z) for key, z in records.items()}
    ```
    """)


@app.cell
def wavelet_summaries(PERIODS_H, np, records, wavelet_transform):
    # jb: include=false
    # the bands of both papers, in hours
    ULTRADIAN_H = (1.0, 3.0)
    CIRCADIAN_H = (23.0, 25.0)


    def summarize(z):
        """Return summaries of the records z.

        These are the mean scalogram, the time-averaged scalograms, and the
        band amplitudes.
        """
        n_animals, N = z.shape
        mean_scalogram = np.zeros((len(PERIODS_H), N))
        time_averaged = np.zeros((n_animals, len(PERIODS_H)))
        bands = {"ultradian": np.zeros((n_animals, N)),
                 "circadian": np.zeros((n_animals, N))}
        band_limits = {"ultradian": ULTRADIAN_H, "circadian": CIRCADIAN_H}
        for j, P_h in enumerate(PERIODS_H):
            amplitude = np.abs(wavelet_transform(z, [60 * P_h])[:, 0, :])
            mean_scalogram[j] = amplitude.mean(axis=0)
            time_averaged[:, j] = amplitude.mean(axis=1)
            for name, (lo, hi) in band_limits.items():
                if lo <= P_h <= hi:
                    bands[name] = np.maximum(bands[name], amplitude)
        return dict(mean_scalogram=mean_scalogram, time_averaged=time_averaged,
                    **bands)


    summaries = {key: summarize(z) for key, z in records.items()}
    return CIRCADIAN_H, summaries


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-mean-scalograms -->
    ### Mean Scalograms

    The figure shows the mean scalogram of each sex and signal: at every period and minute, the mean of $|W_P[k]|$ over the animals. The two panels of each row share a color scale. Every panel has its strongest band at 24 h, the daily rhythm. Below it, amplitude near 12 h and the 1–3 h band come and go with the time of day. The males' 1–3 h band is brighter than the females', and in the females' temperature it fades on days 1 and 5, the estrus days. These are the paper's main observations about its median scalograms.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch22_mean_scalograms.svg" class="light-only" alt="Four scalograms over eight days, period from 1 to 38 hours on a logarithmic axis: female and male core body temperature in the top row, female and male locomotor activity in the bottom row. Each has a bright band at 24 hours. A fainter band between 1 and 3 hours appears in every day, brighter for the males than for the females; in the female temperature panel it fades on days 1 and 5. The cone of influence is shaded white at both ends." />
    <img src="public/ch22_mean_scalograms_dark.svg" class="dark-only" alt="Four scalograms over eight days, period from 1 to 38 hours on a logarithmic axis: female and male core body temperature in the top row, female and male locomotor activity in the bottom row. Each has a bright band at 24 hours. A fainter band between 1 and 3 hours appears in every day, brighter for the males than for the females; in the female temperature panel it fades on days 1 and 5. The cone of influence is shaded white at both ends." />
    """)


@app.cell
def make_mean_scalogram_fig(
    UNIT,
    draw_scalogram,
    np,
    plt,
    save_themed,
    summaries,
):
    # jb: include=false
    def _draw():
        _fig, _axes = plt.subplots(2, 2, figsize=(10, 6.6), sharex=True, sharey=True)
        for _row, _signal in enumerate(["CBT", "LA"]):
            _vmax = max(np.percentile(summaries[_s, _signal]["mean_scalogram"], 99) for _s in ("female", "male"))
            for _col, _sex in enumerate(["female", "male"]):
                _ax = _axes[_row, _col]
                _im = draw_scalogram(_ax, summaries[_sex, _signal]["mean_scalogram"], 8, vmax=_vmax)
                _ax.set_title(f"{_sex}s, {_signal}", style="italic", fontsize=10)
                if _col == 1:
                    _ax.set_ylabel("")
            _cb = _fig.colorbar(_im, ax=list(_axes[_row]), shrink=0.9, pad=0.02)
            _cb.set_label(rf"mean $|W_P[k]|$ ({UNIT[_signal]})")
        for _ax in _axes[1]:
            _ax.set_xlabel("time (days)")
        return _fig

    save_themed(_draw, "ch22_mean_scalograms")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-amplitude-across-periods -->
    ### Amplitude Across Periods

    Averaging each animal's scalogram over time gives one curve per animal: the mean of $|W_P[k]|$ over $k$, as a function of $P$. The figure shows these curves (thin) and their medians over the animals of each sex (thick), with the two bands shaded; it corresponds to the "median rhythmic power" of @smarr2017. In both sexes the curves peak at 24 h, with a shoulder near 12 h (the first harmonic of a daily rhythm that is not a cosine) and a low, broad maximum near 2 h, clearest in the males. The males' median lies above the females' at every period below 30 h.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch22_amplitude_by_period.svg" class="graphic" alt="Two panels with period from 1 to 38 hours on a logarithmic axis. Left: time-averaged wavelet amplitude of core body temperature; right: of locomotor activity. Thin curves for each animal and thick median curves for each sex. All curves rise to a peak at 24 hours, with a shoulder near 12 hours and a low, broad maximum near 2 hours. The male median lies above the female median at every period below 30 hours. The ultradian band from 1 to 3 hours and the circadian band from 23 to 25 hours are shaded." />
    """)


@app.cell
def make_amplitude_by_period_fig(
    CIRCADIAN_H,
    IMAGES_DIR,
    PERIODS_H,
    SEX_COLOR,
    UNIT,
    finish,
    np,
    plt,
    summaries,
):
    # jb: include=false
    _fig, _axes = plt.subplots(1, 2, figsize=(9.5, 3.8))
    for _ax, _signal in zip(_axes, ["CBT", "LA"]):
        _ax.axvspan(1, 3, color="0.88", lw=0)
        _ax.axvspan(*CIRCADIAN_H, color="0.88", lw=0)
        for _sex in ("female", "male"):
            _curves = summaries[_sex, _signal]["time_averaged"]
            _ax.plot(PERIODS_H, _curves.T, color=SEX_COLOR[_sex], lw=0.5, alpha=0.35)
            _ax.plot(PERIODS_H, np.median(_curves, axis=0), color=SEX_COLOR[_sex], lw=2.2, label=f"{_sex}s (median)")
        _ax.set_xscale("log")
        _ax.set_xticks([1, 2, 3, 6, 12, 24], ["1", "2", "3", "6", "12", "24"])
        _ax.set_xlabel("period $P$ (h)")
        _ax.set_ylabel(f"time-averaged $|W_P|$ ({UNIT[_signal]})")
        _ax.set_title(_signal, style="italic")
        _ax.legend(fontsize=8, loc="upper left")
        finish(_ax)
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch22_amplitude_by_period.svg")
    plt.close(_fig)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-circadian-and-ultradian-bands -->
    ### Circadian and Ultradian Bands

    To compare the sexes we reduce each band amplitude to one number per animal, its median over the eight days, and apply the [rank-sum test](#ch22-sec-comparing-two-groups) to the 14 female and 6 male numbers.
    """)


@app.cell(hide_code=True)
def _(UNIT, fmt_p, mo, np, rank_sum_p, summaries):
    _rows = []
    for _band in ("ultradian", "circadian"):
        for _signal in ("CBT", "LA"):
            _f = np.median(summaries["female", _signal][_band], axis=1)
            _m = np.median(summaries["male", _signal][_band], axis=1)
            _rows.append(f"| {_band} | {_signal} ({UNIT[_signal]}) | {np.median(_f):.3g} | {np.median(_m):.3g} "
                         f"| {fmt_p(rank_sum_p(_f, _m))} |")
    mo.md(
        "| band | signal | median band amplitude, females | median band amplitude, males | rank-sum p-value |\n"
        "|:---|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The males' ultradian amplitude is about one and a half times the females' in both signals, and the rank-sum test makes the difference hard to attribute to the choice of animals. @smarr2017 found higher ultradian LA power in males, and @smarr2022 higher ultradian power in males. The circadian band amplitude is also larger in the males here, but the evidence is weaker.

    @smarr2017 also found that the females' ultradian power is reduced on the estrus day and that the males show no effect of day. The figure shows the ultradian band amplitude over time (left, the median over the animals of each sex at each minute, averaged over each hour for display) and its mean over each day for each animal (right, dots; the lines join the daily medians). Estrus days 1 and 5 are shaded in the right panels.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch22_ultradian_by_day.svg" class="graphic" alt="Four panels. Left column: median ultradian band amplitude over eight days for females and males, core body temperature on top and locomotor activity below, rising and falling within each day; the male curve is above the female curve. Right column: each animal's mean ultradian amplitude on each of the eight days, as dots, with lines through the daily medians. The female temperature line dips on days 1 and 5, which are shaded; the male line stays roughly level." />
    """)


@app.cell
def make_ultradian_fig(
    IMAGES_DIR,
    MINUTES_PER_DAY,
    N_DAYS,
    SEX_COLOR,
    UNIT,
    finish,
    np,
    plt,
    shade_dark,
    summaries,
):
    # jb: include=false
    _fig, _axes = plt.subplots(2, 2, figsize=(10, 6.0), gridspec_kw=dict(width_ratios=[2, 1]))
    _rng = np.random.default_rng(22)
    for _row, _signal in enumerate(["CBT", "LA"]):
        _a1, _a2 = _axes[_row]
        shade_dark(_a1, 8)
        for _d in (0, 4):
            _a2.axvspan(_d + 0.5, _d + 1.5, color="C0", alpha=0.12, lw=0)
        for _offset, _sex in ((-0.12, "female"), (0.12, "male")):
            _U = summaries[_sex, _signal]["ultradian"]
            _hourly = np.median(_U, axis=0).reshape(-1, 60).mean(axis=1)
            _a1.plot((np.arange(_hourly.size) + 0.5) / 24, _hourly, color=SEX_COLOR[_sex], lw=1.2, label=f"{_sex}s")
            _daily = _U.reshape(_U.shape[0], N_DAYS, MINUTES_PER_DAY).mean(axis=2)
            _days = np.arange(1, N_DAYS + 1)
            for _row_values in _daily:
                _a2.plot(_days + _offset + _rng.uniform(-0.05, 0.05, N_DAYS), _row_values, "o",
                         color=SEX_COLOR[_sex], ms=2.5, alpha=0.5)
            _a2.plot(_days + _offset, np.median(_daily, axis=0), color=SEX_COLOR[_sex], lw=1.5)
        _a1.set_xlim(0, 8)
        _a1.set_ylabel(f"ultradian amplitude ({UNIT[_signal]})")
        _a1.set_title(f"{_signal}: median over animals, hourly means", style="italic", fontsize=10)
        _a1.legend(fontsize=8, loc="upper right")
        _a2.set_xticks(range(1, 9))
        _a2.set_title(f"{_signal}: daily means", style="italic", fontsize=10)
        for _a in (_a1, _a2):
            finish(_a)
    _axes[1, 0].set_xlabel("time (days)")
    _axes[1, 1].set_xlabel("day")
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch22_ultradian_by_day.svg")
    plt.close(_fig)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The paper tested for an effect of day with a Kruskal–Wallis test over all days. With only two estrus days per female, we ask a sharper question with the *sign test*. For each female, compare her mean ultradian amplitude on the estrus days (1 and 5) with her mean on the other six days. Suppose estrus made no difference, in the sense that each female were equally likely to come out lower or higher on the estrus days, independently of the others. Then each of the $2^{14}$ patterns of "lower" and "higher" would have probability $2^{-14}$ (the uniform measure of [Chapter 4](#ch4-thm-discrete-probability-measures)). The p-value is the probability, under that hypothesis, that the number of females lower on estrus days is at least as far from $7$ as observed: the sum of $\binom{14}{j}/2^{14}$ over those $j$. The table applies the same comparison to the males' days 1 and 5, which mean nothing special for them, as a control.
    """)


@app.cell(hide_code=True)
def _(MINUTES_PER_DAY, N_DAYS, fmt_p, mo, np, sign_test_p, summaries):
    _rows = []
    for _signal in ("CBT", "LA"):
        for _sex in ("female", "male"):
            _U = summaries[_sex, _signal]["ultradian"]
            _daily = _U.reshape(_U.shape[0], N_DAYS, MINUTES_PER_DAY).mean(axis=2)
            _estrus = _daily[:, [0, 4]].mean(axis=1)
            _other = _daily[:, [1, 2, 3, 5, 6, 7]].mean(axis=1)
            _lower = int((_estrus < _other).sum())
            _rows.append(f"| {_signal} | {_sex}s | {_lower} of {_U.shape[0]} | {np.median(_estrus / _other):.2f} "
                         f"| {fmt_p(sign_test_p(_lower, _U.shape[0]))} |")
    mo.md(
        "| signal | animals | lower on days 1 and 5 | median ratio, days 1 and 5 to other days | sign-test p-value |\n"
        "|:---|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Every one of the 14 females has a lower ultradian CBT amplitude on her estrus days, by a median of about 28%, and 12 of the 14 have a lower ultradian LA amplitude. The males show no such pattern. This recreates the estrus effect of @smarr2017.

    Finally, @smarr2017 found that the ultradian CBT power changes between the dark and the light phase about twice as much in males as in females. The table gives each sex's median, over animals, of the mean ultradian amplitude in the dark phases and in the light phases, and the median of each animal's change.
    """)


@app.cell(hide_code=True)
def _(MINUTES_PER_DAY, N_DAYS, UNIT, mo, np, summaries):
    _rows = []
    for _signal in ("CBT", "LA"):
        for _sex in ("female", "male"):
            _U = summaries[_sex, _signal]["ultradian"].reshape(-1, N_DAYS, MINUTES_PER_DAY)
            _dark = _U[:, :, : MINUTES_PER_DAY // 2].mean(axis=(1, 2))
            _light = _U[:, :, MINUTES_PER_DAY // 2 :].mean(axis=(1, 2))
            _rows.append(f"| {_signal} ({UNIT[_signal]}) | {_sex}s | {np.median(_dark):.3g} | {np.median(_light):.3g} "
                         f"| {np.median(_light - _dark):+.3g} |")
    mo.md(
        "| signal | animals | dark phases | light phases | change, light minus dark |\n"
        "|:---|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The ultradian CBT amplitude is larger in the light phase, when the mice rest, than in the dark phase, and the males' change is about twice the females'. That is the paper's ratio. For LA the change has the opposite sign and is small in both sexes.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **The bands are wider than they look.** A {term}`band amplitude` is a maximum of $|W_P|$ over the grid periods in the band, and each $|W_P|$ responds to periods from about $0.77P$ to $1.43P$ at half gain. So the circadian band amplitude, a maximum over the two grid periods $23.6$ h and $24.7$ h, measures rhythms with periods from about 18 h to 35 h, and the ultradian band amplitude measures rhythms from about 0.8 h to 4 h.
    - **Harmonics are counted as rhythms.** By the [Real Records Are Sums of Sinusoids theorem](#ch22-thm-real-records-are-sums-of-sinusoids), a daily rhythm with sharp edges has components at 24 h divided by every whole number, including periods inside the 1–3 h band. A burst of activity that starts sharply at lights-off raises the ultradian band amplitude at that moment, even if nothing oscillates every 1–3 h.
    - **One number per animal.** We test per-animal medians, so each test sees 14 and 6 numbers. Treating every minute as an independent observation would overstate the evidence enormously, because consecutive band amplitudes are nearly equal.
    - **Many tests, few males.** This chapter reports more than a dozen p-values on the same 20 animals. With six males, a single unusual male moves a median, and some small p-values are expected by chance alone among so many tests.
    - **Not the papers' data.** Our 6 males and 8 days are fewer than the papers' 13 males and 12 days, the records have no buffer days, and the papers' exact "power" normalization is not stated. Agreement in direction, not in numbers, is the most we can expect.
    ///
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-recreating-the-2022-analysis -->
    ## Recreating the 2022 Analysis

    @smarr2022 reanalyzed the same records and concluded that female mice show less overall variance than males, with a higher proportion of *structured* variance, at several timescales. Their main measures count, minute by minute, how far each value lies beyond one standard deviation from a baseline: either a single mean for all animals and times, or a mean that changes with the time of day. These counts are then accumulated over the record. They also compared the females aligned by estrus with the same records shifted by whole days against one another, and they measured how much successive days differ by dynamic time warping. The description of the cumulative error leaves its normalization open, so we do not try to reproduce those numbers. Instead we make "structured variance" precise with a filter, and we recreate the paper's one wavelet analysis that goes beyond the 2017 paper.

    <!-- label: ch22-sec-the-mean-day-is-a-comb-filter -->
    ### The Mean Day Is a Comb Filter

    The simplest structure in a record of $D$ whole days is the part that repeats every day. For a record with $N = DL$ samples, $L$ per day, the *mean-day profile* repeated over the record is
    $$q_k := \frac1D\sum_{j=0}^{D-1} z_{(k + jL) \bmod N}, \qquad k = 0, \ldots, N-1:$$
    the mean, over the $D$ days, of the samples taken at the same time of day as sample $k$. Removing it leaves $z - q$, the part of the record that does not repeat daily. @smarr2022 measure each animal's deviations from its own mean day in the same way (their within-day error).

    /// admonition | 📐 **Theorem (The Mean Day Is a Comb Filter)**
        attrs: {class: theorem, id: ch22-thm-the-mean-day-is-a-comb-filter}
    For every record $z$ of length $N = DL$, the DFT of the repeated mean-day profile is $Q_m = Z_m$ if $D$ divides $m$ and $Q_m = 0$ otherwise.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Since $(k + jL) \bmod N = (k - (D - j)L) \bmod N$ and $j \mapsto (D - j) \bmod D$ permutes $\{0, \ldots, D - 1\}$, $q = c \circledast z$ for the kernel with $c_{jL} = 1/D$ for $j = 0, \ldots, D - 1$ and $c_l = 0$ at every other index. Its DFT is
    $$C_m = \frac1D\sum_{j=0}^{D-1}e^{-2\pi i mjL/N} = \frac1D\sum_{j=0}^{D-1}e^{-2\pi i mj/D},$$
    which by the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials) (with $D$ in place of $N$) is $1$ if $D$ divides $m$ and $0$ otherwise. The [Convolution Theorem](#ch22-thm-convolution-theorem) gives $Q_m = C_mZ_m$. $\blacksquare$
    ///

    The components with $D \mid m$ are those with periods $N/m = L/r$ for $r = m/D = 1, 2, 3, \ldots$: one day, half a day, a third of a day, and so on. So the mean-day profile is an ideal *comb filter*: its gain is $1$ at the daily harmonics and $0$ everywhere else, like the teeth of a comb.

    /// admonition | 📐 **Corollary (Structured Variance)**
        attrs: {class: corollary, id: ch22-cor-structured-variance}
    For every real record $z$ of length $N = DL$,
    $$\begin{aligned}
    \operatorname{var}(z) &= \operatorname{var}(q) + \operatorname{var}(z - q),\\
    \operatorname{var}(q) &= \frac1{N^2}\sum_{\substack{0 < m < N\\ D \mid m}}|Z_m|^2,\\
    \operatorname{var}(z - q) &= \frac1{N^2}\sum_{\substack{0 < m < N\\ D \nmid m}}|Z_m|^2.
    \end{aligned}$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By [the comb filter theorem](#ch22-thm-the-mean-day-is-a-comb-filter), $Q_0 = Z_0$, so $q$ has the mean of $z$ and $z - q$ has mean $0$ (by the [Real Records lemma](#ch22-lem-real-records), the mean is $Z_0/N$). The DFT of $z - q$ is $Z_m$ where $D \nmid m$ and $0$ where $D \mid m$. Apply [Parseval](#ch22-thm-parseval) to $q$ and to $z - q$; the two sums together are the sum for $z$. $\blacksquare$
    ///

    We call $\operatorname{var}(q)/\operatorname{var}(z)$ the *daily-structured fraction* of a record's variance. The figure shows it for female 2's CBT: her record with its mean-day profile, the residual $z - q$, and the amplitude spectrum with the daily harmonics, the comb's teeth, marked. The tall gray component at 96 h is her four-day estrous cycle, which repeats every four days, not every day, so the comb leaves it in the residual: the residual is warm on days 1 and 5.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch22_comb_filter.svg" class="graphic" alt="Three panels for female 2's core body temperature. Top: the eight-day record with its mean-day profile repeated every day overlaid. Middle: the residual, record minus mean-day profile, fluctuating around zero with larger swings on days 1 and 5. Bottom: the amplitude spectrum against period on a logarithmic axis, with the daily harmonics at 24, 12, 8, 6 hours and so on marked as orange dots, which include the tallest components; the other components are gray." />
    """)


@app.cell
def comb_filter(MINUTES_PER_DAY, N_DAYS, np):
    # jb: include=false
    def mean_day(z):
        """Return q: each record's mean-day profile, repeated for every day of the record."""
        _days = z.reshape(*z.shape[:-1], N_DAYS, MINUTES_PER_DAY)
        return np.tile(_days.mean(axis=-2), N_DAYS)

    return (mean_day,)


@app.cell
def make_comb_fig(
    IMAGES_DIR,
    MINUTES_PER_DAY,
    N_DAYS,
    animal_record,
    finish,
    mean_day,
    np,
    plt,
    shade_dark,
):
    # jb: include=false
    _z = animal_record("female 2", "CBT")
    _q = mean_day(_z)
    _N = _z.size
    _t = np.arange(_N) / MINUTES_PER_DAY
    _fig, _axes = plt.subplots(3, 1, figsize=(9, 7.0), gridspec_kw=dict(height_ratios=[2, 1.4, 2]))
    shade_dark(_axes[0], 8)
    _axes[0].plot(_t, _z, color="C0", lw=0.4, label="record $z$", rasterized=True)
    _axes[0].plot(_t, _q, color="C1", lw=1.0, label="mean-day profile $q$")
    _axes[0].set_xlim(0, 8)
    _axes[0].set_ylabel(r"CBT ($^\circ$C)")
    _axes[0].legend(fontsize=8, loc="upper right", ncol=2)
    _axes[0].set_title(f"female 2: daily-structured fraction {np.var(_q) / np.var(_z):.2f}", style="italic")
    shade_dark(_axes[1], 8)
    _axes[1].plot(_t, _z - _q, color="C0", lw=0.4, rasterized=True)
    _axes[1].set_xlim(0, 8)
    _axes[1].set_xlabel("time (days)")
    _axes[1].set_ylabel(r"$z - q$ ($^\circ$C)")
    _m = np.arange(1, _N // 2)
    _A = 2 * np.abs(np.fft.fft(_z)[_m]) / _N
    _teeth = _m % N_DAYS == 0
    _axes[2].vlines(_N / _m[~_teeth] / 60, 0, _A[~_teeth], color="0.6", lw=0.6, rasterized=True)
    _axes[2].plot(_N / _m[_teeth] / 60, _A[_teeth], "o", color="C1", ms=3.5, label="daily harmonics ($D$ divides $m$)")
    _axes[2].set_xscale("log")
    _axes[2].set_xlim(0.5, 200)
    _axes[2].set_xticks([0.5, 1, 2, 3, 6, 12, 24, 48, 96, 192], ["0.5", "1", "2", "3", "6", "12", "24", "48", "96", "192"])
    _axes[2].set_xlabel("period $N/m$ (h)")
    _axes[2].set_ylabel(r"$A_m$ ($^\circ$C)")
    _axes[2].legend(fontsize=8, loc="upper left")
    for _a in _axes:
        finish(_a)
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch22_comb_filter.svg", dpi=150)
    plt.close(_fig)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The table compares, for each signal, the total variance $\operatorname{var}(z)$, the residual variance $\operatorname{var}(z - q)$ that does not repeat daily, and the daily-structured fraction, as medians over the animals of each sex with rank-sum p-values.
    """)


@app.cell(hide_code=True)
def _(fmt_p, mean_day, mo, np, rank_sum_p, records):
    _rows = []
    for _signal, _unit in (("CBT", r"$^\circ$C$^2$"), ("LA", "(counts/min)$^2$")):
        _v = {}
        for _sex in ("female", "male"):
            _z = records[_sex, _signal]
            _q = mean_day(_z)
            _v[_sex] = (_z.var(axis=1), (_z - _q).var(axis=1), _q.var(axis=1) / _z.var(axis=1))
        for _i, _name in enumerate(["total variance", "residual variance", "daily-structured fraction"]):
            _u = f" ({_unit})" if _i < 2 else ""
            _rows.append(f"| {_signal} | {_name}{_u} | {np.median(_v['female'][_i]):.3g} | {np.median(_v['male'][_i]):.3g} "
                         f"| {fmt_p(rank_sum_p(_v['female'][_i], _v['male'][_i]))} |")
    mo.md(
        "| signal | measure | median, females | median, males | rank-sum p-value |\n"
        "|:---|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The females' total variance is about 70% of the males' in CBT and about half in LA, and their residual variance is under 60% of the males' in both signals, all with small p-values. The first half of the paper's conclusion, less overall variance in females, holds in our records. For the second half, the females' daily-structured fraction of CBT is higher than the males' (about 0.67 against 0.62), as the paper found, but with six males the rank-sum test cannot distinguish that difference from chance; for LA the fractions are equal. By the [Structured Variance corollary](#ch22-cor-structured-variance), the females' lower residual variance means that their records carry less variance outside the daily harmonics.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Chance structure.** Even a record of pure {term}`white noise` has a positive daily-structured fraction: white noise spreads its {term}`variance` evenly over the components $0 < m < N$, and the comb keeps a fraction $(N/D - 1)/(N - 1) \approx 1/D = 1/8$ of them. The fraction therefore overstates the true daily structure, by the same amount for both sexes, since every record spans eight days.
    - **The comb includes part of the ultradian band.** The daily harmonics with periods 24 h$/r$ for $r = 8, \ldots, 24$ lie between 1 h and 3 h. Ultradian rhythms that recur at the same time every day count as structured; those that drift from day to day do not.
    - **Other cycles.** The comb keeps only the daily harmonics. The females' four-day estrous cycle is not daily, so its effects land in the residual. A comb with $D = 2$ four-day "days" would keep it, but with only two repetitions it would also keep about half of the white noise.
    - **Whole days.** The [comb filter theorem](#ch22-thm-the-mean-day-is-a-comb-filter) requires the record to consist of exactly $D$ whole days; for other lengths the profile is no longer a {term}`circular convolution` with a periodic kernel.
    ///
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-circadian-modulation-of-ultradian-amplitude -->
    ### Circadian Modulation of Ultradian Amplitude

    The ultradian band amplitude rises and falls with the time of day (left panels of the figure in [Circadian and Ultradian Bands](#ch22-sec-circadian-and-ultradian-bands)). @smarr2022 measured how strongly by applying the wavelet transform a second time: they treated each animal's ultradian band amplitude $A_{\text{ultradian}}$ as a new record, transformed it, and took its circadian band amplitude. This is a wavelet transform of an envelope. By the [Amplitude Recovery theorem](#ch22-thm-amplitude-recovery), if $A_{\text{ultradian}}$ were a constant plus a 24 h cosine, the result would be that cosine's amplitude: half the swing of the ultradian amplitude between its daily peak and trough. We reduce the result to one number per animal, its median over time.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def circadian_modulation(ultradian):
        "\"\"Return the median circadian band amplitude of each ultradian row.

        Each row of ultradian is one animal's ultradian band amplitude.
        "\"\"
        W = wavelet_transform(ultradian, 60 * PERIODS_H[in_band(CIRCADIAN_H)])
        return np.median(np.abs(W).max(axis=-2), axis=-1)
    ```
    """)


@app.cell
def second_order(CIRCADIAN_H, PERIODS_H, in_band, np, wavelet_transform):
    # jb: include=false
    def circadian_modulation(ultradian):
        """Return the median circadian band amplitude of each ultradian row.

        Each row of ultradian is one animal's ultradian band amplitude.
        """
        W = wavelet_transform(ultradian, 60 * PERIODS_H[in_band(CIRCADIAN_H)])
        return np.median(np.abs(W).max(axis=-2), axis=-1)

    return (circadian_modulation,)


@app.cell(hide_code=True)
def _(UNIT, circadian_modulation, fmt_p, mo, np, rank_sum_p, summaries):
    _rows = []
    for _signal in ("CBT", "LA"):
        _f = circadian_modulation(summaries["female", _signal]["ultradian"])
        _m = circadian_modulation(summaries["male", _signal]["ultradian"])
        _rows.append(f"| {_signal} ({UNIT[_signal]}) | {np.median(_f):.3g} | {np.median(_m):.3g} "
                     f"| {fmt_p(rank_sum_p(_f, _m))} |")
    mo.md(
        "| signal | median modulation, females | median modulation, males | rank-sum p-value |\n"
        "|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The time of day modulates the males' ultradian amplitude about one and a half times as strongly as the females', in both signals. @smarr2022 report the same direction, with $p = 0.01$ for their circadian modulation of ultradian power.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-further-reading -->
    ## Further Reading

    - @smarr2017, *Sex Differences in Variability across Timescales in BALB/c Mice*: the original study, with median scalograms, band powers, and daily ranges.
    - @smarr2022, *Female Mice Exhibit Less Overall Variance, with a Higher Proportion of Structured Variance, than Males at Multiple Timescales of Continuous Body Temperature and Locomotive Activity Records*: the reanalysis, with cumulative error measures, staggered alignment, and dynamic time warping.
    - @torrence1998, *A Practical Guide to Wavelet Analysis*: the standard introduction to computing wavelet transforms through the FFT, with the cone of influence and significance tests.
    - @lilly2009, *Higher-Order Properties of Analytic Wavelets*, and @lilly2012, *Generalized Morse Wavelets as a Superfamily of Analytic Wavelets*: the theory of Morse wavelets, including bandpass normalization and the time-bandwidth trade-off.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-summary -->
    ## Summary

    - A real record is a sum of sinusoids, one for each period $N/m$, with amplitudes $A_m = 2|Z_m|/N$ given by its **discrete Fourier transform**; the DFT is inverted by the same formula with the opposite sign and a factor $\frac1N$, and Parseval's theorem splits the variance among the components. The spectrum says how strong each period is over the whole record, but not when.
    - A **circular convolution** filter multiplies each DFT component by its **frequency response** (Convolution Theorem); a real, symmetric response scales each sinusoid by its gain without shifting it.
    - A **Morse wavelet** $\Psi(\omega) = a\,\omega^\beta e^{-\omega^\gamma}$ peaks at $\omega_p = (\beta/\gamma)^{1/\gamma}$ with value $2$. The **wavelet transform** $W_P$ applies the stretched response $\Psi(\omega_pP/P_m)$ to the positive-frequency components. Its real part is a band-pass filter with gain $1$ at period $P$, and its modulus recovers the amplitude of a sinusoid of period $P$ exactly, in the signal's units.
    - The **scalogram** $|W_{P_j}[k]|$ shows rhythm amplitude against time and period; its **cone of influence** marks where the wrap-around of the record matters. Larger $\beta\gamma$ sharpens the response in period and blurs it in time.
    - Summing $\operatorname{Re} W_{P_j}$ over a band of periods, scaled by $2\Delta/C_\Psi$, is a band filter with an exactly computable response, close to $1$ inside wide bands; no band narrower than one wavelet's response can be isolated.
    - On our records, as in @smarr2017, males have larger daily ranges and larger ultradian (1–3 h) amplitudes, every female's ultradian CBT amplitude drops on her estrus days, and the light–dark change of ultradian CBT amplitude is about twice as large in males. As in @smarr2022, females have less total and residual variance, and a weaker circadian modulation of their ultradian amplitude.
    - The mean-day profile is an ideal **comb filter** that keeps exactly the daily harmonics, so the daily-structured fraction of the variance is a precise version of "structured variance".
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch22-sec-whats-next -->
    ## What's Next

    The special-topics chapters that follow apply this chapter's tools to other signals from the body. [Chapter 23](#ch23) uses the rank-sum and sign tests to ask whether closing the eyes costs more on foam than on firm ground, a prediction that the Optimal Gain theorem makes about how the nervous system combines its senses to keep a person standing. [Chapter 24](#ch24) uses the DFT to ask what two classical measures of walking from a trunk accelerometer have in common, and [Chapter 25](#ch25) returns to core body temperature to ask how much of its nightly drop comes from sleep rather than from the daily rhythm, with the wavelet transform applied to what remains.
    """)


if __name__ == "__main__":
    app.run()
