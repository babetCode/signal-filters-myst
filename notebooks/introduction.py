# /// script
# dependencies = [
#     "marimo>=0.25.1",
#     "matplotlib==3.11.2",
#     "numpy==2.5.3",
#     "schemdraw==0.23",
# ]
# ///

import marimo

__generated_with = "0.25.1"
app = marimo.App(app_title="Introduction", css_file="notebook-styles.css")


@app.cell
def frontmatter(mo):
    mo.md(r"""
    <!-- jb-frontmatter
    subtitle: "Building Intuition"
    description: "Builds a sequence of simple filters for noisy bathroom-scale readings, ending with the predict-and-update structure of the Kalman filter."
    label: intro
    -->
    """)
    return


@app.cell
def imports():
    # jb: include=false
    import marimo as mo
    import numpy as np
    import matplotlib.pyplot as plt
    import schemdraw
    from schemdraw import flow
    from textwrap import dedent
    from pathlib import Path

    return Path, dedent, flow, mo, np, plt, schemdraw


@app.cell
def display_settings(dedent, mo, plt, schemdraw):
    # jb: include=false
    plt.style.use("default")
    plt.rcParams["svg.hashsalt"] = "introduction"  # reproducible SVG ids
    schemdraw.use("svg")

    def graphic(x):
        return mo.Html(dedent(f'''\
            <div class="graphic">
                {mo.as_html(x)}
            </div>
            '''))

    return (graphic,)


