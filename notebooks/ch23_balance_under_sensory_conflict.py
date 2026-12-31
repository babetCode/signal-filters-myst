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
    app_title="23. Balance Under Sensory Conflict",
    css_file="notebook-styles.css",
)


@app.cell
def frontmatter(mo):
    mo.md(r"""
    <!-- jb-frontmatter
    subtitle: "Sway Measures and Sensory Re-weighting"
    description: "Center-of-pressure sway measures and a sensor-fusion model of balance, tested on a simulated study of standing with eyes closed and on foam."
    label: ch23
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
    from functools import lru_cache
    from math import comb

    return Path, comb, combinations, dedent, lru_cache, mo, np, plt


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
def plot_helpers(np):
    # jb: include=false
    COND_COLOR = {"EO firm": "C0", "EC firm": "C1", "EO foam": "C2", "EC foam": "C3"}

    def finish(ax):
        ax.grid(visible=True, alpha=0.9, linewidth=0.4)

    def fmt_p(p):
        return f"{p:.2g}"

    def ellipse_boundary(x, y, p=0.95, n_points=200):
        """Return the boundary (2 x n_points) of the p confidence ellipse of N(mean, S) of a record."""
        _mu = np.array([x.mean(), y.mean()])
        _lam, _Q = np.linalg.eigh(np.cov(np.vstack([x, y])))
        _theta = np.linspace(0, 2 * np.pi, n_points)
        _u = np.sqrt(-2 * np.log(1 - p)) * np.sqrt(_lam)[:, None] * np.vstack([np.cos(_theta), np.sin(_theta)])
        return _mu[:, None] + _Q @ _u

    return COND_COLOR, ellipse_boundary, finish, fmt_p


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// important | 🔗 **Prerequisites**
    - [Chapter 6](#ch6-thm-variance-of-a-linear-combination): the {term}`variance` of a linear combination, {term}`covariance`, and the [Cauchy–Schwarz inequality](#ch6-thm-cauchyschwarz-inequality).
    - [Chapter 7](#ch7-thm-optimal-gain): the Optimal Gain theorem, by which combining two estimates adds their inverse {term}`error variances <error variance>`.
    - [Chapter 9](#ch9-lem-a-random-walk-spreads-out): {term}`white noise` and the {term}`random walk`.
    - [Chapter 10](#ch10-sec-validating-a-model-are-the-innovations-white): {term}`autocorrelation`.
    - [Chapter 11](#ch11-thm-least-squares-line): the {term}`least squares` line.
    - [Chapter 12](#ch12-thm-shape-and-optimality-of-the-confidence-ellipse): the {term}`covariance matrix` and the {term}`confidence ellipse`.
    - [Chapter 14](#ch14-sec-sensor-fusion-on-the-cart): {term}`sensor fusion`.
    - [Chapter 22](#ch22-sec-comparing-two-groups): the {term}`rank-sum test` and the [sign test](#ch22-sec-circadian-and-ultradian-bands).
    - [Appendix C](#appc-thm-change-of-variables): the change of variables theorem, [polar coordinates](#appc-cor-polar-coordinates), and [Taylor's theorem](#appc-thm-taylors-theorem-with-lagrange-remainder).
    - [Appendix D](#appd-thm-properties-of-the-determinant): {term}`determinants <determinant>` and [orthogonal matrices](#appd-thm-properties-of-orthogonal-matrices).
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A person standing still is not still. The body is an inverted pendulum balanced on the ankles, and it starts to fall as soon as the nervous system stops correcting it. Every correction rests on an {term}`estimate` of how the body is leaning, combined from vision, from *proprioception* (the sense of the body's own posture, from receptors in the muscles, tendons, and joints), and from the vestibular organs of the inner ear. Balance is therefore a {term}`sensor fusion` problem, solved by the nervous system instead of by a {term}`Kalman filter`. This special-topics chapter shows that the [Optimal Gain theorem](#ch7-thm-optimal-gain) of Chapter 7 makes a testable prediction about it: closing the eyes should cost more when the other senses are degraded, as they are when a person stands on foam. We build the measures that balance laboratories compute from force-platform recordings, prove what each one means, and use them to recreate the analysis of a public balance data set [@santos2016] on a simulated cohort whose senses we control. No other page depends on this one.

    /// attention | 🗝️ **Key Idea**
    If the nervous system combines vision with its other senses using the {term}`optimal gain`, closing the eyes multiplies the {term}`error variance` of its estimate of the body's lean by $1 + \eta$, where $\eta$ is the ratio of the other senses' error variance to that of vision. Standing on foam degrades proprioception and raises $\eta$, so closing the eyes costs more on foam. Measures of sway computed from the center of pressure test this prediction.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-the-balance-study -->
    ## The Balance Study

    The Human Balance Evaluation Database [@santos2016], distributed through PhysioNet [@goldberger2000], holds 1,930 recordings of quiet standing from 163 people aged 18 to 85 years: 87 younger than 60 and 76 aged 60 or older. Each person stood barefoot on a force platform for 60 s at a time, arms at the sides, feet at an angle of 20 degrees with the heels 10 cm apart, looking at a target 3 m ahead. There were four *conditions*: eyes open (EO) or eyes closed (EC), on the rigid platform (*firm*) or on a 6 cm foam block (*foam*), each repeated three times, in an order randomized for each person. Foam degrades proprioception: on a compliant surface the angles of the ankles and the pressure under the feet are poorer guides to the body's lean.

    The platform measures the forces and moments that the feet exert on it, 100 times per second, and from them computes where the person's weight acts.

    /// note | 📖 **Definition**
    <u>**Center of pressure**</u>

    The center of pressure (COP) of a person standing on a flat surface is the point of the surface about which the vertical forces between the feet and the surface have zero total moment: the point at which their resultant acts.
    ///

    We describe the COP by two coordinates in centimeters: $x_k$ along the *anteroposterior* (AP) axis, positive forward, and $y_k$ along the *mediolateral* (ML) axis, at the samples $k = 0, 1, \ldots, n-1$ taken every $\Delta t = 0.01$ s. As in [Chapter 22](#ch22-sec-sinusoids-and-the-discrete-fourier-transform), we number samples from $0$. A plot of the path of $\mathbf r_k := [x_k, y_k]^\top$ in the plane is called a *statokinesigram*. The database smoothed every recording with a 10 Hz low-pass filter that does not delay the signal.

    The COP is not the body's center of mass, but it follows it. Gravity turns the body about the ankles in proportion to the horizontal distance between the center of mass and the ankles, and the support turns it back in proportion to the distance between the COP and the ankles. To stop a forward fall, the feet must therefore push the COP ahead of the center of mass, so the COP's excursions are somewhat larger and faster than the body's. Balance studies use the COP as the measurable signal of sway.

    The real recordings can be downloaded from [PhysioNet](https://physionet.org/content/hbedb/1.0.0/). This chapter does not ship them. It analyzes a simulated cohort with the same design ([A Simulated Cohort](#ch23-sec-a-simulated-cohort)), whose sway follows a model we state precisely, so that every measure can be checked against what the simulation built in. The measures apply unchanged to the real trials.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-balance-as-sensor-fusion -->
    ## Balance as Sensor Fusion

    We model what the nervous system knows about the body's lean at one moment. Let $\theta$ be the true lean, and suppose the nervous system has two estimates of it: one from vision, $\hat\theta_v = \theta + e_v$, and one from all the other senses together, $\hat\theta_p = \theta + e_p$. We assume:

    - **(F1)** The errors $e_v$ and $e_p$ have mean $0$ and positive {term}`variances <variance>` $\sigma_v^2$ and $\sigma_p^2$, and they are {term}`uncorrelated`.
    - **(F2)** The nervous system combines the estimates it has with the {term}`optimal gain`.
    - **(F3)** In each condition, the COP record of a trial is $\sigma_f$ times a random record whose {term}`distribution` depends on the person but not on the condition, where $\sigma_f^2$ is the {term}`error variance` of the combined estimate in that condition.

    Assumption (F3) says that sway is driven by the errors of the estimate: a person who misjudges their lean by more makes larger corrections at the wrong times. It ignores every other source of sway, such as noise in the muscles; the end of this section lists what it leaves out.

    The other senses are themselves several estimates: proprioception from each leg and the vestibular organs. If their errors are uncorrelated, combining them one at a time with the optimal gain adds their inverse variances, by part 4 of the [Optimal Gain theorem](#ch7-thm-optimal-gain): $1/\sigma_p^2 = \sum_j 1/\sigma_j^2$ over the individual senses $j$. Each intermediate estimate's error is a linear combination of the errors already used, so it stays uncorrelated with the next sense's error, as the theorem requires. So we may treat the other senses as the single estimate $\hat\theta_p$.

    With the eyes open, part 4 of the Optimal Gain theorem, with $\hat\theta_p$ as the prediction and $\hat\theta_v$ as the measurement, gives
    $$\frac{1}{\sigma_f^2} = \frac{1}{\sigma_p^2} + \frac{1}{\sigma_v^2}.$$
    With the eyes closed only $\hat\theta_p$ remains, and $\sigma_f^2 = \sigma_p^2$. Foam multiplies the error variance of the other senses by a factor $\kappa > 1$. We write
    $$\eta := \frac{\sigma_p^2}{\sigma_v^2}$$
    for the ratio of the other senses' error variance to that of vision on the firm surface: the larger $\eta$, the more the person relies on vision.

    Clinicians compare standing with the eyes open and closed in *Romberg's test*, named after the neurologist Moritz Romberg ([Wikipedia: Romberg's test](https://en.wikipedia.org/wiki/Romberg%27s_test)). The ratio of the two is the standard summary.

    /// note | 📖 **Definition**
    <u>**Romberg quotient**</u>

    Let $m$ be a measure of sway that is positive for every trial, such as the {term}`sway area` defined in [The Sway Area](#ch23-sec-the-sway-area). A person's Romberg quotient of $m$ on a surface (firm or foam) is the mean of $m$ over their eyes-closed trials on that surface divided by the mean of $m$ over their eyes-open trials on that surface. Their *foam ratio* of $m$ with the eyes open (or closed) is the mean of $m$ over their foam trials with the eyes open (or closed) divided by its mean over their firm trials with the eyes open (or closed).
    ///

    A measure $m$ *scales like a variance* if $m(\sqrt c\,\mathbf r) = c\,m(\mathbf r)$ for every record $\mathbf r = (\mathbf r_k)$ and every $c > 0$, where $\sqrt c\,\mathbf r$ is the record $(\sqrt c\,\mathbf r_k)$. The variance of the COP along either axis is an example.

    /// admonition | 📐 **Theorem (Romberg Quotient of Optimal Fusion)**
        attrs: {class: theorem, id: ch23-thm-romberg-quotient-of-optimal-fusion}
    Assume (F1)–(F3), and let $m$ be a measure that scales like a variance and whose expected value is finite and positive in every condition. On a surface where the other senses have error variance $\sigma_p^2$, the expected value of $m$ with the eyes closed divided by its expected value with the eyes open is
    $$1 + \frac{\sigma_p^2}{\sigma_v^2}.$$
    So the ratio is $1 + \eta$ on the firm surface and $1 + \kappa\eta$ on foam, and the ratio on foam exceeds the ratio on the firm surface by the factor
    $$\frac{1 + \kappa\eta}{1 + \eta} > 1.$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By (F3), a trial in condition $C$ is $\sigma_{f,C}\,\mathbf u$ for a random record $\mathbf u$ whose distribution does not depend on $C$, so $m = \sigma_{f,C}^2\,m(\mathbf u)$ because $m$ scales like a variance, and $\mathbb E m = \sigma_{f,C}^2\,\mathbb E\,m(\mathbf u)$, where $\mathbb E\,m(\mathbf u)$ is the same in every condition. So the ratio of expected values is $\sigma_{f,\text{EC}}^2/\sigma_{f,\text{EO}}^2$. With the eyes open, $\sigma_{f,\text{EO}}^2 = \big(1/\sigma_p^2 + 1/\sigma_v^2\big)^{-1} = \sigma_p^2\sigma_v^2/(\sigma_p^2 + \sigma_v^2)$, and with the eyes closed, $\sigma_{f,\text{EC}}^2 = \sigma_p^2$. Dividing, the ratio is $(\sigma_p^2 + \sigma_v^2)/\sigma_v^2 = 1 + \sigma_p^2/\sigma_v^2$. On the firm surface this is $1 + \eta$; on foam the other senses' error variance is $\kappa\sigma_p^2$, so it is $1 + \kappa\eta$. Finally, $(1 + \kappa\eta) - (1 + \eta) = (\kappa - 1)\eta > 0$, because $\kappa > 1$ and $\eta > 0$. $\blacksquare$
    ///

    A Romberg quotient computed from a few trials estimates the ratio of expected values in the theorem, and the [Scaling Law](#ch23-thm-scaling-law-for-sway-measures) below shows that the sway area scales like a variance. The model therefore predicts Romberg quotients above $1$ on both surfaces, larger on foam, and larger for people who rely more on vision. An effect of closing the eyes that depends on the surface is called an *interaction* of vision and surface. This interaction is the signature of *sensory re-weighting*, the nervous system's shift of weight toward whichever sense is still reliable [@peterka2002].

    The interaction can also be read from the foam ratios. For every four positive numbers,
    $$\frac{m_{\text{EC,foam}}/m_{\text{EO,foam}}}{m_{\text{EC,firm}}/m_{\text{EO,firm}}} = \frac{m_{\text{EC,foam}}/m_{\text{EC,firm}}}{m_{\text{EO,foam}}/m_{\text{EO,firm}}},$$
    because both sides equal $m_{\text{EC,foam}}\,m_{\text{EO,firm}}/(m_{\text{EO,foam}}\,m_{\text{EC,firm}})$. So the foam ratio with the eyes closed exceeds the foam ratio with the eyes open by exactly the factor by which the Romberg quotient on foam exceeds the one on the firm surface.

    For the simulation and the interactive below, the code computes $\sigma_f^2$ in the four conditions relative to its value with the eyes open on the firm surface, from the formulas in the proof.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    CONDITIONS = ["EO firm", "EC firm", "EO foam", "EC foam"]


    def fusion_factors(eta, kappa):
        "\"\"Return sigma_f^2 / sigma_f^2(EO firm) in the four CONDITIONS.

        Here eta = sigma_p^2 / sigma_v^2 on the firm surface, and kappa is
        the factor by which foam multiplies sigma_p^2.
        "\"\"
        eta = np.asarray(eta, dtype=float)
        kappa = np.asarray(kappa, dtype=float)
        eo_firm = np.ones_like(eta)
        ec_firm = 1 + eta
        eo_foam = kappa * (1 + eta) / (1 + kappa * eta)
        ec_foam = kappa * (1 + eta)
        return np.stack([eo_firm, ec_firm, eo_foam, ec_foam])
    ```
    """)
    return


