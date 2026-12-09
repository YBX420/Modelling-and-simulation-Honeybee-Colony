// Submission report: honeybee–Varroa treatment design.
// Compile from this folder:  typst compile submission.typ
// Self-contained template: no external packages, only fonts bundled with Typst.

// ---------------------------------------------------------------- template
#let accent = rgb("#1f4e79")
#let soft = rgb("#eef3f8")
#let repo = "https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony"
#let blob = repo + "/blob/main/simulation/"
#let project-page = "https://ybx420.github.io/Modelling-and-simulation-Honeybee-Colony/project-page/index_en.html"

#set document(title: "Suppressing Varroa invasion and protecting a seasonal honeybee colony")
#set page(
  paper: "a4",
  margin: (x: 2.3cm, top: 2.5cm, bottom: 2.4cm),
  numbering: "1",
  header: context {
    if counter(page).get().first() > 1 [
      #set text(8.5pt, fill: luma(110))
      DESE71019 Modelling and Simulation #h(1fr) Varroa treatment design
      #v(-4pt)
      #line(length: 100%, stroke: 0.4pt + luma(190))
    ]
  },
)
#set text(font: "New Computer Modern", size: 10.5pt, lang: "en", region: "gb")
#set par(justify: true, leading: 0.62em, spacing: 0.95em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): it => {
  v(0.9em)
  set text(13pt, fill: accent, weight: "bold")
  it
  v(0.25em)
}
#show heading.where(level: 2): it => {
  v(0.5em)
  set text(11pt, fill: accent, weight: "bold")
  it
}
#set math.equation(numbering: "(1)")
#show link: set text(fill: accent)
#show ref: set text(fill: accent)
#set figure(gap: 0.7em)
#show figure.caption: it => {
  set text(9pt)
  set par(justify: true)
  block(width: 100%, inset: (x: 0.4cm))[*#it.supplement #context it.counter.display(it.numbering).* #it.body]
}
#show figure.where(kind: table): set figure.caption(position: top)
#set table(
  stroke: (x, y) => if y == 0 { (bottom: 0.7pt + accent) } else { (bottom: 0.3pt + luma(215)) },
  inset: (x: 5pt, y: 4pt),
  fill: (x, y) => if y == 0 { soft },
)
#show table: set text(8.8pt)
#show table: set par(justify: false)
#show table.cell.where(y: 0): set text(weight: "bold")

// Visible placeholder for text the author must supply.
#let todo(body) = block(
  width: 100%, fill: rgb("#fff4cc"), inset: 8pt, radius: 2pt,
  stroke: 0.6pt + rgb("#d4a017"),
)[#set text(9.5pt); *TO COMPLETE:* #body]

#let fig(path, caption, width: 100%) = figure(image(path, width: width), caption: caption, gap: 13pt)

// Figure 10(b): the saved plot labels two rows "Threshold, ...". Until the plot is
// regenerated from the notebook, cover its label column and redraw the labels with
// the strategy names used in Tables 3 and 4. Delete this overlay after regenerating.
#let timeline-fig = layout(size => {
  let w = size.width * 0.96
  let h = w * 564 / 1829
  let rows = ((0.103, [No treatment]), (0.230, [Winter]), (0.356, [Summer, cap-penetrating]),
    (0.484, [Monitor and treat,\ at most 2 a year]), (0.610, [Monitor and treat,\ no limit]), (0.738, [Q-learning]))
  box(width: w, height: h, {
    place(image("outputs/figures/policy_timeline.png", width: w))
    place(rect(width: w * 0.236, height: h * 0.80, fill: white, stroke: none))
    for (fy, name) in rows {
      place(dy: h * fy, box(width: w * 0.227, height: 0pt, align(right + horizon, {
        set text(6.6pt, font: "Arial"); set par(leading: 0.35em, justify: false); name
      })))
    }
  })
})

// ---------------------------------------------------------------- title page
#align(center)[
  #v(1.2cm)
  #text(9.5pt, fill: luma(100), tracking: 0.5pt)[IMPERIAL COLLEGE LONDON · DYSON SCHOOL OF DESIGN ENGINEERING]
  #v(0.2cm)
  #text(9.5pt, fill: luma(100))[DESE71019 Modelling and Simulation · Coursework 2026/27]
  #v(1cm)
  #text(21pt, weight: "bold", fill: accent)[Suppressing Varroa invasion and protecting a seasonal honeybee colony]
  #v(0.35cm)
  #text(12pt, style: "italic")[When should a beekeeper treat, and does the rule that stops mites spreading also save the hive?]
  #v(0.9cm)
  #text(11pt)[*Carsten Zhang (CID:02415794)* · *Boxuan Ye (CID:02383865)*]
  #v(0.15cm)
  #text(10pt)[December 2026]
  #v(0.35cm)
  #text(9.5pt)[
    Executable notebook: #link(blob + "honeybee_varroa.ipynb")[`honeybee_varroa.ipynb`] ·
    Repository: #link(repo)[`Modelling-and-simulation-Honeybee-Colony`]
  ]
  #v(0.1cm)
  #text(9.5pt)[Interactive project page, where you pick the treatment dates and watch the colony: #link(project-page)[`project-page`]]
]

#v(1fr)

*Declaration of originality and use of generative AI.* 

We used generative AI tools to improve the clarity of the report, assist with writing and debugging code, and identify candidate references during literature review. All suggested text edits, code implementations, experimental outputs, and bibliographic citations were independently reviewed, tested, and verified by us against primary sources. We take full responsibility for all claims, results, code, and references in this report.

#pagebreak()

#outline(indent: auto, depth: 2)

#pagebreak()

// ---------------------------------------------------------------- body
= The treatment decision <sec:context>

Every autumn a beekeeper must decide whether to treat a hive against the parasitic mite _Varroa destructor_. A treatment applied too early leaves the mites time to rebuild before winter, while one applied too late may reach a colony that is already in decline. In field trials that compared July, August and September treatments, the timing of treatment affected how many colonies survived the following winter @vandooremalen2012. Each treatment also costs money and labour, and some cost adult bees as well as mites. This report treats the choice as an engineering design problem. The design variables are the timing of each treatment, the number of treatments allowed per year, and whether treatments follow a fixed calendar or respond to a measurement of the mite load.

== Two life cycles and how they interact

The model has to capture the two life cycles shown in @fig:life. A worker bee spends about 21 days as brood, made up of three days as an egg, about six as an open larva fed by nurse bees and about twelve as a pupa in a wax-capped cell @winston1987. It then emerges (_ecloses_) as an adult, works inside the hive for some weeks, and finally becomes a _forager_ that flies out for food and dies within a few weeks. The queen lays the eggs, and her laying rate peaks in midsummer and falls almost to zero in winter @chen2023.

A female Varroa mite alternates between two places. As a _phoretic_ mite it rides on an adult bee and feeds on it. To reproduce, it enters a larval cell just before the cell is capped, lays eggs on the developing pupa, and emerges with the young bee together with its mated daughters @martin1998. In winter there is almost no brood, so every mite is phoretic and none breed. The two cycles are therefore coupled in both directions. Mites need bee brood to multiply, and feeding mites shorten the lives of adult bees.

