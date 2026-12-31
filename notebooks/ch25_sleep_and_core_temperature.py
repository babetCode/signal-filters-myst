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
    app_title="25. Sleep and Core Temperature",
    css_file="notebook-styles.css",
)


@app.cell
def frontmatter(mo):
    mo.md(r"""
    <!-- jb-frontmatter
    subtitle: "Separating Sleep from the Circadian Rhythm"
    description: "A rhythm-plus-masking model fitted by least squares separates the cooling effect of sleep from the circadian rhythm in a simulated night of rectal temperature."
    label: ch25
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
    from matplotlib.colors import is_color_like, to_hex, to_rgba

    return Path, dedent, is_color_like, mo, np, plt, to_hex, to_rgba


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

    return IMAGES_DIR, graphic, themed_graphic


@app.cell
def plot_helpers(np):
    # jb: include=false
    def finish(ax):
        ax.grid(visible=True, alpha=0.9, linewidth=0.4)

    def clock_ticks(ax, h0, h1, step=2):
        """Label an axis in hours since midnight of the first day with clock times."""
        _ticks = np.arange(np.ceil(h0 / step) * step, h1 + 1e-9, step)
        ax.set_xticks(_ticks, [f"{int(_t) % 24:02d}:00" for _t in _ticks])

    def clock(hours):
        """Return the clock time hh:mm of a time in hours since midnight."""
        _m = int(round(hours * 60)) % (24 * 60)
        return f"{_m // 60:02d}:{_m % 60:02d}"

    return clock, clock_ticks, finish


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// important | 🔗 **Prerequisites**
    - [Introduction](#intro-sec-exponential-moving-average): the {term}`exponential moving average`, and [Chapter 6](#ch6-lem-ema-weights): the weights it gives to past inputs.
    - [Chapter 11](#ch11-thm-least-squares-line): {term}`least squares`.
    - [Chapter 22](#ch22-sec-filters-in-the-frequency-domain): the {term}`discrete Fourier transform`, {term}`circular convolution` and the [Convolution Theorem](#ch22-thm-convolution-theorem), the {term}`frequency response` and the [Sinusoid Through a Filter corollary](#ch22-cor-a-sinusoid-through-a-filter); the {term}`wavelet transform`, the {term}`scalogram`, and the {term}`cone of influence`.
    - [Appendix C](#appc-thm-properties-of-sine-and-cosine): sine and cosine, and the [Finite Geometric Sum lemma](#appc-lem-finite-geometric-sum).
    - [Appendix D](#appd-thm-completing-the-square-for-matrices): completing the square for matrices, {term}`positive definite` matrices, and {term}`linear independence`.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Core body temperature (CBT) follows a daily rhythm, with its minimum in the early morning, but sleep itself also cools the body. In one night the two effects overlap almost perfectly: the temperature falls after the person falls asleep and also because the hour is late. This special-topics chapter separates them with a filter. We model the effect of sleep as the output of an {term}`exponential moving average` whose input is $1$ while the person sleeps and $0$ while they are awake. For each time constant of that average, the whole model is linear in its other parameters, so {term}`least squares` fits it exactly, and a search over the time constant completes the fit. Subtracting the fitted effect of sleep exposes the daily rhythm, and a {term}`wavelet transform` of what remains shows rhythms tied to the cycles of sleep. On the way we clean the record with medians and smooth it with an average run forward and backward, which we prove does not delay it. We recreate the pipeline on a simulated night modeled on a public sleep data set [@kemp2000; @mourtazaev1995]. No other page depends on this one.

    /// attention | 🗝️ **Key Idea**
    Model the effect of sleep on temperature as $\beta m_k$, where $m_k$ is the exponential moving average, with gain $1/\tau$, of the sleep indicator. For a fixed $\tau$ the model is linear in its other parameters, so least squares fits it exactly; minimizing the residual over $\tau$ completes the fit. Subtracting $\beta m_k$ leaves the daily rhythm that sleep had masked.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-the-sleep-recordings -->
    ## The Sleep Recordings

    The Sleep-EDF Database Expanded on [PhysioNet](https://physionet.org/content/sleep-edfx/1.0.0/) [@kemp2000; @goldberger2000] holds 197 whole-night recordings of sleep. Its 153 *Sleep Cassette* recordings come from a 1987–1991 study of the effects of age on sleep in healthy people aged 25 to 101 [@mourtazaev1995], each recorded at home for about 20 hours. They contain the electrical activity of the brain (the electroencephalogram, EEG) and of the eye and chin muscles, sampled at 100 Hz, and most also contain the rectal temperature, a standard measure of CBT, sampled once per second.

    Technicians divided each recording into 30 s *epochs* and assigned each epoch a stage from the EEG and the other signals, following the rules of Rechtschaffen and Kales: awake (W), rapid-eye-movement sleep (REM), or one of the stages 1 to 4 of non-REM sleep, from light to deep. We merge stages 3 and 4 into one deep stage, as current scoring rules do, and call the stages N1, N2, and N3.

    /// note | 📖 **Definition**
    <u>**Hypnogram**</u>

    The hypnogram of a recording is the {term}`sequence` of sleep stages assigned to its consecutive 30 s epochs.
    ///

    Sleep runs in cycles of about 90 minutes: a descent from N1 through N2 to N3, a return to N2, and a period of REM, with deep sleep concentrated in the early cycles and REM in the later ones. We write $S_k$ for the *sleep indicator* of minute $k$, the fraction of its two epochs that are scored as sleep (any stage but W), so $S_k \in \{0, \frac12, 1\}$.

    This chapter does not ship the recordings. It simulates one night with a stated model (described in [A Simulated Night](#ch25-sec-a-simulated-night)), so that every estimate can be checked against what the simulation built in.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-a-simulated-night -->
    ### A Simulated Night

    The simulated recording starts at 16:10 and lasts 22 h, at one temperature sample per second. The person falls asleep at 23:22 and sleeps through five cycles (the minutes in each stage are in the code), with brief awakenings in the later ones, and wakes for good at 06:37. With $t$ the time of day in hours, the temperature in $^\circ$C at second $k$ is
    $$\begin{aligned}
    T_k &= 37.05 + 0.32\cos\big(2\pi(t - 17)/24\big) - 0.28\,m_k\\
    &\quad + 0.07\,r_k - 0.035\,d_k + 0.35\,x_k + w_k + \text{noise},
    \end{aligned}$$
    where:

    - the cosine is the daily rhythm, with its maximum at 17:00 and its minimum at 05:00;
    - $m_k$ is the exponential moving average, with gain $1/(45 \cdot 60)$ per second (a time constant of 45 min), of the indicator of sleep, so the full effect of sleep is $-0.28\ ^\circ$C;
    - $r_k$ and $d_k$ are the same averages, with time constants of 12 min, of the indicators of REM and of N3, so REM warms the body slightly and deep sleep cools it;
    - $x_k$ is the same average, with a time constant of 20 min, of the indicator of exercise, from 18:05 to 18:40 and from 11:00 to 11:30 the next day;
    - $w_k$ is a slow random drift, with $w_k = 0.9995\,w_{k-1} + 0.0006\,\xi_k$, and the noise is $0.004\,\xi'_k$, where every $\xi_k$ and $\xi'_k$ is a fresh draw from $\mathcal N(0, 1)$, with the random generator seeded with 25.

    Two artifacts of real recordings are added: the probe slips out between 10:40 and 10:56 the next morning, lowering the reading by up to 1.9 $^\circ$C, and the recorder writes the invalid value 30 $^\circ$C from 13:05 to 13:08. The numbers are arbitrary choices that give a realistic night; in particular, the circadian minimum at 05:00 and the masking with $\beta = -0.28\ ^\circ$C and $\tau = 45$ min are what the analysis should recover.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    EPOCH = 30                           # seconds per scored epoch
    STAGES = ["W", "REM", "N1", "N2", "N3"]
    START = 16 * 3600 + 10 * 60          # 16:10, in seconds after midnight
    DURATION = 22 * 3600                 # seconds
    # minutes of N1, N2, N3, N2, REM in each sleep cycle
    CYCLES = [(4, 12, 42, 20, 9), (1, 15, 30, 22, 16), (1, 22, 14, 24, 23),
              (2, 30, 6, 22, 28), (2, 34, 0, 18, 26)]


    def ema(x, alpha, start=None):
        "\"\"Return the exponential moving average of x with gain alpha.

        It starts from start, or from x[0] if start is None.
        "\"\"
        v = float(x[0]) if start is None else float(start)
        out = []
        for xk in np.asarray(x, dtype=float).tolist():
            v += alpha * (xk - v)
            out.append(v)
        return np.array(out)


    def simulate_hypnogram():
        "\"\"Return the stage of every epoch, as an index into STAGES."\"\"
        plan = []
        for i, (n1, n2, n3, n2_late, rem) in enumerate(CYCLES):
            plan += [("N1", n1), ("N2", n2), ("N3", n3)]
            if i > 1:                            # a brief awakening
                plan += [("W", 1), ("N1", 1)]
            plan += [("N2", n2_late), ("REM", rem), ("W", 2.5 if i == 2 else 1)]
        hyp = np.zeros(DURATION // EPOCH, dtype=int)    # awake
        e = (23 * 3600 + 22 * 60 - START) // EPOCH      # asleep at 23:22
        for stage, minutes in plan:
            hyp[e:e + round(2 * minutes)] = STAGES.index(stage)
            e += round(2 * minutes)
        return hyp


    def simulate_temperature(rng, hyp):
        "\"\"Return the rectal temperature (degrees C), once per second."\"\"
        stage = np.repeat(hyp, EPOCH)
        clock = (START + np.arange(DURATION)) / 3600      # hours
        asleep = ema(stage != 0, 1 / 2700, start=0.0)     # tau = 45 min
        rem = ema(stage == 1, 1 / 720, start=0.0)         # tau = 12 min
        deep = ema(stage == 4, 1 / 720, start=0.0)
        exercise = (((clock >= 18 + 5 / 60) & (clock < 18 + 40 / 60))
                    | ((clock >= 35) & (clock < 35.5)))
        heat = ema(exercise, 1 / 1200, start=0.0)          # tau = 20 min
        drift = ema(1.2 * rng.normal(size=DURATION), 0.0005, start=0.0)
        temp = (37.05 + 0.32 * np.cos(2 * np.pi * (clock - 17) / 24)
                - 0.28 * asleep + 0.07 * rem - 0.035 * deep + 0.35 * heat
                + drift + 0.004 * rng.normal(size=DURATION))
        slip = (clock >= 34 + 40 / 60) & (clock < 34 + 56 / 60)
        u = (clock[slip] - clock[slip][0]) / (16 / 60)    # 0 to 1
        temp[slip] -= 1.9 * np.sin(np.pi * u)**0.4        # probe slips out
        temp[(clock >= 37 + 5 / 60) & (clock < 37 + 8 / 60)] = 30.0
        return temp


    hypnogram = simulate_hypnogram()
    temp_1hz = simulate_temperature(np.random.default_rng(25), hypnogram)
    ```
    """)
    return