@app.cell
def fusion(np):
    # jb: include=false
    CONDITIONS = ["EO firm", "EC firm", "EO foam", "EC foam"]


    def fusion_factors(eta, kappa):
        """Return sigma_f^2 / sigma_f^2(EO firm) in the four CONDITIONS.

        Here eta = sigma_p^2 / sigma_v^2 on the firm surface, and kappa is
        the factor by which foam multiplies sigma_p^2.
        """
        eta = np.asarray(eta, dtype=float)
        kappa = np.asarray(kappa, dtype=float)
        eo_firm = np.ones_like(eta)
        ec_firm = 1 + eta
        eo_foam = kappa * (1 + eta) / (1 + kappa * eta)
        ec_foam = kappa * (1 + eta)
        return np.stack([eo_firm, ec_firm, eo_foam, ec_foam])

    return CONDITIONS, fusion_factors


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Editable code:** the output below is produced by the code in the editor that follows it. Edit the code and re-run the cell to see how the output changes.
    """)
    return


@app.cell
def _(mo, np):
    # jb: editor=true server-output=false
    # Check the Romberg Quotient theorem by simulating the two errors and
    # combining them with the optimal gain of Chapter 7.
    fusion_rng = np.random.default_rng(7)
    var_v, var_p = 1.0, 0.6                 # sigma_v^2 and sigma_p^2
    e_v = fusion_rng.normal(0, np.sqrt(var_v), 200_000)
    e_p = fusion_rng.normal(0, np.sqrt(var_p), 200_000)
    gain = var_p / (var_p + var_v)          # vision is the measurement
    e_open = e_p + gain * (e_v - e_p)       # error with the eyes open
    e_closed = e_p                          # only the other senses remain
    mo.md(f"variance ratio, closed / open: {e_closed.var() / e_open.var():.3f}; "
          f"1 + eta = {1 + var_p / var_v:.3f}")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-interactive-the-fusion-model -->
    ### Interactive: The Fusion Model

    The chart shows the error variance $\sigma_f^2$ of the combined estimate in the four conditions, relative to its value with the eyes open on the firm surface, as computed above. The slider $\eta$ sets the reliance on vision, the ratio $\sigma_p^2/\sigma_v^2$ on the firm surface, and the slider $\kappa$ sets the factor by which foam multiplies the other senses' error variance. By (F3), each bar is also the factor by which the expected value of every measure that scales like a variance, such as the sway area, exceeds its value in the first condition. The line below the chart gives the Romberg quotients $1 + \eta$ and $1 + \kappa\eta$, the two foam ratios, and the interaction factor $(1 + \kappa\eta)/(1 + \eta)$. Set $\kappa = 1$ and see the interaction vanish; then raise $\eta$ and see the interaction factor approach $\kappa$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    fusion_eta = mo.ui.slider(steps=[0.1, 0.2, 0.3, 0.5, 0.7, 1, 1.5, 2, 3, 5], value=0.5,
                              label=r"$\eta$", show_value=True)
    fusion_kappa = mo.ui.slider(steps=[1, 1.5, 2, 2.5, 3, 4, 5], value=2.5,
                                label=r"$\kappa$", show_value=True)
    return fusion_eta, fusion_kappa


@app.cell(hide_code=True)
def _(
    COND_COLOR,
    CONDITIONS,
    finish,
    fusion_eta,
    fusion_factors,
    fusion_kappa,
    graphic,
    mo,
    np,
    plt,
):
    _eta, _kappa = float(fusion_eta.value), float(fusion_kappa.value)
    _f = fusion_factors(_eta, _kappa)
    _fig, _ax = plt.subplots(figsize=(7.5, 3.4))
    _bars = _ax.bar(CONDITIONS, _f, color=[COND_COLOR[_c] for _c in CONDITIONS], width=0.6)
    for _b, _v in zip(_bars, _f):
        _ax.text(_b.get_x() + _b.get_width() / 2, _v, f"{_v:.2f}", ha="center", va="bottom", fontsize=9)
    _ax.set_ylim(0, max(4.0, 1.18 * _f.max()))
    _ax.set_axisbelow(True)
    _ax.set_ylabel(r"$\sigma_f^2\,/\,\sigma_f^2(\mathrm{EO\ firm})$")
    _ax.set_title(rf"$\eta = {_eta:g}$, $\kappa = {_kappa:g}$", style="italic")
    finish(_ax)
    _fig.tight_layout()
    _txt = mo.md(
        rf"Romberg quotients: firm $1 + \eta = {_f[1]:.2f}$, foam $1 + \kappa\eta = {_f[3] / _f[2]:.2f}$. "
        rf"Foam ratios: eyes open ${_f[2]:.2f}$, eyes closed ${_f[3] / _f[1]:.2f}$. "
        rf"Interaction factor $(1 + \kappa\eta)/(1 + \eta) = {_f[3] / _f[2] / _f[1]:.2f}$."
    )
    _out = mo.vstack([mo.hstack([fusion_eta, fusion_kappa], justify="start", wrap=True), graphic(_fig), _txt])
    plt.close(_fig)
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A person who barely uses vision ($\eta$ near $0$) sways about as much with the eyes closed as with them open, on either surface. A person who relies on vision is hit hardest when foam also takes the other senses away.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **(F1) Correlated errors.** If the senses share an error, for example because a head movement disturbs vision and the vestibular organs alike, the combined variance is no longer given by adding inverse variances; the [Optimal Gain with Correlated Errors theorem](#ch7-thm-optimal-gain-with-correlated-errors) gives the correct gain and variance.
    - **(F2) Optimal weighting.** People combine visual and haptic cues close to optimally in some perceptual tasks [@ernst2002], but whether posture re-weights optimally, and how fast, is an empirical question. A person who re-weights only partly has Romberg quotients different from $1 + \eta$ and $1 + \kappa\eta$.
    - **(F3) Other sources of sway.** Noise in the muscles, and the gains of the feedback that turns the estimate into corrections, also shape sway; in models of sensory re-weighting those gains themselves change with the weights [@peterka2002]. Then measures that scale like a variance need not change in proportion to $\sigma_f^2$, and sway changes its time course between conditions as well as its size.
    - **Foam is not only a sensory manipulation.** A compliant surface also changes the mechanics of the support, so a foam ratio mixes sensory and mechanical effects.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-a-simulated-cohort -->
    ## A Simulated Cohort

    We simulate 20 people with the database's design: 10 younger than 60 and 10 aged 60 or older, each standing for 60 s three times in each of the four conditions, sampled at 100 Hz. That is 240 trials of $n = 6000$ samples. The simulation follows (F1)–(F3) exactly.

    **People.** Person $i$ has a reliance on vision $\eta_i = 0.6\,e^{0.5 g}$, a foam factor $\kappa_i = 2.5\,e^{0.15 g}$, and a sway scale $s_i = e^{0.3 g}$, multiplied by $1.8$ for the older people, where each $g$ is a fresh draw from $\mathcal N(0, 1)$. These numbers are arbitrary choices that give sway of a realistic size.

    **Trials.** In condition $C$, the variance of each trial is $s_i$ times the factor $\sigma_{f,C}^2/\sigma_{f,\text{EO,firm}}^2$ computed above, times a *day factor* $e^{0.15 g}$ that imitates the variation of one person's sway from trial to trial, which the model leaves out.

    **Sway.** The two axes of every trial are independent random records with the same time course. Each is the sum of a slow *drift*, with 70% of the variance, and a faster *oscillation*, with 30%, smoothed by a centered moving average over 9 samples that imitates the platform's 10 Hz filter. [Diffusion: Drift and Correction](#ch23-sec-diffusion-drift-and-correction) explains why sway needs both parts. The drift is the following process with a time constant of $\tau = 3$ s.

    /// note | 📖 **Definition**
    <u>**First-order autoregressive process**</u>

    A {term}`stochastic process` $(x_k)_{k \in \mathbb N}$ is a first-order autoregressive process if $x_k = a\,x_{k-1} + w_k$ for every $k \ge 1$, where $|a| < 1$ and $(w_k)_{k \ge 1}$ is {term}`white noise` with every $w_k$ {term}`uncorrelated` with $x_0$.
    ///

    It is a {term}`random walk` whose every step first shrinks the previous value by the factor $a$, which pulls it back toward $0$. With $a = e^{-\Delta t/\tau}$, the pull removes the fraction $1 - e^{-1}$ of a displacement in $\tau$ seconds if no new noise arrives, so $\tau$ is the drift's *time constant*. The oscillation imitates a damped spring with natural frequency $0.5$ Hz and damping ratio $\zeta = 0.35$. It obeys $y_k = c_1 y_{k-1} + c_2 y_{k-2} + e_k$ with white noise $(e_k)$, $c_1 = 2r\cos\vartheta$, and $c_2 = -r^2$, where $r = e^{-\zeta\omega_0\Delta t}$, $\omega_0 = 2\pi \cdot 0.5$ rad/s, and $\vartheta = \omega_0\sqrt{1 - \zeta^2}\,\Delta t$. Without the noise, the recursion is satisfied by every sampled damped cosine $y_k = r^k\cos(k\vartheta + \varphi)$, as the identity $2\cos\vartheta\cos\big((k-1)\vartheta + \varphi\big) = \cos(k\vartheta + \varphi) + \cos\big((k-2)\vartheta + \varphi\big)$ shows; these are the free motions of the spring at the sample times.

    Both parts start at $0$ and run for 20 s before the recorded minute, so that the start is forgotten. Each part is divided by its sample standard deviation over all trials, and the axes are multiplied by $0.33$ cm (AP) and $0.23$ cm (ML) times the square root of the trial's variance. The random generator is seeded with 23.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    FS = 100                       # samples per second
    N_SAMPLES = 60 * FS            # one 60 s trial


    def moving_average(x, width):
        "\"\"Return the centered moving average of each row of x.

        The window has width samples, fewer near the ends of the record.
        "\"\"
        n = x.shape[-1]
        zero = np.zeros(x.shape[:-1] + (1,))
        cum = np.concatenate([zero, np.cumsum(x, axis=-1)], axis=-1)
        k = np.arange(n)
        lo = np.maximum(k - width // 2, 0)
        hi = np.minimum(k + width // 2 + 1, n)
        return (cum[..., hi] - cum[..., lo]) / (hi - lo)


    def sway_shapes(rng, n_trials, tau=3.0, osc_share=0.3, width=9):
        "\"\"Return n_trials records of reference sway on one axis.

        Each is a drift (an AR(1) process with time constant tau, in s)
        plus an oscillation (natural frequency 0.5 Hz, damping ratio 0.35)
        with the share osc_share of the variance, smoothed over width
        samples.
        "\"\"
        dt, f0, zeta, burn = 1 / FS, 0.5, 0.35, 20 * FS
        a = np.exp(-dt / tau)
        r = np.exp(-zeta * 2 * np.pi * f0 * dt)
        theta = 2 * np.pi * f0 * np.sqrt(1 - zeta**2) * dt
        c1, c2 = 2 * r * np.cos(theta), -r**2
        w = rng.normal(size=(burn + N_SAMPLES, n_trials))
        e = rng.normal(size=(burn + N_SAMPLES, n_trials))
        s = np.zeros_like(w)                  # the drift
        y = np.zeros_like(e)                  # the oscillation
        for k in range(2, burn + N_SAMPLES):
            s[k] = a * s[k - 1] + w[k]
            y[k] = c1 * y[k - 1] + c2 * y[k - 2] + e[k]
        s, y = s[burn:].T, y[burn:].T         # drop the first 20 s
        x = (np.sqrt(1 - osc_share) * s / s.std()
             + np.sqrt(osc_share) * y / y.std())
        return moving_average(x, width)
    ```
    """)
    return