#fig("outputs/figures/life_cycle.svg", width: 100%)[Worker development and the female Varroa cycle. Numbered markers link cell entry (1) and adult emergence (2) across the two sequences. The model tracks hive workers, foragers and both mite stages, while bee brood enters only through the adult emergence rate.] <fig:life>

== Two objectives

The decision serves two objectives that need not agree. _Suppression_ requires a small number of newly arrived mites to shrink from year to year. _Protection_ requires a colony that already carries a mite load to stay above 1,000 adults, a level we call the _dip threshold_. A colony has a _dip_ if it spends 14 consecutive days below the dip threshold, and it _collapses_ if it falls below one adult. _Survival_, meaning no collapse, is a weaker requirement than protection. The threshold is an assumption, and @app:sens shows that thresholds of 500 and 2,000 adults change the results little. The central question of the report is whether a strategy that achieves suppression also achieves protection.

The system is a single managed colony on a 365-day calendar. There is no swarming, no mites drift in from other hives and there is no weather noise, so the model is deterministic. Disease and the different physiology of winter bees are not modelled, and bee brood enters only through the rate at which new adults emerge. Treatments act instantly, and the mite load is measured exactly and at no cost. Each stage below states the further assumptions it adds, and @app:params lists every parameter with its source. Because the mite growth and harm parameters are scenario inputs rather than field-calibrated values, the results compare mechanisms and strategies and should not be read as forecasts for a particular apiary (@sec:sens).

= Model ladder <sec:ladder>

The model is built in six stages, summarised in @tab:ladder. Each stage removes one simplification of the stage before, adds one behaviour, and introduces the analysis method that behaviour needs. @fig:system shows the four states of the final model and how bees and mites are coupled. Seasonal laying sets adult emergence, the brood switch turns mite invasion and reproduction on and off, and mite harm raises forager mortality.

#figure(
  table(
    columns: (auto, auto, 1fr, 1fr, 1fr),
    align: left,
    [Stage], [States], [Added], [New behaviour], [Method],
    [1 Adult bees], [2], [emergence, recruitment, forager death], [extinction threshold], [fixed points, eigenvalues, scaling],
    [2 Stress], [2], [stress and crowding losses], [two stable states, fold, hysteresis], [continuation, fold condition],
    [3 Seasons], [2, yearly cycle], [seasonal laying], [the fold moves to lower stress], [yearly map, Newton shooting],
    [4 Mites], [2, linear], [phoretic and brood mites], [invasion threshold in colony size], [eigenvalues of a $2 times 2$ matrix],
    [5 Coupled], [4], [brood season, mite harm], [Floquet threshold, transcritical exchange], [Floquet multipliers, Lyapunov exponents],
    [6 Treatment], [4, with jumps], [instantaneous treatments], [dip before the first treatment], [event location, paired ensembles],
  ),
  caption: [The model ladder. Each stage keeps everything in the row above it and adds the process in the third column.],
) <tab:ladder>

#fig("outputs/figures/system_diagram.svg", width: 100%)[The final four-state model. Solid arrows are population flows and dashed connectors are effects on rates. The strip below shows the jumps at a treatment, from the state just before it ($-$) to just after it ($+$).] <fig:system>

== Stage 1: adult bees <sec:khoury>

The first question is whether a colony can sustain itself at all. #cite(<khoury2011>, form: "prose") answer it with a model of adult workers only, split into hive workers $H$ and foragers $F$, with $N = H + F$ adults in total. Brood is not tracked. Instead, new adults emerge at a rate that grows with colony size, because a larger colony can rear more of the queen's eggs. Hive workers are assumed to die at a negligible rate, the population is large enough to treat as continuous, and all rates are constant. The model is
$ (d H)/(d t) = L N/(w + N) - H R, quad (d F)/(d t) = H R - m F, quad R = alpha - sigma F/N, $ <eq:khoury>
where $L = 2000$ bees/day is the _emergence capacity_, the rate at which new adults would emerge in a very large colony, set by the queen's laying rate. Emergence reaches half of this capacity when the colony has $w = 27,000$ adults @khoury2011. Hive workers become foragers at the recruitment rate $R$, which is at most $alpha = 0.25$ per day and is reduced by social inhibition of strength $sigma = 0.75$ per day when foragers are already plentiful. #cite(<khoury2011>, form: "prose") vary the forager death rate $m$ to represent forager losses, and we use $m = 0.24$ per day, their example of a colony that persists.

The five parameters reduce to three after scaling. Measuring bees in units of $w$ and time in units of $1\/alpha = 4$ days, with $h = H\/w$, $f = F\/w$, $n = h + f$ and $tau = alpha t$, and dividing @eq:khoury by $alpha w$ gives
$ (d h)/(d tau) = Lambda n/(1 + n) - h r, quad (d f)/(d tau) = h r - hat(m) f, quad r = 1 - s f/n. $
The group $Lambda = L\/(alpha w) = 0.296$ compares laying with recruitment, $s = sigma\/alpha = 3$ measures inhibition and $hat(m) = m\/alpha = 0.96$ compares forager death with recruitment. These three groups, rather than the five original parameters, decide the fate of the colony, as the threshold below shows.

At equilibrium the forager fraction $q = F\/N$ solves $sigma q^2 - (alpha + sigma + m) q + alpha = 0$ and the colony size is $N^* = L\/(m q) - w$, which gives $N^* = 8,458$ adults at $m = 0.24$ per day. The Jacobian there has two real negative eigenvalues, $-0.830$ and $-0.014$ per day, so the equilibrium is a stable node to which a disturbed colony returns without oscillating (@fig:khoury a). The fast eigenvalue, with a time scale of about a day, restores the proportion of foragers, and the slow one, with a time scale of about 70 days, regrows or shrinks the whole colony (@fig:khoury b). The equilibrium reaches zero when $hat(m) q = Lambda$, which gives the published threshold $m_c = 0.355$ per day. At this point the colony branch meets the extinction state and the two exchange stability in a transcritical bifurcation (@fig:khoury c). Because $F\/N$ is undefined at $N = 0$, the right-hand side is not differentiable there, so we read the exchange from the colony branch reaching zero, as #cite(<khoury2011>, form: "prose") do, and not from a Jacobian at the origin. A colony whose foragers die faster than this cannot replace them. Below $m_c$ the colony persists, and as $m$ rises past it the colony declines smoothly to zero.

#fig("outputs/figures/khoury-report.png")[Stage 1. (a) Phase plane at $m = 0.24$ per day. Every trajectory approaches the stable node, first quickly onto the nullclines and then slowly along them. (b) Time series of a new colony of 9,000 hive workers. (c) Equilibrium size against forager death rate, which reaches zero at $m_c = 0.355$ per day.] <fig:khoury>

== Stage 2: stress and sudden collapse <sec:booton>

Real colonies often collapse suddenly rather than shrinking smoothly, so the second question is what makes a sudden collapse possible. #cite(<booton2017>, form: "prose") answer it with an external stress, such as pesticide or disease, that removes a roughly fixed number of bees per day whatever the colony size. They also add a weak crowding loss among hive workers and an offset that keeps recruitment finite in a very small colony. The model becomes
$ (d H)/(d t) = L N/(w+N) - H R - S H - gamma N H, quad (d F)/(d t) = H R - m F - S F, \
  R = alpha - sigma F/(k + N), quad S = mu/(phi + N), $ <eq:booton>
