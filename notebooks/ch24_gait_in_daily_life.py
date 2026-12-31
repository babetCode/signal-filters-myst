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
    app_title="24. Gait in Daily Life",
    css_file="notebook-styles.css",
)


@app.cell
def frontmatter(mo):
    mo.md(r"""
    <!-- jb-frontmatter
    subtitle: "Regularity and Symmetry of Everyday Walking"
    description: "Autocorrelation and harmonic measures of walking from a lower-back accelerometer, applied to a simulated day of walking and a simulated faller study."
    label: ch24
    -->
    """)
    return


@app.cell
def imports():
    # jb: include=false
    import marimo as mo
    import numpy as np
    import matplotlib.pyplot as plt
    from textwrap import dedent
    from pathlib import Path
    from itertools import combinations

    return Path, combinations, dedent, mo, np, plt


@app.cell
def display_settings(Path, dedent, mo, plt):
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

    return IMAGES_DIR, graphic


@app.cell
def plot_helpers():
    # jb: include=false
    GROUP_COLOR = {"non-fallers": "C0", "fallers": "C3"}

    def finish(ax):
        ax.grid(visible=True, alpha=0.9, linewidth=0.4)

    def fmt_p(p):
        return f"{p:.2g}"

    def clock(hours):
        """Return a clock time hh:mm for a time in hours."""
        _m = int(round(hours * 60))
        return f"{_m // 60:02d}:{_m % 60:02d}"

    return GROUP_COLOR, clock, finish, fmt_p


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// important | 🔗 **Prerequisites**
    - [Chapter 6](#ch6-sec-the-sample-mean): the {term}`sample mean` and the {term}`standard deviation`.
    - [Chapter 10](#ch10-sec-validating-a-model-are-the-innovations-white): {term}`autocorrelation`.
    - [Chapter 19](#ch19-sec-inertial-sensors-and-their-models): the {term}`accelerometer`, which measures {term}`specific force`.
    - [Chapter 20](#ch20-sec-the-gait-cycle): {term}`strides <stride>`, steps, and the {term}`gait cycle`.
    - [Chapter 21](#ch21-sec-gait-parameters): {term}`cadence`.
    - [Chapter 22](#ch22-sec-the-discrete-fourier-transform): the {term}`discrete Fourier transform`, with the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials), [DFT Inversion](#ch22-thm-dft-inversion), and the [Parseval theorem](#ch22-thm-parseval); the {term}`rank-sum test`.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A clinic tests a person's walking for a few minutes, at their best, while someone watches. A sensor worn at home records hundreds of short, unplanned walks a day, and the way people walk in them can differ from the way they walk when observed. This special-topics chapter turns the signal of one {term}`accelerometer` worn on the lower back into measures of how regular and how symmetric walking is, finds the walking in a day of such a signal, and compares people who fall with people who do not. The tools are two ways of exploiting the near-periodicity of walking: the {term}`autocorrelation` of the signal, which peaks after every step and every {term}`stride`, and the {term}`discrete Fourier transform` of one stride, whose harmonics record how alike the two steps are. We prove that these two classical measures summarize the same property of the signal, then recreate the pipeline of a public fall-risk data set [@weiss2013] on simulated recordings. No other page depends on this one.

    /// attention | 🗝️ **Key Idea**
    In a signal that repeats every stride, the autocorrelation at the step lag equals $(E_{\text{even}} - E_{\text{odd}})/(E_{\text{even}} + E_{\text{odd}})$, where $E_{\text{even}}$ and $E_{\text{odd}}$ are the energies of the even and odd harmonics of the stride. Identical left and right steps cancel the odd harmonics and make the step-lag autocorrelation $1$, so both the autocorrelation and the harmonic ratio measure step symmetry.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-the-movement-monitoring-study -->
    ## The Movement Monitoring Study

    The Long Term Movement Monitoring database on [PhysioNet](https://physionet.org/content/ltmm/1.0.0/) [@weiss2013; @goldberger2000] holds recordings from 71 community-living older adults aged 65 to 87. People who reported at least two falls in the past year were classified as *fallers*, the others as *non-fallers*. Each wore a three-axis accelerometer (with a gyroscope) on the lower back for three days at home, sampled at 100 Hz, and also walked for about a minute at a comfortable speed in the laboratory. In the original study, the two groups took similar numbers of steps a day, but measures of the *quality* of their walking from the three days differed and helped to identify fallers [@weiss2013].

    The accelerometer measures the {term}`specific force` along three axes fixed to the trunk: *vertical* (V), *mediolateral* (ML), and *anteroposterior* (AP). The database stores it in multiples of $g$; we convert to $\text{m/s}^2$ with $g = 9.81\ \text{m/s}^2$. Standing upright and still, the vertical axis reads $+g$ (as in [Chapter 19](#ch19-sec-inertial-sensors-and-their-models)), and walking adds an oscillation to all three axes.

    Recall from [Chapter 20](#ch20-sec-the-gait-cycle) that a *step* is the interval from a heel strike of one foot to the next heel strike of the other, so a {term}`stride` consists of two steps, one ending on each foot. The trunk feels each heel strike: the vertical acceleration peaks once per step, the AP acceleration oscillates once per step, and the ML acceleration sways toward the foot that is bearing the weight, so it changes sign from one step to the next. If the two steps of every stride were identical, the vertical and AP signals would repeat every step and the ML signal would repeat every stride with its sign flipped each step.

    This chapter does not ship the recordings, which reach 200 MB per person. It analyzes simulated recordings with a stated model, so that every measure can be checked against what the simulation built in; the measures apply unchanged to the real files.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-a-simulated-walk -->
    ### A Simulated Walk

    The simulator follows the model of the previous paragraph, with variability added to every part of it.

    1. **Step times.** For a walk with mean step duration $T = 60/\text{cadence}$ (cadence in steps per minute), step $j$ lasts $T(1 + c\,e_j \pm \delta)$. The sign alternates between the feet, so $\delta$ makes one foot's steps longer than the other's, and $e_j = \phi\,e_{j-1} + \sqrt{1 - \phi^2}\,\xi_j$ with every $\xi_j$ a fresh draw from $\mathcal N(0, 1)$ and $e_0 = \xi_0$. Each $e_j$ then has variance $1$, consecutive values have {term}`correlation coefficient` $\phi$, and $c$ is approximately the step durations' standard deviation divided by their mean.
    2. **Waveforms.** With the phase $u \in [0, 1)$ within the step, and $s = \pm1$ for the two feet, the accelerations are, in multiples of $g$,
    $$\begin{aligned}
    a_V &= 0.21\,A_j\big(0.9\cos 2\pi u + 0.28\cos(4\pi u + 0.8)\big),\\
    a_{AP} &= 0.17\,A_j\big(0.7\sin(2\pi u + 0.5) + 0.22\sin 4\pi u\big),\\
    a_{ML} &= 0.09\,a_j\big(s\,(0.8\sin\pi u - 0.3) + 0.1\sin 2\pi u\big),
    \end{aligned}$$
    where $a_j = \text{amp}\,(1 + 0.12\,\xi'_j)$ varies from step to step and $A_j = a_j(1 + \varepsilon s)$ differs between the feet by the asymmetry $\varepsilon$ ($8\%$ unless stated otherwise).
    3. **Noise.** Each axis gets noise of size $\text{noise}$ (in multiples of $g$): a mixture of white noise and white noise averaged over 9 samples.

    The waveforms are arbitrary but have the features described above: the V and AP signals repeat every step when $\varepsilon = 0$, and the ML signal's main term changes sign every step.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    G = 9.81                       # standard gravity (m/s^2)
    FS = 100                       # samples per second


    def step_times(rng, t_start, duration, cadence, cv, phi, asym):
        "\"\"Return the heel-strike times (s) of one walk.

        Step j lasts T (1 + cv e_j + or - asym) with T = 60 / cadence, the
        sign alternating between the feet, and e_j = phi e_(j-1) plus
        sqrt(1 - phi^2) times a draw from N(0, 1).
        "\"\"
        T = 60 / cadence
        n = int(duration / T * 1.3) + 4
        g = rng.normal(size=n)
        e = np.zeros(n)
        e[0] = g[0]
        for j in range(1, n):
            e[j] = phi * e[j - 1] + np.sqrt(1 - phi**2) * g[j]
        side = np.where(np.arange(n) % 2 == 1, 1.0, -1.0)
        steps = np.maximum(0.25, T * (1 + cv * e + side * asym))
        start = t_start + rng.uniform(0, 0.3)
        t = start + np.concatenate([[0.0], np.cumsum(steps)])
        return t[t <= t_start + duration + 2 * T]


    def smooth_noise(rng, n, width):
        "\"\"Return n samples of white noise averaged over width samples."\"\"
        c = np.cumsum(np.concatenate([[0.0], rng.normal(size=n + width)]))
        return (c[width:width + n] - c[:n]) / np.sqrt(width)


    def trunk_acceleration(rng, t, heel_strikes, amp=1.0, asym=0.08,
                           noise=0.03):
        "\"\"Return the V, AP, and ML accelerations (m/s^2) at times t (s).

        Gravity is not included. The steps start at heel_strikes; amp
        scales the waveforms, and asym and noise are fractions.
        "\"\"
        j = np.searchsorted(heel_strikes, t, side="right") - 1
        j = np.clip(j, 0, len(heel_strikes) - 2)
        t0, t1 = heel_strikes[j], heel_strikes[j + 1]
        u = (t - t0) / (t1 - t0)                  # phase within the step
        side = np.where(j % 2 == 1, 1.0, -1.0)    # which foot
        a = amp * (1 + 0.12 * rng.normal(size=len(heel_strikes)))[j]
        big = a * (1 + asym * side)
        v = 0.21 * big * (0.9 * np.cos(2 * np.pi * u)
                          + 0.28 * np.cos(4 * np.pi * u + 0.8))
        ap = 0.17 * big * (0.7 * np.sin(2 * np.pi * u + 0.5)
                           + 0.22 * np.sin(4 * np.pi * u))
        ml = 0.09 * a * (side * (0.8 * np.sin(np.pi * u) - 0.3)
                         + 0.1 * np.sin(2 * np.pi * u))
        out = []
        for x in (v, ap, ml):
            e = (0.7 * rng.normal(size=t.size)
                 + 0.6 * smooth_noise(rng, t.size, 9))
            out.append(G * (x + noise * e))
        return out
    ```
    """)
    return


@app.cell
def simulator(np):
    # jb: include=false
    G = 9.81                       # standard gravity (m/s^2)
    FS = 100                       # samples per second


    def step_times(rng, t_start, duration, cadence, cv, phi, asym):
        """Return the heel-strike times (s) of one walk.

        Step j lasts T (1 + cv e_j + or - asym) with T = 60 / cadence, the
        sign alternating between the feet, and e_j = phi e_(j-1) plus
        sqrt(1 - phi^2) times a draw from N(0, 1).
        """
        T = 60 / cadence
        n = int(duration / T * 1.3) + 4
        g = rng.normal(size=n)
        e = np.zeros(n)
        e[0] = g[0]
        for j in range(1, n):
            e[j] = phi * e[j - 1] + np.sqrt(1 - phi**2) * g[j]
        side = np.where(np.arange(n) % 2 == 1, 1.0, -1.0)
        steps = np.maximum(0.25, T * (1 + cv * e + side * asym))
        start = t_start + rng.uniform(0, 0.3)
        t = start + np.concatenate([[0.0], np.cumsum(steps)])
        return t[t <= t_start + duration + 2 * T]


    def smooth_noise(rng, n, width):
        """Return n samples of white noise averaged over width samples."""
        c = np.cumsum(np.concatenate([[0.0], rng.normal(size=n + width)]))
        return (c[width:width + n] - c[:n]) / np.sqrt(width)


    def trunk_acceleration(rng, t, heel_strikes, amp=1.0, asym=0.08,
                           noise=0.03):
        """Return the V, AP, and ML accelerations (m/s^2) at times t (s).

        Gravity is not included. The steps start at heel_strikes; amp
        scales the waveforms, and asym and noise are fractions.
        """
        j = np.searchsorted(heel_strikes, t, side="right") - 1
        j = np.clip(j, 0, len(heel_strikes) - 2)
        t0, t1 = heel_strikes[j], heel_strikes[j + 1]
        u = (t - t0) / (t1 - t0)                  # phase within the step
        side = np.where(j % 2 == 1, 1.0, -1.0)    # which foot
        a = amp * (1 + 0.12 * rng.normal(size=len(heel_strikes)))[j]
        big = a * (1 + asym * side)
        v = 0.21 * big * (0.9 * np.cos(2 * np.pi * u)
                          + 0.28 * np.cos(4 * np.pi * u + 0.8))
        ap = 0.17 * big * (0.7 * np.sin(2 * np.pi * u + 0.5)
                           + 0.22 * np.sin(4 * np.pi * u))
        ml = 0.09 * a * (side * (0.8 * np.sin(np.pi * u) - 0.3)
                         + 0.1 * np.sin(2 * np.pi * u))
        out = []
        for x in (v, ap, ml):
            e = (0.7 * rng.normal(size=t.size)
                 + 0.6 * smooth_noise(rng, t.size, 9))
            out.append(G * (x + noise * e))
        return out

    return FS, G, step_times, trunk_acceleration


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The figure shows 6 s of a simulated walk at 105 steps per minute with the default asymmetry, $c = 2.8\%$, and $\text{noise} = 0.03$. The vertical lines mark the heel strikes. The V signal peaks at every heel strike, and the ML signal swings to opposite sides on consecutive steps.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch24_example_walk.svg" class="graphic" alt="Three stacked panels over six seconds of simulated walking, with vertical lines at every heel strike. Top: vertical acceleration, a large oscillation that peaks at each heel strike. Middle: anteroposterior acceleration, a smaller oscillation once per step. Bottom: mediolateral acceleration, which swings positive during one step and negative during the next, so it repeats every two steps." />
    """)
    return


@app.cell
def make_example_fig(FS, IMAGES_DIR, finish, np, plt, step_times, trunk_acceleration):
    # jb: include=false
    _rng = np.random.default_rng(1)
    _hs = step_times(_rng, 0.0, 8.0, 105, 0.028, 0.35, 0.011)
    _t = np.arange(int(6 * FS)) / FS
    _v, _ap, _ml = trunk_acceleration(_rng, _t, _hs)
    _fig, _axes = plt.subplots(3, 1, figsize=(9, 5.4), sharex=True)
    for _ax, _x, _name in zip(_axes, (_v, _ap, _ml), ("V", "AP", "ML")):
        for _h in _hs[_hs < 6]:
            _ax.axvline(_h, color="0.6", lw=0.8, ls=":")
        _ax.plot(_t, _x, color="C0", lw=1.0)
        _ax.set_ylabel(f"{_name} (m/s$^2$)")
        finish(_ax)
    _axes[0].set_title("simulated trunk acceleration; dotted lines: heel strikes", style="italic")
    _axes[-1].set_xlabel("time (s)")
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch24_example_walk.svg")
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-walking-as-a-periodic-signal -->
    ## Walking as a Periodic Signal

    Throughout this section a *record* is a finite {term}`sequence` $x_0, \ldots, x_{N-1}$ of real numbers with {term}`sample mean` $\bar x$, deviations $a_i := x_i - \bar x$, and $s^2 := \frac1N\sum_i a_i^2 > 0$, the variance $\operatorname{var}(x)$ of [Chapter 22](#ch22-thm-parseval). The record *has period* $L$ if $x_{i+L} = x_i$ whenever $0 \le i < N - L$. A record of steady walking with identical steps has period $L_1$, the number of samples per step; with different left and right steps it still has period $L_2 = 2L_1$, the number of samples per stride.

    <!-- label: ch24-sec-the-sample-autocorrelation -->
    ### The Sample Autocorrelation

    The {term}`autocorrelation` of [Chapter 10](#ch10-sec-validating-a-model-are-the-innovations-white) is a property of a {term}`stochastic process`. From one record we estimate it as follows.

    /// note | 📖 **Definition**
    <u>**Sample autocorrelation**</u>

    The sample autocorrelation of a record $x_0, \ldots, x_{N-1}$ with $s^2 > 0$ at lag $k \in \{0, \ldots, N - 1\}$ is
    $$r(k) := \frac{1}{s^2}\cdot\frac{1}{N - k}\sum_{i=0}^{N-1-k} a_i\,a_{i+k}.$$
    Its *circular* version is $r_\circ(k) := \frac{1}{s^2}\cdot\frac1N\sum_{i=0}^{N-1} a_i\,a_{(i+k) \bmod N}$.
    ///

    Both equal $1$ at lag $0$. The factor $\frac1{N-k}$ averages over the $N - k$ products that exist at lag $k$; the circular version instead wraps around the end of the record, as the DFT does. Gait studies use $r$ [@moe2004], and our theory uses $r_\circ$; for the records that matter here they agree, by the [Periodic Records lemma](#ch24-lem-periodic-records).

    /// admonition | 📐 **Lemma (Periodic Records)**
        attrs: {class: lemma, id: ch24-lem-periodic-records}
    Let $x_0, \ldots, x_{N-1}$ be a record with $s^2 > 0$ that has period $L$, where $L$ divides $N$. Then:
    1. its {term}`DFT <discrete fourier transform>` $Z$ satisfies $Z_m = 0$ unless $N/L$ divides $m$;
    2. $r(jL) = 1$ for every {term}`integer <integers>` $j$ with $0 \le jL < N$;
    3. if $L$ is even, then $r(L/2) = r_\circ(L/2)$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By induction, $x_{i+qL} = x_i$ whenever both indices lie in $\{0, \ldots, N - 1\}$; so $a$ also has period $L$, and every sum of a function of $i \bmod L$ over $p$ consecutive whole periods is $p$ times its sum over one period.
    1. Write $i = j + qL$ with $0 \le j < L$ and $0 \le q < N/L$. Then $Z_m = \sum_{j<L} x_j e^{-2\pi i mj/N}\sum_{q<N/L} e^{-2\pi i mq/(N/L)}$, and the inner sum is $0$ unless $N/L$ divides $m$, by the [Orthogonality lemma](#ch22-lem-orthogonality-of-complex-exponentials) with $N/L$ in place of $N$.
    2. For $k = jL$, $a_{i+k} = a_i$, so the sum in $r(k)$ is $\sum_{i<N-k} a_i^2$, a sum over $(N - k)/L$ whole periods. Hence it equals $\frac{N-k}{L}\sum_{i<L}a_i^2$, while $Ns^2 = \sum_{i<N}a_i^2 = \frac NL\sum_{i<L}a_i^2$. Dividing, $r(k) = 1$.
    3. Let $k = L/2$, $S_1 := \sum_{i<k}a_ia_{i+k}$, and $S_2 := \sum_{i=k}^{L-1}a_ia_{i+k}$. Substituting $i = i' + k$ in $S_2$ and using $a_{i'+L} = a_{i'}$ gives $S_2 = \sum_{i'<k}a_{i'+k}a_{i'} = S_1$. The products $a_ia_{i+k}$, with $a$ extended periodically, depend only on $i \bmod L$, and the circular sum $\sum_{i<N}a_ia_{(i+k)\bmod N}$ runs over $N/L$ whole periods of them: it is $\frac NL(S_1 + S_2) = \frac{2N}{L}S_1$. The sum in $r(k)$ runs over the $N - k$ indices $i < N - k$, that is, $N/L - 1$ whole periods and then $k$ more indices: it is $(\frac NL - 1)(S_1 + S_2) + S_1 = \frac{2N - L}{L}S_1 = \frac{2(N - k)}{L}S_1$. Dividing the first by $N$ and the second by $N - k$ gives the same number, $2S_1/L$. $\blacksquare$
    ///

    The circular autocorrelation is the inverse DFT of the record's energy at each frequency; this identity turns the autocorrelation at the step lag into a statement about harmonics.

    <!-- label: ch24-sec-steps-and-harmonics -->
    ### Steps and Harmonics

    Let a record have period $L_2$, an even number of samples per stride, with $L_2$ dividing $N$, and let $L_1 := L_2/2$. By part 1 of the [Periodic Records lemma](#ch24-lem-periodic-records), its DFT is zero except at the multiples $m = hN/L_2$ of the stride frequency; we call the component $m = hN/L_2$ the *$h$-th harmonic of the stride*, and write
    $$E_{\text{even}} := \sum_{\substack{0 < h < L_2\\ h \text{ even}}}\big|Z_{hN/L_2}\big|^2, \qquad E_{\text{odd}} := \sum_{\substack{0 < h < L_2\\ h \text{ odd}}}\big|Z_{hN/L_2}\big|^2$$
    for the energies of the even and odd harmonics.

    /// admonition | 📐 **Theorem (Step Regularity and Harmonics)**
        attrs: {class: theorem, id: ch24-thm-step-regularity-and-harmonics}
    Let $x_0, \ldots, x_{N-1}$ have $s^2 > 0$ and period $L_2 = 2L_1$, with $L_2$ dividing $N$. Then
    $$r(L_1) = \frac{E_{\text{even}} - E_{\text{odd}}}{E_{\text{even}} + E_{\text{odd}}}, \qquad r(L_2) = 1.$$
    Moreover, $E_{\text{odd}} = 0$ (so $r(L_1) = 1$) if and only if $a_{i+L_1} = a_i$ for every $i < N - L_1$, and $E_{\text{even}} = 0$ (so $r(L_1) = -1$) if and only if $a_{i+L_1} = -a_i$ for every $i < N - L_1$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    $r(L_2) = 1$ is part 2 of the [Periodic Records lemma](#ch24-lem-periodic-records). For $r(L_1)$, let $A$ be the DFT of the deviations $a$. Since $a = x - \bar x$ and the DFT of a constant vanishes at every $m \ne 0$, $A_m = Z_m$ for $m \ne 0$, while $A_0 = \sum_i a_i = 0$. For every lag $k$, substituting [DFT Inversion](#ch22-thm-dft-inversion) for $a_{(i+k)\bmod N}$ (whose index can be replaced by $i + k$, because $e^{2\pi i m N/N} = 1$) gives
    $$\sum_{i<N}a_ia_{(i+k)\bmod N} = \frac1N\sum_{m<N}A_m e^{2\pi i mk/N}\sum_{i<N}a_ie^{2\pi i mi/N} = \frac1N\sum_{m<N}|A_m|^2e^{2\pi i mk/N},$$
    because $a$ is real, so $\sum_i a_ie^{2\pi i mi/N}$ is the complex conjugate of $A_m$. At $k = 0$ this is the [Parseval theorem](#ch22-thm-parseval): $Ns^2 = \frac1N\sum_m|A_m|^2$. Dividing,
    $$r_\circ(k) = \frac{\sum_m |A_m|^2 e^{2\pi i mk/N}}{\sum_m |A_m|^2}.$$
    Only the harmonics $m = hN/L_2$, $0 < h < L_2$, contribute, and for them $e^{2\pi i mL_1/N} = e^{\pi i h} = (-1)^h$. So $r_\circ(L_1) = (E_{\text{even}} - E_{\text{odd}})/(E_{\text{even}} + E_{\text{odd}})$, and $r(L_1) = r_\circ(L_1)$ by part 3 of the lemma.

    For the equivalences, let $\sigma \in \{1, -1\}$ and suppose $a_{i+L_1} = \sigma a_i$ for every $i < N - L_1$. Writing $i = j + qL_1$ with $0 \le j < L_1$ and $0 \le q < Q := 2N/L_2$ gives $a_i = \sigma^q a_j$, and for $m = hN/L_2$, $e^{-2\pi i m(j + qL_1)/N} = e^{-2\pi i mj/N}(-1)^{hq}$. So
    $$A_m = \sum_{j<L_1}a_je^{-2\pi i mj/N}\sum_{q<Q}\big(\sigma(-1)^h\big)^q,$$
    and the inner sum, of an even number $Q$ of terms, is $0$ when $\sigma(-1)^h = -1$. With $\sigma = 1$ this makes every odd harmonic vanish, so $E_{\text{odd}} = 0$; with $\sigma = -1$, every even one, so $E_{\text{even}} = 0$. Conversely, if $E_{\text{odd}} = 0$, [DFT Inversion](#ch22-thm-dft-inversion) writes $a_i$ as a sum of terms $A_m e^{2\pi i mi/N}$ with $h$ even, each of which is multiplied by $e^{2\pi i mL_1/N} = (-1)^h = 1$ when $i$ grows by $L_1$, so $a_{i+L_1} = a_i$. If $E_{\text{even}} = 0$, the same computation with $h$ odd gives the factor $-1$, so $a_{i+L_1} = -a_i$. $\blacksquare$
    ///

    So the autocorrelation at the step lag of a stride-periodic record is $1$ exactly when the two steps of every stride are identical, and it falls as the odd harmonics, which only a difference between the steps can create, gain energy. A record whose signal flips sign from step to step, like the ML signal, has only odd harmonics and $r(L_1) = -1$.

    Real walking is not exactly periodic: step durations vary, and every step differs a little. Then the peaks of $r$ fall below $1$, at both lags, and the peak at the stride lag falls further, because timing errors accumulate over two steps. Two classical measures read these peaks and harmonics.

    /// note | 📖 **Definition**
    <u>**Step regularity**</u>

    In a record of walking sampled at $f_s$, let $L_1$ be the lag of the highest local maximum of the {term}`sample autocorrelation` of the vertical acceleration between $0.27$ s and $0.8$ s, and $L_2$ the lag of its largest value between $1.6L_1$ and $2.4L_1$. The step regularity is $A_{d1} := r(L_1)$, the *stride regularity* is $A_{d2} := r(L_2)$, and the *step symmetry* is $A_{d1}/A_{d2}$ [@moe2004].
    ///

    The lag bounds cover cadences from 75 to 222 steps per minute. Since a stride consists of two steps, the cadence of the record is $2 \cdot 60 f_s/L_2$ steps per minute, which we compute with $L_2$ refined to a fraction of a sample by the [Parabolic Peak lemma](#ch24-lem-parabolic-peak) below.

    /// note | 📖 **Definition**
    <u>**Harmonic ratio**</u>

    Cut a record of walking into consecutive segments of one stride each, of $n$ samples (the stride lag $L_2$, rounded), and let $Z$ be the DFT of a segment. For the V and AP signals, the segment's harmonic ratio is $\sum_{h} |Z_h|$ over the even $h$ from $2$ to $20$ divided by $\sum_h |Z_h|$ over the odd $h$ from $1$ to $19$; for the ML signal it is the inverse. The harmonic ratio of the record is the median over its segments [@menz2003].
    ///

    By the [Step Regularity and Harmonics theorem](#ch24-thm-step-regularity-and-harmonics), a symmetric walker's V and AP signals have small odd harmonics and their ML signal small even ones, so all three harmonic ratios are large. The step regularity weighs the harmonics by their energies $|Z|^2$ and the harmonic ratio by their amplitudes $|Z|$, but both measure the same balance between the even and odd harmonics of the stride.

    The code computes the sample autocorrelation of every row of an array at once. Padding a record of length $N$ with zeros to a length $M \ge 2N - 1$ before taking the DFT makes the circular sums of the identity in the proof above equal to the ordinary ones: a product $a_ia_{(i+k)\bmod M}$ with $i + k \ge M$ has $i \ge M - k > N - 1$ and so contains a padded zero.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def autocorrelation(x, max_lag):
        "\"\"Return r(0), ..., r(max_lag) for each row of x."\"\"
        a = x - x.mean(axis=-1, keepdims=True)
        n = a.shape[-1]
        m = 2 ** int(np.ceil(np.log2(2 * n)))    # zero padding: no wrap
        A = np.fft.rfft(a, m)
        sums = np.fft.irfft(A * np.conj(A), m)[..., :max_lag + 1]
        s2 = (a**2).mean(axis=-1, keepdims=True)
        return sums / (n - np.arange(max_lag + 1)) / s2


    def parabolic_peak(y, i):
        "\"\"Return the position of the vertex of the parabola through
        (i - 1, y[i - 1]), (i, y[i]), and (i + 1, y[i + 1]).
        "\"\"
        den = y[i - 1] - 2 * y[i] + y[i + 1]
        return i + (0.5 * (y[i - 1] - y[i + 1]) / den if den != 0 else 0.0)


    def harmonic_ratio(x, stride, even_over_odd=True):
        "\"\"Return the median harmonic ratio over the whole strides of x.

        Here stride is the stride lag in samples.
        "\"\"
        n = int(round(stride))
        k = x.size // n                            # whole strides
        Z = np.abs(np.fft.fft(x[:k * n].reshape(k, n), axis=1))
        even, odd = Z[:, 2:21:2].sum(axis=1), Z[:, 1:20:2].sum(axis=1)
        return np.median(even / odd if even_over_odd else odd / even)


    def gait_features(v, ap=None, ml=None):
        "\"\"Return the lags, regularity, cadence, and harmonic ratios of a walk.

        Returns None if the vertical acceleration v has no step peak.
        "\"\"
        r = autocorrelation(v, int(2.4 * FS))
        lags = np.arange(int(0.27 * FS), int(0.8 * FS) + 1)
        peaks = lags[(r[lags] > r[lags - 1]) & (r[lags] >= r[lags + 1])]
        if peaks.size == 0:
            return None
        L1 = peaks[np.argmax(r[peaks])]           # the step lag
        lo, hi = int(1.6 * L1), min(int(2.4 * L1) + 1, r.size - 1)
        L2 = lo + int(np.argmax(r[lo:hi]))        # the stride lag
        stride = parabolic_peak(r, L2)
        f = {"step lag": L1, "stride lag": stride,
             "step regularity": r[L1], "stride regularity": r[L2],
             "step symmetry": r[L1] / r[L2], "cadence": 120 * FS / stride,
             "harmonic ratio V": harmonic_ratio(v, stride)}
        if ap is not None:
            f["harmonic ratio AP"] = harmonic_ratio(ap, stride)
            f["harmonic ratio ML"] = harmonic_ratio(ml, stride, False)
        return f
    ```
    """)
    return


@app.cell
def features(FS, np):
    # jb: include=false
    def autocorrelation(x, max_lag):
        """Return r(0), ..., r(max_lag) for each row of x."""
        a = x - x.mean(axis=-1, keepdims=True)
        n = a.shape[-1]
        m = 2 ** int(np.ceil(np.log2(2 * n)))    # zero padding: no wrap
        A = np.fft.rfft(a, m)
        sums = np.fft.irfft(A * np.conj(A), m)[..., :max_lag + 1]
        s2 = (a**2).mean(axis=-1, keepdims=True)
        return sums / (n - np.arange(max_lag + 1)) / s2


    def parabolic_peak(y, i):
        """Return the position of the vertex of the parabola through
        (i - 1, y[i - 1]), (i, y[i]), and (i + 1, y[i + 1]).
        """
        den = y[i - 1] - 2 * y[i] + y[i + 1]
        return i + (0.5 * (y[i - 1] - y[i + 1]) / den if den != 0 else 0.0)


    def harmonic_ratio(x, stride, even_over_odd=True):
        """Return the median harmonic ratio over the whole strides of x.

        Here stride is the stride lag in samples.
        """
        n = int(round(stride))
        k = x.size // n                            # whole strides
        Z = np.abs(np.fft.fft(x[:k * n].reshape(k, n), axis=1))
        even, odd = Z[:, 2:21:2].sum(axis=1), Z[:, 1:20:2].sum(axis=1)
        return np.median(even / odd if even_over_odd else odd / even)


    def gait_features(v, ap=None, ml=None):
        """Return the lags, regularity, cadence, and harmonic ratios of a walk.

        Returns None if the vertical acceleration v has no step peak.
        """
        r = autocorrelation(v, int(2.4 * FS))
        lags = np.arange(int(0.27 * FS), int(0.8 * FS) + 1)
        peaks = lags[(r[lags] > r[lags - 1]) & (r[lags] >= r[lags + 1])]
        if peaks.size == 0:
            return None
        L1 = peaks[np.argmax(r[peaks])]           # the step lag
        lo, hi = int(1.6 * L1), min(int(2.4 * L1) + 1, r.size - 1)
        L2 = lo + int(np.argmax(r[lo:hi]))        # the stride lag
        stride = parabolic_peak(r, L2)
        f = {"step lag": L1, "stride lag": stride,
             "step regularity": r[L1], "stride regularity": r[L2],
             "step symmetry": r[L1] / r[L2], "cadence": 120 * FS / stride,
             "harmonic ratio V": harmonic_ratio(v, stride)}
        if ap is not None:
            f["harmonic ratio AP"] = harmonic_ratio(ap, stride)
            f["harmonic ratio ML"] = harmonic_ratio(ml, stride, False)
        return f

    return autocorrelation, gait_features, parabolic_peak


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-interactive-regularity-and-symmetry -->
    ### Interactive: Regularity and Symmetry

    The panels show a 30 s simulated walk at 105 steps per minute, with equal step durations for both feet ($\delta = 0$) and $\phi = 0.35$. The top panel shows 4 s of its vertical acceleration. The middle panel shows the sample autocorrelation $r(k)$ of the whole vertical signal, with the step regularity $A_{d1}$ and the stride regularity $A_{d2}$ marked. The bottom panel shows the amplitudes $|Z_h|$ of the first 20 stride harmonics of the vertical signal, averaged over the strides, with the even harmonics in one color and the odd in another. The sliders set the asymmetry $\varepsilon$ between the feet, the variability $c$ of the step durations, and the noise level. The walk uses the same random numbers for every setting. Start with all three at $0$: the record is then nearly periodic with period $L_1$, so $A_{d1}$ and $A_{d2}$ are close to $1$ and the odd harmonics almost vanish (the step-to-step variation of the amplitude, which the sliders do not control, keeps them from vanishing exactly). Then raise each slider in turn, and see which of $A_{d1}$, $A_{d2}$, and the harmonic ratio it lowers.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    walk_asym = mo.ui.slider(steps=[0, 0.04, 0.08, 0.12, 0.16, 0.24, 0.32], value=0.08,
                             label=r"asymmetry $\varepsilon$", show_value=True)
    walk_cv = mo.ui.slider(steps=[0, 0.01, 0.02, 0.03, 0.04, 0.06, 0.08], value=0.03,
                           label="step-time variability $c$", show_value=True)
    walk_noise = mo.ui.slider(steps=[0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12], value=0.03,
                              label="noise", show_value=True)
    return walk_asym, walk_cv, walk_noise


@app.cell(hide_code=True)
def _(
    FS,
    autocorrelation,
    finish,
    gait_features,
    graphic,
    mo,
    np,
    plt,
    step_times,
    trunk_acceleration,
    walk_asym,
    walk_cv,
    walk_noise,
):
    _rng = np.random.default_rng(5)
    _hs = step_times(_rng, 0.0, 30.0, 105, float(walk_cv.value), 0.35, 0.0)
    _t = np.arange(30 * FS) / FS
    _v, _, _ = trunk_acceleration(_rng, _t, _hs, asym=float(walk_asym.value), noise=float(walk_noise.value))
    _f = gait_features(_v)
    _r = autocorrelation(_v, int(2.4 * FS))
    _lags = np.arange(_r.size) / FS

    _fig, (_a1, _a2, _a3) = plt.subplots(3, 1, figsize=(9, 7.4), gridspec_kw=dict(height_ratios=[1, 1.3, 1.3]))
    _a1.plot(_t[: 4 * FS], _v[: 4 * FS], color="C0", lw=1.0)
    _a1.set_xlabel("time (s)")
    _a1.set_ylabel("V (m/s$^2$)")
    _a2.plot(_lags, _r, color="C0", lw=1.2)
    _a2.axhline(0, color="0.5", lw=0.6)
    if _f is not None:
        _L1, _L2 = int(_f["step lag"]), int(round(_f["stride lag"]))
        _a2.plot([_L1 / FS], [_f["step regularity"]], "o", color="C1", ms=7, label=r"$A_{d1}$ (step)")
        _a2.plot([_L2 / FS], [_f["stride regularity"]], "s", color="C3", ms=7, label=r"$A_{d2}$ (stride)")
        _a2.legend(fontsize=8, loc="upper right")
        _n = _L2
        _k = _v.size // _n
        _Z = np.abs(np.fft.fft(_v[: _k * _n].reshape(_k, _n), axis=1)).mean(axis=0)[1:21]
        _h = np.arange(1, 21)
        _a3.bar(_h[_h % 2 == 0], _Z[_h % 2 == 0], color="C0", label="even harmonics")
        _a3.bar(_h[_h % 2 == 1], _Z[_h % 2 == 1], color="C3", label="odd harmonics")
        _a3.legend(fontsize=8, loc="upper right")
    _a2.set_xlabel("lag $k/f_s$ (s)")
    _a2.set_ylabel("$r(k)$")
    _a2.set_ylim(-1.05, 1.05)
    _a3.set_xlabel("stride harmonic $h$")
    _a3.set_ylabel(r"mean $|Z_h|$ (m/s$^2$)")
    _a3.set_xticks(range(1, 21))
    _a1.set_title(rf"$\varepsilon = {float(walk_asym.value):g}$, $c = {float(walk_cv.value):g}$, "
                  f"noise {float(walk_noise.value):g}", style="italic")
    for _a in (_a1, _a2, _a3):
        finish(_a)
    _fig.tight_layout()
    if _f is None:
        _txt = mo.md("No step peak was found.")
    else:
        _txt = mo.md(
            rf"$A_{{d1}} = {_f['step regularity']:.3f}$, $A_{{d2}} = {_f['stride regularity']:.3f}$, "
            rf"step symmetry ${_f['step symmetry']:.3f}$, harmonic ratio (V) ${_f['harmonic ratio V']:.2f}$, "
            rf"cadence ${_f['cadence']:.1f}$ steps/min."
        )
    _out = mo.vstack([mo.hstack([walk_asym, walk_cv, walk_noise], justify="start", wrap=True), graphic(_fig), _txt])
    plt.close(_fig)
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The asymmetry lowers $A_{d1}$ and the harmonic ratio and leaves $A_{d2}$ nearly unchanged, as the [Step Regularity and Harmonics theorem](#ch24-thm-step-regularity-and-harmonics) predicts. Variable step durations lower both peaks, $A_{d2}$ more than $A_{d1}$, so with symmetric feet the step symmetry $A_{d1}/A_{d2}$ can exceed $1$. Noise lowers both peaks by the same factor, because it adds to the variance $s^2$ but not to the products at nonzero lags.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Whole strides.** The theorem assumes an exactly periodic record of whole strides. Real records are neither, so it describes the ideal that the measures depart from, not their values.
    - **What the trunk feels.** Turns, stairs, slopes, and carrying something change the signal without any change in the walker, and lower all three measures.
    - **Placement.** The waveforms, and so the measures, depend on where and how firmly the sensor sits on the trunk; values are comparable only between recordings made the same way.
    - **Peak picking.** If the vertical signal has a stronger peak at half a step than at a step, the highest local maximum in the allowed range can fall on the wrong lag; the measures then describe something else.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-steps-and-their-variability -->
    ## Steps and Their Variability

    The autocorrelation averages over the whole record. To measure how much individual steps vary, we locate each step. The vertical acceleration peaks once per step, so we smooth it with a centered moving average over $0.25$ s, a low-pass filter whose frequency response is zero at 4 Hz and its multiples, and take its highest local maxima, keeping only peaks at least $0.65$ step lags apart. Each peak is then refined between samples.

    /// admonition | 📐 **Lemma (Parabolic Peak)**
        attrs: {class: lemma, id: ch24-lem-parabolic-peak}
    Let $y_{-1}, y_0, y_1$ be numbers with $y_{-1} - 2y_0 + y_1 < 0$. The parabola $p$ with $p(d) = y_d$ for $d = -1, 0, 1$ has its maximum at
    $$d^* = \frac{y_{-1} - y_1}{2\,(y_{-1} - 2y_0 + y_1)},$$
    and if $y_0 \ge y_{-1}$ and $y_0 \ge y_1$, then $|d^*| \le \frac12$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Write $p(d) = \alpha d^2 + \beta d + \gamma$. The three conditions give $\gamma = y_0$, $\alpha + \beta = y_1 - y_0$, and $\alpha - \beta = y_{-1} - y_0$, so $\alpha = \frac12(y_{-1} - 2y_0 + y_1) < 0$ and $\beta = \frac12(y_1 - y_{-1})$. A parabola with $\alpha < 0$ has its maximum where $p'(d) = 2\alpha d + \beta = 0$, at $d^* = -\beta/(2\alpha)$, which is the formula. If $y_0$ is the largest value, then $|y_{-1} - y_1| \le (y_0 - y_{-1}) + (y_0 - y_1) = -(y_{-1} - 2y_0 + y_1)$, so $|d^*| \le \frac12$. $\blacksquare$
    ///

    The differences between consecutive step times are the step durations. Their variability is reported relative to their mean.

    /// note | 📖 **Definition**
    <u>**Coefficient of variation**</u>

    The coefficient of variation of positive numbers $y_1, \ldots, y_n$, $n \ge 2$, is $100\,s/\bar y$ percent, where $\bar y$ is their {term}`sample mean` and $s$ the square root of their {term}`sample variance`.
    ///

    Before computing the step-time coefficient of variation, we drop durations below $0.6$ or above $1.5$ times their median, which come from a missed or an extra peak.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def moving_average(x, width):
        "\"\"Return the centered moving average of x over width samples.

        The window has fewer samples near the ends of the record.
        "\"\"
        n = x.size
        cum = np.concatenate([[0.0], np.cumsum(x)])
        k = np.arange(n)
        lo = np.maximum(k - width // 2, 0)
        hi = np.minimum(k + width // 2 + 1, n)
        return (cum[hi] - cum[lo]) / (hi - lo)


    def step_events(v, step_lag):
        "\"\"Return the times (s) of the steps in the vertical acceleration v."\"\"
        y = moving_average(v - v.mean(), FS // 4)  # zero response at 4 Hz
        peaks = np.flatnonzero((y[1:-1] > y[:-2]) & (y[1:-1] >= y[2:])) + 1
        peaks = peaks[y[peaks] > 0]
        chosen = []
        for i in peaks[np.argsort(-y[peaks])]:     # highest first
            if all(abs(i - j) >= 0.65 * step_lag for j in chosen):
                chosen.append(i)
        return np.array([parabolic_peak(y, i) for i in sorted(chosen)]) / FS


    def step_time_cv(times):
        "\"\"Return the coefficient of variation (%) of the step durations."\"\"
        d = np.diff(times)
        med = np.median(d)
        d = d[(d > 0.6 * med) & (d < 1.5 * med)]  # missed or extra peaks
        return 100 * d.std(ddof=1) / d.mean()
    ```
    """)
    return


@app.cell
def steps(FS, np, parabolic_peak):
    # jb: include=false
    def moving_average(x, width):
        """Return the centered moving average of x over width samples.

        The window has fewer samples near the ends of the record.
        """
        n = x.size
        cum = np.concatenate([[0.0], np.cumsum(x)])
        k = np.arange(n)
        lo = np.maximum(k - width // 2, 0)
        hi = np.minimum(k + width // 2 + 1, n)
        return (cum[hi] - cum[lo]) / (hi - lo)


    def step_events(v, step_lag):
        """Return the times (s) of the steps in the vertical acceleration v."""
        y = moving_average(v - v.mean(), FS // 4)  # zero response at 4 Hz
        peaks = np.flatnonzero((y[1:-1] > y[:-2]) & (y[1:-1] >= y[2:])) + 1
        peaks = peaks[y[peaks] > 0]
        chosen = []
        for i in peaks[np.argsort(-y[peaks])]:     # highest first
            if all(abs(i - j) >= 0.65 * step_lag for j in chosen):
                chosen.append(i)
        return np.array([parabolic_peak(y, i) for i in sorted(chosen)]) / FS


    def step_time_cv(times):
        """Return the coefficient of variation (%) of the step durations."""
        d = np.diff(times)
        med = np.median(d)
        d = d[(d > 0.6 * med) & (d < 1.5 * med)]  # missed or extra peaks
        return 100 * d.std(ddof=1) / d.mean()

    return step_events, step_time_cv


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-finding-walking-in-a-day -->
    ## Finding Walking in a Day

    At home, walking comes in short, unplanned stretches between sitting, standing, and moving about. Before measuring walking we must find it.

    /// note | 📖 **Definition**
    <u>**Walking bout**</u>

    A walking bout is a maximal interval of time during which a person walks without stopping for longer than a set gap; in this chapter the gap is 2 s, and intervals shorter than 10 s are not counted as bouts.
    ///

    **A simulated day.** We simulate the vertical acceleration of one person from 08:00 to 20:00 at 100 Hz. Each second is of one kind: lying (a nap from 13:30 to 14:12), sitting (from 12:00 to 13:30 and after 18:00), or, in the remaining hours, standing. A random 34% of the standing 4-minute blocks are spent *moving without walking* (doing chores, say), and a random 31% of the standing 5-minute blocks sitting. Still seconds read the vertical component of gravity for the posture, $0.03g$ lying, $0.9g$ sitting, and $0.99g$ standing, plus white noise; moving seconds add a smoothly varying random acceleration of about $0.07g$. Walking bouts start at random: in each minute, a bout starts with probability $r/60$, where $r$ is 14 per hour in the morning, 5 at lunch, 11 in the afternoon, and 4 in the evening, and lasts $e^{\ln 22 + 0.8\xi}$ seconds, clipped to 9–300 s. Two long walks, 8 min at 10:30 and 12 min at 15:00, are added, and bouts closer than 4 s to another are dropped. Each bout is a walk of the previous section with cadence $103 + 4\xi$ steps per minute. The simulation also builds in two effects: bouts shorter than 20 s have a cadence 6 steps per minute lower, a step-time variability $c = 5\%$ instead of $2.8\%$, and more noise ($0.05$ instead of $0.03$), and evening bouts are 3 steps per minute slower with 25% more variability and 20% more noise. Each $\xi$ is a fresh draw from $\mathcal N(0, 1)$; the random generator is seeded with 24.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    DAY_START, DAY_HOURS = 8, 12     # 08:00 to 20:00
    # kinds of second: 0 lying, 1 sitting, 2 standing, 3 moving, 4 walking
    POSTURE = np.array([0.03, 0.9, 0.99, 0.97, 1.0])   # vertical, in g
    STILL_NOISE = np.array([0.004, 0.006, 0.01, 0.012, 0.0])
    SCHEDULE = [(8, 12, 2), (12, 13.5, 1), (13.5, 14.2, 0),
                (14.2, 18, 2), (18, 20, 1)]       # (from, to, kind)
    BOUT_RATE = [(8, 12, 14), (12, 13.5, 5), (13.5, 14.2, 0),
                 (14.2, 18, 11), (18, 20, 4)]     # (from, to, per hour)


    def simulate_day(rng):
        "\"\"Return the vertical acceleration (m/s^2), the kind of each second,
        and the true walking bouts (first second, end second) of a day.
        "\"\"
        n_sec = DAY_HOURS * 3600
        hour = DAY_START + np.arange(n_sec) / 3600
        kind = np.ones(n_sec, dtype=int)
        for h0, h1, k in SCHEDULE:
            kind[(hour >= h0) & (hour < h1)] = k
        for size, test, new in ((240, lambda z: z > 0.4, 3),
                                (300, lambda z: z < -0.5, 1)):
            block = np.arange(n_sec) // size
            z = rng.normal(size=block[-1] + 1)[block]
            kind[(kind == 2) & test(z)] = new
        starts = [(2.5 * 3600, 480), (7 * 3600, 720)]  # 10:30 and 15:00
        for s in range(0, n_sec, 60):
            rate = sum(r for h0, h1, r in BOUT_RATE
                       if h0 <= hour[s] < h1)
            if rng.uniform() < rate / 60:
                d = np.exp(np.log(22) + 0.8 * rng.normal())
                starts.append((s + 60 * rng.uniform(), min(300, max(9, d))))
        bouts = []
        for t0, d in starts:
            a, b = round(t0), round(t0 + d)
            if b < n_sec and all(a > e + 4 or b < s - 4 for s, e in bouts):
                bouts.append((a, b))
        bouts.sort()
        n = n_sec * FS
        k = np.repeat(kind, FS)
        v = POSTURE[k] + STILL_NOISE[k] * rng.normal(size=n)
        knots = rng.normal(size=n // 22 + 2)
        wander = np.interp(np.arange(n) / 22, np.arange(knots.size), knots)
        v[k == 3] += 0.07 * wander[k == 3]
        v *= G
        for a, b in bouts:
            kind[a:b] = 4
            short, evening = b - a < 20, DAY_START + a / 3600 >= 18
            cadence = 103 + 4 * rng.normal() - 6 * short - 3 * evening
            cv = (0.05 if short else 0.028) * (1.25 if evening else 1.0)
            noise = (0.05 if short else 0.03) * (1.2 if evening else 1.0)
            hs = step_times(rng, a, b - a, cadence, cv, 0.35,
                            0.012 + 0.01 * rng.uniform())
            t = np.arange(a * FS, b * FS) / FS
            walk_v = trunk_acceleration(rng, t, hs, 1 + 0.12 * rng.normal(),
                                        noise=noise)[0]
            v[a * FS:b * FS] = G + walk_v
        return v, kind, bouts


    day_v, day_kind, true_bouts = simulate_day(np.random.default_rng(24))
    ```
    """)
    return


@app.cell
def day(FS, G, np, step_times, trunk_acceleration):
    # jb: include=false
    DAY_START, DAY_HOURS = 8, 12     # 08:00 to 20:00
    # kinds of second: 0 lying, 1 sitting, 2 standing, 3 moving, 4 walking
    POSTURE = np.array([0.03, 0.9, 0.99, 0.97, 1.0])   # vertical, in g
    STILL_NOISE = np.array([0.004, 0.006, 0.01, 0.012, 0.0])
    SCHEDULE = [(8, 12, 2), (12, 13.5, 1), (13.5, 14.2, 0),
                (14.2, 18, 2), (18, 20, 1)]       # (from, to, kind)
    BOUT_RATE = [(8, 12, 14), (12, 13.5, 5), (13.5, 14.2, 0),
                 (14.2, 18, 11), (18, 20, 4)]     # (from, to, per hour)


    def simulate_day(rng):
        """Return the vertical acceleration (m/s^2), the kind of each second,
        and the true walking bouts (first second, end second) of a day.
        """
        n_sec = DAY_HOURS * 3600
        hour = DAY_START + np.arange(n_sec) / 3600
        kind = np.ones(n_sec, dtype=int)
        for h0, h1, k in SCHEDULE:
            kind[(hour >= h0) & (hour < h1)] = k
        for size, test, new in ((240, lambda z: z > 0.4, 3),
                                (300, lambda z: z < -0.5, 1)):
            block = np.arange(n_sec) // size
            z = rng.normal(size=block[-1] + 1)[block]
            kind[(kind == 2) & test(z)] = new
        starts = [(2.5 * 3600, 480), (7 * 3600, 720)]  # 10:30 and 15:00
        for s in range(0, n_sec, 60):
            rate = sum(r for h0, h1, r in BOUT_RATE
                       if h0 <= hour[s] < h1)
            if rng.uniform() < rate / 60:
                d = np.exp(np.log(22) + 0.8 * rng.normal())
                starts.append((s + 60 * rng.uniform(), min(300, max(9, d))))
        bouts = []
        for t0, d in starts:
            a, b = round(t0), round(t0 + d)
            if b < n_sec and all(a > e + 4 or b < s - 4 for s, e in bouts):
                bouts.append((a, b))
        bouts.sort()
        n = n_sec * FS
        k = np.repeat(kind, FS)
        v = POSTURE[k] + STILL_NOISE[k] * rng.normal(size=n)
        knots = rng.normal(size=n // 22 + 2)
        wander = np.interp(np.arange(n) / 22, np.arange(knots.size), knots)
        v[k == 3] += 0.07 * wander[k == 3]
        v *= G
        for a, b in bouts:
            kind[a:b] = 4
            short, evening = b - a < 20, DAY_START + a / 3600 >= 18
            cadence = 103 + 4 * rng.normal() - 6 * short - 3 * evening
            cv = (0.05 if short else 0.028) * (1.25 if evening else 1.0)
            noise = (0.05 if short else 0.03) * (1.2 if evening else 1.0)
            hs = step_times(rng, a, b - a, cadence, cv, 0.35,
                            0.012 + 0.01 * rng.uniform())
            t = np.arange(a * FS, b * FS) / FS
            walk_v = trunk_acceleration(rng, t, hs, 1 + 0.12 * rng.normal(),
                                        noise=noise)[0]
            v[a * FS:b * FS] = G + walk_v
        return v, kind, bouts


    day_v, day_kind, true_bouts = simulate_day(np.random.default_rng(24))
    return DAY_START, day_kind, day_v, true_bouts


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **The detector.** Walking is periodic and other movement is not, so the detector looks for the step and stride peaks of the autocorrelation. It first computes the standard deviation of the vertical acceleration in every second and calls the second *moving* if it lies between $0.04g$ and $0.9g$. Then, every 2 s, it takes a 4 s window that has a moving second in its middle, computes the window's sample autocorrelation, and records two numbers: $r_1$, the height of the highest local maximum at lags from $0.27$ s to $0.8$ s (a step), and $r_2$, the largest value at $1.7$ to $2.3$ times that lag (a stride). If both reach a threshold $\theta$, the middle two seconds of the window count as walking. Walking seconds separated by gaps of at most 2 s are joined, and runs shorter than 10 s are dropped, which leaves the walking bouts.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def walking_windows(v):
        "\"\"Return the first second, r_1, and r_2 of every 4 s window that
        has a moving second in its middle.
        "\"\"
        n_sec = v.size // FS
        sd = v[:n_sec * FS].reshape(n_sec, FS).std(axis=1)
        moving = (sd > 0.04 * G) & (sd < 0.9 * G)
        first = np.array([s for s in range(0, n_sec - 4, 2)
                          if moving[s + 1] or moving[s + 2]])
        windows = np.stack([v[s * FS:(s + 4) * FS] for s in first])
        r = autocorrelation(windows, int(1.7 * FS))
        lags = np.arange(int(0.27 * FS), int(0.8 * FS) + 1)
        is_peak = (r[:, lags] > r[:, lags - 1]) & (r[:, lags] >= r[:, lags + 1])
        heights = np.where(is_peak, r[:, lags], -np.inf)
        L1 = lags[np.argmax(heights, axis=1)]
        r1 = heights.max(axis=1)
        r2 = np.array([row[int(1.7 * L):int(2.3 * L) + 1].max()
                       for row, L in zip(r, L1)])
        return first, r1, r2


    def find_bouts(first, r1, r2, n_sec, theta=0.3, min_duration=10):
        "\"\"Return the walking bouts (first second, end second) found."\"\"
        walk = np.zeros(n_sec, dtype=bool)
        hit = first[(r1 >= theta) & (r2 >= theta)]
        walk[hit + 1] = True                       # the middle two seconds
        walk[hit + 2] = True
        bouts, s = [], 0
        while s < n_sec:
            if not walk[s]:
                s += 1
                continue
            end = last = s
            while end < n_sec and (walk[end] or end - last <= 2):
                if walk[end]:
                    last = end
                end += 1
            if last + 1 - s >= min_duration:
                bouts.append((s, last + 1))
            s = last + 1
        return bouts


    first_second, r1, r2 = walking_windows(day_v)
    found_bouts = find_bouts(first_second, r1, r2, day_kind.size)
    ```
    """)
    return


@app.cell
def detector(FS, G, autocorrelation, day_kind, day_v, np):
    # jb: include=false
    def walking_windows(v):
        """Return the first second, r_1, and r_2 of every 4 s window that
        has a moving second in its middle.
        """
        n_sec = v.size // FS
        sd = v[:n_sec * FS].reshape(n_sec, FS).std(axis=1)
        moving = (sd > 0.04 * G) & (sd < 0.9 * G)
        first = np.array([s for s in range(0, n_sec - 4, 2)
                          if moving[s + 1] or moving[s + 2]])
        windows = np.stack([v[s * FS:(s + 4) * FS] for s in first])
        r = autocorrelation(windows, int(1.7 * FS))
        lags = np.arange(int(0.27 * FS), int(0.8 * FS) + 1)
        is_peak = (r[:, lags] > r[:, lags - 1]) & (r[:, lags] >= r[:, lags + 1])
        heights = np.where(is_peak, r[:, lags], -np.inf)
        L1 = lags[np.argmax(heights, axis=1)]
        r1 = heights.max(axis=1)
        r2 = np.array([row[int(1.7 * L):int(2.3 * L) + 1].max()
                       for row, L in zip(r, L1)])
        return first, r1, r2


    def find_bouts(first, r1, r2, n_sec, theta=0.3, min_duration=10):
        """Return the walking bouts (first second, end second) found."""
        walk = np.zeros(n_sec, dtype=bool)
        hit = first[(r1 >= theta) & (r2 >= theta)]
        walk[hit + 1] = True                       # the middle two seconds
        walk[hit + 2] = True
        bouts, s = [], 0
        while s < n_sec:
            if not walk[s]:
                s += 1
                continue
            end = last = s
            while end < n_sec and (walk[end] or end - last <= 2):
                if walk[end]:
                    last = end
                end += 1
            if last + 1 - s >= min_duration:
                bouts.append((s, last + 1))
            s = last + 1
        return bouts


    first_second, r1, r2 = walking_windows(day_v)
    found_bouts = find_bouts(first_second, r1, r2, day_kind.size)
    return find_bouts, first_second, found_bouts, r1, r2


@app.cell
def detector_score(np):
    # jb: include=false
    def score_bouts(bouts, kind):
        """Return the percentages of walking seconds found and of found seconds that are not walking."""
        _found = np.zeros(kind.size, dtype=bool)
        for _a, _b in bouts:
            _found[_a:_b] = True
        _walking = kind == 4
        _sens = 100 * (_found & _walking).sum() / _walking.sum()
        _false = 100 * (_found & ~_walking).sum() / max(1, _found.sum())
        return _sens, _false, _found

    return (score_bouts,)


@app.cell(hide_code=True)
def _(day_kind, found_bouts, mo, score_bouts, true_bouts):
    _sens, _false, _ = score_bouts(found_bouts, day_kind)
    mo.md(
        f"The simulated day has {len(true_bouts)} walking bouts and {(day_kind == 4).sum() / 60:.0f} minutes of walking, "
        f"and {(day_kind == 3).sum() / 3600:.1f} hours of moving without walking. With $\\theta = 0.3$ the detector finds "
        f"{len(found_bouts)} bouts, covering {_sens:.1f}% of the walking seconds; {_false:.1f}% of the seconds it calls "
        f"walking are not."
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-interactive-the-walking-detector -->
    ### Interactive: The Walking Detector

    The top panel shows the whole simulated day as two rows: the true walking bouts and the bouts the detector finds. The bottom panel zooms into 10 minutes, starting at the chosen time, and shows the vertical acceleration with the true walking shaded and the found bouts marked by a bar above the signal. The sliders set the threshold $\theta$ that both autocorrelation peaks must reach and the shortest run counted as a bout. The line below gives the number of bouts found, the percentage of walking seconds found, and the percentage of found seconds that are not walking. Lower $\theta$ and watch moving without walking start to count as walking; raise it and watch the irregular short bouts disappear first.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    det_theta = mo.ui.slider(steps=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7], value=0.3,
                             label=r"threshold $\theta$", show_value=True)
    det_min = mo.ui.slider(steps=[2, 5, 10, 20, 30], value=10, label="shortest bout (s)", show_value=True)
    det_zoom = mo.ui.dropdown(options=[f"{_h:02d}:{_m:02d}" for _h in range(8, 20) for _m in (0, 30)],
                              value="09:00", label="zoom from")
    return det_min, det_theta, det_zoom


@app.cell(hide_code=True)
def _(
    DAY_START,
    FS,
    day_kind,
    day_v,
    det_min,
    det_theta,
    det_zoom,
    find_bouts,
    finish,
    first_second,
    graphic,
    mo,
    np,
    plt,
    r1,
    r2,
    score_bouts,
    true_bouts,
):
    _bouts = find_bouts(first_second, r1, r2, day_kind.size, theta=float(det_theta.value),
                        min_duration=int(det_min.value))
    _sens, _false, _found = score_bouts(_bouts, day_kind)
    _fig, (_a1, _a2) = plt.subplots(2, 1, figsize=(9.5, 5.6), gridspec_kw=dict(height_ratios=[1, 2]))
    for _row, _list, _color in ((1, true_bouts, "C0"), (0, _bouts, "C1")):
        _a1.broken_barh([(DAY_START + _a / 3600, (_b - _a) / 3600) for _a, _b in _list], (_row - 0.35, 0.7),
                        color=_color)
    _a1.set_yticks([0, 1], ["found", "true"])
    _a1.set_xlim(DAY_START, DAY_START + day_kind.size / 3600)
    _a1.set_xlabel("time of day (h)")
    _h0, _m0 = (int(_p) for _p in det_zoom.value.split(":"))
    _z0 = int((_h0 + _m0 / 60 - DAY_START) * 3600)
    _z1 = min(day_kind.size, _z0 + 600)
    _a1.axvspan(DAY_START + _z0 / 3600, DAY_START + _z1 / 3600, color="0.5", alpha=0.25, lw=0)
    _t = np.arange(_z0 * FS, _z1 * FS) / FS
    _a2.plot((_t - _z0) / 60, day_v[_z0 * FS:_z1 * FS], color="C0", lw=0.4)
    _walking = day_kind[_z0:_z1] == 4
    _a2.fill_between(np.arange(_z0, _z1) / 60 - _z0 / 60, 0, 1, where=_walking, color="0.5", alpha=0.24, lw=0,
                     transform=_a2.get_xaxis_transform(), step="post", label="true walking")
    for _a, _b in _bouts:
        if _b > _z0 and _a < _z1:
            _a2.plot([(max(_a, _z0) - _z0) / 60, (min(_b, _z1) - _z0) / 60], [0.95, 0.95], color="C1", lw=4,
                     transform=_a2.get_xaxis_transform(), solid_capstyle="butt")
    _a2.plot([], [], color="C1", lw=4, label="found bouts")
    _a2.set_xlim(0, (_z1 - _z0) / 60)
    _a2.set_xlabel(f"minutes after {det_zoom.value}")
    _a2.set_ylabel("V (m/s$^2$)")
    _a2.legend(fontsize=8, loc="lower right")
    for _a in (_a1, _a2):
        finish(_a)
    _fig.tight_layout()
    _txt = mo.md(
        rf"$\theta = {float(det_theta.value):g}$, shortest bout {int(det_min.value)} s: {len(_bouts)} bouts found; "
        f"{_sens:.1f}% of the walking seconds found; {_false:.1f}% of the found seconds are not walking."
    )
    _out = mo.vstack([mo.hstack([det_theta, det_min, det_zoom], justify="start", wrap=True), graphic(_fig), _txt])
    plt.close(_fig)
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Most of the seconds wrongly called walking are at the edges of true bouts, where a 4 s window still sees enough steps; moving without walking rarely produces both a step peak and a stride peak.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Periodic movement that is not walking.** Running, cycling, or rhythmic chores also produce autocorrelation peaks; the lag bounds exclude only movements that are much faster or slower than steps.
    - **Edges.** A bout's start and end are known only to within a window, about 2 s, which matters most for the many short bouts.
    - **Sensor removal and long sitting.** Time without the sensor, or without moving, contains no bouts, so walking minutes per day depend on how long the sensor was worn.
    - **The simulation's movement.** The simulated non-walking movement is smooth random wandering; real activities can be harder to tell from walking.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-gait-in-daily-life -->
    ## Gait in Daily Life

    For each bout the detector finds, we cut the vertical acceleration into 10 s windows (a bout shorter than 20 s is one window), compute the measures of [Walking as a Periodic Signal](#ch24-sec-walking-as-a-periodic-signal) in each window, and summarize the bout by the medians over its windows.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def bout_windows(v, bouts):
        "\"\"Return the features of every 10 s window of every bout, with
        the window's bout number and middle time (s).
        "\"\"
        rows = []
        for b, (a, e) in enumerate(bouts):
            n_win = max(1, (e - a) // 10)
            for w in range(n_win):
                lo = a + 10 * w
                hi = e if n_win == 1 else lo + 10
                f = gait_features(v[lo * FS:hi * FS])
                if f is not None:
                    rows.append({"bout": b, "time": (lo + hi) / 2, **f})
        return rows


    windows = bout_windows(day_v, found_bouts)
    ```
    """)
    return


@app.cell
def daily(FS, day_v, found_bouts, gait_features):
    # jb: include=false
    def bout_windows(v, bouts):
        """Return the features of every 10 s window of every bout, with
        the window's bout number and middle time (s).
        """
        rows = []
        for b, (a, e) in enumerate(bouts):
            n_win = max(1, (e - a) // 10)
            for w in range(n_win):
                lo = a + 10 * w
                hi = e if n_win == 1 else lo + 10
                f = gait_features(v[lo * FS:hi * FS])
                if f is not None:
                    rows.append({"bout": b, "time": (lo + hi) / 2, **f})
        return rows


    windows = bout_windows(day_v, found_bouts)
    return (windows,)


@app.cell
def bout_table(DAY_START, found_bouts, np, windows):
    # jb: include=false
    _keys = ["step regularity", "stride regularity", "step symmetry", "cadence", "harmonic ratio V"]
    bout_rows = []
    for _b, (_a, _e) in enumerate(found_bouts):
        _w = [_r for _r in windows if _r["bout"] == _b]
        if _w:
            bout_rows.append({"duration": _e - _a, "hour": DAY_START + _a / 3600,
                              **{_k: float(np.median([_r[_k] for _r in _w])) for _k in _keys}})
    return (bout_rows,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The table compares the medians over all bouts with those over the bouts of at least 30 s, which make up most of the walking time but a minority of the bouts.
    """)
    return


@app.cell(hide_code=True)
def _(bout_rows, mo, np):
    _keys = [("step regularity", "step regularity $A_{d1}$", 3), ("stride regularity", "stride regularity $A_{d2}$", 3),
             ("step symmetry", "step symmetry", 3), ("cadence", "cadence (steps/min)", 1),
             ("harmonic ratio V", "harmonic ratio, V", 2)]
    _long = [_r for _r in bout_rows if _r["duration"] >= 30]
    _rows = [f"| bouts | {len(bout_rows)} | {len(_long)} |",
             f"| walking time (min) | {sum(_r['duration'] for _r in bout_rows) / 60:.0f} "
             f"| {sum(_r['duration'] for _r in _long) / 60:.0f} |"]
    for _k, _name, _d in _keys:
        _rows.append(f"| {_name} | {np.median([_r[_k] for _r in bout_rows]):.{_d}f} "
                     f"| {np.median([_r[_k] for _r in _long]):.{_d}f} |")
    mo.md("| measure (median over bouts) | all bouts | bouts of at least 30 s |\n|:---|:---:|:---:|\n" + "\n".join(_rows))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The left panel of the figure plots each bout's step regularity against its duration. Short bouts start, stop, and turn, and in the simulation they are also more variable and noisier, so their walking looks less regular; this is why bout length matters when daily-life gait is summarized [@meyer2022a]. The other two panels answer a practical question: how much walking must be recorded before a summary settles [@meyer2022b]? They show the running medians of the 10 s windows' step regularity and cadence as the windows accumulate in time order, each with a band around its final value ($\pm 0.01$ and $\pm 1$ step/min) and a dashed line where the running median enters the band for good. The step regularity settles within the first few minutes of walking. The cadence takes far longer: the 12 min walk at 15:00, slower than most of the morning's walking, contributes 72 of the day's 10 s windows and pulls the running median down when it arrives. A summary over windows weights each bout by its length, so for a quantity that varies from bout to bout it depends on a few long bouts and on when the recording ends, not only on how much walking it contains.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch24_daily_life.svg" class="graphic" alt="Three panels. Left: step regularity of each walking bout of the simulated day against bout duration on a logarithmic axis from about 10 to 700 seconds; short bouts scatter widely and lower, long bouts cluster near the top, and evening bouts are marked differently. Middle: running median of step regularity against cumulative walking minutes; it enters a narrow band around its final value within the first few minutes and stays there. Right: running median of cadence against cumulative walking minutes; it rises during the morning's walking, falls when a long, slower walk at 15:00 is added, and enters its band only after that walk." />
    """)
    return


@app.cell
def make_daily_fig(IMAGES_DIR, bout_rows, finish, np, plt, windows):
    # jb: include=false
    _fig, _axes = plt.subplots(1, 3, figsize=(10.5, 3.6))
    _dur = np.array([_r["duration"] for _r in bout_rows])
    _reg = np.array([_r["step regularity"] for _r in bout_rows])
    _eve = np.array([_r["hour"] >= 18 for _r in bout_rows])
    _axes[0].plot(_dur[~_eve], _reg[~_eve], "o", color="C0", ms=4, alpha=0.8, label="before 18:00")
    _axes[0].plot(_dur[_eve], _reg[_eve], "^", color="C1", ms=5, alpha=0.9, label="after 18:00")
    _axes[0].set_xscale("log")
    _axes[0].set_xlabel("bout duration (s)")
    _axes[0].set_ylabel("step regularity $A_{d1}$")
    _axes[0].set_title("each bout", style="italic", fontsize=10)
    _axes[0].legend(fontsize=8, loc="lower right")
    _order = sorted(windows, key=lambda _r: _r["time"])
    _minutes = 10 * np.arange(1, len(_order) + 1) / 60
    for _ax, _key, _band, _label in ((_axes[1], "step regularity", 0.01, "running median of $A_{d1}$"),
                                     (_axes[2], "cadence", 1.0, "running median of cadence (steps/min)")):
        _vals = np.array([_r[_key] for _r in _order])
        _run = np.array([np.median(_vals[: _i + 1]) for _i in range(_vals.size)])
        _final = _run[-1]
        _outside = np.flatnonzero(np.abs(_run - _final) > _band)
        _settle = _minutes[min(_outside[-1] + 1, _minutes.size - 1)] if _outside.size else _minutes[0]
        _ax.axhspan(_final - _band, _final + _band, color="0.5", alpha=0.24, lw=0)
        _ax.plot(_minutes, _run, color="C0", lw=1.4)
        _ax.axvline(_settle, color="C1", lw=1.0, ls="--")
        _ax.text(_settle, 0.04, f" {_settle:.0f} min", transform=_ax.get_xaxis_transform(), color="C1", fontsize=9)
        _ax.set_xlabel("walking so far, in time order (min)")
        _ax.set_ylabel(_label)
    _axes[1].set_title("how much walking is enough?", style="italic", fontsize=10)
    _axes[2].set_title("a quantity that varies between bouts", style="italic", fontsize=10)
    for _a in _axes:
        finish(_a)
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch24_daily_life.svg")
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Variability, too, depends on the timescale over which it is measured. The table gives the standard deviation of the step regularity and of the cadence at three timescales: between the 10 s windows of one bout (the median over the bouts with at least three windows), between the bouts that start in the same clock hour (the median over the hours with at least three bouts), and between the hourly medians.
    """)
    return


@app.cell(hide_code=True)
def _(bout_rows, mo, np, windows):
    _rows = []
    for _k, _name, _d in (("step regularity", "step regularity $A_{d1}$", 3), ("cadence", "cadence (steps/min)", 1)):
        _within = [np.std([_r[_k] for _r in windows if _r["bout"] == _b], ddof=1)
                   for _b in set(_r["bout"] for _r in windows)
                   if sum(_r["bout"] == _b for _r in windows) >= 3]
        _hours = {}
        for _r in bout_rows:
            _hours.setdefault(int(_r["hour"]), []).append(_r[_k])
        _between = [np.std(_v, ddof=1) for _v in _hours.values() if len(_v) >= 3]
        _hourly = np.std([np.median(_v) for _v in _hours.values()], ddof=1)
        _rows.append(f"| {_name} | {np.median(_within):.{_d}f} | {np.median(_between):.{_d}f} | {_hourly:.{_d}f} |")
    mo.md(
        "| measure | within a bout | between bouts in an hour | between hours |\n"
        "|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Both measures vary least within a bout and most between the bouts of one hour, which differ in length, noise, and variability; the hourly medians vary somewhat less. A summary of daily-life gait therefore depends on which bouts it includes as well as on how the person walks.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **The effects are built in.** Short and evening bouts were simulated to be less regular; the figure and tables show that the pipeline recovers such effects, not that they exist.
    - **One day.** The real recordings span three days, and day-to-day variation, which one simulated day cannot show, is a further timescale.
    - **Bout windows.** A 10 s window of a slow walker holds fewer strides than one of a fast walker, so the measures are not equally precise for everyone.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-fallers-and-non-fallers -->
    ## Fallers and Non-fallers

    Finally we recreate the laboratory comparison. We simulate 38 lab walks of 38 s each, 20 by non-fallers and 18 by fallers. A non-faller walks with cadence $105 + 6\xi$, step-time variability $c = 0.028\,e^{0.3\xi}$, $\phi = 0.35$, a difference $\delta = 0.011\,e^{0.4\xi}$ between the step durations of the two feet, noise $0.034\,e^{0.25\xi}$, and amplitude $1 + 0.12\xi$; a faller has cadence $101 + 6\xi$, $c = 0.036\,e^{0.3\xi}$, $\phi = 0.45$, $\delta = 0.017\,e^{0.4\xi}$, noise $0.042\,e^{0.25\xi}$, and amplitude $0.93(1 + 0.12\xi)$. Every $\xi$ is a fresh draw from $\mathcal N(0, 1)$, and the random generator is seeded with 21. These differences test the pipeline; they are not findings. We drop the first and last 2 s of each walk, where the walker speeds up and slows down, and compute the measures of the previous sections from all three axes.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def simulate_lab_walks(rng, n_non=20, n_fall=18, duration=38):
        "\"\"Return the trimmed V, AP, ML accelerations of each lab walk, its
        group, and its true step-time coefficient of variation (%).
        "\"\"
        walks = []
        for i in range(n_non + n_fall):
            faller = i >= n_non
            cadence = (101 if faller else 105) + 6 * rng.normal()
            cv = (0.036 if faller else 0.028) * np.exp(0.3 * rng.normal())
            phi = 0.45 if faller else 0.35
            asym = (0.017 if faller else 0.011) * np.exp(0.4 * rng.normal())
            noise = (0.042 if faller else 0.034) * np.exp(0.25 * rng.normal())
            amp = (0.93 if faller else 1.0) * (1 + 0.12 * rng.normal())
            hs = step_times(rng, 0.0, duration, cadence, cv, phi, asym)
            t = np.arange(2 * FS, (duration - 2) * FS) / FS
            axes = trunk_acceleration(rng, t, hs, amp=amp, noise=noise)
            d = np.diff(hs[(hs >= 2) & (hs < duration - 2)])
            walks.append({"group": "fallers" if faller else "non-fallers",
                          "axes": axes,
                          "true cv": 100 * d.std(ddof=1) / d.mean()})
        return walks


    lab_walks = simulate_lab_walks(np.random.default_rng(21))
    for walk in lab_walks:
        walk.update(gait_features(*walk["axes"]))
        lag = 60 * FS / walk["cadence"]
        walk["step-time CV"] = step_time_cv(step_events(walk["axes"][0], lag))
    ```
    """)
    return


@app.cell
def lab(FS, gait_features, np, step_events, step_time_cv, step_times, trunk_acceleration):
    # jb: include=false
    def simulate_lab_walks(rng, n_non=20, n_fall=18, duration=38):
        """Return the trimmed V, AP, ML accelerations of each lab walk, its
        group, and its true step-time coefficient of variation (%).
        """
        walks = []
        for i in range(n_non + n_fall):
            faller = i >= n_non
            cadence = (101 if faller else 105) + 6 * rng.normal()
            cv = (0.036 if faller else 0.028) * np.exp(0.3 * rng.normal())
            phi = 0.45 if faller else 0.35
            asym = (0.017 if faller else 0.011) * np.exp(0.4 * rng.normal())
            noise = (0.042 if faller else 0.034) * np.exp(0.25 * rng.normal())
            amp = (0.93 if faller else 1.0) * (1 + 0.12 * rng.normal())
            hs = step_times(rng, 0.0, duration, cadence, cv, phi, asym)
            t = np.arange(2 * FS, (duration - 2) * FS) / FS
            axes = trunk_acceleration(rng, t, hs, amp=amp, noise=noise)
            d = np.diff(hs[(hs >= 2) & (hs < duration - 2)])
            walks.append({"group": "fallers" if faller else "non-fallers",
                          "axes": axes,
                          "true cv": 100 * d.std(ddof=1) / d.mean()})
        return walks


    lab_walks = simulate_lab_walks(np.random.default_rng(21))
    for walk in lab_walks:
        walk.update(gait_features(*walk["axes"]))
        lag = 60 * FS / walk["cadence"]
        walk["step-time CV"] = step_time_cv(step_events(walk["axes"][0], lag))
    return (lab_walks,)


@app.cell(hide_code=True)
def _(lab_walks, mo, np):
    _true = np.array([_w["true cv"] for _w in lab_walks])
    _found = np.array([_w["step-time CV"] for _w in lab_walks])
    mo.md(
        f"Across the 38 walks, the step-time coefficient of variation from the detected steps has correlation coefficient "
        f"{np.corrcoef(_true, _found)[0, 1]:.2f} with the one computed from the simulator's true heel strikes, and the "
        f"median difference between them is {np.median(_found - _true):+.2f} percentage points."
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    To compare the groups we use the {term}`rank-sum test` of [Chapter 22](#ch22-sec-comparing-two-groups). With 20 and 18 walks there are $\binom{38}{18} \approx 3.4 \times 10^{10}$ labelings, far too many to list as Chapter 22 did. The p-value needs only how many labelings give each rank sum, and these numbers can be counted one value at a time.

    /// admonition | 📐 **Lemma (Counting Labelings by Rank Sum)**
        attrs: {class: lemma, id: ch24-lem-counting-labelings-by-rank-sum}
    Let $v_1, \ldots, v_n$ be numbers, and for $0 \le j \le n$ let $c_j(k, t)$ be the number of $k$-element subsets $S \subseteq \{1, \ldots, j\}$ with $\sum_{i\in S} v_i = t$. Then $c_0(0, 0) = 1$, $c_0(k, t) = 0$ for every other pair $(k, t)$, and for $j \ge 1$
    $$c_j(k, t) = c_{j-1}(k, t) + c_{j-1}(k - 1, t - v_j),$$
    where the second term is $0$ if $k = 0$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    The only subset of the {term}`empty set` is the empty set itself, with $0$ elements and sum $0$. For $j \ge 1$, a $k$-element subset $S \subseteq \{1, \ldots, j\}$ with sum $t$ either does not contain $j$, and is then a $k$-element subset of $\{1, \ldots, j - 1\}$ with sum $t$, or contains $j$, and then $S \setminus \{j\}$ is a $(k-1)$-element subset of $\{1, \ldots, j - 1\}$ with sum $t - v_j$. Removing $j$ is a {term}`bijection <bijective>` from the second kind onto those subsets, and the two kinds are {term}`disjoint`, so the counts add. $\blacksquare$
    ///

    With $v_i$ the ranks of the $n$ values, $c_n(n_b, t)$ is the number of labelings whose rank sum is $t$, and the p-value is the sum of $c_n(n_b, t)/\binom{n}{n_b}$ over the $t$ with $|t - c| \ge |R - c|$. Tied values get half-integer mean ranks, so the code counts with twice the ranks, which are integers. The table can be built in about $n \cdot n_b \cdot n(n+1)$ additions, a few hundred thousand here.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def rank_sum_p(a, b):
        "\"\"Return the exact p-value of the rank-sum test for groups a and b.

        Counts the labelings with each rank sum instead of listing them.
        "\"\"
        values = np.concatenate([a, b])
        n, n_b = len(values), len(b)
        below = (values[None, :] < values[:, None]).sum(axis=1)
        tied = (values[None, :] == values[:, None]).sum(axis=1)
        ranks2 = 2 + 2 * below + (tied - 1)       # twice the mean ranks
        # count[k, t]: k-element subsets of the values so far, rank sum t / 2
        count = np.zeros((n_b + 1, ranks2.sum() + 1))
        count[0, 0] = 1
        for v in ranks2:
            count[1:, v:] = count[1:, v:] + count[:-1, :-v]
        c2 = n_b * (n + 1)                        # twice the mean of R
        R2 = ranks2[n - n_b:].sum()               # twice the rank sum of b
        far = np.abs(np.arange(count.shape[1]) - c2) >= abs(R2 - c2)
        return count[n_b, far].sum() / count[n_b].sum()
    ```
    """)
    return


@app.cell
def rank_test(np):
    # jb: include=false
    def rank_sum_p(a, b):
        """Return the exact p-value of the rank-sum test for groups a and b.

        Counts the labelings with each rank sum instead of listing them.
        """
        values = np.concatenate([a, b])
        n, n_b = len(values), len(b)
        below = (values[None, :] < values[:, None]).sum(axis=1)
        tied = (values[None, :] == values[:, None]).sum(axis=1)
        ranks2 = 2 + 2 * below + (tied - 1)       # twice the mean ranks
        # count[k, t]: k-element subsets of the values so far, rank sum t / 2
        count = np.zeros((n_b + 1, ranks2.sum() + 1))
        count[0, 0] = 1
        for v in ranks2:
            count[1:, v:] = count[1:, v:] + count[:-1, :-v]
        c2 = n_b * (n + 1)                        # twice the mean of R
        R2 = ranks2[n - n_b:].sum()               # twice the rank sum of b
        far = np.abs(np.arange(count.shape[1]) - c2) >= abs(R2 - c2)
        return count[n_b, far].sum() / count[n_b].sum()

    return (rank_sum_p,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Editable code:** the output below is produced by the code in the editor that follows it. Edit the code and re-run the cell to see how the output changes.
    """)
    return


@app.cell
def _(combinations, mo, np, rank_sum_p):
    # jb: editor=true server-output=false
    # Compare the counting with listing every labeling, as in Chapter 22,
    # on two small groups; rounding to one decimal creates ties.
    check_rng = np.random.default_rng(3)
    group_a = check_rng.normal(0.0, 1.0, size=8).round(1)
    group_b = check_rng.normal(0.8, 1.0, size=6).round(1)
    both = np.concatenate([group_a, group_b])
    n_all, n_b = both.size, group_b.size
    below = (both[None, :] < both[:, None]).sum(axis=1)
    tied = (both[None, :] == both[:, None]).sum(axis=1)
    ranks = 1 + below + (tied - 1) / 2
    center = n_b * (n_all + 1) / 2
    R_all = np.array([ranks[list(s)].sum()
                      for s in combinations(range(n_all), n_b)])
    R_b = ranks[n_all - n_b:].sum()
    listed = np.mean(np.abs(R_all - center) >= abs(R_b - center))
    mo.md(f"listing {R_all.size} labelings: p = {listed:.6f}; "
          f"counting: p = {rank_sum_p(group_a, group_b):.6f}")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The table gives each group's median of every measure and the exact rank-sum p-value.
    """)
    return


@app.cell(hide_code=True)
def _(fmt_p, lab_walks, mo, np, rank_sum_p):
    _names = [("step regularity", "step regularity $A_{d1}$", 3), ("stride regularity", "stride regularity $A_{d2}$", 3),
              ("step symmetry", "step symmetry", 3), ("cadence", "cadence (steps/min)", 1),
              ("harmonic ratio V", "harmonic ratio, V", 2), ("harmonic ratio AP", "harmonic ratio, AP", 2),
              ("harmonic ratio ML", "harmonic ratio, ML", 2), ("step-time CV", "step-time CV (%)", 2)]
    _rows = []
    for _k, _name, _d in _names:
        _a = np.array([_w[_k] for _w in lab_walks if _w["group"] == "non-fallers"])
        _b = np.array([_w[_k] for _w in lab_walks if _w["group"] == "fallers"])
        _rows.append(f"| {_name} | {np.median(_a):.{_d}f} | {np.median(_b):.{_d}f} | {fmt_p(rank_sum_p(_a, _b))} |")
    mo.md("| measure | non-fallers | fallers | rank-sum p-value |\n|:---|:---:|:---:|:---:|\n" + "\n".join(_rows))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The figure shows the individual walks for three of the measures, with each group's median as a horizontal line.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch24_fallers.svg" class="graphic" alt="Three panels comparing 20 simulated non-fallers and 18 simulated fallers, one dot per walk with a horizontal line at each group's median. Left: step regularity, lower for the fallers. Middle: anteroposterior harmonic ratio, lower for the fallers. Right: step-time coefficient of variation in percent, higher for the fallers. The groups overlap in every panel." />
    """)
    return


@app.cell
def make_faller_fig(GROUP_COLOR, IMAGES_DIR, finish, lab_walks, np, plt):
    # jb: include=false
    _fig, _axes = plt.subplots(1, 3, figsize=(10, 3.6))
    _rng = np.random.default_rng(0)
    for _ax, (_k, _label) in zip(_axes, (("step regularity", "step regularity $A_{d1}$"),
                                         ("harmonic ratio AP", "harmonic ratio, AP"),
                                         ("step-time CV", "step-time CV (%)"))):
        for _x, _g in enumerate(("non-fallers", "fallers")):
            _vals = np.array([_w[_k] for _w in lab_walks if _w["group"] == _g])
            _ax.plot(_x + _rng.uniform(-0.12, 0.12, _vals.size), _vals, "o", color=GROUP_COLOR[_g], ms=4, alpha=0.7)
            _ax.plot([_x - 0.25, _x + 0.25], [np.median(_vals)] * 2, color=GROUP_COLOR[_g], lw=2.4)
        _ax.set_xticks([0, 1], ["non-fallers", "fallers"])
        _ax.set_xlim(-0.6, 1.6)
        _ax.set_title(_label, style="italic", fontsize=10)
        finish(_ax)
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch24_fallers.svg")
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The pipeline recovers most of the differences the simulation built in: the fallers' walks are less regular, less symmetric by the harmonic ratios, and more variable in step time, with overlapping groups. The step symmetry hardly differs, because in both groups the stride regularity falls about as much as the step regularity. The cadence does not differ either: the simulation's mean difference of 4 steps per minute is small beside the spread of 6 steps per minute between walkers, and in these 38 draws the simulated cadences themselves have group medians only about one step per minute apart. A measure that the model makes different can still fail to separate a small sample.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Many tests.** The table reports eight p-values on the same 38 walks; with many tests, some small p-values can arise by chance.
    - **Correlated measures.** The regularities, the harmonic ratios, and the step-time variability all respond to the same changes in the signal, so they are not eight independent pieces of evidence.
    - **Groups defined by recall.** Fallers are defined by remembered falls in the past year, which is a noisy label; a measure can predict future falls better or worse than it separates these groups.
    - **Thirty-eight seconds.** A short lab walk holds about 30 strides, so each measure is itself noisy, as the scatter of the true and detected step-time variability shows.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-further-reading -->
    ## Further Reading

    - @weiss2013, *Does the Evaluation of Gait Quality During Daily Life Provide Insight Into Fall Risk?*: the study behind the database, with frequency-domain measures of three days of walking.
    - @moe2004, *Estimation of Gait Cycle Characteristics by Trunk Accelerometry*: the step and stride regularity and the step symmetry.
    - @menz2003, *Acceleration Patterns of the Head and Pelvis When Walking on Level and Irregular Surfaces*: the harmonic ratios.
    - @meyer2022a, *Open-Source Dataset Reveals Relationship between Walking Bout Duration and Fall Risk Classification Performance in Persons with Multiple Sclerosis*, and @meyer2021, *Wearables and Deep Learning Classify Fall Risk From Gait in Multiple Sclerosis*: how bout duration and learned features affect fall-risk classification.
    - @meyer2022b, *How Much Data Is Enough?*: how many days of wearable data a stable estimate of gait and sway needs.
    - @gurchiek2019, *Open-Source Remote Gait Analysis*: a pipeline for gait in daily life after knee surgery.
    - @varner2025: the variability of activity measured by a wearable device across timescales, and how it differs between the sexes.
    - @anderson2026: machine-learning classifiers of everyday activities from inertial data, compared on a community-based sample.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch24-sec-summary -->
    ## Summary

    - The **sample autocorrelation** $r(k)$ of a record averages the products of deviations $k$ samples apart; a record with period $L$ that divides its length has $r(L) = 1$. Its circular version is the inverse DFT of the record's energy at each frequency, divided by the total energy.
    - For a record that repeats every stride of $L_2 = 2L_1$ samples, $r(L_1) = (E_{\text{even}} - E_{\text{odd}})/(E_{\text{even}} + E_{\text{odd}})$, where $E_{\text{even}}$ and $E_{\text{odd}}$ are the energies of the even and odd stride harmonics. Identical steps cancel the odd harmonics and give $r(L_1) = 1$; a signal that flips sign every step has only odd harmonics.
    - The **step regularity** $A_{d1}$, the stride regularity $A_{d2}$, and the step symmetry $A_{d1}/A_{d2}$ read the autocorrelation peaks, and the **harmonic ratio** compares the amplitudes of the even and odd stride harmonics; both measure step symmetry, and both fall with variable or noisy walking. The cadence is $120 f_s/L_2$ steps per minute.
    - Steps are found as peaks of the low-passed vertical acceleration, refined by the vertex of a parabola; the **coefficient of variation** of their durations measures step-time variability.
    - **Walking bouts** are found as stretches whose 4 s windows show both a step and a stride peak; on the simulated day the detector finds nearly all walking seconds with few false ones. Short bouts are less regular, so daily-life summaries depend on bout length.
    - The exact rank-sum p-value can be computed for large groups by **counting** labelings by rank sum instead of listing them. On simulated lab walks, the measures recover the built-in differences between fallers and non-fallers.
    """)
    return


if __name__ == "__main__":
    app.run()