@app.cell
def simulator(np):
    # jb: include=false
    FS = 100                       # samples per second
    N_SAMPLES = 60 * FS            # one 60 s trial


    def moving_average(x, width):
        """Return the centered moving average of each row of x.

        The window has width samples, fewer near the ends of the record.
        """
        n = x.shape[-1]
        zero = np.zeros(x.shape[:-1] + (1,))
        cum = np.concatenate([zero, np.cumsum(x, axis=-1)], axis=-1)
        k = np.arange(n)
        lo = np.maximum(k - width // 2, 0)
        hi = np.minimum(k + width // 2 + 1, n)
        return (cum[..., hi] - cum[..., lo]) / (hi - lo)


    def sway_shapes(rng, n_trials, tau=3.0, osc_share=0.3, width=9):
        """Return n_trials records of reference sway on one axis.

        Each is a drift (an AR(1) process with time constant tau, in s)
        plus an oscillation (natural frequency 0.5 Hz, damping ratio 0.35)
        with the share osc_share of the variance, smoothed over width
        samples.
        """
        dt, f0, zeta, burn = 1 / FS, 0.5, 0.35, 20 * FS
        a = np.exp(-dt / tau)
        r = np.exp(-zeta * 2 * np.pi * f0 * dt)
        theta = 2 * np.pi * f0 * np.sqrt(1 - zeta**2) * dt
        c1, c2 = 2 * r * np.cos(theta), -r**2
        w = rng.normal(size=(burn + N_SAMPLES, n_trials))
        e = rng.normal(size=(burn + N_SAMPLES, n_trials))
        s = np.zeros_like(w)                  # the drift
        y = np.zeros_like(e)                  # the oscillation
        for k in range(2, burn + N_SAMPLES):
            s[k] = a * s[k - 1] + w[k]
            y[k] = c1 * y[k - 1] + c2 * y[k - 2] + e[k]
        s, y = s[burn:].T, y[burn:].T         # drop the first 20 s
        x = (np.sqrt(1 - osc_share) * s / s.std()
             + np.sqrt(osc_share) * y / y.std())
        return moving_average(x, width)

    return FS, N_SAMPLES, sway_shapes


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The cohort is built from these records. The arrays `cop_x` and `cop_y` hold $x_k$ and $y_k$ for every person, condition, and repetition.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    cohort_rng = np.random.default_rng(23)
    N_PEOPLE = 20                           # 10 younger, then 10 older
    PEOPLE = ([f"younger {i}" for i in range(1, 11)]
              + [f"older {i}" for i in range(1, 11)])
    older = np.arange(N_PEOPLE) >= 10
    eta = 0.6 * np.exp(0.5 * cohort_rng.normal(size=N_PEOPLE))
    kappa = 2.5 * np.exp(0.15 * cohort_rng.normal(size=N_PEOPLE))
    sway_scale = (np.exp(0.3 * cohort_rng.normal(size=N_PEOPLE))
                  * np.where(older, 1.8, 1.0))
    day_factor = np.exp(0.15 * cohort_rng.normal(size=(N_PEOPLE, 4, 3)))
    # the variance of each trial: person x condition x repetition
    trial_var = (sway_scale[:, None, None] * day_factor
                 * fusion_factors(eta, kappa).T[:, :, None])
    shape = trial_var.shape + (N_SAMPLES,)
    amp = np.sqrt(trial_var)[..., None]
    n_trials = trial_var.size
    cop_x = 0.33 * amp * sway_shapes(cohort_rng, n_trials).reshape(shape)
    cop_y = 0.23 * amp * sway_shapes(cohort_rng, n_trials).reshape(shape)
    ```
    """)
    return


@app.cell
def cohort(N_SAMPLES, fusion_factors, np, sway_shapes):
    # jb: include=false
    cohort_rng = np.random.default_rng(23)
    N_PEOPLE = 20                           # 10 younger, then 10 older
    PEOPLE = ([f"younger {i}" for i in range(1, 11)]
              + [f"older {i}" for i in range(1, 11)])
    older = np.arange(N_PEOPLE) >= 10
    eta = 0.6 * np.exp(0.5 * cohort_rng.normal(size=N_PEOPLE))
    kappa = 2.5 * np.exp(0.15 * cohort_rng.normal(size=N_PEOPLE))
    sway_scale = (np.exp(0.3 * cohort_rng.normal(size=N_PEOPLE))
                  * np.where(older, 1.8, 1.0))
    day_factor = np.exp(0.15 * cohort_rng.normal(size=(N_PEOPLE, 4, 3)))
    # the variance of each trial: person x condition x repetition
    trial_var = (sway_scale[:, None, None] * day_factor
                 * fusion_factors(eta, kappa).T[:, :, None])
    shape = trial_var.shape + (N_SAMPLES,)
    amp = np.sqrt(trial_var)[..., None]
    n_trials = trial_var.size
    cop_x = 0.33 * amp * sway_shapes(cohort_rng, n_trials).reshape(shape)
    cop_y = 0.23 * amp * sway_shapes(cohort_rng, n_trials).reshape(shape)
    return PEOPLE, cop_x, cop_y, eta, kappa, older


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-measuring-sway -->
    ## Measuring Sway

    A trial is a record $\mathbf r_k = [x_k, y_k]^\top$, $k = 0, \ldots, n-1$. Its *sample mean* is $\bar{\mathbf r} := \frac1n\sum_k \mathbf r_k$, and its *sample covariance matrix* is
    $$\mathbf S := \frac{1}{n - 1}\sum_{k=0}^{n-1}(\mathbf r_k - \bar{\mathbf r})(\mathbf r_k - \bar{\mathbf r})^\top,$$
    whose diagonal entries $s_{xx}$ and $s_{yy}$ are the {term}`sample variances <sample variance>` of the two coordinates and whose off-diagonal entry $s_{xy}$ is the analogous sample covariance. Balance studies summarize a trial by measures of three kinds: how far the COP strays, how much it moves, and how it moves over time [@prieto1996]. This section covers the first two kinds, and [Diffusion: Drift and Correction](#ch23-sec-diffusion-drift-and-correction) the third.

    <!-- label: ch23-sec-the-sway-area -->
    ### The Sway Area

    /// note | 📖 **Definition**
    <u>**Sway area**</u>

    The sway area of a COP record whose sample covariance matrix $\mathbf S$ is {term}`positive definite` is the area of the $0.95$ {term}`confidence ellipse` of $\mathcal N(\bar{\mathbf r}, \mathbf S)$, where $\bar{\mathbf r}$ is the record's sample mean.
    ///

    The ellipse is the region that would contain 95% of the samples if they were drawn independently from the normal distribution with the record's mean and covariance ([Chapter 12](#ch12-thm-two-dimensions)). COP samples are neither independent nor exactly normal, so the ellipse is a summary of the record's spread rather than a statement about probabilities. Its area follows from its shape.

    /// admonition | 📐 **Corollary (Area of a Confidence Ellipse)**
        attrs: {class: corollary, id: ch23-cor-area-of-a-confidence-ellipse}
    For every $\boldsymbol\mu \in \mathbb R^2$, every {term}`positive definite` $\boldsymbol\Sigma \in \mathbb R^{2\times 2}$ with {term}`eigenvalues <eigenvalue>` $\lambda_1$ and $\lambda_2$, and every $p \in (0, 1)$, the $p$ {term}`confidence ellipse` of $\mathcal N(\boldsymbol\mu, \boldsymbol\Sigma)$ has area
    $$-2\pi\ln(1 - p)\sqrt{\lambda_1\lambda_2} = -2\pi\ln(1 - p)\sqrt{\det\boldsymbol\Sigma}.$$
    For $p = 0.95$ the factor $-2\ln(1 - p) = 2\ln 20$ is $5.991$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Let $r_p := \sqrt{-2\ln(1-p)}$. By part 1 of the [Shape and Optimality theorem](#ch12-thm-shape-and-optimality-of-the-confidence-ellipse), $\boldsymbol\Sigma = \mathbf Q\boldsymbol\Lambda\mathbf Q^\top$ with $\mathbf Q$ orthogonal and $\boldsymbol\Lambda = \operatorname{diag}(\lambda_1, \lambda_2)$, $\lambda_1, \lambda_2 > 0$, and $\mathbf x$ lies in the ellipse exactly when $\mathbf u := \mathbf Q^\top(\mathbf x - \boldsymbol\mu)$ satisfies $u_1^2/\lambda_1 + u_2^2/\lambda_2 \le r_p^2$. With $\mathbf A := \operatorname{diag}(r_p\sqrt{\lambda_1}, r_p\sqrt{\lambda_2})$, this says that $\mathbf v := \mathbf A^{-1}\mathbf u$ lies in the closed unit disk. So the ellipse is the image of the closed unit disk under $T(\mathbf v) := \boldsymbol\mu + \mathbf Q\mathbf A\mathbf v$, an invertible affine map whose {term}`Jacobian` is the constant matrix $\mathbf Q\mathbf A$, with $|\det(\mathbf Q\mathbf A)| = |\det\mathbf Q|\det\mathbf A = r_p^2\sqrt{\lambda_1\lambda_2}$, because $\det\mathbf Q = \pm1$ ([Appendix D](#appd-thm-properties-of-orthogonal-matrices)) and the determinant is multiplicative ([Appendix D](#appd-thm-properties-of-the-determinant)). The [change of variables theorem](#appc-thm-change-of-variables), applied to the constant {term}`function` $1$ on the open unit disk and its image, gives that image the area $r_p^2\sqrt{\lambda_1\lambda_2}\cdot\pi$, since the open unit disk has area $\int_0^{2\pi}\int_0^1 r\,dr\,d\theta = \pi$ by [polar coordinates](#appc-cor-polar-coordinates). The boundary adds no area: the unit circle lies in the ring $1 - \varepsilon < \lVert\mathbf v\rVert < 1 + \varepsilon$, of area $4\pi\varepsilon$, so its image lies in a set of area $4\pi\varepsilon\,r_p^2\sqrt{\lambda_1\lambda_2}$ for every $\varepsilon \in (0, 1)$. Finally, $\det\boldsymbol\Sigma = \det\mathbf Q\,\det\boldsymbol\Lambda\,\det\mathbf Q^\top = \lambda_1\lambda_2$, since $\det\mathbf Q\,\det\mathbf Q^\top = (\det\mathbf Q)^2 = 1$. $\blacksquare$
    ///

    So the sway area of a record is $5.991\pi\sqrt{\det\mathbf S} = 5.991\pi\sqrt{s_{xx}s_{yy} - s_{xy}^2}$. Posturography papers call it the 95% confidence ellipse area or the 95% prediction ellipse area.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def sway_area(x, y, p=0.95):
        "\"\"Return the area of the p confidence ellipse of each record (cm^2)."\"\"
        n = x.shape[-1]
        dx = x - x.mean(axis=-1, keepdims=True)
        dy = y - y.mean(axis=-1, keepdims=True)
        s_xx = (dx * dx).sum(axis=-1) / (n - 1)  # the entries of S
        s_yy = (dy * dy).sum(axis=-1) / (n - 1)
        s_xy = (dx * dy).sum(axis=-1) / (n - 1)
        return -2 * np.pi * np.log(1 - p) * np.sqrt(s_xx * s_yy - s_xy**2)
    ```
    """)
    return


@app.cell
def area_measure(np):
    # jb: include=false
    def sway_area(x, y, p=0.95):
        """Return the area of the p confidence ellipse of each record (cm^2)."""
        n = x.shape[-1]
        dx = x - x.mean(axis=-1, keepdims=True)
        dy = y - y.mean(axis=-1, keepdims=True)
        s_xx = (dx * dx).sum(axis=-1) / (n - 1)  # the entries of S
        s_yy = (dy * dy).sum(axis=-1) / (n - 1)
        s_xy = (dx * dy).sum(axis=-1) / (n - 1)
        return -2 * np.pi * np.log(1 - p) * np.sqrt(s_xx * s_yy - s_xy**2)

    return (sway_area,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-path-length-and-mean-velocity -->
    ### Path Length and Mean Velocity

    /// note | 📖 **Definition**
    <u>**Path length**</u>

    The path length of a COP record $\mathbf r_0, \ldots, \mathbf r_{n-1}$ is $L := \sum_{k=1}^{n-1}\lVert\mathbf r_k - \mathbf r_{k-1}\rVert$, the length of the polygon through the samples, where $\lVert\cdot\rVert$ is the Euclidean {term}`norm`. The record's *mean velocity* is $L/T$, where $T = n\Delta t$ is its duration, and its *RMS distance* is $\big(\frac1n\sum_k\lVert\mathbf r_k - \bar{\mathbf r}\rVert^2\big)^{1/2}$.
    ///

    The path length depends on how finely the path is sampled: halving $\Delta t$ adds the small wiggles between samples to the polygon, and fast noise adds its own length. Mean velocities are therefore comparable only between recordings sampled and filtered the same way. All three measures, and the sway area, respond in a simple way to a change in the size of the sway.

    /// admonition | 📐 **Theorem (Scaling Law for Sway Measures)**
        attrs: {class: theorem, id: ch23-thm-scaling-law-for-sway-measures}
    Let $(\mathbf r_k)$ be a COP record with positive definite sample covariance matrix, and let $c > 0$. The record $(\sqrt c\,\mathbf r_k)$ has $c$ times the sway area of $(\mathbf r_k)$, and $\sqrt c$ times its path length, mean velocity, and RMS distance. In particular, the sway area scales like a variance.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    The new record has sample mean $\sqrt c\,\bar{\mathbf r}$, so each deviation $\sqrt c\,\mathbf r_k - \sqrt c\,\bar{\mathbf r}$ is $\sqrt c$ times the old one, and its sample covariance matrix is $c\mathbf S$. Multiplying each of the two rows of $\mathbf S$ by $c$ multiplies the {term}`determinant` by $c^2$ (part 4 of the [Properties of the Determinant theorem](#appd-thm-properties-of-the-determinant)), so the sway area $5.991\pi\sqrt{\det\mathbf S}$ is multiplied by $c$. Each step $\sqrt c\,\mathbf r_k - \sqrt c\,\mathbf r_{k-1}$ and each deviation is $\sqrt c$ times the old one, and $\lVert a\mathbf v\rVert = |a|\,\lVert\mathbf v\rVert$, so $L$, $L/T$, and the RMS distance are multiplied by $\sqrt c$. $\blacksquare$
    ///

    Together with (F3), the Scaling Law and the [Romberg Quotient theorem](#ch23-thm-romberg-quotient-of-optimal-fusion) say that a person's Romberg quotients of the sway area estimate $1 + \eta$ on the firm surface and $1 + \kappa\eta$ on foam. The path length, mean velocity, and RMS distance scale like a standard deviation, $m(\sqrt c\,\mathbf r) = \sqrt c\,m(\mathbf r)$, so the same argument makes their Romberg quotients estimate $\sqrt{1 + \eta}$ and $\sqrt{1 + \kappa\eta}$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def path_length(x, y):
        "\"\"Return the path length L of each record (cm)."\"\"
        return np.hypot(np.diff(x), np.diff(y)).sum(axis=-1)


    def mean_velocity(x, y):
        "\"\"Return the mean velocity L / T of each record (cm/s)."\"\"
        return path_length(x, y) / (x.shape[-1] / FS)


    def rms_distance(x, y):
        "\"\"Return the RMS distance of each record from its mean (cm)."\"\"
        dx = x - x.mean(axis=-1, keepdims=True)
        dy = y - y.mean(axis=-1, keepdims=True)
        return np.sqrt((dx**2 + dy**2).mean(axis=-1))
    ```
    """)
    return


@app.cell
def path_measures(FS, np):
    # jb: include=false
    def path_length(x, y):
        """Return the path length L of each record (cm)."""
        return np.hypot(np.diff(x), np.diff(y)).sum(axis=-1)


    def mean_velocity(x, y):
        """Return the mean velocity L / T of each record (cm/s)."""
        return path_length(x, y) / (x.shape[-1] / FS)


    def rms_distance(x, y):
        """Return the RMS distance of each record from its mean (cm)."""
        dx = x - x.mean(axis=-1, keepdims=True)
        dy = y - y.mean(axis=-1, keepdims=True)
        return np.sqrt((dx**2 + dy**2).mean(axis=-1))

    return mean_velocity, rms_distance


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The measures of every trial in the cohort, and each person's Romberg quotients of the sway area from the means over the three repetitions:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    area = sway_area(cop_x, cop_y)        # person x condition x repetition
    velocity = mean_velocity(cop_x, cop_y)
    rms = rms_distance(cop_x, cop_y)
    mean_area = area.mean(axis=2)         # person x condition
    rq_firm = mean_area[:, 1] / mean_area[:, 0]
    rq_foam = mean_area[:, 3] / mean_area[:, 2]
    ```
    """)
    return


@app.cell
def measures(cop_x, cop_y, mean_velocity, rms_distance, sway_area):
    # jb: include=false
    area = sway_area(cop_x, cop_y)        # person x condition x repetition
    velocity = mean_velocity(cop_x, cop_y)
    rms = rms_distance(cop_x, cop_y)
    mean_area = area.mean(axis=2)         # person x condition
    rq_firm = mean_area[:, 1] / mean_area[:, 0]
    rq_foam = mean_area[:, 3] / mean_area[:, 2]
    return area, mean_area, rms, rq_firm, rq_foam, velocity


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-interactive-one-persons-sway -->
    ### Interactive: One Person's Sway

    Choose a person and a repetition. The four panels show that repetition's statokinesigram in each condition, all on the same scale, with ML across and AP up, and the 95% confidence ellipse whose area is the sway area. The table gives the sway area, mean velocity, and RMS distance of the four trials. The line below it compares the person's Romberg quotients of the sway area, from the means over all three repetitions, with the values $1 + \eta_i$ and $1 + \kappa_i\eta_i$ that the simulation built in. Watch the ellipse grow from EO firm to EC foam, and see how far the measured quotients stray from the model: each repetition is one minute of a random record.
    """)
    return


@app.cell(hide_code=True)
def _(PEOPLE, mo):
    person_choice = mo.ui.dropdown(options=PEOPLE, value="older 7", label="person")
    rep_choice = mo.ui.radio(options=["1", "2", "3"], value="1", label="repetition", inline=True)
    return person_choice, rep_choice


@app.cell(hide_code=True)
def _(
    COND_COLOR,
    CONDITIONS,
    PEOPLE,
    area,
    cop_x,
    cop_y,
    ellipse_boundary,
    eta,
    finish,
    graphic,
    kappa,
    mo,
    np,
    person_choice,
    plt,
    rep_choice,
    rms,
    rq_firm,
    rq_foam,
    velocity,
):
    _i = PEOPLE.index(person_choice.value)
    _r = int(rep_choice.value) - 1
    _lim = 1.08 * max(np.abs(cop_x[_i, :, _r] - cop_x[_i, :, _r].mean(axis=-1, keepdims=True)).max(),
                      np.abs(cop_y[_i, :, _r] - cop_y[_i, :, _r].mean(axis=-1, keepdims=True)).max())
    _fig, _axes = plt.subplots(1, 4, figsize=(10, 3.1), sharex=True, sharey=True)
    for _j, (_ax, _c) in enumerate(zip(_axes, CONDITIONS)):
        _x = cop_x[_i, _j, _r] - cop_x[_i, _j, _r].mean()
        _y = cop_y[_i, _j, _r] - cop_y[_i, _j, _r].mean()
        _ax.plot(_y, _x, color=COND_COLOR[_c], lw=0.5)
        _e = ellipse_boundary(_x, _y)
        _ax.plot(_e[1], _e[0], color="black", lw=1.2)
        _ax.set_aspect("equal")
        _ax.set_xlim(-_lim, _lim)
        _ax.set_ylim(-_lim, _lim)
        _ax.set_title(_c, style="italic", fontsize=10)
        _ax.set_xlabel("ML (cm)")
        finish(_ax)
    _axes[0].set_ylabel("AP (cm)")
    _fig.tight_layout()
    _rows = "\n".join(
        f"| {_c} | {area[_i, _j, _r]:.2f} | {velocity[_i, _j, _r]:.2f} | {rms[_i, _j, _r]:.2f} |"
        for _j, _c in enumerate(CONDITIONS)
    )
    _table = mo.md(
        "| condition | sway area (cm$^2$) | mean velocity (cm/s) | RMS distance (cm) |\n"
        "|:---|:---:|:---:|:---:|\n" + _rows
    )
    _txt = mo.md(
        rf"Romberg quotients of the sway area (three repetitions): firm {rq_firm[_i]:.2f} "
        rf"(model $1 + \eta_i = {1 + eta[_i]:.2f}$), foam {rq_foam[_i]:.2f} "
        rf"(model $1 + \kappa_i\eta_i = {1 + kappa[_i] * eta[_i]:.2f}$)."
    )
    _out = mo.vstack([mo.hstack([person_choice, rep_choice], justify="start", wrap=True), graphic(_fig), _table, _txt])
    plt.close(_fig)
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-diffusion-drift-and-correction -->
    ## Diffusion: Drift and Correction

    The sway area and the path length summarize a whole trial. They do not say how the COP moves over time: whether a displacement tends to continue, as the path of a drifting object does, or to reverse, as a corrected one does. @collins1993 answered this question by asking how far the COP moves, on average, in a given time.

    /// note | 📖 **Definition**
    <u>**Stabilogram diffusion function**</u>

    The stabilogram diffusion function of a COP record $\mathbf r_0, \ldots, \mathbf r_{n-1}$ assigns to each lag $\ell \in \{1, \ldots, n - 1\}$ the mean squared displacement over $\ell$ samples,
    $$\operatorname{SDF}(\ell) := \frac{1}{n - \ell}\sum_{k=0}^{n-1-\ell}\lVert\mathbf r_{k+\ell} - \mathbf r_k\rVert^2.$$
    It is usually plotted against the time lag $\ell\Delta t$ on logarithmic axes.
    ///

    Since $\lVert\mathbf r_{k+\ell} - \mathbf r_k\rVert^2 = (x_{k+\ell} - x_k)^2 + (y_{k+\ell} - y_k)^2$, the SDF is the sum of the mean squared displacements along the two axes, so we can study one coordinate at a time. Two models of a coordinate $(x_k)$ give opposite pictures.

    **A random walk drifts.** If $(x_k)$ is a {term}`random walk` whose steps have variance $Q$, then $x_{k+\ell} - x_k$ is the sum of $\ell$ steps, so it has mean $0$ and, by the [lemma that a random walk spreads out](#ch9-lem-a-random-walk-spreads-out) applied from step $k$, variance $\ell Q$. Its expected squared displacement $\ell Q$ grows in proportion to the lag, without bound.

    **A stationary process returns.** The COP cannot wander without bound: it must stay within the area under the feet, or the person falls. The natural model of a coordinate that keeps returning is a process whose statistics do not change with time.

    /// note | 📖 **Definition**
    <u>**Stationary process**</u>

    A {term}`stochastic process` $(x_k)$ is stationary if all its terms have the same mean $\mu$ and the same finite, positive {term}`variance` $\sigma^2$, and $\operatorname{Cov}(x_j, x_k)$ depends only on $k - j$.
    ///

    Texts that also define a stronger, *strict* stationarity call this *wide-sense* stationarity. For a stationary process the {term}`autocorrelation` $\rho(\ell) := \operatorname{Cov}(x_k, x_{k+\ell})/\sigma^2$ depends only on the lag, and $|\rho(\ell)| \le 1$ by the [Cauchy–Schwarz inequality](#ch6-thm-cauchyschwarz-inequality).

    /// admonition | 📐 **Lemma (Mean Square Displacement of a Stationary Process)**
        attrs: {class: lemma, id: ch23-lem-mean-square-displacement-of-a-stationary-process}
    For a {term}`stationary process` $(x_k)$ with variance $\sigma^2$ and {term}`autocorrelation` $\rho$, and for all $k$ and $\ell \ge 1$,
    $$\mathbb E\big[(x_{k+\ell} - x_k)^2\big] = 2\sigma^2\big(1 - \rho(\ell)\big),$$
    which lies between $0$ and $4\sigma^2$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    The difference has mean $\mu - \mu = 0$, so its expected square is its {term}`variance`, which by the [Variance of a Linear Combination theorem](#ch6-thm-variance-of-a-linear-combination) is $\operatorname{Var}(x_{k+\ell}) + \operatorname{Var}(x_k) - 2\operatorname{Cov}(x_k, x_{k+\ell}) = 2\sigma^2 - 2\sigma^2\rho(\ell)$. The bounds follow from $|\rho(\ell)| \le 1$. $\blacksquare$
    ///

    So the mean squared displacement of a stationary process is bounded, and if $\rho(\ell) \to 0$ as the lag grows, it levels off at $2\sigma^2$, twice the variance. The drift of the simulation behaves in both ways at once, as the [Diffusion of an Autoregressive Process corollary](#ch23-cor-diffusion-of-an-autoregressive-process) shows.

    /// admonition | 📐 **Lemma (Stationary Autoregressive Process)**
        attrs: {class: lemma, id: ch23-lem-stationary-autoregressive-process}
    Let $(x_k)$ be a {term}`first-order autoregressive process` with $x_k = a\,x_{k-1} + w_k$, where the {term}`white noise` $(w_k)$ has variance $q$, and suppose $x_0$ has mean $0$ and variance $q/(1 - a^2)$. Then $(x_k)$ is a {term}`stationary process` with variance $\sigma^2 = q/(1 - a^2)$ and {term}`autocorrelation` $\rho(\ell) = a^\ell$ for every $\ell \ge 0$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By induction on $k$, $x_k = a^k x_0 + \sum_{j=1}^k a^{k-j}w_j$. So $x_k$ has mean $0$, and it is {term}`uncorrelated` with $w_{k+1}, w_{k+2}, \ldots$, because each of these is uncorrelated with $x_0$ and with every $w_j$, $j \ne k + 1, k + 2, \ldots$ ([Properties of Covariance](#ch6-thm-properties-of-covariance), part 3). Hence $\operatorname{Var}(x_k) = a^2\operatorname{Var}(x_{k-1}) + q$ by the [Variance of a Linear Combination theorem](#ch6-thm-variance-of-a-linear-combination), and if $\operatorname{Var}(x_{k-1}) = q/(1 - a^2)$, then $\operatorname{Var}(x_k) = a^2q/(1 - a^2) + q = q/(1 - a^2)$; by induction this holds for every $k$. For $\ell \ge 1$, part 3 of the Properties of Covariance theorem gives $\operatorname{Cov}(x_k, x_{k+\ell}) = \operatorname{Cov}(x_k, a\,x_{k+\ell-1} + w_{k+\ell}) = a\operatorname{Cov}(x_k, x_{k+\ell-1})$, so by induction on $\ell$, $\operatorname{Cov}(x_k, x_{k+\ell}) = a^\ell\sigma^2$, which depends only on $\ell$. $\blacksquare$
    ///

    /// admonition | 📐 **Corollary (Diffusion of an Autoregressive Process)**
        attrs: {class: corollary, id: ch23-cor-diffusion-of-an-autoregressive-process}
    For the process of the [Stationary Autoregressive Process lemma](#ch23-lem-stationary-autoregressive-process) with $a = e^{-\Delta t/\tau}$ for some $\tau > 0$, and with $t := \ell\Delta t$,
    $$\mathbb E\big[(x_{k+\ell} - x_k)^2\big] = 2\sigma^2\big(1 - e^{-t/\tau}\big).$$
    This lies between $2\sigma^2\frac{t}{\tau}\big(1 - \frac{t}{2\tau}\big)$ and $2\sigma^2\frac t\tau$, and it tends to $2\sigma^2$ as $t \to \infty$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    The formula is the [Mean Square Displacement lemma](#ch23-lem-mean-square-displacement-of-a-stationary-process) with $\rho(\ell) = a^\ell = e^{-\ell\Delta t/\tau}$. For $u > 0$, [Taylor's theorem](#appc-thm-taylors-theorem-with-lagrange-remainder) for $e^{-u}$ at $0$ with $n = 1$ gives $1 - e^{-u} = u - \frac{u^2}{2}e^{-\xi}$ for some $\xi \in (0, u)$, and $0 < e^{-\xi} < 1$, so $u - u^2/2 < 1 - e^{-u} < u$. Take $u = t/\tau$. The limit holds because $e^{-t/\tau} \to 0$. $\blacksquare$
    ///

    So for lags much shorter than $\tau$ the drift spreads out almost in proportion to the lag, like a random walk with steps of variance $2\sigma^2\Delta t/\tau$, and for lags much longer than $\tau$ its mean squared displacement levels off at $2\sigma^2$. @collins1993 found both regimes in measured COP records and read the first as open-loop control, in which the body drifts uncorrected, and the second as closed-loop control, in which corrections pull it back.

    The slope of the SDF on logarithmic axes tells whether consecutive displacements tend to continue or to reverse.

    /// admonition | 📐 **Lemma (Persistence and the Log-Log Slope)**
        attrs: {class: lemma, id: ch23-lem-persistence-and-the-log-log-slope}
    Let $(x_k)$ be a {term}`stationary process`, let $\ell \ge 1$, and let $M(\ell) := \mathbb E\big[(x_{k+\ell} - x_k)^2\big] > 0$. Let $c$ be the {term}`correlation coefficient` of the consecutive displacements $x_{k+\ell} - x_k$ and $x_{k+2\ell} - x_{k+\ell}$, and suppose $c > -1$. Then $M(2\ell) = 2(1 + c)\,M(\ell)$, so the line through $(\ln\ell, \ln M(\ell))$ and $(\ln 2\ell, \ln M(2\ell))$ has slope $1 + \log_2(1 + c)$. The slope is above $1$ if $c > 0$, equal to $1$ if $c = 0$, and below $1$ if $c < 0$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    By the [Mean Square Displacement lemma](#ch23-lem-mean-square-displacement-of-a-stationary-process), $M(\ell)$ and $c$ do not depend on $k$, and both displacements have mean $0$ and variance $M(\ell)$. Their sum $x_{k+2\ell} - x_k$ has mean $0$, so by the [Variance of a Linear Combination theorem](#ch6-thm-variance-of-a-linear-combination), $M(2\ell) = M(\ell) + M(\ell) + 2c\,M(\ell) = 2(1 + c)M(\ell)$. The slope is $\big(\ln M(2\ell) - \ln M(\ell)\big)/(\ln 2\ell - \ln\ell) = \ln\big(2(1 + c)\big)/\ln 2 = 1 + \log_2(1 + c)$. $\blacksquare$
    ///

    A displacement that tends to continue ($c > 0$) is called *persistent* and one that tends to reverse ($c < 0$) *anti-persistent*. A random walk, whose displacements over disjoint stretches are {term}`uncorrelated`, has slope exactly $1$ at every lag. @collins1993 summarized a stabilogram diffusion function by straight lines fitted in two regions of lags.

    /// note | 📖 **Definition**
    <u>**Diffusion coefficient**</u>

    Fit a {term}`least squares` line to the {term}`stabilogram diffusion function` against the time lag $t = \ell\Delta t$ over the short-term region $0.02\ \text{s} \le t \le 0.5\ \text{s}$, and another over the long-term region $2\ \text{s} \le t \le 10\ \text{s}$. The *short-term* and *long-term* diffusion coefficients $D_s$ and $D_l$ are half the slopes of these lines. The *scaling exponents* $H_s$ and $H_l$ are half the slopes of least-squares lines fitted to $\ln\operatorname{SDF}$ against $\ln t$ over the same regions, and the *critical time* $\Delta t_c$ is the time lag at which the two lines of the first fit intersect.
    ///

    With the factor $\frac12$, a random walk with steps of variance $Q$ on each axis has $D = Q/\Delta t$ and $H = \frac12$, and by the [Persistence lemma](#ch23-lem-persistence-and-the-log-log-slope), $H > \frac12$ in a region indicates persistent displacements there and $H < \frac12$ anti-persistent ones. The regions are conventions of this chapter; published analyses choose them in several ways, and the critical time moves when they do.

    A change in the size of the sway shifts the SDF without changing its shape.

    /// admonition | 📐 **Corollary (Scaling the Diffusion Function)**
        attrs: {class: corollary, id: ch23-cor-scaling-the-diffusion-function}
    Let $c > 0$. The record $(\sqrt c\,\mathbf r_k)$ has $c$ times the stabilogram diffusion function of $(\mathbf r_k)$ at every lag, and therefore $c$ times its {term}`diffusion coefficients <diffusion coefficient>` $D_s$ and $D_l$, and the same scaling exponents and critical time.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Every squared displacement is multiplied by $c$, so the SDF is too. The least-squares line through points $(t_i, z_i)$ has slope $S_{tz}/S_{tt}$ and intercept $\bar z - (S_{tz}/S_{tt})\bar t$ ([Least-Squares Line theorem](#ch11-thm-least-squares-line)), both linear in the $z_i$, so multiplying every $z_i$ by $c$ multiplies both by $c$, and with them $D_s$ and $D_l$. On logarithmic axes, $\ln(c\operatorname{SDF}) = \ln c + \ln\operatorname{SDF}$, and adding a constant to every $z_i$ leaves $S_{tz}$, and so the slope, unchanged: the exponents stay the same. The scaled lines meet where $c(h_s t + b_s) = c(h_l t + b_l)$, that is, where the original lines meet, so $\Delta t_c$ is unchanged. $\blacksquare$
    ///

    By (F3), changing the condition therefore moves a person's SDF up or down on logarithmic axes: the diffusion coefficients have the Romberg quotients of the sway area, and the scaling exponents and the critical time do not depend on the condition. The figure shows the four conditions for older 7, each the mean of the SDFs of the three repetitions.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    # lags from 0.01 s to 10 s, evenly spaced on a logarithmic axis
    LAGS = np.unique(np.geomspace(1, 10 * FS, 60).round().astype(int))


    def sdf(x, y):
        "\"\"Return the stabilogram diffusion function at LAGS (cm^2)."\"\"
        return np.stack([((x[..., lag:] - x[..., :-lag])**2
                          + (y[..., lag:] - y[..., :-lag])**2).mean(axis=-1)
                         for lag in LAGS], axis=-1)


    def diffusion_parameters(curve):
        "\"\"Return D_s, D_l (cm^2/s), H_s, H_l, and t_c (s) of an SDF."\"\"
        t = LAGS / FS
        short = (t >= 0.02) & (t <= 0.5)
        long = (t >= 2) & (t <= 10)
        slope_s, icpt_s = np.polyfit(t[short], curve[short], 1)
        slope_l, icpt_l = np.polyfit(t[long], curve[long], 1)
        H_s = np.polyfit(np.log(t[short]), np.log(curve[short]), 1)[0] / 2
        H_l = np.polyfit(np.log(t[long]), np.log(curve[long]), 1)[0] / 2
        t_c = (icpt_l - icpt_s) / (slope_s - slope_l)
        return slope_s / 2, slope_l / 2, H_s, H_l, t_c


    # one SDF per person and condition: the mean over the repetitions
    curves = sdf(cop_x, cop_y).mean(axis=2)
    diff_params = np.array([[diffusion_parameters(c) for c in person]
                            for person in curves])
    ```
    """)
    return


@app.cell
def diffusion(FS, cop_x, cop_y, np):
    # jb: include=false
    # lags from 0.01 s to 10 s, evenly spaced on a logarithmic axis
    LAGS = np.unique(np.geomspace(1, 10 * FS, 60).round().astype(int))


    def sdf(x, y):
        """Return the stabilogram diffusion function at LAGS (cm^2)."""
        return np.stack([((x[..., lag:] - x[..., :-lag])**2
                          + (y[..., lag:] - y[..., :-lag])**2).mean(axis=-1)
                         for lag in LAGS], axis=-1)


    def diffusion_parameters(curve):
        """Return D_s, D_l (cm^2/s), H_s, H_l, and t_c (s) of an SDF."""
        t = LAGS / FS
        short = (t >= 0.02) & (t <= 0.5)
        long = (t >= 2) & (t <= 10)
        slope_s, icpt_s = np.polyfit(t[short], curve[short], 1)
        slope_l, icpt_l = np.polyfit(t[long], curve[long], 1)
        H_s = np.polyfit(np.log(t[short]), np.log(curve[short]), 1)[0] / 2
        H_l = np.polyfit(np.log(t[long]), np.log(curve[long]), 1)[0] / 2
        t_c = (icpt_l - icpt_s) / (slope_s - slope_l)
        return slope_s / 2, slope_l / 2, H_s, H_l, t_c


    # one SDF per person and condition: the mean over the repetitions
    curves = sdf(cop_x, cop_y).mean(axis=2)
    diff_params = np.array([[diffusion_parameters(c) for c in person]
                            for person in curves])
    return LAGS, curves, diff_params, diffusion_parameters, sdf


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch23_diffusion_by_condition.svg" class="graphic" alt="Stabilogram diffusion functions of one simulated person in the four conditions, on logarithmic axes from 0.01 to 10 seconds. The four curves have the same shape: each rises steeply up to about one second and then bends toward a nearly flat plateau. They are shifted vertically, lowest for eyes open on the firm surface and highest for eyes closed on foam. The short-term and long-term fitting regions are shaded." />
    """)
    return