where $S$ is the stress loss per bee. In a large colony the total loss $S N$ approaches $mu$ bees per day, so $mu$ measures the strength of the stress, and the offset $phi = 0.402$ bees only keeps $S$ finite as $N arrow 0$. The crowding coefficient is $gamma = 10^(-7)$ per bee per day and the recruitment offset is $k = 0.1$ bees. From this stage on we also use the smaller forager death rate of #cite(<booton2017>, form: "prose"), $m = 0.1$ per day, which lets a colony hold about 30,000 adults even under a stress of 150 bees/day, rather than the 8,458 of Stage 1.

A fixed loss is easy for a large colony to absorb but not for a small one, whose loss per bee is much higher. The result is a strong Allee effect, in which a colony below some size shrinks further. At $mu = 150$ bees/day a stable colony of about 22,000 hive workers and 8,000 foragers coexists with the stable extinction state. Between them lies a saddle of about 2,900 hive workers and 1,100 foragers. The trajectories that flow into the saddle form the boundary between the two basins of attraction, so two colonies that start a few hundred bees apart can end at different attractors (@fig:booton a).

Natural-parameter continuation with Newton's method follows the equilibria as $mu$ increases and shows the stable colony and the saddle approaching each other. They meet and disappear in a saddle-node fold at $mu = 287.7$ bees/day, which we locate by solving the equilibrium equations together with $det J = 0$, the condition for a zero eigenvalue. A slow stress ramp reveals hysteresis (@fig:booton b), because once the colony has collapsed past the fold, removing the stress does not bring it back. Close to the fold the recovery time from a small disturbance grows without bound (@fig:booton c), which would warn of the coming collapse.

#fig("outputs/figures/booton_phase.png")[Stage 2. (a) Phase plane at $mu = 150$ bees/day. The separatrix through the saddle divides colonies that recover (blue) from those that die out (red). (b) Equilibrium branches against stress. A slow ramp up and back down follows the stable branch to the fold, collapses, and does not return. (c) Recovery time diverges at the fold.] <fig:booton>

== Stage 3: seasonal laying <sec:seasonal>

How much does winter weaken a colony? In Stage 2 the queen lays at the same rate all year, whereas real laying rises in spring, peaks in midsummer and nearly stops in winter. #cite(<chen2023>, form: "prose") model this with cosine functions, and we follow them by replacing the constant $L$ with
$ L(t) = L_0 [1 + epsilon cos(2 pi (t - psi)\/365)], $
where $t$ is in days from 1 January and $L_0 = 2000$ bees/day is now the yearly mean of the emergence capacity. The amplitude $epsilon = 0.6$ gives a winter minimum of 800 and a summer peak of 3,200 bees/day, and the peak falls on day $psi = 172$ (21 June, the summer solstice). Both $epsilon$ and $psi$ are assumed, and @app:sens reports the effect of varying them.

With seasonal laying the colony no longer settles to a fixed point but to a repeating yearly cycle. Such a cycle is studied with the _stroboscopic Poincaré map_ $P$, which takes the state of the colony on one calendar day and returns its state on the same day a year later. A yearly cycle is a fixed point of this map, with $P(bold(y)) = bold(y)$, and we find it by applying Newton's method to a one-year integration, a technique known as _shooting_. The stability of the cycle is set by the eigenvalues of the Jacobian $D P$, and the seasonal fold is where one of them reaches 1, so that $det(D P - I) = 0$.

Seasonality makes the colony much more fragile. At $mu = 200$ a colony with constant laying settles at about 27,000 adults, whereas the same colony with seasonal laying dies in its first winter, when few new bees emerge (@fig:seasonal a). The seasonal fold accordingly lies at $mu = 131.7$ bees/day, less than half of the constant-laying value (@fig:seasonal b).

#fig("outputs/figures/seasonal_fold-report.png")[Stage 3. (a) Adults over three years under constant and seasonal laying at stresses of 100 and 200 bees/day, with winter shaded. (b) At the fold, the stable colony disappears. The threshold is 287.7 bees/day with constant laying and 131.7 with seasonal laying.] <fig:seasonal>

== Stage 4: mites at constant colony size <sec:mites>

Up to this point the stress has been a generic external loss. Stages 4 and 5 replace it with Varroa, and Stage 4 first asks when a mite population can grow at all, before the mites are coupled to the bees. #cite(<saff2026>, form: "prose") split the mites into phoretic mites $V_P$, which ride on adult bees, and brood mites $V_R$ in capped cells, and we adopt the same split. In this stage the colony size $N$ is held fixed, brood is always present, and the mites do not yet harm the bees. The mite model is
$ (d V_P)/(d t) = nu s_e V_R - (a + delta) V_P, quad (d V_R)/(d t) = a V_P - s_e V_R, quad a = gamma_m N. $ <eq:mites>
Phoretic mites invade brood cells at rate $a$, which is proportional to colony size because a larger colony has more cells to invade, with invasion coefficient $gamma_m = 8 times 10^(-6)$ per bee per day. Brood mites emerge at rate $s_e = 1\/11.75$ per day, the inverse of the capped period of worker brood @martin1998. Each emerging mother mite returns $nu = 1.42$ mated females, herself included, and phoretic mites die at rate $delta = 0.006$ per day @martin1998. The two remaining values, $gamma_m$ and $nu$, are fitted to two conditions in a colony of 25,000 adults. A phoretic mite should ride on bees for about five days, $1\/(a + delta)$, before entering a cell, and the mite population should grow at 0.021 per day, the growth rate while brood is present reported by #cite(<martin1998>, form: "prose").

Because @eq:mites is linear, it can be written as $dot(bold(V)) = M bold(V)$ with
$ M = mat(-(a + delta), nu s_e; a, -s_e), quad tr M = -(a + delta + s_e) < 0, quad det M = s_e [delta - a(nu - 1)]. $
The trace of $M$ is always negative, so the mite-free state can lose stability only when a real eigenvalue crosses zero, which happens when $det M$ changes sign. Mites therefore grow when $a(nu - 1) > delta$, which gives
$ N > N_c = delta / (gamma_m (nu - 1)) = 0.006 / (8 times 10^(-6) times 0.42) approx 1,786 "adults". $ <eq:nc>
Mites can breed only by entering brood cells, and they find cells faster in a larger colony, so below about 1,800 adults they die faster than they reproduce.

== Stage 5: the coupled seasonal model <sec:full>

A real colony changes size through the year, has no brood in winter and is harmed by its mites. Stage 5 adds all three effects by joining the seasonal bee model of Stage 3 to the mite model of Stage 4. The stress term is removed, and instead the mites raise the forager death rate by an amount $b$. Bee brood is reared only during a brood season from day 105 (mid-April) to day 288 (mid-October), 183 days in all. The length of the brood season varies with climate and is uncertain, so we also test shorter seasons of 128 and 155.5 days with the same midpoint, the 128-day season matching the one used by #cite(<martin1998>, form: "prose"). Outside the brood season mites cannot invade cells ($a = 0$), no new daughters emerge ($nu = 1$), and phoretic mites die more slowly, at $delta_w = 0.002$ per day @martin1998. A switch $chi(t)$, equal to 1 in the brood season and 0 outside it, turns these processes on and off in
$ (d H)/(d t) &= L(t) N/(w+N) - H R - gamma N H, \
  (d F)/(d t) &= H R - m F - b F, \
  (d V_P)/(d t) &= nu(t) s_e V_R - (a(t) + delta(t)) V_P, \
  (d V_R)/(d t) &= a(t) V_P - s_e V_R, $ <eq:full>