@app.cell
def simulator(np):
    # jb: include=false
    EPOCH = 30                           # seconds per scored epoch
    STAGES = ["W", "REM", "N1", "N2", "N3"]
    START = 16 * 3600 + 10 * 60          # 16:10, in seconds after midnight
    DURATION = 22 * 3600                 # seconds
    # minutes of N1, N2, N3, N2, REM in each sleep cycle
    CYCLES = [(4, 12, 42, 20, 9), (1, 15, 30, 22, 16), (1, 22, 14, 24, 23),
              (2, 30, 6, 22, 28), (2, 34, 0, 18, 26)]


    def ema(x, alpha, start=None):
        """Return the exponential moving average of x with gain alpha.

        It starts from start, or from x[0] if start is None.
        """
        v = float(x[0]) if start is None else float(start)
        out = []
        for xk in np.asarray(x, dtype=float).tolist():
            v += alpha * (xk - v)
            out.append(v)
        return np.array(out)


    def simulate_hypnogram():
        """Return the stage of every epoch, as an index into STAGES."""
        plan = []
        for i, (n1, n2, n3, n2_late, rem) in enumerate(CYCLES):
            plan += [("N1", n1), ("N2", n2), ("N3", n3)]
            if i > 1:                            # a brief awakening
                plan += [("W", 1), ("N1", 1)]
            plan += [("N2", n2_late), ("REM", rem), ("W", 2.5 if i == 2 else 1)]
        hyp = np.zeros(DURATION // EPOCH, dtype=int)    # awake
        e = (23 * 3600 + 22 * 60 - START) // EPOCH      # asleep at 23:22
        for stage, minutes in plan:
            hyp[e:e + round(2 * minutes)] = STAGES.index(stage)
            e += round(2 * minutes)
        return hyp


    def simulate_temperature(rng, hyp):
        """Return the rectal temperature (degrees C), once per second."""
        stage = np.repeat(hyp, EPOCH)
        clock = (START + np.arange(DURATION)) / 3600      # hours
        asleep = ema(stage != 0, 1 / 2700, start=0.0)     # tau = 45 min
        rem = ema(stage == 1, 1 / 720, start=0.0)         # tau = 12 min
        deep = ema(stage == 4, 1 / 720, start=0.0)
        exercise = (((clock >= 18 + 5 / 60) & (clock < 18 + 40 / 60))
                    | ((clock >= 35) & (clock < 35.5)))
        heat = ema(exercise, 1 / 1200, start=0.0)          # tau = 20 min
        drift = ema(1.2 * rng.normal(size=DURATION), 0.0005, start=0.0)
        temp = (37.05 + 0.32 * np.cos(2 * np.pi * (clock - 17) / 24)
                - 0.28 * asleep + 0.07 * rem - 0.035 * deep + 0.35 * heat
                + drift + 0.004 * rng.normal(size=DURATION))
        slip = (clock >= 34 + 40 / 60) & (clock < 34 + 56 / 60)
        u = (clock[slip] - clock[slip][0]) / (16 / 60)    # 0 to 1
        temp[slip] -= 1.9 * np.sin(np.pi * u)**0.4        # probe slips out
        temp[(clock >= 37 + 5 / 60) & (clock < 37 + 8 / 60)] = 30.0
        return temp


    hypnogram = simulate_hypnogram()
    temp_1hz = simulate_temperature(np.random.default_rng(25), hypnogram)
    return EPOCH, START, STAGES, ema, hypnogram, temp_1hz


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The drift's recursion is an exponential moving average too: $w_k = w_{k-1} + 0.0005\,(1.2\,\xi_k - w_{k-1})$, which is $0.9995\,w_{k-1} + 0.0006\,\xi_k$.

    <!-- label: ch25-sec-cleaning-the-record -->
    ## Cleaning the Record

    A rectal probe produces spikes, slow slips, and dropouts. The first step reduces the record to one value per minute in a way that ignores isolated spikes.

    /// admonition | 📐 **Lemma (Medians Ignore a Minority)**
        attrs: {class: lemma, id: ch25-lem-medians-ignore-a-minority}
    Let $y_1 \le y_2 \le \cdots \le y_n$ be $n$ numbers in increasing order, and let their *median* be $y_{(n+1)/2}$ if $n$ is odd and $\frac12(y_{n/2} + y_{n/2+1})$ if $n$ is even. If fewer than $n/2$ of the numbers are replaced by arbitrary values, the median of the new numbers lies between the smallest and the largest of the numbers that were not replaced.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Let $q < n/2$ numbers be replaced, and let $c_{\min}$ and $c_{\max}$ be the smallest and largest of the $n - q$ others. At most $q$ of the new numbers are below $c_{\min}$, because only replaced ones can be, so the $(q+1)$-th smallest new number is at least $c_{\min}$; likewise the $(q+1)$-th largest is at most $c_{\max}$. The median is the middle number, or the mean of the two middle numbers, and both middle numbers are at least the $(q+1)$-th smallest and at most the $(q+1)$-th largest, because $q + 1 \le n/2 + \frac12$, that is, $q + 1 \le \lceil n/2\rceil$. So the median lies in $[c_{\min}, c_{\max}]$. $\blacksquare$
    ///

    The mean of the same numbers can be moved arbitrarily far by a single replaced value. So the median of each minute's 60 samples ignores a spike lasting less than half a minute. Longer artifacts survive and are removed by rules on the minute medians: a minute is rejected if its median is outside 33–41 $^\circ$C, if it differs by more than 0.3 $^\circ$C from the median of the surrounding 61 minutes, or if it differs by more than 0.12 $^\circ$C from the previous minute (then both minutes are rejected). Every rejected minute also rejects the two minutes on either side, and gaps of up to 90 minutes are filled by linear interpolation.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def minute_medians(x):
        "\"\"Return the median of each whole minute of a record at 1 Hz."\"\"
        return np.median(x[:x.size // 60 * 60].reshape(-1, 60), axis=1)


    def running_median(x, width):
        "\"\"Return the median of the finite values of x within width // 2
        samples of each sample.
        "\"\"
        out = np.full(x.size, np.nan)
        for i in range(x.size):
            seg = x[max(0, i - width // 2):i + width // 2 + 1]
            seg = seg[np.isfinite(seg)]
            if seg.size:
                out[i] = np.median(seg)
        return out


    def clean(raw):
        "\"\"Return the minute medians with the rejected minutes set to NaN."\"\"
        bad = (raw < 33) | (raw > 41)
        kept = np.where(bad, np.nan, raw)
        bad |= np.abs(kept - running_median(kept, 61)) > 0.3
        jump = np.abs(np.diff(kept)) > 0.12
        bad[1:] |= jump
        bad[:-1] |= jump
        padded = bad.copy()
        for s in (1, 2):                         # two minutes either side
            padded[s:] |= bad[:-s]
            padded[:-s] |= bad[s:]
        return np.where(padded, np.nan, raw)


    def fill_gaps(x, max_gap=90):
        "\"\"Return x with its runs of at most max_gap NaNs interpolated."\"\"
        k = np.arange(x.size)
        ok = np.isfinite(x)
        y = np.interp(k, k[ok], x[ok])
        run = np.cumsum(ok)              # a gap's NaNs share their count
        for g in np.unique(run[~ok]):
            gap = ~ok & (run == g)
            if gap.sum() > max_gap:
                y[gap] = np.nan
        return y


    raw_minutes = minute_medians(temp_1hz)
    clean_minutes = clean(raw_minutes)
    filled = fill_gaps(clean_minutes)
    ```
    """)
    return


@app.cell
def cleaning(np, temp_1hz):
    # jb: include=false
    def minute_medians(x):
        """Return the median of each whole minute of a record at 1 Hz."""
        return np.median(x[:x.size // 60 * 60].reshape(-1, 60), axis=1)


    def running_median(x, width):
        """Return the median of the finite values of x within width // 2
        samples of each sample.
        """
        out = np.full(x.size, np.nan)
        for i in range(x.size):
            seg = x[max(0, i - width // 2):i + width // 2 + 1]
            seg = seg[np.isfinite(seg)]
            if seg.size:
                out[i] = np.median(seg)
        return out


    def clean(raw):
        """Return the minute medians with the rejected minutes set to NaN."""
        bad = (raw < 33) | (raw > 41)
        kept = np.where(bad, np.nan, raw)
        bad |= np.abs(kept - running_median(kept, 61)) > 0.3
        jump = np.abs(np.diff(kept)) > 0.12
        bad[1:] |= jump
        bad[:-1] |= jump
        padded = bad.copy()
        for s in (1, 2):                         # two minutes either side
            padded[s:] |= bad[:-s]
            padded[:-s] |= bad[s:]
        return np.where(padded, np.nan, raw)


    def fill_gaps(x, max_gap=90):
        """Return x with its runs of at most max_gap NaNs interpolated."""
        k = np.arange(x.size)
        ok = np.isfinite(x)
        y = np.interp(k, k[ok], x[ok])
        run = np.cumsum(ok)              # a gap's NaNs share their count
        for g in np.unique(run[~ok]):
            gap = ~ok & (run == g)
            if gap.sum() > max_gap:
                y[gap] = np.nan
        return y


    raw_minutes = minute_medians(temp_1hz)
    clean_minutes = clean(raw_minutes)
    filled = fill_gaps(clean_minutes)
    return clean_minutes, filled, raw_minutes


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-smoothing-without-delay -->
    ### Smoothing Without Delay

    To find the time of the lowest temperature, the *nadir*, we smooth the cleaned record. An {term}`exponential moving average` smooths, but it lags behind the signal ([Chapter 6](#ch6-sec-tracking-a-ramp-lag)), which would move the nadir later. Running the same average a second time, backward in time, cancels the lag. To prove this we use the tools of [Chapter 22](#ch22-sec-filters-in-the-frequency-domain) for a record $z_0, \ldots, z_{N-1}$ that repeats every $N$ samples, and write $\mathcal R z$ for the reversed record, $(\mathcal R z)_k := z_{(-k) \bmod N}$.

    /// admonition | 📐 **Theorem (Filtering Forward and Backward)**
        attrs: {class: theorem, id: ch25-thm-filtering-forward-and-backward}
    Let $h$ be a real kernel of length $N$ with {term}`frequency response` $H$, and let $\mathcal F z := h \circledast z$ be its {term}`circular convolution` filter. Then the filter $z \mapsto \mathcal R\mathcal F\mathcal R\mathcal F z$, which filters forward, reverses, filters again, and reverses back, is the circular convolution filter with the real, symmetric, nonnegative frequency response $|H_m|^2$. So it multiplies every {term}`sinusoid` $z_k = A\cos(2\pi mk/N + \varphi)$, $0 < m < N/2$, by $|H_m|^2$ without shifting it.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    For a real record $y$ with DFT $Y$, the substitution $j = (-k) \bmod N$, which permutes $\{0, \ldots, N - 1\}$, gives the DFT of $\mathcal R y$ as $\sum_k y_{(-k)\bmod N}e^{-2\pi i mk/N} = \sum_j y_je^{2\pi i mj/N} = \overline{Y_m}$, using $e^{2\pi i m N/N} = 1$ and part 1 of the [Properties of the Complex Exponential lemma](#ch22-lem-properties-of-the-complex-exponential). By the [Convolution Theorem](#ch22-thm-convolution-theorem), $\mathcal Fz$ has DFT $H_mZ_m$; reversing it gives $\overline{H_m}\,\overline{Z_m}$; filtering gives $H_m\overline{H_m}\,\overline{Z_m} = |H_m|^2\overline{Z_m}$; and reversing again gives $|H_m|^2Z_m$, since $|H_m|^2$ is real. All four steps keep records real. So the composite maps $Z_m$ to $|H_m|^2Z_m$, which by the Convolution Theorem and [DFT Inversion](#ch22-thm-dft-inversion) is the circular convolution filter whose kernel has DFT $|H_m|^2$. That response is real and nonnegative, and symmetric because $H_{(N-m)\bmod N} = \overline{H_m}$ for the real kernel $h$ ([Real Records lemma](#ch22-lem-real-records)). The last statement is the [Sinusoid Through a Filter corollary](#ch22-cor-a-sinusoid-through-a-filter). $\blacksquare$
    ///

    The exponential moving average with gain $\alpha$ gives the input $j$ samples back the weight $\alpha(1-\alpha)^j$ ([EMA Weights lemma](#ch6-lem-ema-weights)). Wrapped around a record of length $N$, these weights form the kernel $h_j = \alpha(1 - \alpha)^j/\big(1 - (1-\alpha)^N\big)$, $j = 0, \ldots, N - 1$, whose frequency response follows from the [Finite Geometric Sum lemma](#appc-lem-finite-geometric-sum): with $q := (1 - \alpha)e^{-2\pi i m/N}$ and $q^N = (1 - \alpha)^N$,
    $$H_m = \frac{\alpha}{1 - (1-\alpha)^N}\sum_{j=0}^{N-1}q^j = \frac{\alpha}{1 - (1 - \alpha)e^{-2\pi i m/N}}.$$
    Its squared modulus at the period $P = N/m$ samples is
    $$|H_m|^2 = \frac{\alpha^2}{1 - 2(1 - \alpha)\cos(2\pi/P) + (1 - \alpha)^2},$$
    which is $1$ for very long periods and falls toward $\alpha^2/(2 - \alpha)^2$ for periods near two samples. We use $\alpha = 0.2$ per minute: the forward-and-backward average keeps at least 90% of the amplitude of rhythms with periods longer than about 84 min, half at a period of 28 min, and less at shorter periods. The average run over the record from its first sample is not exactly the circular filter, because it starts from the first value instead of wrapping around; by the EMA Weights lemma the difference is weighted by $(1 - \alpha)^k$, below $10^{-9}$ after 100 minutes, so the theorem applies away from the two ends of the record.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def forward_backward_ema(x, alpha):
        "\"\"Return the EMA of x run forward and then backward."\"\"
        return ema(ema(x, alpha)[::-1], alpha)[::-1]


    smooth = forward_backward_ema(filled, 0.2)
    ```
    """)
    return


@app.cell
def smoothing(ema, filled):
    # jb: include=false
    def forward_backward_ema(x, alpha):
        """Return the EMA of x run forward and then backward."""
        return ema(ema(x, alpha)[::-1], alpha)[::-1]


    smooth = forward_backward_ema(filled, 0.2)
    return (smooth,)


@app.cell
def night_summary(EPOCH, START, clean_minutes, hypnogram, np, smooth):
    # jb: include=false
    N_MIN = smooth.size
    HOURS = (START + 60 * (np.arange(N_MIN) + 0.5)) / 3600       # hours since midnight of day 1
    SLEEP = (hypnogram != 0).reshape(N_MIN, 60 // EPOCH).mean(axis=1)
    STAGE_MIN = hypnogram[:: 60 // EPOCH]                        # the stage at the start of each minute
    _asleep = np.flatnonzero(SLEEP > 0)
    MAIN_SLEEP = (_asleep[0], _asleep[-1] + 1)                   # the main sleep period, in minutes
    VALID = np.isfinite(clean_minutes)
    _inner = np.where(VALID[60:-60], smooth[60:-60], np.nan)
    NADIR = 60 + int(np.nanargmin(_inner))
    return HOURS, MAIN_SLEEP, NADIR, N_MIN, SLEEP, STAGE_MIN, VALID


@app.cell(hide_code=True)
def _(HOURS, MAIN_SLEEP, NADIR, VALID, clock, mo, smooth):
    mo.md(
        f"Of the {VALID.size} minutes, {VALID.size - VALID.sum()} are rejected, all around the slipped probe and the "
        f"invalid values. The smoothed temperature reaches its nadir of {smooth[NADIR]:.2f} $^\\circ$C at "
        f"{clock(HOURS[NADIR])}, {(NADIR - MAIN_SLEEP[0]) / 60:.1f} h after sleep onset at {clock(HOURS[MAIN_SLEEP[0]])} "
        f"and {60 * (HOURS[NADIR] - 29):.0f} minutes after the 05:00 minimum of the simulated daily rhythm."
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The figure shows the hypnogram and the temperature over the whole recording: the minute medians (gray), the rejected minutes (crosses), and the smoothed record (orange) with its nadir. The temperature falls steeply after sleep onset, while the clock's rhythm is still falling slowly, and the nadir comes after the rhythm's minimum: by the time of the nadir, sleep and the hour together hold the temperature down.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/ch25_night.svg" class="graphic" alt="Two panels sharing a time axis from 16:00 to 14:00 the next day. Top: the hypnogram, with five sleep cycles between 23:22 and 06:37 descending from N1 to N3 and returning to REM, deep sleep in the early cycles and long REM periods in the later ones. Bottom: rectal temperature, minute medians in gray and the smoothed record in orange, rising to a peak in the late afternoon, falling steeply after sleep onset to a nadir near 05:40, and rising after waking; crosses mark the rejected minutes around a dip at 10:40 and a dropout at 13:05." />
    """)
    return


@app.cell
def make_night_fig(
    HOURS,
    IMAGES_DIR,
    NADIR,
    STAGE_MIN,
    VALID,
    clock_ticks,
    finish,
    np,
    plt,
    raw_minutes,
    smooth,
):
    # jb: include=false
    _fig, (_a1, _a2) = plt.subplots(2, 1, figsize=(9.5, 5.4), sharex=True, gridspec_kw=dict(height_ratios=[1, 2]))
    _order = {0: 4, 1: 3, 2: 2, 3: 1, 4: 0}                      # W top, then REM, N1, N2, N3
    _level = np.array([_order[_s] for _s in STAGE_MIN])
    _a1.step(HOURS, _level, where="post", color="C0", lw=0.9)
    _rem = STAGE_MIN == 1
    _a1.plot(np.where(_rem, HOURS, np.nan), np.where(_rem, _level, np.nan), color="C3", lw=3)
    _a1.set_yticks(range(5), ["N3", "N2", "N1", "REM", "W"])
    _a1.set_title("hypnogram (REM thick) and rectal temperature", style="italic")
    _ok = np.clip(raw_minutes, 34, 38.5)
    _a2.plot(HOURS, np.where(VALID, raw_minutes, np.nan), color="0.6", lw=0.8, label="minute medians")
    _a2.plot(HOURS[~VALID], _ok[~VALID], "x", color="C3", ms=4, label="rejected (clipped to the axis)")
    _a2.plot(HOURS, smooth, color="C1", lw=1.6, label="smoothed")
    _a2.plot([HOURS[NADIR]], [smooth[NADIR]], "o", color="C1", ms=7, mec="black", label="nadir")
    _a2.set_ylim(35.9, 37.7)
    _a2.set_ylabel(r"temperature ($^\circ$C)")
    _a2.legend(fontsize=8, loc="upper right", ncol=2)
    clock_ticks(_a2, HOURS[0], HOURS[-1])
    _a2.set_xlim(HOURS[0], HOURS[-1])
    for _a in (_a1, _a2):
        finish(_a)
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "ch25_night.svg")
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-a-model-of-rhythm-and-masking -->
    ## A Model of Rhythm and Masking

    Chronobiology distinguishes a body's internal clock from the effects of what the body is doing.

    /// note | 📖 **Definition**
    <u>**Masking**</u>

    Masking is a change in a measured physiological variable that is caused by behavior or by the environment, such as sleep, exercise, or light, rather than by the body's internal clock, and that hides part of the clock's rhythm in the variable.
    ///

    The clock's part is modeled by a cosine with a period of 24 h [@cornelissen2014].

    /// note | 📖 **Definition**
    <u>**Cosinor**</u>

    The cosinor with period $24$ h is the {term}`function` $c(t) = M + a\cos\omega t + b\sin\omega t$ of the time of day $t$ in hours, with $\omega := 2\pi/24$ rad/h and real parameters $M$, $a$, and $b$. $M$ is its *mesor*.
    ///

    /// admonition | 📐 **Lemma (Amplitude and Phase of a Cosinor)**
        attrs: {class: lemma, id: ch25-lem-amplitude-and-phase-of-a-cosinor}
    If $(a, b) \ne (0, 0)$, let $A := \sqrt{a^2 + b^2}$ and let $\phi$ be a time with $\cos\omega\phi = a/A$ and $\sin\omega\phi = b/A$. Then $a\cos\omega t + b\sin\omega t = A\cos\omega(t - \phi)$ for every $t$. So the cosinor oscillates between $M - A$ and $M + A$, with its maxima at the times $\phi + 24n$ and its minima at $\phi + 12 + 24n$, $n \in \mathbb Z$.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    Such a $\phi$ exists because $(a/A)^2 + (b/A)^2 = 1$ ([Appendix C: Sine and Cosine](#appc-sec-sine-and-cosine)). The angle-difference formula ([Properties of Sine and Cosine](#appc-thm-properties-of-sine-and-cosine)) gives $A\cos(\omega t - \omega\phi) = A\cos\omega t\cos\omega\phi + A\sin\omega t\sin\omega\phi = a\cos\omega t + b\sin\omega t$. The cosine is $1$ exactly at the multiples of $2\pi$ and $-1$ exactly at the odd multiples of $\pi$, and $\omega\cdot 12 = \pi$. $\blacksquare$
    ///

    We call $A$ the *amplitude*, $\phi$ (modulo 24 h) the *acrophase*, and $\phi + 12$ the time of the rhythm's minimum.

    The effect of sleep builds up after sleep onset and fades after waking. We model it by the simplest {term}`filter` with this behavior, the {term}`exponential moving average` of the sleep indicator with gain $1/\tau$:
    $$m_k = m_{k-1} + \frac{1}{\tau}\big(S_k - m_{k-1}\big)$$
    for every minute $k = 0, 1, \ldots$ of the record, starting from $m_{-1} := 0$, where $\tau > 1$ is a time in minutes. We call $m_k$ the *masking state* and $\tau$ its *time constant*.

    /// admonition | 📐 **Lemma (Masking State After Sleep Onset)**
        attrs: {class: lemma, id: ch25-lem-masking-state-after-sleep-onset}
    If $m_{k_0} = 0$ and $S_k = 1$ for $k_0 < k \le k_0 + j$, then $m_{k_0 + j} = 1 - (1 - 1/\tau)^j$. In particular, $m$ covers the fraction $1 - (1 - 1/\tau)^{\tau} > 1 - e^{-1} \approx 0.63$ of the way to $1$ within $\tau$ minutes of sleep, whenever $\tau$ is a whole number.
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    The recursion gives $1 - m_k = (1 - 1/\tau)(1 - m_{k-1})$ while $S_k = 1$, so $1 - m_{k_0 + j} = (1 - 1/\tau)^j(1 - m_{k_0}) = (1 - 1/\tau)^j$. For the bound, $\ln(1 - x) < -x$ for $0 < x < 1$ (the {term}`function` $x \mapsto \ln(1-x) + x$ is $0$ at $0$ and has the negative {term}`derivative` $1 - 1/(1-x)$), so $(1 - 1/\tau)^\tau = e^{\tau\ln(1 - 1/\tau)} < e^{-1}$. $\blacksquare$
    ///

    The full model of the cleaned minute medians $z_k$, at the times $t_k$, is
    $$z_k = M + a\cos\omega t_k + b\sin\omega t_k + \beta\,m_k(\tau) + e_k,$$
    where $\beta$, in $^\circ$C, is the full effect of sleep and $e_k$ collects everything the model leaves out. The time constant enters $m_k(\tau)$ nonlinearly, but for a fixed $\tau$ the model is linear in $\boldsymbol\theta := [M, a, b, \beta]^\top$: $\mathbf z = \mathbf X_\tau\boldsymbol\theta + \mathbf e$, where the four columns of $\mathbf X_\tau$ hold $1$, $\cos\omega t_k$, $\sin\omega t_k$, and $m_k(\tau)$. The [Least-Squares Line theorem](#ch11-thm-least-squares-line) of Chapter 11 fits two parameters; the same idea fits any number.

    /// admonition | 📐 **Theorem (Linear Least Squares)**
        attrs: {class: theorem, id: ch25-thm-linear-least-squares}
    Let $\mathbf X \in \mathbb R^{n \times p}$ have {term}`linearly independent <linear independence>` columns and $\mathbf z \in \mathbb R^n$. Then $J(\boldsymbol\theta) := \lVert\mathbf z - \mathbf X\boldsymbol\theta\rVert^2$ has exactly one minimizer,
    $$\hat{\boldsymbol\theta} = (\mathbf X^\top\mathbf X)^{-1}\mathbf X^\top\mathbf z.$$
    ///

    /// admonition | ✍️ **Proof**
        attrs: {class: proof}
    For $\mathbf v \ne \mathbf 0$, $\mathbf X\mathbf v \ne \mathbf 0$ by linear independence, so $\mathbf v^\top\mathbf X^\top\mathbf X\mathbf v = \lVert\mathbf X\mathbf v\rVert^2 > 0$: $\mathbf S := \mathbf X^\top\mathbf X$ is {term}`positive definite`. Expanding, $J(\boldsymbol\theta) = \mathbf z^\top\mathbf z - \boldsymbol\theta^\top\mathbf X^\top\mathbf z - \mathbf z^\top\mathbf X\boldsymbol\theta + \boldsymbol\theta^\top\mathbf S\boldsymbol\theta$, which is the function $f$ of the [Completing the Square for Matrices theorem](#appd-thm-completing-the-square-for-matrices), with $m = 1$, the row vector $\boldsymbol\theta^\top$ in the role of $\mathbf X$, $\mathbf M := \mathbf z^\top\mathbf X$, and $\mathbf C := \mathbf z^\top\mathbf z$. For a $1 \times 1$ matrix the trace is the matrix itself, so by part 2 of that theorem $J$ is minimized exactly at $\boldsymbol\theta^\top = \mathbf M\mathbf S^{-1} = \mathbf z^\top\mathbf X(\mathbf X^\top\mathbf X)^{-1}$, whose transpose is the formula, since $\mathbf S$ is symmetric. $\blacksquare$
    ///

    So for each $\tau$ on a grid we compute $\hat{\boldsymbol\theta}(\tau)$ and its residual sum of squares $\operatorname{RSS}(\tau) := J\big(\hat{\boldsymbol\theta}(\tau)\big)$, and we take the $\tau$ with the smallest $\operatorname{RSS}$. The pair $\big(\hat\tau, \hat{\boldsymbol\theta}(\hat\tau)\big)$ then minimizes the sum of squares over all parameters with $\tau$ on the grid, because for each $\tau$ no $\boldsymbol\theta$ does better than $\hat{\boldsymbol\theta}(\tau)$. The grid runs from 5 to 240 min in steps of 5 min. Rejected minutes are left out of the fit, and the masking state is computed from the hypnogram at every minute.

    Adding parameters can only lower the residual sum of squares, so to ask whether the masking term is worth its two extra parameters, $\beta$ and $\tau$, we compare the models by the *Bayesian information criterion* (BIC), $n\ln(\operatorname{RSS}/n) + p\ln n$ for a model with $p$ parameters fitted to $n$ values, of which the smaller is preferred [@schwarz1978]. The cosinor alone has $p = 3$; the model with masking has $p = 5$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    OMEGA = 2 * np.pi / 24              # rad/h: a 24 h rhythm
    TAU_GRID = np.arange(5, 245, 5)     # time constants (min)


    def design(hours, sleep, tau=None):
        "\"\"Return the columns 1, cos, sin, and (if tau) the masking state."\"\"
        cols = [np.ones_like(hours), np.cos(OMEGA * hours),
                np.sin(OMEGA * hours)]
        if tau is not None:
            cols.append(ema(sleep, 1 / tau, start=0.0))
        return np.column_stack(cols)


    def least_squares(X, z):
        "\"\"Return theta_hat and the residual sum of squares."\"\"
        theta = np.linalg.solve(X.T @ X, X.T @ z)
        return theta, np.sum((z - X @ theta)**2)


    def fit_masking(hours, sleep, z):
        "\"\"Return RSS(tau) on TAU_GRID, the best tau, and its theta_hat."\"\"
        ok = np.isfinite(z)
        rss = np.array([least_squares(design(hours, sleep, tau)[ok],
                                      z[ok])[1] for tau in TAU_GRID])
        best = int(TAU_GRID[np.argmin(rss)])
        theta, _ = least_squares(design(hours, sleep, best)[ok], z[ok])
        return rss, best, theta


    def amplitude_and_minimum(a, b):
        "\"\"Return the amplitude and the time of the minimum (h) of
        a cos(OMEGA t) + b sin(OMEGA t).
        "\"\"
        acrophase = (np.arctan2(b, a) / OMEGA) % 24
        return np.hypot(a, b), (acrophase + 12) % 24


    def bic(rss, n, p):
        "\"\"Return the Bayesian information criterion."\"\"
        return n * np.log(rss / n) + p * np.log(n)


    rss_grid, tau_hat, theta_hat = fit_masking(HOURS, SLEEP, clean_minutes)
    ok = np.isfinite(clean_minutes)
    theta_cos, rss_cos = least_squares(design(HOURS, SLEEP)[ok],
                                       clean_minutes[ok])
    ```
    """)
    return


@app.cell
def model(HOURS, SLEEP, clean_minutes, ema, np):
    # jb: include=false
    OMEGA = 2 * np.pi / 24              # rad/h: a 24 h rhythm
    TAU_GRID = np.arange(5, 245, 5)     # time constants (min)


    def design(hours, sleep, tau=None):
        """Return the columns 1, cos, sin, and (if tau) the masking state."""
        cols = [np.ones_like(hours), np.cos(OMEGA * hours),
                np.sin(OMEGA * hours)]
        if tau is not None:
            cols.append(ema(sleep, 1 / tau, start=0.0))
        return np.column_stack(cols)


    def least_squares(X, z):
        """Return theta_hat and the residual sum of squares."""
        theta = np.linalg.solve(X.T @ X, X.T @ z)
        return theta, np.sum((z - X @ theta)**2)


    def fit_masking(hours, sleep, z):
        """Return RSS(tau) on TAU_GRID, the best tau, and its theta_hat."""
        ok = np.isfinite(z)
        rss = np.array([least_squares(design(hours, sleep, tau)[ok],
                                      z[ok])[1] for tau in TAU_GRID])
        best = int(TAU_GRID[np.argmin(rss)])
        theta, _ = least_squares(design(hours, sleep, best)[ok], z[ok])
        return rss, best, theta


    def amplitude_and_minimum(a, b):
        """Return the amplitude and the time of the minimum (h) of
        a cos(OMEGA t) + b sin(OMEGA t).
        """
        acrophase = (np.arctan2(b, a) / OMEGA) % 24
        return np.hypot(a, b), (acrophase + 12) % 24


    def bic(rss, n, p):
        """Return the Bayesian information criterion."""
        return n * np.log(rss / n) + p * np.log(n)


    rss_grid, tau_hat, theta_hat = fit_masking(HOURS, SLEEP, clean_minutes)
    ok = np.isfinite(clean_minutes)
    theta_cos, rss_cos = least_squares(design(HOURS, SLEEP)[ok],
                                       clean_minutes[ok])
    return (
        TAU_GRID,
        amplitude_and_minimum,
        bic,
        design,
        least_squares,
        ok,
        rss_cos,
        rss_grid,
        tau_hat,
        theta_cos,
        theta_hat,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The table compares the cosinor alone with the model with masking, and both with the values the simulation built in.
    """)
    return


@app.cell(hide_code=True)
def _(amplitude_and_minimum, bic, clock, mo, ok, rss_cos, rss_grid, tau_hat, theta_cos, theta_hat):
    _n = int(ok.sum())
    _A0, _min0 = amplitude_and_minimum(theta_cos[1], theta_cos[2])
    _A1, _min1 = amplitude_and_minimum(theta_hat[1], theta_hat[2])
    _rows = [
        f"| amplitude $A$ ($^\\circ$C) | {_A0:.3f} | {_A1:.3f} | 0.32 |",
        f"| time of the rhythm's minimum | {clock(_min0)} | {clock(_min1)} | 05:00 |",
        f"| effect of sleep $\\beta$ ($^\\circ$C) | | {theta_hat[3]:.3f} | -0.28 |",
        f"| time constant $\\tau$ (min) | | {tau_hat} | 45 |",
        f"| residual RMS ($^\\circ$C) | {(rss_cos / _n) ** 0.5:.4f} | {(rss_grid.min() / _n) ** 0.5:.4f} | |",
        f"| BIC | {bic(rss_cos, _n, 3):.0f} | {bic(rss_grid.min(), _n, 5):.0f} | |",
    ]
    mo.md("| | cosinor alone | with masking | simulated |\n|:---|:---:|:---:|:---:|\n" + "\n".join(_rows))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The cosinor alone has to explain the night's drop with the daily rhythm, so it overstates the amplitude by about half and puts the minimum about half an hour early. With the masking term, the amplitude and the time of the minimum come close to the simulated values, the time constant that minimizes the residual sum of squares is the simulated one, and the effect of sleep is recovered roughly; the residual RMS falls, and the BIC prefers the model with masking by a wide margin. The estimates are not exact because the simulation contains effects the model leaves out: the warming in REM, the cooling in deep sleep, the exercise, and the drift. The difference between the two amplitudes is the part of the night's drop that sleep explains.

    <!-- label: ch25-sec-interactive-choosing-the-time-constant -->
    ### Interactive: Choosing the Time Constant

    The slider sets the time constant $\tau$. The top panel shows the cleaned minute medians (gray), the least-squares fit of the full model for that $\tau$ (orange), and its cosinor part alone (dashed); the middle panel shows the fitted masking term $\hat\beta\,m_k(\tau)$, with the main sleep period shaded; the bottom panel shows $\operatorname{RSS}(\tau)$ over the whole grid, with the chosen $\tau$ marked. Move $\tau$ away from the minimum of $\operatorname{RSS}$ in both directions, and watch how the fitted effect of sleep and the time of the rhythm's minimum change to compensate.
    """)
    return


@app.cell(hide_code=True)
def _(TAU_GRID, mo, tau_hat):
    tau_choice = mo.ui.slider(steps=[int(_t) for _t in TAU_GRID], value=tau_hat, label=r"time constant $\tau$ (min)",
                              show_value=True)
    return (tau_choice,)


@app.cell(hide_code=True)
def _(
    HOURS,
    MAIN_SLEEP,
    SLEEP,
    TAU_GRID,
    amplitude_and_minimum,
    clean_minutes,
    clock,
    clock_ticks,
    design,
    finish,
    graphic,
    least_squares,
    mo,
    np,
    ok,
    plt,
    rss_grid,
    tau_choice,
):
    _tau = int(tau_choice.value)
    _X = design(HOURS, SLEEP, _tau)
    _theta, _rss = least_squares(_X[ok], clean_minutes[ok])
    _fit = _X @ _theta
    _circ = _X[:, :3] @ _theta[:3]
    _A, _tmin = amplitude_and_minimum(_theta[1], _theta[2])
    _fig, (_a1, _a2, _a3) = plt.subplots(3, 1, figsize=(9.5, 7.2), gridspec_kw=dict(height_ratios=[2, 1, 1.3]))
    for _a in (_a1, _a2):
        _a.axvspan(HOURS[MAIN_SLEEP[0]], HOURS[MAIN_SLEEP[1] - 1], color="0.5", alpha=0.18, lw=0)
    _a1.plot(HOURS, clean_minutes, color="0.6", lw=0.8, label="cleaned minute medians")
    _a1.plot(HOURS, _fit, color="C1", lw=1.6, label="model fit")
    _a1.plot(HOURS, _circ, color="C1", lw=1.2, ls="--", label="cosinor part")
    _a1.set_ylim(35.9, 37.7)
    _a1.set_ylabel(r"temperature ($^\circ$C)")
    _a1.legend(fontsize=8, loc="upper right", ncol=3)
    _a2.plot(HOURS, _theta[3] * _X[:, 3], color="C0", lw=1.4)
    _a2.set_ylim(-0.45, 0.05)
    _a2.set_ylabel(r"$\hat\beta\,m_k$ ($^\circ$C)")
    for _a in (_a1, _a2):
        clock_ticks(_a, HOURS[0], HOURS[-1])
        _a.set_xlim(HOURS[0], HOURS[-1])
    _a3.plot(TAU_GRID, rss_grid, color="C0", lw=1.4, marker="o", ms=3)
    _a3.plot([_tau], [_rss], "o", color="C1", ms=8)
    _a3.set_xlabel(r"time constant $\tau$ (min)")
    _a3.set_ylabel(r"RSS ($^\circ$C$^2$)")
    _a1.set_title(rf"$\tau = {_tau}$ min", style="italic")
    for _a in (_a1, _a2, _a3):
        finish(_a)
    _fig.tight_layout()
    _txt = mo.md(
        rf"$\hat\beta = {_theta[3]:.3f}\ ^\circ$C, amplitude $A = {_A:.3f}\ ^\circ$C, minimum of the rhythm at "
        rf"{clock(_tmin)}, $\operatorname{{RSS}} = {_rss:.3f}\ ^\circ\text{{C}}^2$."
    )
    _out = mo.vstack([tau_choice, graphic(_fig), _txt])
    plt.close(_fig)
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A short time constant makes the masking state jump at sleep onset and waking; a long one spreads it over hours, where it starts to imitate the daily rhythm, and the cosinor's amplitude and phase shift to compensate. In a record shorter than one daily cycle, the two terms are partly interchangeable, which is why the estimates of $\beta$ and $\tau$ are only rough.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Less than one cycle.** A 22 h record does not contain a full daily cycle of the clock, so the cosinor and the masking term can partly stand in for each other; recordings over several days separate them better.
    - **A linear, first-order effect.** The model lets sleep act through one exponential moving average with one gain. Real thermoregulation also acts through blood flow to the skin, posture, and activity, and a long $\tau$ can absorb a slow drift instead of an effect of sleep.
    - **Correlated residuals.** The BIC assumes residuals that are independent across minutes. The simulated drift and real physiology make them correlated, so the BIC overstates the evidence for the more complex model, here and in real recordings.
    - **Other masking.** Exercise and meals heat the body too; the simulated exercise bouts are left in the residual.
    - **The hypnogram is an input.** Errors in the scored stages, or in an automatic sleep–wake classification used in their place, enter the masking state directly.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-rhythms-within-the-night -->
    ## Rhythms Within the Night

    The residual $z_k - \big(\hat M + \hat a\cos\omega t_k + \hat b\sin\omega t_k + \hat\beta m_k(\hat\tau)\big)$ is what neither the clock nor the masking explains. To ask whether it oscillates with the cycles of sleep, we compute its {term}`wavelet transform` with the Morse wavelet of [Chapter 22](#ch22-sec-the-wavelet-transform) ($\beta = 5$ and $\gamma = 3$, unrelated to the effect of sleep $\beta$ above), on the periods $P_j = 20 \cdot 2^{j/10}$ min for $j = 0, \ldots, 40$, from 20 min to 320 min, after filling the rejected minutes by interpolation. By the [Amplitude Recovery theorem](#ch22-thm-amplitude-recovery), the modulus $|W_P[k]|$ estimates the amplitude, in $^\circ$C, of the part of the residual whose period is near $P$ at minute $k$. We average it over the minutes of the main sleep period and over the minutes outside it, excluding the {term}`cone of influence`, and compare the two time-averaged spectra.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    BETA, GAMMA = 5.0, 3.0              # the Morse parameters of Chapter 22
    PERIODS_MIN = 20 * 2.0 ** (np.arange(41) / 10)   # 20 to 320 min


    def morse_response(omega, beta=BETA, gamma=GAMMA):
        "\"\"Return the frequency-domain generalized Morse wavelet Psi(omega)."\"\"
        a = 2 * (np.e * gamma / beta) ** (beta / gamma)
        w = np.maximum(omega, 0.0)
        return np.where(omega > 0, a * w**beta * np.exp(-(w**gamma)), 0.0)


    def wavelet_transform(z, periods, beta=BETA, gamma=GAMMA):
        "\"\"Return W[j, k], the coefficients W_P[k] of the record z.

        Here P = periods[j], in samples.
        "\"\"
        N = z.size
        m = np.arange(N)
        inside = (m > 0) & (2 * m < N)          # the components 0 < m < N/2
        omega_p = (beta / gamma) ** (1 / gamma)
        Z = np.fft.fft(z)
        return np.stack([np.fft.ifft(np.where(inside, morse_response(
            omega_p * P * m / N, beta, gamma), 0.0) * Z) for P in periods])


    def coi_halfwidth(P, N):
        "\"\"Return w_P in samples, the half-width of the cone of influence."\"\"
        m = np.arange(N)
        inside = (m > 0) & (2 * m < N)
        omega_p = (BETA / GAMMA) ** (1 / GAMMA)
        kernel = np.abs(np.fft.ifft(np.where(
            inside, morse_response(omega_p * P * m / N), 0.0)))
        dist = np.minimum(np.arange(N), N - np.arange(N))
        return dist[kernel >= np.exp(-2) * kernel.max()].max()
    ```
    """)
    return


@app.cell
def wavelets(np):
    # jb: include=false
    BETA, GAMMA = 5.0, 3.0              # the Morse parameters of Chapter 22
    PERIODS_MIN = 20 * 2.0 ** (np.arange(41) / 10)   # 20 to 320 min


    def morse_response(omega, beta=BETA, gamma=GAMMA):
        """Return the frequency-domain generalized Morse wavelet Psi(omega)."""
        a = 2 * (np.e * gamma / beta) ** (beta / gamma)
        w = np.maximum(omega, 0.0)
        return np.where(omega > 0, a * w**beta * np.exp(-(w**gamma)), 0.0)


    def wavelet_transform(z, periods, beta=BETA, gamma=GAMMA):
        """Return W[j, k], the coefficients W_P[k] of the record z.

        Here P = periods[j], in samples.
        """
        N = z.size
        m = np.arange(N)
        inside = (m > 0) & (2 * m < N)          # the components 0 < m < N/2
        omega_p = (beta / gamma) ** (1 / gamma)
        Z = np.fft.fft(z)
        return np.stack([np.fft.ifft(np.where(inside, morse_response(
            omega_p * P * m / N, beta, gamma), 0.0) * Z) for P in periods])


    def coi_halfwidth(P, N):
        """Return w_P in samples, the half-width of the cone of influence."""
        m = np.arange(N)
        inside = (m > 0) & (2 * m < N)
        omega_p = (BETA / GAMMA) ** (1 / GAMMA)
        kernel = np.abs(np.fft.ifft(np.where(
            inside, morse_response(omega_p * P * m / N), 0.0)))
        dist = np.minimum(np.arange(N), N - np.arange(N))
        return dist[kernel >= np.exp(-2) * kernel.max()].max()

    return PERIODS_MIN, coi_halfwidth, wavelet_transform


@app.cell
def residual_spectra(
    HOURS,
    MAIN_SLEEP,
    N_MIN,
    PERIODS_MIN,
    SLEEP,
    VALID,
    coi_halfwidth,
    design,
    filled,
    np,
    tau_hat,
    theta_hat,
    wavelet_transform,
):
    # jb: include=false
    COI = np.array([coi_halfwidth(_P, N_MIN) for _P in PERIODS_MIN])
    _k = np.arange(N_MIN)
    OUTSIDE_COI = (_k[None, :] >= COI[:, None]) & (_k[None, :] < N_MIN - COI[:, None])
    IN_MAIN = (_k >= MAIN_SLEEP[0]) & (_k < MAIN_SLEEP[1])
    WAVELET_INPUTS = {
        "model residual": filled - design(HOURS, SLEEP, tau_hat) @ theta_hat,
        "temperature minus a straight line": filled - np.polyval(np.polyfit(_k, filled, 1), _k),
    }

    def time_averaged(amplitude, minutes):
        """Return the mean of |W| over the given minutes outside the cone of influence, per period."""
        _sel = OUTSIDE_COI & minutes[None, :] & VALID[None, :]
        return np.array([amplitude[_j][_sel[_j]].mean() if _sel[_j].sum() >= 60 else np.nan
                         for _j in range(PERIODS_MIN.size)])

    SPECTRA = {}
    for _name, _z in WAVELET_INPUTS.items():
        _A = np.abs(wavelet_transform(_z, PERIODS_MIN))
        SPECTRA[_name] = (_A, time_averaged(_A, IN_MAIN), time_averaged(_A, ~IN_MAIN))
    return COI, SPECTRA, WAVELET_INPUTS


@app.cell(hide_code=True)
def _(PERIODS_MIN, SPECTRA, mo, np):
    _A, _sleep, _wake = SPECTRA["model residual"]
    _j = int(np.nanargmax(_sleep))
    _band = (PERIODS_MIN >= 60) & (PERIODS_MIN <= 150)
    mo.md(
        f"During the main sleep period, the time-averaged amplitude of the residual peaks at a period of "
        f"{PERIODS_MIN[_j]:.0f} min, at {_sleep[_j]:.3f} $^\\circ$C; outside it, the amplitude in the same band of "
        f"60–150 min averages {np.nanmean(_wake[_band]):.3f} $^\\circ$C, against {np.nanmean(_sleep[_band]):.3f} "
        f"$^\\circ$C asleep, and it stays near that level out to the longest periods."
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-interactive-the-residual-scalogram -->
    ### Interactive: The Residual Scalogram

    Choose what the wavelet transform is applied to: the residual of the model with masking, or the temperature with only a straight line removed. The top panel shows the chosen record with the main sleep period shaded; the middle panel shows its {term}`scalogram`, $|W_P[k]|$ against time and period, with the cone of influence shaded white and the band of 60–150 min marked by dashed lines; the bottom panel shows the two time-averaged spectra, over the main sleep period and outside it. With the residual, look for the band near 90 min during sleep, set by the REM periods that the simulation made slightly warmer, and for the broad bursts at the times of the simulated exercise. With only a line removed, the drop at sleep onset and the daily rhythm dominate every long period.
    """)
    return


@app.cell(hide_code=True)
def _(WAVELET_INPUTS, mo):
    wavelet_input = mo.ui.radio(options=list(WAVELET_INPUTS), value="model residual", label="wavelet input",
                                inline=True)
    return (wavelet_input,)


@app.cell(hide_code=True)
def _(
    COI,
    HOURS,
    MAIN_SLEEP,
    N_MIN,
    PERIODS_MIN,
    SPECTRA,
    WAVELET_INPUTS,
    clock_ticks,
    finish,
    mo,
    np,
    plt,
    themed_graphic,
    wavelet_input,
):
    _z = WAVELET_INPUTS[wavelet_input.value]
    _A, _sleep, _wake = SPECTRA[wavelet_input.value]
    _vmax = np.percentile(_A, 99)

    def _draw():
        _fig, (_a1, _a2, _a3) = plt.subplots(3, 1, figsize=(9.5, 7.6), gridspec_kw=dict(height_ratios=[1, 1.6, 1.3]))
        _a1.axvspan(HOURS[MAIN_SLEEP[0]], HOURS[MAIN_SLEEP[1] - 1], color="0.5", alpha=0.24, lw=0)
        _a1.plot(HOURS, _z, color="C0", lw=0.8)
        _a1.set_ylabel(r"$^\circ$C")
        _a1.set_title(wavelet_input.value, style="italic")
        _y = np.log2(PERIODS_MIN)
        _dy = _y[1] - _y[0]
        _im = _a2.imshow(_A, aspect="auto", origin="lower", cmap="viridis", vmin=0, vmax=_vmax,
                         extent=[HOURS[0], HOURS[-1], _y[0] - _dy / 2, _y[-1] + _dy / 2], interpolation="nearest")
        _a2.fill_betweenx(_y, HOURS[0], HOURS[0] + COI / 60, color="white", alpha=0.55, lw=0)
        _a2.fill_betweenx(_y, HOURS[-1] - COI / 60, HOURS[-1], color="white", alpha=0.55, lw=0)
        for _P in (60, 150):
            _a2.axhline(np.log2(_P), color="white", lw=0.8, ls="--")
        _a2.set_yticks(np.log2([20, 40, 60, 90, 150, 240]), ["20", "40", "60", "90", "150", "240"])
        _a2.set_ylabel("period $P$ (min)")
        _cb = _fig.colorbar(_im, ax=_a2, pad=0.01)
        _cb.set_label(r"$|W_P[k]|$ ($^\circ$C)")
        for _a in (_a1, _a2):
            clock_ticks(_a, HOURS[0], HOURS[-1])
            _a.set_xlim(HOURS[0], HOURS[-1])
        _a3.plot(PERIODS_MIN, _sleep, color="C0", lw=1.6, label="main sleep period")
        _a3.plot(PERIODS_MIN, _wake, color="C1", lw=1.6, label="outside it")
        _a3.axvspan(60, 150, color="0.5", alpha=0.18, lw=0)
        _a3.set_xscale("log")
        _a3.minorticks_off()
        _a3.set_xticks([20, 40, 60, 90, 150, 240], ["20", "40", "60", "90", "150", "240"])
        _a3.set_xlabel("period $P$ (min)")
        _a3.set_ylabel(r"mean $|W_P|$ ($^\circ$C)")
        _a3.legend(fontsize=8, loc="upper left")
        for _a in (_a1, _a3):
            finish(_a)
        _fig.tight_layout()
        return _fig

    mo.vstack([wavelet_input, themed_graphic(_draw),
               mo.md(f"Color scale: 0 to {_vmax:.3f} $^\\circ$C (the 99th percentile of this scalogram).")])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Within sleep, the residual's amplitude concentrates near the length of a sleep cycle; outside it, the amplitude is spread over all periods, because the drift and the exercise are not periodic. With only a straight line removed, the peak near 90 min during sleep is still there, since the sleep cycles add the same small oscillation to both records. What changes is everything around it: the night's drop and the daily rhythm dominate the periods longer than about 2.5 h, and the band of 60–150 min brightens around sleep onset, where the drop is steepest. A sharp change is a sum of sinusoids of many periods, by the [Real Records Are Sums of Sinusoids theorem](#ch22-thm-real-records-are-sums-of-sinusoids), so removing the masking term keeps the drop from being read as a rhythm.

    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Few cycles.** One night holds four or five sleep cycles, so a time-averaged amplitude near 90 min rests on a handful of oscillations; treat it as exploratory.
    - **The cone of influence.** A record of 22 h leaves the longest periods inside the cone of influence for most of the night, and the time-averaged spectra exclude those minutes.
    - **Model errors leak.** Whatever the masking model gets wrong, such as a slightly wrong $\tau$, stays in the residual and appears in the scalogram near sleep onset and waking.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-temperature-and-sleep-stages -->
    ### Temperature and Sleep Stages

    Finally, the simulation made REM slightly warming and deep sleep slightly cooling. The table gives the mean rate of change of the smoothed temperature, $60(\bar z_k - \bar z_{k-1})$ in $^\circ$C/h, over the minutes of the main sleep period in each stage, and the number of minutes.
    """)
    return


@app.cell(hide_code=True)
def _(MAIN_SLEEP, STAGES, STAGE_MIN, VALID, mo, np, smooth):
    _rate = 60 * np.diff(smooth)                       # rate[k - 1] belongs to minute k
    _k = np.arange(1, smooth.size)
    _in = (_k >= MAIN_SLEEP[0]) & (_k < MAIN_SLEEP[1]) & VALID[1:]
    _rows = []
    for _s in ("W", "N1", "N2", "N3", "REM"):
        _sel = _in & (STAGE_MIN[1:] == STAGES.index(_s))
        _rows.append(f"| {_s} | {_rate[_sel].mean():+.3f} | {int(_sel.sum())} |" if _sel.sum() else f"| {_s} | | 0 |")
    mo.md("| stage | mean rate of change ($^\\circ$C/h) | minutes |\n|:---|:---:|:---:|\n" + "\n".join(_rows))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The temperature falls during N3 and rises during REM, as built in. Because the temperature responds to each stage through a moving average, and the smoothing spreads it further, each stage's rate also carries some of the stages before it; the long N3 periods of the first cycles also fall in the night's steepest decline.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-further-reading -->
    ## Further Reading

    - @kemp2000 and @mourtazaev1995: the Sleep-EDF recordings and the age study they come from.
    - @cornelissen2014, *Cosinor-Based Rhythmometry*: fitting cosine models to biological rhythms, with confidence regions for the amplitude and the acrophase.
    - @burks2026a: a dynamical model that removes the transient heating of locomotor activity from mouse core temperature, the same idea as the masking model with activity as the input; @burks2026b applies a mechanistic model to skin temperature during sleep.
    - @riggle2022, *Modified Wavelet Analyses Permit Quantification of Dynamic Interactions Between Ultradian and Circadian Rhythms*, and @grant2018: how ultradian and circadian rhythms interact.
    - @smarr2016: frequency analysis of continuous core temperature that detects pregnancy in mice within hours.
    - @soltani2025, *Augmenting Circadian Biology Research With Data Science*: a review of methods for continuous physiological records.
    - @torrence1998: the practical guide to wavelet analysis cited in Chapter 22.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: ch25-sec-summary -->
    ## Summary

    - Medians of each minute ignore spikes that last less than half a minute, because a median lies between the smallest and largest of the values that a minority did not replace. Range, deviation, and jump rules then remove longer artifacts.
    - Running a filter forward and then backward gives the frequency response $|H_m|^2$, which is real and symmetric, so it scales each sinusoid without delaying it. For the exponential moving average with gain $\alpha$, $|H|^2 = \alpha^2/\big(1 - 2(1-\alpha)\cos(2\pi/P) + (1-\alpha)^2\big)$ at the period $P$.
    - **Masking** by sleep is modeled as $\beta m_k$, where the masking state $m_k$ is the exponential moving average, with gain $1/\tau$, of the sleep indicator; it covers more than 63% of the way to its full value within $\tau$ minutes of sleep. Together with the **cosinor**, the model is linear in $(M, a, b, \beta)$ for each fixed $\tau$, so the **linear least squares** solution $(\mathbf X^\top\mathbf X)^{-1}\mathbf X^\top\mathbf z$ fits it, and a search over $\tau$ completes the fit.
    - On the simulated night, the cosinor alone overstates the daily amplitude and puts its minimum early; the model with masking recovers the amplitude and the minimum, estimates the effect of sleep roughly, and is preferred by the BIC.
    - The wavelet transform of the residual shows amplitude near the 90 min sleep cycle during sleep and broadband amplitude outside it; without removing the masking term, the night's drop dominates the longer periods and adds spurious amplitude around sleep onset.
    """)
    return


if __name__ == "__main__":
    app.run()