@app.cell
def make_diffusion_fig(
    COND_COLOR,
    CONDITIONS,
    FS,
    IMAGES_DIR,
    LAGS,
    PEOPLE,
    curves,
    finish,
    plt,
):
    # jb: include=false
    _fig, _ax = plt.subplots(figsize=(7.5, 4.2))
    _t = LAGS / FS
    _ax.axvspan(0.02, 0.5, color="0.5", alpha=0.12, lw=0)
    _ax.axvspan(2, 10, color="0.5", alpha=0.12, lw=0)
    for _j, _c in enumerate(CONDITIONS):
        _ax.plot(_t, curves[PEOPLE.index("older 7"), _j], color=COND_COLOR[_c], lw=1.6, label=_c)
    _ax.set_xscale("log")
    _ax.set_yscale("log")
    _ax.set_xlabel(r"time lag $\ell\Delta t$ (s)")
    _ax.set_ylabel(r"SDF (cm$^2$)")
    _ax.set_title("older 7: mean over three repetitions", style="italic")
    _ax.text(0.1, 0.03, "short-term", transform=_ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=8)
    _ax.text(4.5, 0.03, "long-term", transform=_ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=8)
    _ax.legend(fontsize=8, loc="upper left")
    finish(_ax)
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch23_diffusion_by_condition.svg")
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-interactive-shaping-the-diffusion-function -->
    ### Interactive: Shaping the Diffusion Function

    The panel shows the stabilogram diffusion function of the reference sway of the simulator (standard deviations $0.33$ cm AP and $0.23$ cm ML), averaged over ten simulated trials, on logarithmic axes. The two fitted lines of the {term}`diffusion coefficient` definition are drawn on the same axes, where they appear curved, and the critical time is marked. The dashed curve is the drift alone, without the platform filter, from the [Diffusion of an Autoregressive Process corollary](#ch23-cor-diffusion-of-an-autoregressive-process). The first slider sets the drift's time constant $\tau$, the second the share of the variance in the oscillation, and the checkbox switches the platform filter (the 9-sample moving average) on and off. The trials use the same random numbers for every setting. First switch the filter off and set the oscillation's share to $0$: the record is then the drift alone, the curve follows the dashed one, and $H_s$ is close to $\frac12$. Then change $\tau$ and watch the bend, and with it $\Delta t_c$, move. Finally switch the filter on and raise the oscillation's share, and watch $H_s$ rise above $\frac12$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    shape_tau = mo.ui.slider(steps=[0.5, 1, 2, 3, 5, 10], value=3, label=r"drift time constant $\tau$ (s)",
                             show_value=True)
    shape_osc = mo.ui.slider(steps=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6], value=0.3, label="oscillation's share",
                             show_value=True)
    shape_filter = mo.ui.checkbox(value=True, label="platform filter")
    return shape_filter, shape_osc, shape_tau