with $a(t) = gamma_m N chi(t)$ and $nu(t) = 1 + 0.42 chi(t)$, and with $delta(t)$ equal to $delta$ in the brood season and $delta_w$ outside it. The switch makes the right-hand side jump twice a year, so the system is _piecewise-smooth_.

How mites shorten forager lives is not known quantitatively, so we compare three harm laws that differ in how the harm per bee changes as the colony shrinks,
$ b_"ratio" = c V_P / N, quad b_"phoretic mass" = c V_P / N_"ref", quad b_"mass action" = 0.35 c (V_P + V_R) / N_"ref". $ <eq:harm>
Under _ratio_ harm each bee's risk depends on the number of mites per bee, so the same mites do more damage when fewer bees share them. Under the two _mass_ laws the damage depends only on how many mites there are. The reference size $N_"ref" = 25,000$ adults makes $c$ comparable across laws. The factor 0.35 is the share of mites that are phoretic in a growing population at 25,000 adults, taken from the eigenvector of $M$ in Stage 4. With this factor, mass-action harm from all mites equals phoretic mass harm in such a colony. The harm strength $c$ is the least certain parameter in the model. It is constrained by field observations of which late-October loads a colony survives (@app:calib), and these give scenario bands of $c = 0.100$–$0.182$ for the ratio and phoretic mass laws and $c = 1.48$–$2.69$ for mass action. Analyses that need a single scenario use ratio harm, the most damaging of the three laws, with $c = 0.147$, a point inside its band taken from the calibration grid (@app:calib).

@fig:infest shows one untreated colony. Without mites it follows a yearly cycle between about 13,200 adults in February and 64,100 in late July. Eight phoretic mites (0.05 per 100 adults) introduced on 1 January multiply through the first brood season, when most mites are in brood. When brood stops in October they all become phoretic and slowly decline over winter. The colony therefore enters its second spring with a hundred times more mites. These reach about 67,000 by autumn, and the colony falls below the dip threshold on day 686, in November of its second year.

#fig("outputs/figures/seasonal_infestation-report.png", width: 92%)[Stage 5 under ratio harm, untreated. Top: bees, with the mite-free yearly cycle dashed and the 1,000-adult threshold dotted. Bottom: phoretic and brood mites on a log scale. Shading marks the 183-day brood season, during which most mites move into brood. They return to the bees when brood stops in autumn.] <fig:infest>

== Stage 6: treatment <sec:treatment-model>

Stage 6 asks how treatment changes this outcome. A treatment acts instantly at a time $t_k$ and multiplies the state by fixed factors,
$ V_P (t_k^+) = (1 - p) V_P (t_k^-), quad V_R (t_k^+) = (1 - r) V_R (t_k^-), quad (H, F)(t_k^+) = (1 - ell)(H, F)(t_k^-), $ <eq:pulse>
where $p$ is the fraction of phoretic mites killed, $r$ the fraction of brood mites killed and $ell$ the fraction of adult bees lost. Broodless winter trials of oxalic acid report kills of 93–99.6% @altoufailia2015. Single scenarios therefore use kills of 95–99%, and the ensembles of @sec:treatment draw kills between 90% and 100% to include weaker treatments. Two kinds of treatment are compared, following the distinction drawn by #cite(<saff2026>, form: "prose"). A _phoretic-only_ treatment cannot reach mites under the wax caps, so $r = 0$. A _cap-penetrating_ treatment also kills mites in capped brood, so $r = p$. The adult loss per treatment, $ell = 0$–$5%$, is a scenario choice. The strategies that decide when treatments are given are set out at the start of @sec:treatment.

= Numerical accuracy, stability and cost <sec:numerics>

All results in this report come from numerical integration, so we first check that the integrators are accurate and then choose a solver suited to the full model. Both checks compare against tight reference solutions of Stage 1. For the classical fourth-order Runge–Kutta method (RK4), halving the step reduces the error with an observed order of 4.15, as expected (@fig:solver a). Its stability region reaches $h |lambda| < 2.785$ on the real axis. The fastest rate met along the run is 1.05 per day, so steps longer than 2.66 days should be unstable, and a 4-day step does indeed diverge. In single precision the error bottoms out at about $2 times 10^(-4)$ bees and then grows as the step shrinks, because round-off accumulates over more steps, whereas double precision follows $h^4$ down to $2 times 10^(-11)$ bees. The adaptive Runge–Kutta–Fehlberg method (RKF45) is cheaper still, reaching a five times smaller error than quarter-day RK4 with a quarter of the function evaluations, 168 against 640 (@fig:solver b). Cost scales simply. RK4 uses four evaluations per step, so a run of length $T$ costs $4 T\/h$ evaluations, and because its error falls as $h^4$, reaching an error $epsilon$ costs $O(epsilon^(-1\/4))$ evaluations. The ensembles of @sec:treatment multiply the cost of one ten-year run by the number of scenarios, strategies and harm laws ($256 times 8 times 3$), and these runs are independent, so they are computed in parallel.

#fig("outputs/figures/solver_verification-report.png", width: 92%)[Solver verification on Stage 1. (a) RK4 error falls as $h^4$ until round-off takes over, much earlier in single (float32) than in double (float64) precision. (b) Adaptive RKF45 reaches a given accuracy with far fewer evaluations than fixed-step RK4.] <fig:solver>

The choice of solver for the full model depends on its time scales, listed in @tab:scales from fastest to slowest. A mite spends about 12 days in a capped cell, only 3% of a year, so the mite dynamics are fast compared with the seasons. In a healthy colony the two bee time scales already differ by a factor of 40, which makes the problem moderately _stiff_, and the ratio becomes far larger as a colony approaches collapse. Stage 2 shows how severe this gets. With 0.7 bees left the fastest rate reaches about 137 per day, set by the stress loss per bee $mu\/(phi + N)$, and an implicit Radau solver then needs 13 evaluations per simulated day against 780 for RKF45. Ratio harm, $c V_P\/N$, grows in the same way as the colony shrinks. We therefore integrate the full model with implicit solvers (Radau and LSODA). @app:adiabatic tests whether the separation of time scales allows a cheaper averaged description.