@app.cell
def data(Path, np):
    # jb: include=false
    IMAGES_DIR = Path(__file__).parent.parent / "notebooks" / "public"
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    # Bathroom scale: constant true weight, HX711 at 10 SPS, 3 s of data, sigma = 0.5 kg
    true_weight = 70.0  # kg
    _sps = 10  # samples per second
    _k = np.arange(1, 3 * _sps + 1)  # k = 1, ..., 30
    scale_t = _k / _sps  # time of measurement k, in seconds
    scale_z = np.round(true_weight + np.random.default_rng(1).normal(0.0, 0.5, _k.size), 2)

    # Bulking: 28 daily weigh-ins, true gain 0.1 kg/day, daily reading noise sigma = 0.5 kg
    bulk_rate = 0.1  # kg/day (0.7 kg/week)
    bulk_days = np.arange(1, 29)
    bulk_x = true_weight + bulk_rate * (bulk_days - 1)
    bulk_z = np.round(bulk_x + np.random.default_rng(2).normal(0.0, 0.5, bulk_days.size), 1)
    return (
        IMAGES_DIR,
        bulk_days,
        bulk_rate,
        bulk_x,
        bulk_z,
        scale_t,
        scale_z,
        true_weight,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Every time we want to know a real-world value, we must measure it. Since our measurements always have limited precision, we can often combine multiple measurements to get a better estimate of the real-world value. This chapter turns that idea into a sequence of simple filters, each a small improvement on the last. By the end, we will have the basic structure of the Kalman filter, which the rest of the book builds on.

    /// attention | 🗝️ **Key Idea**
    More measurements can allow for better {term}`estimates <estimate>`, even if *none* of the measurements are 100% precise.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This can work for all sorts of measurements, from speedometers, to pacemakers, to AHRS. To see how this might work, imagine that we are building a digital bathroom scale to measure your body weight. Body weight provides a simple example because:

    1. We can assume your weight does not change over short periods of time (a few seconds).
    2. Your weight can be represented by a single number.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-measurements-and-definitions -->
    ## Measurements and Definitions

    When you step on a bathroom scale, a sensor called a strain gauge load cell[^loadcell] underneath the platform measures your downward force. The load cell outputs an analog voltage that is then converted to a sequence of digital measurements by an ADC. A typical ADC for scales, the HX711, converts the voltage to a 24-bit number either 10 or 80 times per second (10 or 80 SPS), selected by one of its pins [@avia_hx711_datasheet]. Since the output from the load cell and the output from the ADC can both be represented as functions[^informal-function] of time, we call both of them **signals**.

    [^loadcell]: A strain gauge load cell is an electronic component that converts force into a proportional change in resistance, using metal foil grids (called strain gauges) whose resistance changes under load: it increases under tension and decreases under compression. Load cells are used in almost all digital bathroom scales because they are thin, relatively accurate, mass-producible, and have no moving parts to wear out.

    [^informal-function]: Used informally here: a function assigns to each input exactly one output. Functions are defined precisely in [Chapter 2](#ch2-sec-functions).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Signal**</u>

    A {term}`function` whose {term}`domain` is a set of times (or positions) and whose value at each time (or position) is the value of some quantity, such as a voltage, a force, or a weight, at that time (or position).
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    In this book, time is counted in **steps** $k = 1, 2, 3, \ldots$, one per measurement, and $k = 0$ stands for the starting point before any measurement has been taken. We write

    - $z_k$ for the **measurement** at step $k$ (for the scale, the $k$-th reading from the ADC, converted to kilograms), and
    - $x_k$ for the **true value** at step $k$ (your true weight at the time of the $k$-th measurement).

    Both $k \mapsto z_k$ and $k \mapsto x_k$ are signals whose domain is the set of steps. We can observe every $z_k$, but we can never observe any $x_k$ directly, and that is the whole problem.

    Because nobody stands perfectly still, the force on the platform fluctuates as your weight shifts, so the measurements differ from your true weight. Even if you stood perfectly still, electrical fluctuations in the load cell and the ADC would remain. We call these differences **noise**.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Noise**</u>

    The difference between a measured {term}`signal` and the true signal it represents. For measurements $z_k$ of true values $x_k$, the noise at step $k$ is $z_k - x_k$.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Like the true value, the noise can never be observed directly, since computing $z_k - x_k$ would require knowing $x_k$. To reason about how large it tends to be, [Chapter 5](#ch5-sec-the-measurement-noise-model) will model it as random.

    Since the stream of measurements from the ADC constantly fluctuates, we can never know your true weight with 100% precision (remember, it's impossible to measure anything with 100% precision). The best we can do is to compute an **estimate** of it.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Estimate**</u>

    A value that is computed from measurements (and from assumptions fixed in advance, such as "the weight does not change") and is used in place of an unknown true value. We write $\hat x_k$ ("x hat") for the estimate of $x_k$ computed after the measurement $z_k$ has been incorporated.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The **error** of an estimate is $\hat x_k - x_k$: positive when we overestimate and negative when we underestimate. Like the noise, it can never be computed, because $x_k$ is unknown; our goal is to keep it small. [Chapter 6](#ch6-sec-estimators) treats the rule that produces estimates as a mathematical object of its own (an *estimator*), and [Chapter 7](#ch7-sec-setting-up-the-problem) gives the error a symbol and measures "small" precisely.

    To keep the error small, we must remove as much of the noise as we can, hence the term **filter**.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Filter**</u>

    An algorithm that maps a {term}`sequence` of measurements $z_1, z_2, z_3, \ldots$ to a sequence of {term}`estimates <estimate>` $\hat x_1, \hat x_2, \hat x_3, \ldots$ in such a way that each estimate $\hat x_k$ is computed from $z_1, \ldots, z_k$ only (together with choices fixed in advance, such as a starting value).
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Requiring each $\hat x_k$ to use only the measurements received so far means that a filter can run in real time, producing each estimate as soon as its measurement arrives. An algorithm that may also use later measurements $z_{k+1}, z_{k+2}, \ldots$ to estimate $x_k$ is called a *smoother* instead.

    In general, a filter used to estimate a real-world value receives a sequence[^informal-sequence] of digital measurements and outputs a sequence of estimates:

    [^informal-sequence]: Used informally here: a list $z_1, z_2, z_3, \ldots$ indexed by the steps. Sequences are defined precisely in [Chapter 3](#ch3-sec-indexed-families-and-sequences).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/intro_filter_diagram.svg" class="graphic" alt="Flow diagram: a real-world value is measured by a measurement device, producing a sequence of digital measurements, which a filter turns into an estimate of the real-world value." />
    """)
    return


@app.cell(hide_code=True)
def make_filter_diagram(IMAGES_DIR, flow, schemdraw):
    # jb: include=false
    with schemdraw.Drawing(show=False) as _d:
        _d.config(fontsize=12)

        flow.Start().label("Real-world value\nwe want to know").drop("S")
        flow.Arrow().down(1)
        flow.RoundBox().label("Measurement device")
        flow.Arrow().down(1)
        flow.RoundBox().label("Sequence of digital\nmeasurements").drop("E")
        flow.Line().right(1)
        flow.Line().up(4)
        flow.Arrow().right(1.5)
        flow.RoundBox().label("Filter removes noise\nfrom the measurements").drop("S")
        flow.Arrow().down(1)
        flow.Terminal().label("Estimate of the real-world value")

    _d.save(IMAGES_DIR / "intro_filter_diagram.svg")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    For our particular example of a scale measuring weight, this sequence looks like the following (each arrow is labeled with the output of the box before it):
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/intro_scale_diagram.svg" class="graphic" alt="Flow diagram: force on the platform tenses and compresses strain gauges; the load cell outputs a continuous analog voltage; the ADC samples it into a sequence of digital measurements; the filter turns these into a weight estimate, shown as the scale reading." />
    """)
    return


@app.cell(hide_code=True)
def make_scale_diagram(IMAGES_DIR, flow, schemdraw):
    # jb: include=false
    with schemdraw.Drawing(show=False) as _d:
        _d.config(fontsize=12)

        flow.Start().label("Force is applied to\nthe scale's platform").drop("S")
        flow.Arrow().down(1).label(
            "Tensed/compressed\nstrain gauges", loc="bottom"
        )
        flow.RoundBox().label(
            "Load cell measures force\nvia strain gauge resistance"
        )
        flow.Arrow().down(1).label(
            "Continuous\nanalog voltage", loc="bottom"
        )
        flow.RoundBox().label("ADC samples\nthe voltage signal")
        flow.Line().down(1).label(
            "Sequence of digital\nmeasurements", loc="bottom", ofst=(0, 0.25)
        )
        flow.Line().right(3.5)
        flow.Line().up(5)
        flow.Arrow().right(1)
        flow.RoundBox().label("Filter removes\nnoise from the\nmeasurements").drop("S")
        flow.Arrow().down(1).label("Weight estimate", loc="bottom")
        flow.Terminal().label("Scale reading")

    _d.save(IMAGES_DIR / "intro_scale_diagram.svg")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-averaging-measurements -->
    ## Averaging Measurements

    We have yet to explain *how* a filter could remove noise, but we're getting there. Imagine you step on the scale and the first 10 measurements look like this:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/intro_weight_measurements_fig.svg" class="graphic" alt="Ten weight measurements taken 0.1 s apart, scattered between about 69.3 and 70.5 kg." />
    """)
    return


@app.cell(hide_code=True)
def make_weight_measurements_fig(
    IMAGES_DIR,
    np,
    plt,
    scale_t,
    scale_z,
    true_weight,
):
    # jb: include=false
    _fig, _ax = plt.subplots(figsize=(7, 4))
    _ax.plot(
        scale_t[:10], scale_z[:10], "o",
        markerfacecolor="none", markeredgecolor="black", label="Measurement $z_k$",
    )
    _ax.set(
        xlabel="Time (s)",
        ylabel="Weight (kg)",
        xticks=scale_t[:10],
        ylim=(true_weight - 1.5, true_weight + 1.5),
        yticks=np.arange(true_weight - 1.5, true_weight + 2, 0.5),
    )
    _ax.legend(loc="upper right")
    _ax.grid(visible=True, alpha=0.9, linewidth=0.4)
    _ax.set_title("Weight Measurements at 10 SPS", style="italic")
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "intro_weight_measurements_fig.svg", metadata={"Date": None})
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    We can immediately tell that you weigh about 70 kg, but we're not sure exactly where. The fluctuations look random[^informal-random]: some readings are too high and others too low. We will make two assumptions about the noise:

    1. **Zero mean:** if the same measurement could be repeated many times, its noise would average out to 0 kg[^zero-mean]. In other words, the scale does not systematically read too high or too low.
    2. **Unrelated noise:** the noise in one measurement tells us nothing about the noise in any other[^unrelated].

    Under these assumptions, averaging measurements makes the noise cancel out in a precise sense. The average of $k$ measurements is centered on the true value, just like a single measurement, but the variance[^informal-variance] of its noise (roughly, the average squared size of the noise) is $1/k$ times as large. Since the typical size of the noise is the square root of its variance, the typical error shrinks like $1/\sqrt{k}$: if a single measurement typically misses by about 0.5 kg, as our simulated scale does, then the average of 30 measurements typically misses by only about $0.5/\sqrt{30} \approx 0.09$ kg.

    [^informal-random]: Used informally here: we cannot predict the next fluctuation. Randomness is made precise by probability spaces in [Chapter 4](#ch4-sec-kolmogorovs-axioms) and random variables in [Chapter 5](#ch5-sec-definition).

    [^zero-mean]: The mean (or *expected value*) is defined in [Chapter 6](#ch6-sec-expected-value). This is an assumption about the *mean* of the noise, not its median: the noise may be negative more often than positive, as long as its positive values are correspondingly larger, so that it still averages out to zero.

    [^unrelated]: [Chapter 5](#ch5-sec-independence) makes this precise as *independence*, and [Chapter 6](#ch6-sec-variance-of-sums) shows that the weaker condition of being *uncorrelated* is enough for the variance result. We also assume every measurement is equally noisy, which is reasonable for repeated readings from the same scale.

    [^informal-variance]: Used informally here. Variance is defined in [Chapter 6](#ch6-thm-mean-and-variance-of-the-sample-mean), which also proves the result quoted here: the average of $k$ measurements whose noise has mean zero and variance $\sigma^2$, and is uncorrelated between measurements, has mean equal to the true value and variance $\sigma^2/k$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// attention | 🗝️ **Key Idea**
    If the {term}`noise` has mean zero and the noise in different measurements is unrelated, then the error of the average of $k$ measurements also has mean zero, and its {term}`variance` is $1/k$ times the variance of a single measurement's noise.
    ///

    /// caution | ⚠️ **Assumptions and Failure Modes**
    Averaging relies on three assumptions, and each one can fail:

    - **The true value is constant.** If it changes while we average (you are still stepping onto the platform, or you pick up a cat), the average mixes old and new values and lags behind the truth. Most of the rest of this chapter deals with this failure.
    - **The {term}`noise` has mean zero.** If every reading is 1 kg too high because the scale is miscalibrated, then so is the average of any number of readings: averaging cannot remove an error that every measurement shares. [Chapter 11](#ch11-sec-sensor-bias-and-a-drifting-tare) treats such {term}`sensor bias`.
    - **The noise in different measurements is unrelated.** If you sway slowly back and forth, neighboring readings err in the same direction, and averaging $k$ of them reduces the {term}`variance` by much less than a factor of $k$.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The most basic way to combine measurements is by averaging them. For example, if we only had the first two measurements, our estimate would be
    """)
    return


@app.cell(hide_code=True)
def _(mo, scale_z):
    mo.md(rf"""
    $$({scale_z[0]:.2f} + {scale_z[1]:.2f})/2 = {(scale_z[0] + scale_z[1]) / 2:.2f}\text{{ kg}}.$$
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    After the third, we would have
    """)
    return


@app.cell(hide_code=True)
def _(mo, scale_z):
    mo.md(rf"""
    $$({scale_z[0]:.2f} + {scale_z[1]:.2f} + {scale_z[2]:.2f})/3 = {(scale_z[0] + scale_z[1] + scale_z[2]) / 3:.2f}\text{{ kg}},$$
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    and so on. Under the assumptions above, the more measurements we average, the smaller the variance of our estimate's error.

    This seems like a good strategy, but our list of measurements grows quickly, and a scale's microcontroller may have only 64 of its 256 bytes of data memory available for data processing [@holtek_ht45f75_data_sheet]. With each measurement stored as a 32-bit integer (4 bytes), 64 bytes hold only 16 measurements, so at 10 SPS the memory would be full within 1.6 seconds.

    We don't actually need the whole list, though. The average only needs two numbers: the running sum $z_1 + z_2 + \cdots + z_k$ and the count $k$. But the sum has a different problem: it grows without bound. The HX711 reports each measurement as a 24-bit signed integer, which can be as large as $2^{23}$ in magnitude, while a 32-bit signed integer can hold numbers only up to about $2^{31}$ in magnitude. Since $2^{31}/2^{23} = 256$, a sum of more than 256 full-scale measurements can overflow: after about 26 seconds at 10 SPS, or about 3 seconds at 80 SPS. (Low-cost microcontrollers often lack floating-point hardware, so integer arithmetic is the natural choice.) Instead, we will store two different numbers: the count and the previous *average*, which can never grow larger than the measurements themselves.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-a-recursive-average -->
    ### A Recursive Average

    Let our measurements be denoted $z_1, z_2, z_3, \ldots$, so that after $k$ measurements, we have $z_1, z_2, \ldots, z_k$. After $k-1$ measurements, our average is

    $$\bar{x}_{k-1} = \frac{z_1 + z_2 + \cdots + z_{k-1}}{k-1},$$

    and after $k$ measurements it is

    $$\bar{x}_k = \frac{z_1 + z_2 + \cdots + z_{k-1} + z_k}{k}.$$

    Here $\bar{x}_k$ is pronounced "x bar", where the bar is statistical notation for an average; it is our estimate, $\hat x_k = \bar x_k$. Multiplying the first equation by $k-1$ shows that $z_1 + \cdots + z_{k-1} = (k-1)\bar x_{k-1}$. Substituting this into the second equation, we can calculate each $\bar{x}_k$ from just the number of measurements ($k$), the previous average ($\bar{x}_{k-1}$), and the new measurement ($z_k$): for every $k \ge 2$,

    $$\bar{x}_k = \frac{(k-1)\bar{x}_{k-1} + z_k}{k} = \frac{k\bar x_{k-1} - \bar x_{k-1} + z_k}{k} = \bar{x}_{k-1} + \frac{1}{k}(z_k - \bar{x}_{k-1}).$$

    For $k = 1$ the same formula gives $\bar x_1 = \bar x_0 + (z_1 - \bar x_0) = z_1$ whatever starting value $\bar x_0$ we choose, so it holds for every $k \ge 1$. By writing each estimate in terms of the previous estimate, the factor $\frac1k$, and the new measurement, we can run this algorithm while storing only two numbers, $k$ and $\bar x_{k-1}$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The recursive form has a useful interpretation. Before $z_k$ arrives, our best guess for $x_k$ is $\bar x_{k-1}$: we assumed your weight does not change, so our estimate of $x_{k-1}$ is also our guess for $x_k$. A guess made *before* the measurement is called a **prediction**.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Prediction**</u>

    An {term}`estimate` of $x_k$ that is formed before the measurement $z_k$ is incorporated, that is, computed from $z_1, \ldots, z_{k-1}$ only (together with choices fixed in advance). We write it $\hat x_k^-$, where the minus sign means "before $z_k$".
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The difference between what we measure and what we predicted is the part of $z_k$ that the prediction did not anticipate: the new information the measurement brings. It is therefore called the **innovation**.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Innovation**</u>

    The difference $\tilde y_k = z_k - \hat x_k^-$ between the measurement $z_k$ and the {term}`prediction` $\hat x_k^-$ of $x_k$.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    With the prediction $\hat x_k^- = \hat x_{k-1}$, the recursive average becomes

    $$\hat x_k = \hat x_k^- + \frac{1}{k}\,\tilde y_k:$$

    the new estimate is the prediction plus a multiple of the innovation. The factor that multiplies the innovation, here $\frac1k$, decides how far the estimate moves from the prediction toward the measurement. It is called the **gain**[^gain-name].

    [^gain-name]: The name comes from electronics, where the gain of an amplifier is the factor by which it multiplies its input signal.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Gain**</u>

    The factor by which a {term}`filter` multiplies the {term}`innovation` $\tilde y_k$ to obtain the correction it adds to one of its {term}`estimates <estimate>`. In the update $\hat x_k = \hat x_k^- + \alpha\,\tilde y_k$, the gain is $\alpha$: with $\alpha = 0$ the estimate $\hat x_k$ equals the {term}`prediction` $\hat x_k^-$, and with $\alpha = 1$ it equals the measurement $z_k$.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The cumulative average's gain is $\frac1k$; we will soon meet other gains. Compared with storing a running sum, the form *prediction + gain $\times$ innovation* has three advantages:

    1. **Bounded magnitude.** Rearranged, $\bar x_k = \left(1 - \frac1k\right)\bar x_{k-1} + \frac1k z_k$. This is a weighted combination of $\bar x_{k-1}$ and $z_k$ whose weights lie between 0 and 1 and add up to 1, so $\bar x_k$ lies between $\bar x_{k-1}$ and $z_k$. Starting from $\bar x_1 = z_1$ and repeating this argument one step at a time (a proof by induction, [Chapter 2](#ch2-thm-induction)) shows that every $\bar x_k$ lies between the smallest and the largest measurement so far. The stored estimate therefore fits in any number format that can hold one measurement, and the innovation $z_k - \bar x_{k-1}$, a difference of two such numbers, needs just one extra bit[^fixed-point].
    2. **An estimate at every step.** The stored number *is* the current estimate, ready to display after every measurement with no extra work.
    3. **A structure that generalizes.** *Prediction + gain $\times$ innovation* is the shape of every filter we build in this book, up to and including the Kalman filter. Only the prediction and the gain will change.

    [^fixed-point]: In integer arithmetic, dividing by $k$ rounds the result. Storing the estimate with a few extra fractional bits (fixed-point arithmetic) keeps this rounding error small.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// attention | 🗝️ **Key Idea**
    We avoid storing every measurement, and keep every stored number bounded, by writing each {term}`estimate` in terms of the previous one: the new estimate is the {term}`prediction` plus the {term}`gain` times the {term}`innovation`.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This can be implemented in Python as:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def cumulative_average(measurements):
        "\"\"Return the recursive averages x_hat[1], ..., x_hat[k]."\"\"
        # x_hat[0]: any value works, because the first step gives x_hat[1] = z[1]
        x_hat = 0.0
        estimates = []
        for k, z in enumerate(measurements, start=1):
            x_pred = x_hat  # prediction: the weight is assumed constant
            # prediction + gain * innovation
            x_hat = x_pred + (1 / k) * (z - x_pred)
            estimates.append(x_hat)
        return np.array(estimates)
    ```
    """)
    return


@app.cell
def _(np):
    # jb: include=false
    def cumulative_average(measurements):
        """Return the recursive averages x_hat[1], ..., x_hat[k]."""
        # x_hat[0]: any value works, because the first step gives x_hat[1] = z[1]
        x_hat = 0.0
        estimates = []
        for k, z in enumerate(measurements, start=1):
            x_pred = x_hat  # prediction: the weight is assumed constant
            # prediction + gain * innovation
            x_hat = x_pred + (1 / k) * (z - x_pred)
            estimates.append(x_hat)
        return np.array(estimates)

    return (cumulative_average,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Over 3 seconds, this looks like:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/intro_cumulative_avg_fig.svg" class="graphic" alt="Thirty weight measurements over 3 seconds with their cumulative average, which settles close to the true weight of 70 kg." />
    """)
    return


@app.cell(hide_code=True)
def make_cumulative_avg_fig(
    IMAGES_DIR,
    cumulative_average,
    np,
    plt,
    scale_t,
    scale_z,
    true_weight,
):
    # jb: include=false
    _fig, _ax = plt.subplots(figsize=(7, 4))
    _ax.axhline(true_weight, color="black", linewidth=1.2, label="True weight $x_k$")
    _ax.plot(
        scale_t, scale_z, "o",
        markerfacecolor="none", markeredgecolor="black", label="Measurement $z_k$",
    )
    _ax.plot(
        scale_t, cumulative_average(scale_z), color="C1", marker=".",
        label=r"Cumulative average $\hat{x}_k$",
    )
    _ax.set(
        xlabel="Time (s)",
        ylabel="Weight (kg)",
        xticks=np.arange(0, 3.01, 0.2),
        ylim=(true_weight - 1.5, true_weight + 1.5),
        yticks=np.arange(true_weight - 1.5, true_weight + 2, 0.5),
    )
    _ax.tick_params(axis="x", labelrotation=45)
    _ax.legend(loc="upper right")
    _ax.grid(visible=True, alpha=0.9, linewidth=0.4)
    _ax.set_title("Weight Measurements & Cumulative Average at 10 SPS", style="italic")
    _fig.tight_layout()
    _fig.savefig(IMAGES_DIR / "intro_cumulative_avg_fig.svg", metadata={"Date": None})
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    As desired, the estimates (orange) have quickly stabilized relative to the measurements (circles), and they stay close to the true weight (black line), which the filter never sees. This is a reasonable algorithm for a scale, but real scales face one more complication.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-exponential-moving-average -->
    ## Exponential Moving Average

    Currently, our formula is

    $$\hat{x}_k = \hat{x}_{k-1} + \frac{1}{k}(z_k - \hat{x}_{k-1}),$$

    where the gain $\frac 1k$ ensures that as each new measurement is added, all the measurements stay weighted equally. If your weight really is constant and we know nothing about it before the first measurement, that is exactly right: [Chapter 7](#ch7-thm-optimal-gains-for-a-constant) proves that, under the assumptions above, no other choice of gains in this recursive form gives an error with smaller variance. (A starting guess whose error variance is known, such as yesterday's weight, changes the best gains slightly: [Chapter 9](#ch9-thm-no-process-noise) shows that it counts as a number of extra measurements.) On a real scale, however, "constant" only holds approximately: the reading ramps up while you step on, you shift your weight, or you pick up your cat. After $k$ measurements, a new measurement gets a weight of only $\frac1k$, so the longer the cumulative average runs, the more slowly it responds to any real change.

    In practice, we therefore care more about recent measurements than old ones, and rather than using a gain that decreases as $k$ grows, it's common to use a constant gain $\alpha$:

    $$\hat{x}_k = \hat{x}_{k-1} + \alpha (z_k - \hat{x}_{k-1}).$$

    This equation is called the EMA.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// note | 📖 **Definition**
    <u>**Exponential moving average**</u>

    A {term}`filter` that, for a constant {term}`gain` $\alpha$ with $0 < \alpha < 1$ (in this context also called the *smoothing factor*), starts from an initial value $\hat x_0$ and computes each {term}`estimate` as $\hat x_k = \hat x_{k-1} + \alpha(z_k - \hat x_{k-1})$ for $k = 1, 2, 3, \ldots$
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The prediction is still $\hat x_k^- = \hat x_{k-1}$, because we still assume the true value does not change, so the EMA again has the form *prediction + gain $\times$ innovation*, with the constant gain $\alpha$ in place of $\frac1k$. Rearranged into its more common form, it reads

    $$\hat{x}_k = \alpha z_k + (1-\alpha) \hat x_{k-1},$$

    so $z_k$ has a weight of $\alpha$ and $\hat x_{k-1}$ has a weight of $1-\alpha$[^ema]. As $\alpha$ goes to $0$, $\hat x_k$ goes to $\hat{x}_{k-1}$, and as $\alpha$ goes to $1$, $\hat x_k$ goes to $z_k$. In other words, each estimate is some value between the previous estimate $\hat{x}_{k-1}$ and the new measurement $z_k$. With a smaller $\alpha$ (closer to $0$), we stay closer to the previous estimate. With a larger $\alpha$ (closer to $1$), we move closer to the new measurement.

    Choosing $\alpha$ is therefore a trade-off between noise and lag:

    - A **small** $\alpha$ spreads the weight over many past measurements, so more noise is averaged away, but the EMA responds slowly to real changes: it *lags* behind them.
    - A **large** $\alpha$ responds quickly to real changes, but it averages over fewer measurements, so more noise gets through.

    [Chapter 6](#ch6-sec-the-lagnoise-trade-off) quantifies both sides of this trade-off and finds the $\alpha$ that balances them when the true value changes at a constant rate.

    [^ema]: The exponential moving average gets its name from the weights it gives to past measurements. Substituting $\hat x_{k-1} = \alpha z_{k-1} + (1-\alpha)\hat x_{k-2}$ into $\hat x_k = \alpha z_k + (1-\alpha)\hat x_{k-1}$, then substituting for $\hat x_{k-2}$ in the same way, and so on down to $\hat x_0$ (formally, a proof by induction) gives
        $$\hat x_k = \sum_{n=0}^{k-1} \alpha(1-\alpha)^n z_{k-n} + (1-\alpha)^k\,\hat x_0.$$
        Each measurement is multiplied by $\alpha$ when it arrives and by $(1-\alpha)$ at every step afterward, so the measurement from $n$ steps ago, $z_{k-n}$ with $0 \le n \le k-1$, has weight $\alpha(1-\alpha)^n$: the weights decay exponentially with age. By the formula for a geometric sum ([Appendix C: Series](#appc-sec-series)), these weights add up to $1 - (1-\alpha)^k$, and the initial value $\hat x_0$ gets the remaining $(1-\alpha)^k$. With first-measurement initialization ($\hat x_0 = z_1$, described below), $z_1$ appears twice, and its total weight is $\alpha(1-\alpha)^{k-1} + (1-\alpha)^k = (1-\alpha)^{k-1}$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// attention | 🗝️ **Key Idea**
    Each {term}`estimate` is chosen to be some value between the previous estimate $\hat{x}_{k-1}$ and the new measurement $z_k$. With a smaller $\alpha$ (closer to $0$), we choose closer to $\hat x_{k-1}$, which averages away more {term}`noise` but responds more slowly to real changes. With a larger $\alpha$ (closer to $1$), we choose closer to $z_k$, which responds faster but lets more noise through.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-initialization -->
    ### Initialization

    One additional consideration with EMA filters is initialization. The cumulative average returns the first measurement as its first estimate no matter what $\bar x_0$ is, because its first weight is $\frac11 = 1$. The EMA's weight is $\alpha < 1$, so we must give it a starting value $\hat x_0$ to combine with the first measurement. There are three common approaches:

    1. *First-measurement initialization:* We set $\hat x_0 = z_1$ as soon as we get the first measurement, ensuring that the first estimate equals the first measurement, $\hat x_1 = z_1$. This is the most common approach and the one we use here.
    2. *Zero initialization:* We set $\hat x_0 = 0$, so that the first estimate is $\hat x_1 = \alpha z_1$. This is fast and simple, but the filter takes some time to stabilize, especially with low $\alpha$ values: since each step multiplies the weight of $\hat x_0$ by $1-\alpha$, it still carries a weight of $(1-\alpha)^k$ after $k$ steps. With $\alpha = 0.1$, that is about 10% after 22 measurements, enough to pull a 70 kg reading down by about 7 kg, so the beginning of the filtered signal may need to be cropped out.
    3. *Calibration-period initialization:* We reserve some period of time at the beginning of data collection for calibration, during which we average the measurements. Then we set $\hat x_0$ equal to that average and begin filtering with our EMA. This is less computationally efficient and is more common in economic forecasting and stock predictions.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-implementation -->
    ### Implementation

    Our EMA with first-measurement initialization can be implemented in Python as:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def ema(measurements, alpha):
        "\"\"Return the EMA estimates x_hat[1], ..., x_hat[k].

        Uses first-measurement initialization.
        "\"\"
        x_hat = measurements[0]  # x_hat[0] = z[1], so that x_hat[1] = z[1]
        estimates = []
        for z in measurements:
            x_pred = x_hat  # prediction: the weight is assumed constant
            # prediction + alpha * innovation
            x_hat = x_pred + alpha * (z - x_pred)
            estimates.append(x_hat)
        return np.array(estimates)
    ```
    """)
    return


@app.cell
def _(np):
    # jb: include=false
    def ema(measurements, alpha):
        """Return the EMA estimates x_hat[1], ..., x_hat[k].

        Uses first-measurement initialization.
        """
        x_hat = measurements[0]  # x_hat[0] = z[1], so that x_hat[1] = z[1]
        estimates = []
        for z in measurements:
            x_pred = x_hat  # prediction: the weight is assumed constant
            # prediction + alpha * innovation
            x_hat = x_pred + alpha * (z - x_pred)
            estimates.append(x_hat)
        return np.array(estimates)

    return (ema,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Use the slider to choose $\alpha$; the cumulative average (gray, dashed) is shown for comparison. Then tick the box to pick up a 5 kg cat halfway through, so that the true value is no longer constant.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    ema_alpha = mo.ui.slider(
        start=0.05, stop=0.95, step=0.05, value=0.1, label=r"$\alpha$", show_value=True
    )
    ema_cat = mo.ui.checkbox(value=False, label="Pick up a 5 kg cat at 1.5 s")
    return ema_alpha, ema_cat


@app.cell(hide_code=True)
def ema_fig_interactive(
    cumulative_average,
    ema,
    ema_alpha,
    ema_cat,
    graphic,
    mo,
    np,
    plt,
    scale_t,
    scale_z,
    true_weight,
):
    _cat = np.where(scale_t > 1.5, 5.0, 0.0) if ema_cat.value else np.zeros_like(scale_t)
    ema_truth = true_weight + _cat
    _z = scale_z + _cat
    ema_estimates = ema(_z, ema_alpha.value)
    ema_averages = cumulative_average(_z)

    _fig, _ax = plt.subplots(figsize=(7, 4.2))
    _ax.plot(scale_t, ema_truth, color="black", linewidth=1.2, label="True value $x_k$")
    _ax.plot(
        scale_t, _z, "o",
        markerfacecolor="none", markeredgecolor="black", label="Measurement $z_k$",
    )
    _ax.plot(scale_t, ema_averages, "--", color="0.5", label="Cumulative average")
    _ax.plot(
        scale_t, ema_estimates, color="C1", marker=".",
        label=rf"EMA $\hat{{x}}_k$, $\alpha = {ema_alpha.value:.2f}$",
    )
    _top = true_weight + (7 if ema_cat.value else 1.5)
    _ax.set(
        xlabel="Time (s)",
        ylabel="Weight (kg)",
        xticks=np.arange(0, 3.01, 0.2),
        ylim=(true_weight - 3, _top),
    )
    _ax.tick_params(axis="x", labelrotation=45)
    _ax.legend(loc="upper left", fontsize="small")
    _ax.grid(visible=True, alpha=0.9, linewidth=0.4)
    _ax.set_title(
        rf"Weight Measurements & EMA with $\alpha = {ema_alpha.value:.2f}$", style="italic"
    )
    _fig.tight_layout()
    _out = graphic(_fig)
    plt.close(_fig)

    mo.vstack([mo.hstack([ema_alpha, ema_cat], justify="start", wrap=True, gap=2), _out])
    return ema_averages, ema_estimates, ema_truth


@app.cell(hide_code=True)
def _(ema_averages, ema_estimates, ema_truth, mo, scale_t):
    mo.md(rf"""
    After {scale_t[-1]:.0f} seconds, the EMA reads {ema_estimates[-1]:.2f} kg and the cumulative average reads {ema_averages[-1]:.2f} kg, while the true value is {ema_truth[-1]:.0f} kg.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Without the cat, the EMA has no advantage: for a constant weight, the cumulative average has the smallest error variance (Chapter 7 proves this), and larger values of $\alpha$ visibly let more noise through. With the cat, the cumulative average is still about halfway between the old and new values at the end, because the 15 measurements taken before the cat still make up half of its average, while the EMA closes most of the gap, and closes it faster the larger $\alpha$ is. We have now built a simple filter of the kind found in many digital scales and other embedded devices.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The EMA works because we've assumed that your true weight changes little between measurements: in a world with no noise, all of our measurements and estimates would equal the same true value $x_k$. Combining them therefore averages the noise, and under the zero-mean and unrelated-noise assumptions, this shrinks its variance. [Chapter 6](#ch6-thm-ema-of-a-constant-value) shows that for a constant true value, the variance of the EMA's error approaches $\frac{\alpha}{2-\alpha}$ times the variance of a single measurement's noise: about $0.05$ times for $\alpha = 0.1$. Unlike the variance of the cumulative average, which keeps shrinking like $\frac1k$, the variance of the EMA stops shrinking. That is the price of its constant attention to recent measurements.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// attention | 🗝️ **Key Idea**
    We can use the EMA equation

    $$\hat{x}_k = \hat{x}_{k-1} + \alpha (z_k - \hat{x}_{k-1})$$

    to estimate a real-world value with the assumption that it changes little between measurements. If we expect noisier measurements, we should pick a smaller $\alpha$; if we expect the true value to change faster, we should pick a larger one.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    If we expect our real-world value to change *steadily* between measurements, we will have to update our filtering strategy.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-alpha-beta-filter -->
    ## Alpha-Beta Filter

    <!-- label: intro-sec-predicting-the-change -->
    ### Predicting the Change

    Our EMA relied on the assumption that your true weight does not change between measurements, which is what made the previous estimate $\hat x_{k-1}$ a sensible prediction of $x_k$. If we *do* expect the true value to change, then even a perfect previous estimate, $\hat x_{k-1} = x_{k-1}$, would miss $x_k$ by the change $x_k - x_{k-1}$.

    So we predict the change, too. Let $\Delta x_k$ be the change we *expect* from step $k-1$ to step $k$, and predict

    $$\hat x_k^- = \hat x_{k-1} + \Delta x_k.$$

    In a world with no noise, where $\hat x_{k-1} = x_{k-1}$, $z_k = x_k$, and the actual change $x_k - x_{k-1}$ is exactly the expected change $\Delta x_k$, this prediction would be exactly right:

    $$\hat x_k^- = x_{k-1} + (x_k - x_{k-1}) = x_k = z_k.$$

    You might say, "Well, of course if there were no imperfections then our estimates and measurements would be perfect, but how is that useful?" It tells us that $\hat x_k^-$ and $z_k$ are two attempts at the same number, $x_k$, each spoiled only by noise. So we can use the same strategy as the EMA, and choose a value between them with a gain $\alpha$:

    $$\hat{x}_k = \hat x_k^- + \alpha (z_k - \hat x_k^-) = \hat x_k^- + \alpha\,\tilde y_k.$$

    We will call this the *alpha filter*. It has exactly the form of the EMA, *prediction + weight $\times$ innovation*, but with a better prediction. (With $\Delta x_k = 0$, it *is* the EMA.)

    Notice the difference between the *expected* change $\Delta x_k$, which we choose before seeing $z_k$, and the *actual* change $x_k - x_{k-1}$, which we never observe. In reality the two differ: your weight changes from day to day in ways no diet plan predicts. The gap $(x_k - x_{k-1}) - \Delta x_k$ between the actual and the expected change is called *process noise*[^informal-process-noise], because it is noise in the process we are measuring rather than in the measurement. It makes the prediction $\hat x_k^-$ noisy even when $\hat x_{k-1}$ is perfect, which is one more reason to combine the prediction with the measurement instead of trusting either one alone.

    [^informal-process-noise]: Used informally here. {term}`Process noise` is defined precisely in [Chapter 9](#ch9-sec-process-noise), which also shows how to choose $\alpha$ when both kinds of noise are present.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// attention | 🗝️ **Key Idea**
    If we can predict $x_k$ from $\hat x_{k-1}$ with a {term}`prediction` that would be exactly right without {term}`noise`, then we can combine the prediction with the measurement, using some {term}`gain` $\alpha$, so that part of the noise in each averages out.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-step-by-step-example -->
    ### Step-by-Step Example

    As an example, imagine that after weighing yourself on your bathroom scale, you decide to start eating more in order to bulk up. You start weighing yourself every morning for four weeks to track your progress. For our EMA, we had 10 measurements per second. Here, we are only taking one measurement per day, and each daily reading is off by about 0.5 kg in either direction because of the water and food in your body[^daily-noise]:

    [^daily-noise]: Each daily reading is itself the output of the scale's own filter, so the scale's electrical noise is small. What remains is mostly real day-to-day variation in the water and food in your body. Since we want to track the slow trend in your weight, we treat that variation as noise: the "true value" $x_k$ is the trend.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="public/intro_alpha_beta_weight_measurements_fig.svg" class="graphic" alt="Twenty-eight daily weigh-ins that scatter by about half a kilogram around a slowly rising trend, from about 70 kg to about 72.7 kg." />
    """)
    return


@app.cell(hide_code=True)
def make_alpha_beta_weight_measurements_fig(
    IMAGES_DIR,
    bulk_days,
    bulk_z,
    np,
    plt,
):
    # jb: include=false
    _fig, _ax = plt.subplots(figsize=(7, 4))
    _ax.plot(
        bulk_days, bulk_z, "o",
        markerfacecolor="none", markeredgecolor="black", label="Measurement $z_k$",
    )
    _ax.set(
        xlabel="Time (days)",
        ylabel="Weight (kg)",
        xticks=bulk_days,
        ylim=(np.floor(bulk_z.min()) - 1, np.ceil(bulk_z.max()) + 1),
    )
    _ax.tick_params(axis="x", labelrotation=45)
    _ax.legend(loc="upper left")
    _ax.grid(visible=True, alpha=0.9, linewidth=0.4)
    _ax.set_title("Bulking Daily Weigh-Ins", style="italic")
    _fig.tight_layout()
    _fig.savefig(
        IMAGES_DIR / "intro_alpha_beta_weight_measurements_fig.svg", metadata={"Date": None}
    )
    plt.close(_fig)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    How fast should we expect your weight to change? An energy-balance estimate[^delta-prediction] predicts that if you eat about 3,300 kcal per day, your weight will increase by about 0.1 kg per day (0.7 kg per week). So we choose the same expected change every day, $\Delta x_k = 0.1$ kg, together with the gain $\alpha = 0.2$.

    [^delta-prediction]: For our example person, a moderately active 23-year-old man who is 175 cm tall and weighs 70 kg, a realistic rate of weight increase can be obtained with the following strategy:
        - Use the Mifflin–St Jeor estimate for BMR:
          $$\begin{aligned}
          \text{BMR} &\approx 10(\text{weight in kg}) + 6.25(\text{height in cm}) - 5(\text{age in years}) + 5\\
          &\approx 1{,}684\text{ kcal/day}.
          \end{aligned}$$
          (For women, the final $+5$ is replaced by $-161$.)
        - TDEE is commonly estimated by multiplying BMR by some activity multiplier. For moderate activity, 1.5 is used:
          $$\text{TDEE} \approx 1.5\,\text{BMR} \approx 2{,}526\text{ kcal/day}.$$
        - Estimate the energy balance from DEI and TDEE:
          $$\text{Energy Balance} = \text{DEI} - \text{TDEE}.$$
        - Max Wishnofsky's 1958 paper, *Caloric Equivalents of Gained or Lost Weight*, estimates that $7{,}700\text{ kcal} \approx 1\text{ kg}$ of body weight [@wishnofsky1958].
        - Estimate the daily weight change:
          $$\text{Weight Change (kg/day)} = \frac{\text{Energy Balance}}{7{,}700}.$$
          An increase of 0.1 kg per day therefore takes a surplus of $0.1 \times 7{,}700 = 770$ kcal per day, that is, a DEI of about $2{,}526 + 770 = 3{,}296$ kcal per day.

        All of these are rough population averages, so your true rate may well differ from the prediction; the rest of this section shows what happens when $\Delta x_k$ is wrong. Also, TDEE grows with body weight, so the same intake produces a slightly smaller increase as you grow; [Chapter 10](#ch10-sec-the-energy-balance-model) builds this into the prediction.
    """)
    return


@app.cell
def step_example(bulk_z):
    # jb: include=false
    # Hand computation of the first three days with alpha = 0.2 and expected change 0.1 kg/day
    _alpha, _dx = 0.2, 0.1
    ex_z = bulk_z[:3]
    ex_pred2 = ex_z[0] + _dx
    ex_innov2 = ex_z[1] - ex_pred2
    ex_est2 = ex_pred2 + _alpha * ex_innov2
    ex_pred3 = ex_est2 + _dx
    ex_innov3 = ex_z[2] - ex_pred3
    ex_est3 = ex_pred3 + _alpha * ex_innov3
    return ex_est2, ex_est3, ex_innov2, ex_innov3, ex_pred2, ex_pred3, ex_z


@app.cell(hide_code=True)
def _(
    ex_est2,
    ex_est3,
    ex_innov2,
    ex_innov3,
    ex_pred2,
    ex_pred3,
    ex_z,
    mo,
):
    mo.md(rf"""
    **Day 1:** The scale reads $z_1 = {ex_z[0]:.1f}$ kg. Using first-measurement initialization, we set our first estimate

    $$\hat x_1 = z_1 = {ex_z[0]:.1f}\text{{ kg}}.$$

    **Day 2:**

    - <u>Prediction Step</u>

      First we predict $x_2$ by adding the expected change to our previous estimate:

      $$\hat x^-_2 = \hat x_1 + \Delta x_2 = {ex_z[0]:.1f} + 0.1 = {ex_pred2:.2f}\text{{ kg}}.$$

    - <u>Measurement Update Step</u>

      Next, we use the measurement to update this prediction. The scale reads $z_2 = {ex_z[1]:.1f}$ kg, so the innovation is $\tilde y_2 = z_2 - \hat x^-_2 = {ex_innov2:.2f}$ kg, and our second estimate is

      $$\hat x_2 = \hat x^-_2 + \alpha\tilde y_2 = {ex_pred2:.2f} + 0.2\,({ex_innov2:.2f}) = {ex_est2:.2f}\text{{ kg}}.$$

    **Day 3:**

    - <u>Prediction Step</u>

      $$\hat x^-_3 = \hat x_2 + \Delta x_3 = {ex_est2:.2f} + 0.1 = {ex_pred3:.2f}\text{{ kg}}.$$

    - <u>Measurement Update Step</u>

      The scale reads $z_3 = {ex_z[2]:.1f}$ kg, so $\tilde y_3 = {ex_innov3:.2f}$ kg and

      $$\hat x_3 = \hat x^-_3 + \alpha\tilde y_3 = {ex_pred3:.2f} + 0.2\,({ex_innov3:.2f}) = {ex_est3:.2f}\text{{ kg}}.$$

    And then we continue in this fashion, repeating the prediction step and then the measurement update step for each of our future measurements.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-the-alpha-filter-in-code -->
    ### The Alpha Filter in Code

    In code, this could look like:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def alpha_filter(measurements, alpha, delta_x):
        "\"\"Alpha filter with a constant expected change delta_x.

        Uses first-measurement initialization. Returns arrays of the
        predictions x_pred[k] and the estimates x_hat[k], one entry per
        measurement (there is no prediction for k = 1, so that entry is NaN).
        "\"\"
        x_hat = measurements[0]  # x_hat[1] = z[1]
        predictions, estimates = [np.nan], [x_hat]
        for z in measurements[1:]:
            # Prediction step
            x_pred = x_hat + delta_x
            # Measurement update step
            x_hat = x_pred + alpha * (z - x_pred)
            predictions.append(x_pred)
            estimates.append(x_hat)
        return np.array(predictions), np.array(estimates)
    ```
    """)
    return


@app.cell
def _(np):
    # jb: include=false
    def alpha_filter(measurements, alpha, delta_x):
        """Alpha filter with a constant expected change delta_x.

        Uses first-measurement initialization. Returns arrays of the
        predictions x_pred[k] and the estimates x_hat[k], one entry per
        measurement (there is no prediction for k = 1, so that entry is NaN).
        """
        x_hat = measurements[0]  # x_hat[1] = z[1]
        predictions, estimates = [np.nan], [x_hat]
        for z in measurements[1:]:
            # Prediction step
            x_pred = x_hat + delta_x
            # Measurement update step
            x_hat = x_pred + alpha * (z - x_pred)
            predictions.append(x_pred)
            estimates.append(x_hat)
        return np.array(predictions), np.array(estimates)

    return (alpha_filter,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Let's run this filter on all 28 days of measurements. In this simulation, the true weight (black line) rises by exactly 0.1 kg per day, so $\Delta x = 0.1$ kg/day is the correct expected change. Use the sliders to change $\alpha$ and the expected change $\Delta x$, which is the same for every day.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    af_alpha = mo.ui.slider(
        start=0.05, stop=1.0, step=0.05, value=0.2, label=r"$\alpha$", show_value=True
    )
    af_dx = mo.ui.slider(
        start=-0.2, stop=0.5, step=0.025, value=0.1,
        label=r"$\Delta x$ (kg/day)", show_value=True,
    )
    return af_alpha, af_dx


@app.cell(hide_code=True)
def alpha_filter_fig_interactive(
    af_alpha,
    af_dx,
    alpha_filter,
    bulk_days,
    bulk_x,
    bulk_z,
    graphic,
    mo,
    np,
    plt,
):
    _pred, af_estimates = alpha_filter(bulk_z, af_alpha.value, af_dx.value)

    _fig, _ax = plt.subplots(figsize=(7, 4.2))
    _ax.plot(bulk_days, bulk_x, color="black", linewidth=1.2, label="True weight $x_k$")
    _ax.plot(
        bulk_days, bulk_z, "o",
        markerfacecolor="none", markeredgecolor="black", label="Measurement $z_k$",
    )
    _ax.plot(
        bulk_days, _pred, ":", color="red", marker="d", markersize=4,
        label=r"Prediction $\hat{x}_k^-$",
    )
    _ax.plot(bulk_days, af_estimates, color="C1", marker=".", label=r"Estimate $\hat{x}_k$")
    _lo = min(68.0, np.nanmin([_pred, af_estimates]) - 0.25)
    _hi = max(75.5, np.nanmax([_pred, af_estimates]) + 0.25)
    _ax.set(xlabel="Time (days)", ylabel="Weight (kg)", ylim=(_lo, _hi))
    _ax.legend(loc="upper left", fontsize="small")
    _ax.grid(visible=True, alpha=0.9, linewidth=0.4)
    _ax.set_title(
        rf"Alpha Filter with $\alpha = {af_alpha.value:.2f}$, $\Delta x = {af_dx.value:.3f}$ kg/day",
        style="italic",
    )
    _fig.tight_layout()
    _out = graphic(_fig)
    plt.close(_fig)

    mo.vstack([mo.hstack([af_alpha, af_dx], justify="start", wrap=True, gap=2), _out])
    return (af_estimates,)


@app.cell(hide_code=True)
def _(af_alpha, af_dx, af_estimates, bulk_rate, bulk_x, mo, np):
    _offset = (1 - af_alpha.value) / af_alpha.value * (af_dx.value - bulk_rate)
    _last_week = np.mean(af_estimates[-7:] - bulk_x[-7:])
    mo.md(rf"""
    With $\alpha = {af_alpha.value:.2f}$ and $\Delta x = {af_dx.value:.3f}$ kg/day, the estimates over the last week are on average {_last_week:+.2f} kg away from the true weight. The noise-free calculation below predicts a steady offset of {_offset:+.2f} kg.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Unsurprisingly, this works quite well when our value of $\Delta x$ is correct. When $\Delta x$ is wrong, however, the estimates drift away from the true weight until they settle at a constant offset. Try $\Delta x = 0.5$ kg/day, the kind of rate a careless diet calculation might suggest, or $\Delta x = 0$, which turns the alpha filter back into the EMA.

    We can compute this offset. Suppose there is no noise, the true weight changes by the same amount $c$ every step, and our constant expected change $\Delta x$ is wrong by $d = \Delta x - c$. Write $e_k = \hat x_k - x_k$ for the error at step $k$. Since $z_k = x_k$,

    $$\begin{aligned}
    e_k &= \hat x_k^- + \alpha(x_k - \hat x_k^-) - x_k\\
    &= (1-\alpha)(\hat x_k^- - x_k)\\
    &= (1-\alpha)(\hat x_{k-1} + \Delta x - x_{k-1} - c)\\
    &= (1-\alpha)(e_{k-1} + d).
    \end{aligned}$$

    The number $e^* = \frac{1-\alpha}{\alpha}\,d$ satisfies the same equation, $e^* = (1-\alpha)(e^* + d)$, as expanding the right-hand side confirms. Subtracting the two equations gives $e_k - e^* = (1-\alpha)(e_{k-1} - e^*)$, so each step multiplies the distance from $e^*$ by $1-\alpha$, and

    $$e_k - e^* = (1-\alpha)^{k-1}(e_1 - e^*).$$

    Since $0 \le 1-\alpha < 1$, the right-hand side shrinks toward 0 as $k$ grows, so the error settles at

    $$e^* = \frac{1-\alpha}{\alpha}\,(\Delta x - c).$$

    (With noise, the errors fluctuate around this value.) Two consequences stand out. First, the offset is proportional to the error in $\Delta x$, so a wrong $\Delta x$ never washes out. Second, it grows as $\alpha$ shrinks, so the small $\alpha$ we want for averaging away noise makes the offset worse. For the EMA ($\Delta x = 0$), the offset is $-\frac{1-\alpha}{\alpha}c$: the EMA lags behind a steadily rising weight by $\frac{1-\alpha}{\alpha}$ steps' worth of change, which is the lag from the noise-versus-lag trade-off above.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-beta-weighting-term -->
    ### Beta Weighting Term

    To fix this, we want some way to correct $\Delta x$ in addition to correcting our estimate. The innovations tell us how. If $\Delta x$ is too small, the measurements keep coming in above our predictions, so the innovations $\tilde y_k = z_k - \hat x_k^-$ are positive more often than not; if $\Delta x$ is too large, they are mostly negative. So, just as we correct the prediction of $x_k$ by $\alpha$ times the innovation, we can correct the expected change by a second gain $\beta$ times the innovation. Since the expected change is now estimated from the data, we give it a hat, $\widehat{\Delta x}_k$, and each step becomes:

    - **Prediction step:** $\hat x_k^- = \hat x_{k-1} + \widehat{\Delta x}_k$.
    - **Measurement update step:** with the innovation $\tilde y_k = z_k - \hat x_k^-$,

      $$\hat x_k = \hat x_k^- + \alpha\,\tilde y_k, \qquad \widehat{\Delta x}_{k+1} = \widehat{\Delta x}_k + \beta\,\tilde y_k.$$

    Here $\widehat{\Delta x}_{k+1}$ is our estimate of the change from step $k$ to step $k+1$, made after seeing $z_k$, and one step is one day ($\Delta t = 1$ day)[^beta-conventions]. This is the **alpha-beta filter**[^informal-alpha-beta]. We start it with first-measurement initialization, $\hat x_1 = z_1$, and an initial guess $\widehat{\Delta x}_2$ for the first day's change. With $\beta = 0$, it never changes $\widehat{\Delta x}$, and it is the alpha filter again.

    [^beta-conventions]: Other texts write the update of the change differently. Some track a rate per unit time, $\hat v_k = \widehat{\Delta x}_k/\Delta t$, and so scale $\beta$ by $1/\Delta t$: $\hat v_{k+1} = \hat v_k + \frac{\beta}{\Delta t}\,\tilde y_k$. Others update from the change in the estimate, $\widehat{\Delta x}_{k+1} = \widehat{\Delta x}_k + \beta'\big[(\hat x_k - \hat x_{k-1}) - \widehat{\Delta x}_k\big]$. Since $\hat x_k - \hat x_{k-1} = \widehat{\Delta x}_k + \alpha\tilde y_k$, the bracket equals $\alpha\tilde y_k$, so this is our form with $\beta = \alpha\beta'$.

    [^informal-alpha-beta]: [Chapter 13](#ch13-sec-alpha-beta-revisited) defines the {term}`alpha-beta filter` formally and shows how to choose its gains $\alpha$ and $\beta$ as those of a steady-state Kalman filter.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Why does this fix the offset? Repeat the noise-free calculation with a true change of $c$ per step. Write $e_k = \hat x_k - x_k$ for the error in the estimate and $d_k = \widehat{\Delta x}_{k+1} - c$ for the error in the expected change. The prediction misses by $\hat x_k^- - x_k = e_{k-1} + d_{k-1}$, so the innovation is $\tilde y_k = x_k - \hat x_k^- = -(e_{k-1} + d_{k-1})$, and the two update equations become

    $$e_k = (1-\alpha)(e_{k-1} + d_{k-1}), \qquad d_k = d_{k-1} - \beta\,(e_{k-1} + d_{k-1}).$$

    If the errors settle at constant values $e$ and $d$, the second equation gives $\beta(e + d) = 0$. So, if $\beta > 0$, then $e + d = 0$, and the first equation gives $e = (1-\alpha) \cdot 0 = 0$, and hence $d = 0$. Unlike the alpha filter, the only place the alpha-beta filter can settle is at *zero* error, whatever the initial guess $\widehat{\Delta x}_2$. Whether the errors actually get there depends on the gains: if they are too large, each correction overshoots by more than the last, and the errors grow without bound. For all gains with $0 < \alpha \le 1$ and $0 < \beta < 2$, which includes every setting of the sliders below except $\beta = 0$, the errors do shrink to zero[^ab-stability].

    [^ab-stability]: Together, the two error equations say that each step multiplies the pair $(e_{k-1}, d_{k-1})$ by a fixed matrix ([Appendix D: Matrices and Linear Maps](#appd-sec-matrices-and-linear-maps)), and the errors shrink to zero from every starting point exactly when both roots of $\lambda^2 - (2 - \alpha - \beta)\lambda + (1 - \alpha) = 0$, the eigenvalues of that matrix ([Appendix D: Eigenvalues and Eigenvectors](#appd-sec-eigenvalues-and-eigenvectors)), have magnitude less than 1. The [Jury stability criterion](https://en.wikipedia.org/wiki/Jury_stability_criterion) shows that this happens exactly when $0 < \alpha < 2$ and $0 < \beta < 4 - 2\alpha$. See also [Wikipedia: Alpha beta filter](https://en.wikipedia.org/wiki/Alpha_beta_filter).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-the-alpha-beta-filter-in-code -->
    ### The Alpha-Beta Filter in Code

    In code, the alpha-beta filter needs only a few more lines than the alpha filter:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ```python
    def alpha_beta_filter(measurements, alpha, beta, delta_x_initial):
        "\"\"Alpha-beta filter with first-measurement initialization.

        Returns arrays of the predictions x_pred[k], the estimates x_hat[k],
        and the expected changes delta_x_hat[k+1], one entry per measurement
        (there is no prediction for k = 1, so that entry is NaN).
        "\"\"
        x_hat = measurements[0]  # x_hat[1] = z[1]
        # delta_x_hat[2]: initial guess for the change from step 1 to 2
        delta_x_hat = delta_x_initial
        predictions, estimates, changes = [np.nan], [x_hat], [delta_x_hat]
        for z in measurements[1:]:
            # Prediction step
            x_pred = x_hat + delta_x_hat
            # Measurement update step
            innovation = z - x_pred
            x_hat = x_pred + alpha * innovation
            delta_x_hat = delta_x_hat + beta * innovation
            predictions.append(x_pred)
            estimates.append(x_hat)
            changes.append(delta_x_hat)
        return np.array(predictions), np.array(estimates), np.array(changes)
    ```
    """)
    return


@app.cell
def _(np):
    # jb: include=false
    def alpha_beta_filter(measurements, alpha, beta, delta_x_initial):
        """Alpha-beta filter with first-measurement initialization.

        Returns arrays of the predictions x_pred[k], the estimates x_hat[k],
        and the expected changes delta_x_hat[k+1], one entry per measurement
        (there is no prediction for k = 1, so that entry is NaN).
        """
        x_hat = measurements[0]  # x_hat[1] = z[1]
        # delta_x_hat[2]: initial guess for the change from step 1 to 2
        delta_x_hat = delta_x_initial
        predictions, estimates, changes = [np.nan], [x_hat], [delta_x_hat]
        for z in measurements[1:]:
            # Prediction step
            x_pred = x_hat + delta_x_hat
            # Measurement update step
            innovation = z - x_pred
            x_hat = x_pred + alpha * innovation
            delta_x_hat = delta_x_hat + beta * innovation
            predictions.append(x_pred)
            estimates.append(x_hat)
            changes.append(delta_x_hat)
        return np.array(predictions), np.array(estimates), np.array(changes)

    return (alpha_beta_filter,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Try it on the same 28 days of data. The initial guess starts at $\widehat{\Delta x}_2 = 0$ ("I have no idea how fast my weight is going up"). Watch the lower panel, where $\beta$ pulls the expected change toward the true 0.1 kg/day. Then set $\beta = 0$ to get the alpha filter back, with its offset, or start from the careless guess of 0.5 kg/day.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    ab_alpha = mo.ui.slider(
        start=0.05, stop=1.0, step=0.05, value=0.3, label=r"$\alpha$", show_value=True
    )
    ab_beta = mo.ui.slider(
        start=0.0, stop=0.3, step=0.01, value=0.03, label=r"$\beta$", show_value=True
    )
    ab_dx0 = mo.ui.slider(
        start=-0.2, stop=0.5, step=0.025, value=0.0,
        label=r"Initial $\widehat{\Delta x}_2$ (kg/day)", show_value=True,
    )
    return ab_alpha, ab_beta, ab_dx0


@app.cell(hide_code=True)
def alpha_beta_fig_interactive(
    ab_alpha,
    ab_beta,
    ab_dx0,
    alpha_beta_filter,
    bulk_days,
    bulk_rate,
    bulk_x,
    bulk_z,
    graphic,
    mo,
    np,
    plt,
):
    _pred, ab_estimates, ab_changes = alpha_beta_filter(
        bulk_z, ab_alpha.value, ab_beta.value, ab_dx0.value
    )

    _fig, (_ax, _ax_rate) = plt.subplots(
        2, 1, figsize=(7, 6), sharex=True, gridspec_kw={"height_ratios": [2, 1]}
    )
    _ax.plot(bulk_days, bulk_x, color="black", linewidth=1.2, label="True weight $x_k$")
    _ax.plot(
        bulk_days, bulk_z, "o",
        markerfacecolor="none", markeredgecolor="black", label="Measurement $z_k$",
    )
    _ax.plot(
        bulk_days, _pred, ":", color="red", marker="d", markersize=4,
        label=r"Prediction $\hat{x}_k^-$",
    )
    _ax.plot(bulk_days, ab_estimates, color="C1", marker=".", label=r"Estimate $\hat{x}_k$")
    _lo = min(68.0, np.nanmin([_pred, ab_estimates]) - 0.25)
    _hi = max(75.5, np.nanmax([_pred, ab_estimates]) + 0.25)
    _ax.set(ylabel="Weight (kg)", ylim=(_lo, _hi))
    _ax.legend(loc="upper left", fontsize="small")
    _ax.grid(visible=True, alpha=0.9, linewidth=0.4)
    _ax.set_title(
        rf"Alpha-Beta Filter with $\alpha = {ab_alpha.value:.2f}$, $\beta = {ab_beta.value:.2f}$",
        style="italic",
    )

    _ax_rate.axhline(bulk_rate, color="black", linewidth=1.2, label="True change per day")
    _ax_rate.plot(
        bulk_days, ab_changes, color="C1", marker=".",
        label=r"Expected change $\widehat{\Delta x}_{k+1}$",
    )
    _ax_rate.set(
        xlabel="Time (days)",
        ylabel="Change (kg/day)",
        ylim=(min(-0.25, ab_changes.min() - 0.05), max(0.55, ab_changes.max() + 0.05)),
    )
    _ax_rate.legend(loc="upper right", fontsize="small")
    _ax_rate.grid(visible=True, alpha=0.9, linewidth=0.4)
    _fig.tight_layout()
    _out = graphic(_fig)
    plt.close(_fig)

    mo.vstack([mo.hstack([ab_alpha, ab_beta, ab_dx0], justify="start", wrap=True, gap=2), _out])
    return ab_changes, ab_estimates


@app.cell(hide_code=True)
def _(ab_changes, ab_estimates, bulk_rate, bulk_x, mo):
    mo.md(rf"""
    After 28 days, the alpha-beta filter estimates the change per day as {ab_changes[-1]:.3f} kg/day (true: {bulk_rate:.3f} kg/day) and your weight as {ab_estimates[-1]:.2f} kg (true: {bulk_x[-1]:.2f} kg).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// caution | ⚠️ **Assumptions and Failure Modes**
    - **Alpha filter: the expected change is right.** If $\Delta x$ is wrong by $d$ at every step, the {term}`estimates <estimate>` settle at an offset of $\frac{1-\alpha}{\alpha}\,d$, as computed above.
    - **{term}`Alpha-beta filter <alpha-beta filter>`: the change per step is (nearly) constant.** The filter learns a single rate. If the rate itself changes, say because you switch diets halfway through, the estimates lag behind until $\widehat{\Delta x}$ catches up, and the smaller $\beta$ is, the longer that takes.
    - **{term}`Gains <gain>` in the stable range.** If $\alpha$ or $\beta$ is too large, each correction overshoots, and the errors grow instead of shrinking.
    - **{term}`Measurement noise <measurement noise>`, as before:** zero mean and unrelated from one measurement to the next. Water weight that persists for several days violates the second assumption, and the filters will partly mistake it for a real change.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-summary -->
    ## Summary

    Our goal when designing a signal filter is to estimate the true values $x_k$ from noisy measurements $z_k$. If the noise has mean zero and is unrelated from one measurement to the next, then combining measurements reduces the variance of the noise in our estimate. Every filter in this chapter does this recursively: it forms a {term}`prediction` $\hat x_k^-$ of $x_k$, compares it with the measurement to get the {term}`innovation` $\tilde y_k = z_k - \hat x_k^-$, and adds the innovation, multiplied by a {term}`gain`, to the prediction:

    $$\hat{x}_k = \hat x_k^- + \alpha (z_k - \hat x_k^-).$$

    The four filters differ only in how they form the prediction and which gains they use:

    | Filter | Prediction $\hat x_k^-$ | Gains |
    |:---|:---:|:---|
    | Cumulative average | $\hat x_{k-1}$ | $\frac1k$ |
    | Exponential moving average | $\hat x_{k-1}$ | $\alpha$ |
    | Alpha filter | $\hat x_{k-1} + \Delta x_k$ | $\alpha$ |
    | Alpha-beta filter | $\hat x_{k-1} + \widehat{\Delta x}_k$ | $\alpha$ for the estimate, $\beta$ for the expected change:<br>$\widehat{\Delta x}_{k+1} = \widehat{\Delta x}_k + \beta\,\tilde y_k$ |

    Smaller gains average away more noise but respond more slowly to real changes. The second gain $\beta$ corrects the expected change using the same innovations, which removes the steady offset that a wrong expected change causes in the alpha filter.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- label: intro-sec-whats-next -->
    ## What's Next

    So far we have chosen the gains $\alpha$ (and $\beta$) by feel. Both the prediction $\hat x_k^-$ and the measurement $z_k$ are noisy, so the estimate $\hat x_k = \hat x_k^- + \alpha(z_k - \hat x_k^-)$ is noisy too, and how noisy depends on $\alpha$. A natural question is therefore:

    > Given some amounts of noise in our prediction ($\hat x_k^-$) and measurement ($z_k$), what value of $\alpha$ makes the error of our estimate ($\hat x_k$) as small as possible?

    **Part I: Choosing Alpha** is dedicated to answering this question. Since modeling noise relies on probability, probability is built on set theory, and set theory is built on logic, we introduce these topics along the way: logic in [Chapter 1](#ch1), sets in [Chapters 2](#ch2) and [3](#ch3), and probability in [Chapters 4](#ch4) through [6](#ch6). [Chapter 7](#ch7) then answers the question. Write $P_k^-$ for the variance of the prediction's error and $R$ for the variance of the measurement's noise. If both errors have mean zero and are unrelated, the $\alpha$ that gives the error of $\hat x_k$ the smallest variance is the prediction's share of the total variance ([Chapter 7: Optimal Gain](#ch7-thm-optimal-gain)),

    $$\alpha = \frac{P_k^-}{P_k^- + R},$$

    so the noisier the prediction is compared with the measurement, the larger $\alpha$ should be. A special case settles our first filter: when the true value is constant and nothing is known about it before the first measurement, choosing this $\alpha$ at every step gives exactly the cumulative average's gains $\frac1k$ ([Chapter 7: Optimal Gains for a Constant](#ch7-thm-optimal-gains-for-a-constant)). [Chapter 8](#ch8) reinterprets the answer using Bayes' theorem.

    Once we know the optimal $\alpha$ for given levels of noise in $\hat x_k^-$ and $z_k$, the remaining parts answer the following questions.

    **Part II: The Scalar Kalman Filter** ([Chapters 9](#ch9) through [11](#ch11))

    > How do we determine the levels of noise in $\hat x_k^-$ and $z_k$?

    (Spoiler: $z_k$ will be pretty simple, but $\hat x_k^-$ will take a bit more work. The answer is the Kalman filter, and [Chapter 9](#ch9-thm-the-steady-state-kalman-filter-is-an-ema) shows that in the long run it becomes an EMA, which finally tells us how to choose the EMA's $\alpha$.)

    > What is the best way to calculate $\hat x_k^-$?

    (There are endless ways to do this, and we will not cover them all. [Chapter 10](#ch10) shows how to build a model of how the true value changes, and how to judge whether it is a good one.)

    > What if my sensor doesn't measure the real-world value I want to know?

    (Time for measurement functions in [Chapter 11](#ch11)!)

    **Part III: State Vectors** ([Chapters 12](#ch12) through [14](#ch14))

    > What if my real-world value can't be represented as a scalar?

    (Time for state vectors! The alpha-beta filter already tracks two numbers, a weight and its change per day. [Chapter 13](#ch13-thm-the-alpha-beta-filter-is-a-constant-gain-kalman-filter) shows that it is a special case of the multivariate Kalman filter, and [Chapter 14](#ch14) covers tuning, sensor fusion, and checking that a filter is working.)

    **Part IV: Nonlinearity** ([Chapters 15](#ch15) and [16](#ch16))

    > What if I expect my real-world value to change in super weird, nonlinear ways?

    (Linear approximation techniques in the extended Kalman filter, then sigma points in the unscented Kalman filter.)

    **Part V: Orientation** ([Chapters 17](#ch17) through [19](#ch19))

    > What if I need to avoid singularities in my state representation?

    (Quaternion time! We represent orientation with rotation matrices and quaternions, then build an AHRS that fuses gyroscopes, accelerometers, and magnetometers.)

    **Part VI: Inertial Navigation for Gait** ([Chapters 20](#ch20) and [21](#ch21))

    > Can a single IMU strapped to a shoe measure how someone walks?

    (We put everything together: we integrate the IMU's measurements to track the foot, and correct the resulting drift every time the foot is flat on the ground, to measure stride length, cadence, and gait speed.)

    **Optional appendices.** Four appendices build foundational material from the ground up: [Appendix A: Formal Logic](#appa), [Appendix B: Constructing the Number Systems](#appb), [Appendix C: Calculus](#appc), and [Appendix D: Linear Algebra](#appd). You don't need to read them front to back. Every chapter after this one opens with a Prerequisites box that lists exactly which appendix sections it relies on, so read a section when a chapter points to it and the material is new to you. In particular, if they are unfamiliar, read Appendix C's sections on sequences and series before Chapter 4, and Appendix D before Part III.

    We begin with [Chapter 1: Language of Logic](#ch1).
    """)
    return


if __name__ == "__main__":
    app.run()