@app.cell(hide_code=True)
def _(
    FS,
    LAGS,
    diffusion_parameters,
    finish,
    graphic,
    mo,
    np,
    plt,
    sdf,
    shape_filter,
    shape_osc,
    shape_tau,
    sway_shapes,
):
    _tau, _osc = float(shape_tau.value), float(shape_osc.value)
    _width = 9 if shape_filter.value else 1
    _rng = np.random.default_rng(1)
    _x = 0.33 * sway_shapes(_rng, 10, tau=_tau, osc_share=_osc, width=_width)
    _y = 0.23 * sway_shapes(_rng, 10, tau=_tau, osc_share=_osc, width=_width)
    _curve = sdf(_x, _y).mean(axis=0)
    _Ds, _Dl, _Hs, _Hl, _tc = diffusion_parameters(_curve)
    _t = LAGS / FS
    _short = (_t >= 0.02) & (_t <= 0.5)
    _long = (_t >= 2) & (_t <= 10)
    _ps = np.polyfit(_t[_short], _curve[_short], 1)
    _pl = np.polyfit(_t[_long], _curve[_long], 1)
    _drift = 2 * (0.33**2 + 0.23**2) * (1 - _osc) * (1 - np.exp(-_t / _tau))

    _fig, _ax = plt.subplots(figsize=(7.5, 4.2))
    _ax.plot(_t, _curve, color="C0", lw=1.8, label="simulated SDF")
    _ax.plot(_t, _drift, color="black", lw=1.0, ls="--", label="drift alone (corollary)")
    _tt = np.geomspace(0.01, 10, 300)
    for _p, _lab in ((_ps, "short-term line"), (_pl, "long-term line")):
        _v = np.polyval(_p, _tt)
        _ax.plot(_tt[_v > 0], _v[_v > 0], color="C1", lw=1.0, ls=":")
    if 0.01 < _tc < 10:
        _ax.plot([_tc], [np.polyval(_ps, _tc)], "o", color="C1", ms=6, label=r"critical time $\Delta t_c$")
    _ax.set_xscale("log")
    _ax.set_yscale("log")
    _ax.set_xlim(0.01, 10)
    _ax.set_ylim(1e-5, 1.0)
    _ax.set_xlabel(r"time lag $\ell\Delta t$ (s)")
    _ax.set_ylabel(r"SDF (cm$^2$)")
    _ax.set_title(rf"$\tau = {_tau:g}$ s, oscillation's share {_osc:g}, filter {'on' if _width > 1 else 'off'}",
                  style="italic")
    _ax.legend(fontsize=8, loc="lower right")
    finish(_ax)
    _fig.tight_layout()
    _txt = mo.md(
        rf"$D_s = {_Ds:.3f}$ cm$^2$/s, $D_l = {_Dl:.4f}$ cm$^2$/s, $H_s = {_Hs:.2f}$, $H_l = {_Hl:.2f}$, "
        rf"$\Delta t_c = {_tc:.2f}$ s."
    )
    _out = mo.vstack([mo.hstack([shape_tau, shape_osc, shape_filter], justify="start", wrap=True), graphic(_fig), _txt])
    plt.close(_fig)
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    With the drift alone the SDF bends where the corollary says, around $t = \tau$, and longer time constants move the critical time to longer lags, although it cannot move far past the start of the long-term region at 2 s. The short-term exponent reports how smooth the path is over fractions of a second, which depends on fast oscillations and on the platform's own filter as well as on the person.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Stationarity within a trial.** A person who leans further and further during the minute, or shifts the feet, violates it; the long-term region then reflects the trend instead of the corrections.
    - **Short records.** A 60 s trial contains only a few independent stretches of 2–10 s, so $D_l$ and $H_l$ vary much more between repetitions than $D_s$ and $H_s$ do.
    - **Conventions.** The fitting regions are choices, the critical time moves with them, and the short-term region also measures the platform's filter and sampling rate.
    - **Pure scaling.** Under (F3) a condition changes only the size of the sway, so the scaling exponents and the critical time cannot differ between conditions in the simulation. In real recordings the time course can change as well, and the SDF then carries information that the sway area does not.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-recreating-the-study -->
    ## Recreating the Study

    We now analyze the cohort as a balance laboratory would analyze the database: average each person's three repetitions in each condition, form Romberg quotients and foam ratios, and test them across people. The table gives the median over the 20 people of each person's mean sway area and mean velocity in each condition, and of the diffusion parameters of each person's mean SDF.
    """)
    return


@app.cell(hide_code=True)
def _(CONDITIONS, area, diff_params, mo, np, velocity):
    _rows = []
    for _j, _c in enumerate(CONDITIONS):
        _rows.append(
            f"| {_c} | {np.median(area[:, _j].mean(axis=1)):.2f} | {np.median(velocity[:, _j].mean(axis=1)):.2f} "
            f"| {np.median(diff_params[:, _j, 0]):.3f} | {np.median(diff_params[:, _j, 2]):.2f} "
            f"| {np.median(diff_params[:, _j, 3]):.2f} | {np.median(diff_params[:, _j, 4]):.2f} |"
        )
    mo.md(
        "| condition | sway area (cm$^2$) | velocity (cm/s) | $D_s$ (cm$^2$/s) | $H_s$ | $H_l$ | $\\Delta t_c$ (s) |\n"
        "|:---|:---:|:---:|:---:|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    From EO firm to EC foam the median sway area grows by a factor of about $3.5$ and the median mean velocity by a factor of about $1.9$, close to $\sqrt{3.5} \approx 1.87$, as the [Scaling Law](#ch23-thm-scaling-law-for-sway-measures) predicts. The diffusion coefficient $D_s$ grows with the area, while the scaling exponents and the critical time stay nearly the same in every condition, as the [Scaling the Diffusion Function corollary](#ch23-cor-scaling-the-diffusion-function) predicts.

    Each comparison in the next table is made within people. For each person we form one ratio of mean sway areas, count the people whose ratio exceeds $1$, and compute the p-value of the sign test of [Chapter 22](#ch22-sec-circadian-and-ultradian-bands): the probability of a count at least that far from $10$ if each person were equally likely to come out above or below $1$, independently of the others. The last row tests the interaction: is the Romberg quotient larger on foam than on the firm surface?
    """)
    return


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
    return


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
def _(fmt_p, mean_area, mo, np, rq_firm, rq_foam, sign_test_p):
    _comparisons = [
        ("eyes closed vs open, firm", mean_area[:, 1] / mean_area[:, 0]),
        ("eyes closed vs open, foam", mean_area[:, 3] / mean_area[:, 2]),
        ("foam vs firm, eyes open", mean_area[:, 2] / mean_area[:, 0]),
        ("foam vs firm, eyes closed", mean_area[:, 3] / mean_area[:, 1]),
        ("interaction: Romberg quotient, foam vs firm", rq_foam / rq_firm),
    ]
    _rows = []
    for _name, _ratio in _comparisons:
        _above = int((_ratio > 1).sum())
        _rows.append(f"| {_name} | {_above} of {_ratio.size} | {np.median(_ratio):.2f} "
                     f"| {fmt_p(sign_test_p(_above, _ratio.size))} |")
    mo.md(
        "| comparison | ratio above 1 | median ratio | sign-test p-value |\n"
        "|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Every person sways more with the eyes closed and more on foam, and the Romberg quotient is larger on foam for most people. The left panel of the figure shows each person's two Romberg quotients joined by a line, with the medians in black. The right panel plots each measured quotient against the value that the simulation built in, $1 + \eta_i$ (firm) or $1 + \kappa_i\eta_i$ (foam); the diagonal marks perfect agreement.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch23_romberg_quotients.svg" class="graphic" alt="Two panels. Left: for each of 20 simulated people, a thin line joins the Romberg quotient of the sway area on the firm surface to the one on foam; most lines rise, and a thick black line joins the two medians. Right: measured Romberg quotients against the model values one plus eta (firm, one color) and one plus kappa times eta (foam, another color) on logarithmic axes; the points scatter around the diagonal line of perfect agreement." />
    """)
    return


@app.cell
def make_quotient_fig(IMAGES_DIR, eta, finish, kappa, np, plt, rq_firm, rq_foam):
    # jb: include=false
    _fig, (_a1, _a2) = plt.subplots(1, 2, figsize=(9.5, 4.0))
    _TICKS = [1, 1.5, 2, 3, 4, 6]
    for _f, _o in zip(rq_firm, rq_foam):
        _a1.plot([0, 1], [_f, _o], color="C0", lw=0.8, alpha=0.6, marker="o", ms=3)
    _a1.plot([0, 1], [np.median(rq_firm), np.median(rq_foam)], color="black", lw=2.4, marker="o", ms=5, label="medians")
    _a1.set_xticks([0, 1], ["firm", "foam"])
    _a1.set_xlim(-0.3, 1.3)
    _a1.set_yscale("log")
    _a1.minorticks_off()
    _a1.set_yticks(_TICKS, [f"{_t:g}" for _t in _TICKS])
    _a1.set_ylabel("Romberg quotient of the sway area")
    _a1.set_title("each person: firm and foam", style="italic")
    _a1.legend(fontsize=8, loc="upper left")
    _model_firm, _model_foam = 1 + eta, 1 + kappa * eta
    _a2.plot(_model_firm, rq_firm, "o", color="C0", ms=5, label=r"firm: model $1 + \eta_i$")
    _a2.plot(_model_foam, rq_foam, "s", color="C3", ms=5, label=r"foam: model $1 + \kappa_i\eta_i$")
    _lo = 0.9 * min(_model_firm.min(), rq_firm.min())
    _hi = 1.1 * max(_model_foam.max(), rq_foam.max())
    _a2.plot([_lo, _hi], [_lo, _hi], color="black", lw=0.8)
    _a2.set_xscale("log")
    _a2.set_yscale("log")
    _a2.minorticks_off()
    _a2.set_xticks(_TICKS, [f"{_t:g}" for _t in _TICKS])
    _a2.set_yticks(_TICKS, [f"{_t:g}" for _t in _TICKS])
    _a2.set_xlim(_lo, _hi)
    _a2.set_ylim(_lo, _hi)
    _a2.set_xlabel("value built into the simulation")
    _a2.set_ylabel("measured Romberg quotient")
    _a2.set_title("measured against model", style="italic")
    _a2.legend(fontsize=8, loc="upper left")
    for _a in (_a1, _a2):
        finish(_a)
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch23_romberg_quotients.svg")
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The measured quotients follow the model but scatter around it, because each mean is taken over only three one-minute trials, each with its own day factor and its own random sway.

    Finally, the age groups. The simulation multiplied the older people's sway scale by $1.8$. The table compares each person's mean sway area between the 10 younger and the 10 older people with the {term}`rank-sum test`; with $\binom{20}{10} = 184{,}756$ labelings, the p-value is computed exactly.
    """)
    return