#figure(
  table(
    columns: (1.6fr, auto, 1.3fr),
    align: (left, right, left),
    [Process], [Days], [Origin],
    [hive workers and foragers return to their usual proportions after a disturbance], [1.5], [fast eigenvalue of Stage 2, healthy colony at $mu = 150$],
    [mites settle into a fixed split between bees and brood], [3.0], [$1\/(lambda_1 - lambda_2)$ at 25,000 adults],
    [a phoretic mite rides on bees before entering a cell], [4.9], [$1\/(a + delta)$ at 25,000 adults],
    [a mite stays in a capped cell], [11.8], [$1\/s_e$],
    [the mite population doubles in the brood season], [32.6], [$ln 2\/lambda_1$ at 25,000 adults],
    [the whole colony regrows or shrinks after a disturbance], [60.6], [slow eigenvalue of Stage 2, healthy colony at $mu = 150$],
    [brood season], [128–183], [assumed (@sec:full)],
    [seasonal forcing], [365], [–],
  ),
  caption: [Characteristic time scales of the model. $lambda_1 > lambda_2$ are the two eigenvalues of the Stage 4 mite matrix $M$, so $lambda_1$ is the growth rate of the mites.],
) <tab:scales>

Every run is split at brood switches and treatments, and threshold crossings are located by root finding. Two implicit solvers agree to $4 times 10^(-5)$ on a reference run, and the repository tests repeat paired ensemble draws at a tighter tolerance (@app:numerics).

= Invasion threshold, bifurcation and chaos <sec:invasion>

When mites are rare they do not affect the bees, so they evolve along the healthy yearly bee cycle according to the linear part of @eq:full. Integrating that linear system over one year, including any treatments, gives a $2 times 2$ matrix that maps the mite state on one calendar day to the state a year later. Its eigenvalue of largest magnitude, $rho$, is the _Floquet multiplier_, the factor by which a small mite population grows per year. If $rho < 1$ newly arrived mites die out year after year, and if $rho > 1$ the mite-free cycle is unstable to a small infestation, whose eventual size depends on the nonlinear coupling with the bees. Untreated, $rho$ is 20 for the 128-day brood season and 87 for the 183-day season.

Write $Phi(t_2, t_1)$ for the matrix that carries the mite state from day $t_1$ to day $t_2$ along the healthy cycle, and $rho_0$ for the untreated multiplier. A treatment on day $tau$ multiplies the state by $D = "diag"(1 - p, 1 - r)$, so the yearly matrix is
$ A = Phi(T, tau) thin D thin Phi(tau, 0), quad rho = max |"eig" A|. $ <eq:yearly>
A cap-penetrating treatment with no adult loss has $D = (1 - p) I$, which commutes with $Phi$, so
$ rho = (1 - p) rho_0, quad p_c = 1 - 1\/rho_0, $ <eq:pc>
whatever the treatment day. This critical kill $p_c$ is 95.0% for $rho_0 = 20$ and 98.85% for $rho_0 = 87$. A phoretic-only treatment has $D = "diag"(1 - p, 1)$ and can approach this bound only when almost every mite is phoretic. If a treatment also kills adults, the bee cycle itself changes and @eq:pc is only approximate.

To find when a single yearly treatment works best, @fig:invasion computes $rho$ for a treatment on each day of the year. Brood shields mites from a phoretic-only treatment, so such a treatment is worth less when most mites are in brood (@fig:invasion a). During the brood season no phoretic-only kill brings $rho$ below 1. After the season ends, mites still emerging from the last capped cells keep $rho$ high for several weeks. In winter every mite is on the bees, and a single winter treatment needs a kill of 95.00%, 97.65% and 98.88% for the 128-, 155.5- and 183-day seasons (@fig:invasion b). These values sit at or just above the bound $p_c$ of @eq:pc, which a cap-penetrating treatment meets on every day. At 99% kill in the 183-day season, a phoretic-only treatment on day 20 gives $rho = 0.892$. Also killing 99% of brood mites lowers this only to 0.872, because almost no mites are in brood on day 20.

#fig("outputs/figures/invasion-report.png")[Suppression of rare mites with one treatment a year. (a) Yearly multiplier $rho$ against the treatment day for the 183-day brood season (shaded). A phoretic-only treatment (solid) cannot bring $rho$ below 1 during the brood season or for several weeks after it, while a cap-penetrating one (dashed) works on any day. (b) Phoretic kill needed for $rho = 1$ in late winter, for the three season lengths.] <fig:invasion>

Once mites are no longer rare they harm the bees, and the full yearly map $P$ of the four-state system must be iterated. Its fixed points are yearly cycles. As the winter kill falls below the threshold of 98.88% for the 183-day season, a _coexistence_ cycle, in which mites and bees persist together, grows out of the mite-free cycle (@fig:transcritical a). At the threshold the two cycles cross and exchange stability. This is a transcritical bifurcation like the one in Stage 1, and branch continuation confirms it for all three harm laws. The cobweb diagram in @fig:transcritical b shows the three possible outcomes. At 99.50% kill ($rho = 0.46$) the mites die out, at 98.68% ($rho = 1.17$) they settle on the coexistence cycle, and at 97.20% ($rho = 2.46$) the colony crosses the dip threshold in year 7, after which the yearly map is not followed further. Missing the threshold kill therefore does not lead straight to a dip. Just below it the mites persist at a level the colony survives, and only at clearly lower kills does the coexistence cycle carry enough mites to push the colony below the dip threshold.

#fig("outputs/figures/transcritical.png")[Transcritical bifurcation of the yearly map (183-day season, phoretic-only treatment on day 20). (a) Mites on the yearly cycle against kill. Below 98.88% the mite-free cycle (black) loses stability to a coexistence cycle for each harm law. (b) Cobweb of total mites from year to year under ratio harm, for three kills.] <fig:transcritical>

Lyapunov exponents of the yearly map test for chaos. A first screen of 71 cases found positive exponents in 13, all within 0.002 of the threshold kill, where convergence is slow. Followed for up to 400 years, 11 of the 13 positive cases converged to fixed points and the other 2 stayed unresolved (@app:chaos), so within the tested range there is no evidence of sustained chaos.

= Treatment strategies <sec:treatment>

The calendars in @tab:strategies target different outcomes. The suppression dates minimise the annual mite multiplier $rho$ across three brood seasons. The protection dates minimise the mean of the dip and collapse fractions for a day-125 infestation, using 64 separate training scenarios (@app:sens).

#figure(
  table(
    columns: (1.1fr, 2.15fr, 0.65fr),
    align: (left, left, center),
    [Strategy], [When it treats], [Annual limit],
    [No treatment], [Never], [0],
    [Winter], [Day 20, when brood is absent], [1],
    [Summer, cap-penetrating], [Day 180, also kills mites in brood], [1],
    [Calendar for suppression], [Day 105, or days 20 and 105], [1 or 2],
    [Calendar for protection], [Day 281, or days 245 and 294], [1 or 2],
    [Monitor and treat], [Above 3 phoretic mites per 100 adults at a check], [1, 2 or none],
    [Q-learning], [At a check, using season, load and adult count], [None],
  ),
  caption: [Treatment rules. All treatments except the summer reference target phoretic mites only.],
) <tab:strategies>

Both monitoring rules inspect the colony every 28 days, with at least 28 days between treatments. The monitor-and-treat threshold follows the 2–3 mites per 100 adults guidance @hbhc2022. We trained the Q-learning rule @watkins1992 on 64 scenarios, penalising each treatment and the duration and depth of shortfalls below 1,000 adults (@app:q-learning). The simulations assume exact, cost-free observations.