@app.cell(hide_code=True)
def _(CONDITIONS, fmt_p, mean_area, mo, np, older, rank_sum_p):
    _rows = []
    for _j, _c in enumerate(CONDITIONS):
        _young, _old = mean_area[~older, _j], mean_area[older, _j]
        _rows.append(f"| {_c} | {np.median(_young):.2f} | {np.median(_old):.2f} | {fmt_p(rank_sum_p(_young, _old))} |")
    mo.md(
        "| condition | median sway area, younger (cm$^2$) | median sway area, older (cm$^2$) | rank-sum p-value |\n"
        "|:---|:---:|:---:|:---:|\n" + "\n".join(_rows)
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The older group's median sway area is larger in every condition, and the p-values are near $0.01$ in three conditions and near $0.08$ in the fourth. With 10 people per group, and sway scales that typically differ by a factor of $e^{0.3} \approx 1.35$ between people of the same group, a factor of $1.8$ between the groups is detectable but far from certain to be detected. A within-person comparison, such as a Romberg quotient, divides out each person's own sway scale and is much more sensitive, which is why the sensory contrasts above are so clear with the same 20 people.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **The effect is built in.** The simulation obeys (F1)–(F3), so it can only show that the measures recover the model, not that the model holds. On the real recordings the same analysis tests it.
    - **Ratios of means.** A Romberg quotient divides two means of three noisy trials. With so few trials a single unusual minute moves it, which is the scatter in the right panel of the figure.
    - **Order and learning.** The real trials were done in a random order, so practice and fatigue add noise but no bias between conditions. The simulation has neither.
    - **Many tests.** This section reports nine p-values on the same 20 people; a few small p-values among many tests can arise by chance.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-further-reading -->
    ## Further Reading

    - @santos2016, *A Public Data Set of Human Balance Evaluations*: the data set, its protocol, and its participants.
    - @collins1993, *Open-Loop and Closed-Loop Control of Posture*: the stabilogram diffusion analysis and its interpretation.
    - @prieto1996, *Measures of Postural Steadiness*: the classical sway measures, including the confidence ellipse area and frequency measures, compared between younger and older adults.
    - @peterka2002, *Sensorimotor Integration in Human Postural Control*: a feedback model of stance in which the weights of the senses change with the conditions.
    - @ernst2002, *Humans Integrate Visual and Haptic Information in a Statistically Optimal Fashion*: evidence for inverse-variance weighting of the senses in perception.
    - @scheidt2005 and @judkins2014: how vision and proprioception combine when people adapt their reaching movements, the same question asked of the arm.
    - @meyer2023 and @meyer2024: sway measured with a chest-worn accelerometer and validated against a force platform, in the laboratory and at home, in people with multiple sclerosis.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch23-sec-summary -->
    ## Summary

    - Standing balance is a **sensor fusion** problem. If the nervous system combines vision with its other senses by the optimal gain and sway scales with the error of the combined estimate, closing the eyes multiplies every measure that scales like a variance by $1 + \eta$ in expectation, where $\eta = \sigma_p^2/\sigma_v^2$. Foam multiplies $\sigma_p^2$ by $\kappa > 1$, so the **Romberg quotient** on foam, $1 + \kappa\eta$, exceeds the one on the firm surface: an interaction of vision and surface that signals sensory re-weighting.
    - The **sway area**, the area of the 95% confidence ellipse of the COP samples, is $5.991\pi\sqrt{\det\mathbf S}$ and scales like a variance; the **path length**, mean velocity, and RMS distance scale like a standard deviation.
    - The **stabilogram diffusion function** is the mean squared displacement against the lag. It grows in proportion to the lag for a random walk and is bounded by $4\sigma^2$ for a **stationary process**, for which it equals $2\sigma^2(1 - \rho(\ell))$. A **first-order autoregressive process** with time constant $\tau$ does both: it spreads like a random walk for lags much shorter than $\tau$ and levels off at $2\sigma^2$ for much longer ones. Its slope on logarithmic axes exceeds $1$ exactly when consecutive displacements are positively correlated.
    - The **diffusion coefficients** and scaling exponents summarize the SDF in a short-term and a long-term region. Scaling the sway multiplies the diffusion coefficients and leaves the exponents and the critical time unchanged.
    - On a simulated cohort that obeys the model, the Romberg quotients of the sway area recover $1 + \eta_i$ and $1 + \kappa_i\eta_i$ with the scatter of three one-minute trials, and the sign test detects the interaction; the between-group comparison of ages is much less sensitive than these within-person contrasts.
    """)
    return


if __name__ == "__main__":
    app.run()