A winter treatment that kills 99% of phoretic mites suppresses a rare infestation ($rho = 0.89$). Yet after a spring introduction the colony crosses below 1,000 adults on day 324 and completes a dip on day 338. Its first winter treatment is due on day 385 (@fig:counter a). In the three-year comparison (@fig:counter b), Q-learning first treats on day 140 and monitor and treat with no limit on day 224. Both avoid a dip, with eight treatments for Q-learning and nine for monitor and treat. The #link(blob + "outputs/figures/policy_comparison.gif")[five-strategy animation] shows how bee and mite numbers change between treatments.

#figure(
  stack(
    dir: ttb,
    spacing: 4pt,
    text(9pt, weight: "semibold")[(a) Winter treatment, and monitor and treat with no limit],
    image("outputs/figures/counterexample-report.png", width: 85%),
    text(9pt, weight: "semibold")[(b) Treatments and colony outcomes over three years],
    timeline-fig,
  ),
  kind: image,
  placement: top,
  gap: 8pt,
  caption: [Day-125 introduction of 0.5 mites per 100 adults, ratio harm and 99% kill. (a) Treatments cause no adult loss. (b) Ticks mark treatments, diamonds the first confirmed dip and crosses collapse. Each treatment costs 2% of adults, or 5% for the cap-penetrating summer treatment.],
) <fig:counter>

We introduced mites on day 125 in 256 paired scenarios and followed each colony for ten years under each harm law (@tab:policy). Each strategy started from the same colony state within a scenario. A Latin hypercube varied initial load (0.5–40 mites per 100 adults), harm strength, phoretic residence time, treatment kill and brood-season length (@app:params). These cases were held out from training.

With two treatments a year, the calendar for protection (early September and late October) prevented collapse in 255 of 256 colonies under mass action. Monitor and treat with the same limit lost 37 colonies, because it can spend both treatments before autumn (@fig:counter b), and the suppression calendar lost 243. Survival is not protection, however. Of the colonies on the protection calendar, 156 (61%) still dipped below 1,000 adults under mass action and 151 (59%) under phoretic mass harm. No strategy limited to two treatments a year prevented dips reliably under any harm law.

Without an annual limit, Q-learning and monitor and treat avoided every dip and collapse under both mass laws, and Q-learning did so with fewer treatments per colony-year, down from 3.07 to 2.33 under phoretic mass harm (24% fewer) and from 2.94 to 2.40 under mass action (18% fewer). Under ratio harm it also treated less often (2.94 versus 3.47 per colony-year), but 160 colonies collapsed against 154 with monitor and treat.

#figure(
  table(
    columns: (1.7fr, auto, auto, auto, auto, auto, auto, 0.8fr),
    align: (left, right, right, right, right, right, right, right),
    table.header(
      table.cell(rowspan: 2, align: bottom)[Strategy],
      table.cell(colspan: 2, align: center)[Ratio],
      table.cell(colspan: 2, align: center)[Phoretic mass],
      table.cell(colspan: 2, align: center)[Mass action],
      table.cell(rowspan: 2, align: bottom)[Treatments per colony-year],
      [Collapse], [Dip], [Collapse], [Dip], [Collapse], [Dip],
    ),
    table.cell(colspan: 8)[_At most one treatment a year_],
    [Monitor and treat, at most 1 a year], [256], [256], [200], [253], [223], [256], [1.23],
    [Calendar for suppression, day 105], [256], [256], [237], [256], [256], [256], [0.29],
    [Calendar for protection, day 281], [256], [256], [16], [252], [31], [246], [1.00],
    table.cell(colspan: 8)[_At most two treatments a year_],
    [Monitor and treat, at most 2 a year], [255], [255], [166], [240], [37], [256], [1.98],
    [Calendar for suppression, days 20 and 105], [256], [256], [229], [256], [243], [256], [1.17],
    [Calendar for protection, days 245 and 294], [254], [254], [0], [151], [1], [156], [2.00],
    table.cell(colspan: 8)[_No limit_],
    [Monitor and treat, no limit], [154], [170], [0], [0], [0], [0], [3.00],
    [Q-learning], [160], [175], [0], [0], [0], [0], [2.37],
  ),
  caption: [Ten-year outcomes for 256 paired scenarios per harm law, with 2% adult loss per treatment. The last column averages the two mass-law rates. Each rate counts treatments per year alive after infestation, including partial years. It can exceed the annual limit, which applies per calendar year, when a colony is treated in two calendar years but dies less than a year after infestation.],
) <tab:policy>

Arrival date changes which strategy protects the colony (@fig:intro). With mites arriving on day 35, monitor and treat with at most two treatments a year lost 27% of colonies under ratio harm, compared with 97% for the protection calendar tuned to day 125. Q-learning was tested only for day-125 arrivals.

#fig("outputs/figures/introduction_day.png")[Collapse fraction by arrival day for 64 paired scenarios per day, with 2% adult loss per treatment. Shading gives 95% Wilson intervals.] <fig:intro>

= Sensitivity to parameters <sec:sens>

The paired ensembles of @sec:treatment already test sensitivity to the five most uncertain inputs and to the form of the harm law, while @fig:basins and @fig:intro test sensitivity to the initial state and to the day mites arrive. This section covers the remaining parameters.

At equal load per 100 adults, a quarter-sized colony can avoid a dip that a full-sized colony experiences (@fig:basins). It starts with fewer mites, and mites find brood cells more slowly. Their daily growth rate is 0.012 at 9,400 adults and 0.021 at 25,000.

#fig("outputs/figures/basins.png", width: 92%)[Ten-year outcomes under ratio harm by initial mite load and colony size. Mites arrive on day 125.] <fig:basins>

Initial load also explains the ratio columns of @tab:policy. The ensemble draws initial loads of 0.5–40 mites per 100 adults, whereas under ratio harm a healthy-sized colony managed by monitor and treat with no limit already dips above 1.66 per 100 (@fig:load). Most draws start beyond that load, so the ratio columns describe a worst case and do not show that treatment is futile.

The baseline mite growth is fitted to the growth rate Martin measured while brood is present, at 25,000 adults. Along the seasonal bee cycle, however, it gives 20-fold yearly growth for the 128-day season, whereas Martin's own seasonal model predicts 12-fold @martin1998. The excess arises because the summer colony is larger than 25,000 adults and invasion scales with $N$. An alternative fit that changes only $nu$, so that yearly growth is 12-fold at 128 days, lowers the number of dips and collapses under monitor and treat, and under both fits monitor and treat still has the fewest dips for every harm law.

No single value of the harm strength $c$ satisfies every field target (@app:calib). The October survival targets give the narrow scenario bands used above, whereas the autumn mite totals of #cite(<martin2001>, form: "prose") would need two to three times more harm. This is why the results compare strategies rather than predict outcomes for a real hive.

Raising the adult loss from 0 to 5% per treatment barely changes the number of collapses, and changing the dip threshold or its 14-day duration barely changes the dip counts. A one-at-a-time screen of 23 inputs finds that the timing and size of the introduction, the laying rate and its seasonal peak matter most (@app:sens). In the joint draws of that screen, monitor and treat with no limit again has the fewest dips under every harm law.

= Conclusions and recommendation <sec:conclusions>

+ Suppression of rare mites is governed by a Floquet threshold, $rho = 1$. Because brood shields mites, a single winter treatment needs a kill of 95–99%, rising with season length.
+ Suppression and protection are different objectives. A winter treatment with $rho = 0.89$ still lets a spring introduction push the colony through a dip before the treatment is given.
+ The transition from a mite-free to an infested colony is a transcritical bifurcation of the yearly map, and the Lyapunov screen finds no sustained chaos.
+ In the day-125 tests, Q-learning and monitor and treat with no limit both prevent every collapse and dip under the two mass harm laws. Q-learning uses fewer treatments, while monitor and treat with no limit has fewer collapses and dips under ratio harm.
+ With two treatments a year, the calendar for protection prevents almost every collapse under the two mass laws after a day-125 introduction, but about 60% of those colonies still dip. It secures survival and not protection, and its advantage over monitor and treat with the same limit depends on when mites arrive.
+ Seasonality makes the colony fragile. It halves the stress the colony can survive, and winter is when mite damage turns into collapse.

For a spring introduction under the two mass laws, Q-learning kept every colony above the dip threshold with about a fifth fewer treatments than monitor and treat with no limit. It needs an estimate of the number of adults as well as a mite wash, however, and it was tested only for that arrival day and with exact measurements. Monitor and treat with no limit, at 3 mites per 100 adults, needs only the mite wash, was tested at four arrival days and did better under ratio harm, so it has the stronger case when the harm law or arrival date is uncertain. Where only two treatments a year are possible and mites arrive in spring, the calendar for protection places them in early September and late October, which keeps the colony alive under the mass laws but does not reliably prevent a dip.

These recommendations rest on a deterministic model of one isolated colony, without drifting mites, swarming or virus dynamics. Harm strength and its form are not calibrated, mite growth exceeds Martin's benchmark, measurement is assumed perfect, the labour of 14 inspections a year is not costed, and kills and adult losses are assumed. Field forecasts would need growth and harm fitted together to colony time series, and both feedback strategies should be retested with sampling error before field use. The learned rule also needs evaluation at other arrival dates and with error in the estimated adult population.

// ---------------------------------------------------------------- references
#[
  #set par(justify: false)
  #set text(9.3pt)
  #bibliography("refs.bib", title: "References", style: "harvard-cite-them-right", full: true)
]

// ---------------------------------------------------------------- appendices
#pagebreak()
#counter(heading).update(0)
#set heading(numbering: "A.1", supplement: [Appendix])
#show heading.where(level: 1): it => {
  v(0.9em)
  set text(13pt, fill: accent, weight: "bold")
  [Appendix #counter(heading).display() #h(0.4em) #it.body]
  v(0.25em)
}

= Parameters <app:params>

@tab:params lists every parameter of the final model. The _Status_ column records where each value comes from. _Source_ values are taken from the cited work, _fitted_ values are derived from a cited observation, and _assumed_ values are modelling choices whose effect is tested in @app:sens.

#figure(
  table(
    columns: (auto, 1.3fr, 1.2fr, 1fr),
    align: (left, left, left, left),
    [Symbol], [Meaning], [Value], [Status],
    [$H, F, N$], [hive workers, foragers, adults $N = H + F$], [state (bees)], [–],
    [$V_P, V_R$], [phoretic and brood mites], [state (mites)], [–],
    [$L_0$], [mean emergence capacity (constant $L$ in Stages 1–2)], [2,000 bees/day], [source @khoury2011],
    [$epsilon, psi$], [seasonal amplitude, day of peak laying], [0.6, day 172], [assumed, form from @chen2023],
    [$w$], [colony size at half of the emergence capacity], [27,000 bees], [source @khoury2011],
    [$alpha, sigma$], [maximum recruitment, social inhibition], [0.25, 0.75 per day], [source @khoury2011],
    [$m$], [forager death rate], [0.24 per day (Stage 1), 0.1 per day (Stages 2–6)], [source @khoury2011, then @booton2017],
    [$mu, phi$], [stress strength, stress offset (Stages 2–3 only)], [varied, 0.402 bees], [form from @booton2017, $phi$ assumed],
    [$gamma, k$], [crowding coefficient, recruitment offset], [$10^(-7)$ per bee per day, 0.1 bees], [form from @booton2017, values assumed],
    [$s_e$], [emergence rate of brood mites], [1/11.75 per day], [source @martin1998],
    [$delta, delta_w$], [phoretic death rate in brood season, in winter], [0.006, 0.002 per day], [source @martin1998],
    [$gamma_m$], [invasion coefficient into brood], [$8 times 10^(-6)$ per bee per day], [fitted @martin1998],
    [$nu$], [mated females per emerging mother mite], [1.42], [fitted @martin1998],
    [–], [brood season], [days 105–288 (183 days), with 128 and 155.5 days tested], [assumed, @martin1998],
    [$c$], [harm strength], [0.100–0.182 (ratio, phoretic mass), 1.48–2.69 (mass action), 0.147 in single scenarios], [calibrated band, @app:calib],
    [$N_"ref"$, 0.35], [reference colony size, phoretic share in mass-action harm], [25,000 adults, 0.35], [assumed, 0.35 from the Stage 4 eigenvector],
    [$p, r$], [phoretic and brood kill per treatment], [$p = 0.95$–$0.99$ (single scenarios), 0.90–1.00 (ensembles), $r = 0$ or $p$], [assumed, @altoufailia2015],
    [$ell$], [adult loss per treatment], [0–5%], [assumed],
    [–], [monitoring threshold, sampling interval], [3 per 100 adults, 28 days], [@hbhc2022],
  ),
  caption: [Parameters of the final model.],
) <tab:params>

The pair $gamma_m$, $nu$ is fitted together. In each ensemble draw the phoretic residence time is sampled between 4 and 11 days, and $gamma_m$ and $nu$ are solved so that the dominant growth rate at 25,000 adults stays at 0.021 per day. The rounded values above, which correspond to a residence time of about five days, are used in all single-scenario analyses.

= The adiabatic multiplier <app:adiabatic>

Because the mite clock is fast compared with the year (@tab:scales), one might hope to approximate $rho$ without integrating the full year. In the _adiabatic_ approximation, $N$ is frozen at each instant, mites grow at the leading eigenvalue $lambda_"dom"(t)$ of the Stage 4 matrix $M$, and a treatment removes the phoretic share $f_P$ of the corresponding eigenvector, so that
$ rho_"ad" = exp(integral_0^T lambda_"dom" dif t) (1 - p f_P). $
Away from the brood switches this overestimates the exact Floquet multiplier by 5–7% (@fig:adiabatic). It fails near the switches. At switch-on every mite is still phoretic, whereas the frozen eigenvector places most of them in brood, which produces errors of up to fifteen-fold. After switch-off the remaining brood mites decay as $e^(-s_e tau)$ and the survivor factor $1 - p$ magnifies that residue, so at 95% kill the error stays above 10% for 55–57 days, about five emergence times. All results in the main text therefore use the exact yearly matrix.

#fig("outputs/figures/adiabatic.png", width: 85%)[Error of the adiabatic multiplier against the exact Floquet multiplier, for a single 95% treatment on each day.] <fig:adiabatic>

= Lyapunov screen <app:chaos>

The Lyapunov exponent of the yearly map was estimated by following a small perturbation of each orbit, renormalised every year, with two perturbation sizes ($10^(-5)$ and $10^(-6)$) after a 200-year warm-up, extended to 400 years when the estimate had not settled. @fig:returnmap shows the screen. Positive estimates appear only within 0.002 of the threshold kill, where the orbit approaches its fixed point very slowly. In the longer follow-up, 11 of these 13 cases and all three stable controls converged to fixed points. The 2 unresolved cases lie 0.0003 below the threshold kill, under ratio and phoretic mass harm.

#fig("outputs/figures/return_map.png", width: 92%)[Lyapunov screen of the yearly map against winter kill, for the three harm laws. The top row shows mites on the yearly map after warm-up, with fixed points as open circles. The bottom row shows short-run exponent estimates, and the dashed line is the invasion threshold.] <fig:returnmap>

= Calibration of harm strength <app:calib>

Harm strength was tested against four field targets in late October, when there is no brood (@tab:calib).

#figure(
  table(
    columns: (1.5fr, 1.2fr, auto, auto),
    align: left,
    [Target], [Source], [Ratio], [Mass action],
    [≤11 mites/100 bees in late October survives the winter], [@gatien2003], [$c <= 0.182$], [$c <= 2.69$],
    [≥20/100 in late October falls below 1,000 adults by April], [@currie2006; @genersch2010], [$c >= 0.100$], [$c >= 1.48$],
    [2,000–3,600 autumn mites are lethal], [@martin2001 (model result)], [needs $c >= 0.22$–$0.40$], [needs $c >= 3.25$–$5.85$],
    [36–89 July mites collapse the colony in the third winter (days 1,018–1,199)], [@fries2006], [collapse on days 669–697], [collapse on days 646–673],
  ),
  caption: [Harm calibration targets and the resulting constraints on $c$.],
) <tab:calib>

The October targets give narrow intervals, which define the scenario bands. The single-scenario value $c = 0.147$ comes from a first, coarser calibration grid with six values per decade, on which $c = 10^(-5\/6) approx 0.147$ was the only value that met both October targets under ratio harm. It lies inside the band from the later, finer grid, so it was kept for the single-scenario analyses. The autumn totals require two to three times more harm, because 2,000 and 3,600 mites are only 5.1 and 9.1 per 100 adults in a healthy October colony, below the 11 per 100 that must be survivable. Colonies seeded at the Gotland loads of #cite(<fries2006>, form: "prose") collapse about a year early, consistent with the excess mite growth in @sec:sens. The phoretic mass band was matched to ratio harm at 25,000 adults. Its own October interval (0.52–0.94) lies above that band, so this law is milder than the October targets imply.

#fig("outputs/figures/calibration.png")[The largest late-October load a colony survives until spring, against harm strength. The targets require this boundary to lie between 11 and 20 mites per 100 adults (green). The autumn totals of #cite(<martin2001>, form: "prose") need stronger harm (diamonds).] <fig:calib>

= Q-learning settings <app:q-learning>

The Q-learning rule observes three quantities at each check. The time of year has 14 slots, one per 28-day check. The measured load has 8 bands, with edges at 0.25, 0.5, 1, 2, 3, 5 and 8 mites per 100 adults. These bands roughly double in width and include the threshold of 3, so the learned rule can reproduce monitor and treat if that is best. The number of adults has 4 bands, with edges at 5,000, 15,000 and 30,000, which separate a colony near the dip threshold, a colony of winter size and one of summer size.

The cost of each check is the shortfall below the dip threshold, $integral max(0, 1 - N\/1000) dif t$, over the next 28 days, divided by 28 so that a whole interval with no adults costs 1. A treatment costs a further 0.1, the equivalent of about three days with no adults. A collapse is charged the discounted cost of having no adults for the rest of the ten-year horizon. Future costs are discounted by 0.97 per check, about 0.67 per year, which gives an effective horizon of $1\/(1 - 0.97) approx 33$ checks, or about two and a half years. The band edges, treatment cost and discount are modelling choices, and their effect on the learned rule was not tested.

Training used batch (fitted) Q-learning. Each of 60 rounds simulated 96 runs on the 64 training scenarios, choosing a random action with a small probability, and then re-solved the Q-learning equations over all transitions stored so far. The training reward in @fig:q-policy still fluctuates at the end, so the rule may not be fully converged. Where training never tried both actions in a state, the rule falls back on the fixed threshold of 3 mites per 100 adults.

#fig("outputs/figures/rl_policy.png")[Training reward and learned actions for two adult population bands. Grey cells use the monitor-and-treat threshold (dashed).] <fig:q-policy>

= Further sensitivity tests <app:sens>

We fitted the protection calendar on 64 independently drawn training scenarios. We searched single dates on a 7-day grid and pairs on a 28-day grid, then refined the best dates locally.

Increasing adult loss per treatment from 0 to 5% left collapse counts unchanged in the factorial sweep. Under phoretic mass harm, monitor and treat with at most two treatments a year still lost 45 of 64 colonies, although direct treatment losses rose to 2,900 adults per year.

Varying the dip threshold (500, 1,000 or 2,000 adults) and duration (0, 14 or 30 days) changed the dip count of monitor and treat by at most 2 of 64. One strategy ranking reversed. At 500 adults for 30 days under ratio harm, 47 of the summer treatment’s 57 dips disappeared because those colonies collapsed within 30 days of crossing below 500 adults.

In a healthy-sized colony under ratio harm, dips first appear above 4.75 mites per 100 adults with summer cap-penetrating treatment and above 1.66 with monitor and treat with no limit (@fig:load). A higher load can bring the first treatment forward, so dip risk need not rise steadily.

#fig("outputs/figures/healthy_load.png", width: 85%)[Ten-year outcome of a healthy-sized colony against the initial load under ratio harm, for each strategy. Triangles mark where the outcome changes.] <fig:load>

We screened 23 inputs individually and in 32 joint Latin hypercube draws across three harm laws and four strategies. Introduction date and load, laying rate, seasonal peak and half-saturation had the largest effects on days below 1,000 adults. Kill, adult loss, trigger level, mite death rates and recruitment offset had little effect over the tested ranges. Of the 32 draws, 26 had a positive mite-free annual cycle. Across those 26, monitor and treat with no limit had the fewest dips (8 under each mass law and 11 under ratio harm).

= Numerical safeguards <app:numerics>

Three design choices keep the full model accurate. First, every run is split at brood switches and treatments, so that no step straddles a discontinuity and loses its order of accuracy. Second, the times at which a colony crosses 1,000 adults or the one-adult collapse level are located by root finding on the solver's continuous output rather than read from the step grid. Third, Jacobians are computed by central differences with a relative step of $10^(-6)$, close to the optimum $u^(1\/3)$ for double-precision round-off $u$. Tolerances are $10^(-7)$–$10^(-8)$ for ensembles and $2 times 10^(-9)$ for the yearly transition matrices. As cross-checks, two different implicit solvers (Radau and BDF) agree to $4 times 10^(-5)$ on a reference run, and the mite-free cycle with yearly treatments closes on itself to better than $10^(-6)$ bees.
