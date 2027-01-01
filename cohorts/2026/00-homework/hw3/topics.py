"""The words of the posters: one `Topic` or `Comparison` for each picture.

Notes
-----
For users: change a sentence here and run ``python posters.py`` again.

For developers: a number in a text always comes from the facts of a plot, never from the keyboard.
Facts arrive in the order of the plots: the main plot first, then the small ones.

See Also
--------
posters.py : Turns these words into pictures.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import topic_plots as more
import true_plots as tp
from true_plots import Facts

type Number = tuple[str, str]
CV = "right in cross-validation"


@dataclass(frozen=True)
class Plot:
    """One true plot, its title, and one line that may use its numbers."""

    title: str
    draw: Callable[[Any], Facts]
    says: str | Callable[[Facts], str] = ""

    def caption(self, facts: Facts) -> str:
        """Return the line below the plot."""
        return self.says if isinstance(self.says, str) else self.says(facts)


@dataclass(frozen=True)
class Topic:
    """One idea and one real case: a formula, a main plot, three numbers, small plots and three boxes of advice."""

    title: str
    tagline: str
    case: str
    formula: tuple[str, str]
    plots: tuple[Plot, ...]
    numbers: Callable[[Sequence[Facts]], Sequence[Number]]
    assumes: tuple[str, ...]
    tips: tuple[str, ...]
    careful: tuple[str, ...]
    data: str
    page: str


@dataclass(frozen=True)
class Comparison:
    """Nine models on the same data."""

    title: str
    tagline: str
    case: str
    plots: tuple[Plot, ...]
    score: str
    lesson: Callable[[Sequence[Facts]], str]
    data: str
    page: str
    groups: tuple[str, ...] = ()


def _percent(key: str = "score", words: str = CV) -> Callable[[Facts], str]:
    return lambda facts: f"{facts[key]:.0%} {words}"


TUMORS = "569 breast tumors, University of Wisconsin"
WINES = "178 wines from one region of Italy"
DIGITS = "1797 digits, written by 43 people"
PATIENTS = "442 patients with diabetes"


def _nine_classifiers() -> tuple[Plot, ...]:
    from sklearn.discriminant_analysis import QuadraticDiscriminantAnalysis
    from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import GaussianNB
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.neural_network import MLPClassifier
    from sklearn.svm import SVC
    from sklearn.tree import DecisionTreeClassifier

    def network() -> Any:
        return MLPClassifier((20,), max_iter=3000, random_state=0)

    models: tuple[tuple[str, str, Callable[[], Any]], ...] = (
        ("Logistic Regression", "straight borders", lambda: LogisticRegression(max_iter=1000)),
        ("Nearest Neighbors", "15 closest tumors vote", lambda: KNeighborsClassifier(15)),
        ("Decision Tree", "one question after the other",
         lambda: DecisionTreeClassifier(max_depth=4, random_state=0)),
        ("Random Forest", "200 trees vote", lambda: RandomForestClassifier(200, random_state=0)),
        ("Gradient Boosting", "each tree repairs the last",
         lambda: GradientBoostingClassifier(random_state=0)),
        ("SVM, RBF kernel", "widest street, bent", SVC),
        ("Naive Bayes", "each feature on its own", GaussianNB),
        ("QDA", "one shape per group", QuadraticDiscriminantAnalysis),
        ("Neural Network", "20 small units together", network),
    )  # fmt: skip
    return tuple(Plot(title, more.tumor_map(make), says) for title, says, make in models)


def _nine_regressors() -> tuple[Plot, ...]:
    from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
    from sklearn.linear_model import LinearRegression, Ridge
    from sklearn.neighbors import KNeighborsRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import PolynomialFeatures, SplineTransformer, StandardScaler
    from sklearn.svm import SVR
    from sklearn.tree import DecisionTreeRegressor

    def curve() -> Any:
        return make_pipeline(StandardScaler(), PolynomialFeatures(3), LinearRegression())

    def support() -> Any:
        return make_pipeline(StandardScaler(), SVR(C=100))

    models: tuple[tuple[str, str, Callable[[], Any]], ...] = (
        ("Linear Regression", "one straight line", LinearRegression),
        ("Polynomial", "one curve of degree 3", curve),
        ("Spline", "short curves, joined smoothly",
         lambda: make_pipeline(SplineTransformer(5), Ridge(1e-3))),
        ("Nearest Neighbors", "mean of the 30 closest", lambda: KNeighborsRegressor(30)),
        ("Decision Tree", "steps, three questions deep",
         lambda: DecisionTreeRegressor(max_depth=3, random_state=0)),
        ("Random Forest", "mean of 200 full trees",
         lambda: RandomForestRegressor(200, random_state=0)),
        ("Gradient Boosting", "each tree repairs the last",
         lambda: GradientBoostingRegressor(random_state=0)),
        ("SVM, RBF kernel", "a smooth tube", support),
        ("One Neighbor", "copies the closest patient", lambda: KNeighborsRegressor(1)),
    )  # fmt: skip
    return tuple(Plot(title, more.regressor(make), says) for title, says, make in models)


TOPICS: dict[str, Topic] = {
    "support-vector-machines": Topic(
        "Support Vector Machines",
        "Find the widest street between two groups. The border is its middle line.",
        "Real case: is this breast tumor benign or malignant?",
        ("Goal", r"$\min_{w,b,\xi}\ \frac{1}{2}\|w\|^2+C\sum_i\xi_i\quad\mathrm{with}\quad"
                 r"y_i(w^\top x_i+b)\geq 1-\xi_i,\ \ \xi_i\geq 0$"),
        (Plot("The street between the tumors", more.street),
         Plot("Linear kernel", more.kernel("linear"), _percent()),
         Plot("Polynomial kernel", more.kernel("poly"), _percent()),
         Plot("RBF kernel", more.kernel("rbf"), _percent())),
        lambda f: ((f"{f[0]['hold']} of {f[0]['tumors']}", "tumors hold the street"),
                   (f"{f[0]['missed']} of {f[0]['malignant']}", "malignant tumors missed"),
                   (f"{f[0]['score']:.0%}", "right for new tumors")),
        ("Distances mean something, so scale the features first.",
         "A wide street also works for new data."),
        ("Small C: wide street, more mistakes allowed.", "Tune C and gamma together.",
         "Compare the linear and the RBF kernel."),
        ("Slow with very many rows.", "It gives a side, not a probability.",
         "A high gamma learns the noise."),
        TUMORS, "auto_examples/svm/plot_iris_svc.html",
    ),
    "lda-qda": Topic(
        "LDA and QDA",
        "Describe each group by a cloud. The border is where two clouds are equally likely.",
        "Real case: which of three growers made this wine?",
        ("LDA score", r"$\delta_k(x)=x^\top\Sigma^{-1}\mu_k-\frac{1}{2}\,\mu_k^\top\Sigma^{-1}\mu_k"
                      r"+\log\pi_k$"),
        (Plot("LDA presses 13 chemical values into 2", more.wine_map),
         Plot("LDA: one shared shape", more.shapes(shared=True), _percent()),
         Plot("QDA: one shape each", more.shapes(shared=False), _percent()),
         Plot("QDA with all 13 values", more.wine_mistakes("qda"),
              lambda f: f"{f['wrong']} of {f['all']} wines wrong")),
        lambda f: ((f"{f[0]['before']} to {f[0]['after']}", f"values for each of {f[0]['wines']} wines"),
                   (f"{f[0]['score']:.1%}", "LDA, right for new wines"),
                   (f"{f[3]['score']:.1%}", "QDA, right for new wines")),
        ("Each group looks like a bell-shaped cloud.", "LDA: all clouds have the same shape."),
        ("Little data: LDA. Much data: QDA.",
         "Use LDA to draw many features in 2D."),
        ("Outliers pull the clouds.", "QDA needs many rows for each group."),
        WINES, "auto_examples/classification/plot_lda_qda.html",
    ),
    "nearest-neighbors": Topic(
        "Nearest Neighbors",
        "Look at the closest known examples and let them vote.",
        "Real case: which digit did this person write?",
        ("Vote", r"$\hat{y}(x)=\mathrm{arg\,max}_c\ \sum_{i\in N_k(x)}\mathbf{1}(y_i=c)$"),
        (Plot("New digits and their five closest neighbors", more.similar_digits),
         Plot("How many neighbors?", more.digits_by_k, lambda f: f"best here: {f['best']}"),
         Plot("Which digits are hard?", more.hard_digits,
              lambda f: f"{f['times']} mistakes with the digit {f['hardest']}"),
         Plot("More data helps", more.digits_by_data,
              lambda f: f"from {f['first_score']:.0%} to {f['last_score']:.0%} right")),
        lambda f: ((f"{f[0]['score']:.1%}", "right with five neighbors"),
                   (f"{f[0]['wrong']} of {f[0]['digits']}", "digits read wrong"),
                   (f"{f[3]['first_score']:.0%}", f"right with only {f[3]['first']} known digits")),
        ("Close examples have the same answer.", "All features have the same scale."),
        ("Scale the features first.", "Choose k with cross-validation.",
         "An odd k avoids a tie between two groups."),
        ("It keeps all data, so answers can be slow.", "With many features everything is far away."),
        DIGITS, "auto_examples/classification/plot_digits_classification.html",
    ),
    "decision-trees": Topic(
        "Decision Trees",
        "Ask one simple question after the other, until each box is nearly pure.",
        "Real case: is this breast tumor benign or malignant?",
        ("Impurity", r"$G=1-\sum_k p_k^2\qquad G=0:\ \mathrm{only\ one\ group\ in\ the\ box}$"),
        (Plot("A tree cuts the tumors into boxes", more.tumor_boxes),
         Plot("The same tree as questions", more.tree_sketch,
              lambda f: f"yes goes left, no goes right, {f['tumors']} tumors"),
         Plot("Deeper is not better", more.tree_depth,
              lambda f: f"all 30 values, best at depth {f['depth']}"),
         Plot("What a tree looks at", more.tree_features,
              lambda f: f"depth 3 uses {f['used']} of {f['of']} values")),
        lambda f: ((f"{f[0]['score']:.0%}", f"right with {f[1]['questions']} questions, new tumors"),
                   (f"{f[2]['score']:.0%}", f"right at depth {f[2]['depth']}, new tumors"),
                   (f"{f[2]['known_end']:.0%}", "at depth 10, known tumors")),
        ("Simple cuts along one feature are enough.",),
        ("Limit the depth or the size of a box.", "No scaling needed.",
         "Many trees together are steadier: random forest."),
        ("A deep tree learns the data by heart.", "Small changes in the data can give another tree."),
        TUMORS, "auto_examples/tree/plot_unveil_tree_structure.html",
    ),
    "naive-bayes": Topic(
        "Naive Bayes",
        "Look at each clue on its own, then multiply what the clues say.",
        "Real case: which of three growers made this wine?",
        ("Rule", r"$P(y\mid x_1,\dots,x_n)\ \propto\ P(y)\,\prod_{i=1}^{n}P(x_i\mid y)$"),
        (Plot("The model believes in clouds that are never tilted", more.wine_clouds),
         Plot("Clue 1: flavanoids", more.bells("flavanoids"), _percent()),
         Plot("Clue 2: color", more.bells("color_intensity"), _percent()),
         Plot("All 13 clues", more.wine_mistakes("bayes"),
              lambda f: f"{f['wrong']} of {f['all']} wines wrong")),
        lambda f: ((f"{max(f[1]['score'], f[2]['score']):.0%}", "right with the best of two clues"),
                   (f"{f[3]['score']:.0%}", "right with all 13 clues"),
                   (f"{f[0]['strongest']:+.2f}", "link of the two clues that it ignores")),
        ("Inside a group, the clues do not depend on each other.",
         "Here each clue follows a bell curve."),
        ("Very fast, also with many features.", "For word counts use MultinomialNB.",
         "A good first model to compare with."),
        ("Linked clues are counted twice.", "Its probabilities are often too sure: calibrate them."),
        WINES, "modules/naive_bayes.html",
    ),
    "logistic-regression": Topic(
        "Logistic Regression",
        "Add up the clues, then press the sum into a probability between 0 and 1.",
        "Real case: how likely is it that this breast tumor is malignant?",
        ("Model", r"$P(y=1\mid x)=\frac{1}{1+e^{-(w^\top x+b)}}$"),
        (Plot("From a size to a probability", tp.logistic_regression),
         Plot("The threshold is a choice", more.threshold,
              lambda f: f"at 0.5: {f['missed']} missed, {f['alarms']} false alarms"),
         Plot("More clues, better curve", more.roc, "1.000 would be perfect"),
         Plot("The strongest clues", more.tumor_weights, "plus: points to malignant")),
        lambda f: ((f"{f[0]['half']:.1f}", "mean radius with a chance of one half"),
                   (f"{f[2]['score']:.0%}", "right for new tumors, all 30 values"),
                   (f"{f[2]['all 30']:.3f}", "area under the curve, all 30 values")),
        ("The border between the groups is straight.", "The rows do not depend on each other."),
        ("Scale the features first.", "Choose the threshold by the cost of each mistake.",
         "A smaller C gives smaller weights."),
        ("Weights of linked features are hard to read.",
         "A teaching example, not a medical tool."),
        TUMORS, "auto_examples/model_selection/plot_cost_sensitive_learning.html",
    ),
    "lasso": Topic(
        "Lasso",
        "Fit a line, but pay for every weight. Useless features go to exactly zero.",
        "Real case: which values tell how far diabetes will go?",
        ("Goal", r"$\min_w\ \frac{1}{2n}\|y-Xw\|_2^2+\alpha\,\|w\|_1$"),
        (Plot("A stronger penalty, fewer features", tp.lasso),
         Plot("Find the strength", more.lasso_error,
              lambda f: f"lowest error at {f['strength']:.2f}"),
         Plot("Count what is left", more.lasso_kept,
              lambda f: f"{f['kept']} of {f['of']} at the dashed line"),
         Plot("Linked values calm down", more.lasso_weights, "four blood fats")),
        lambda f: ((f"{f[2]['kept']} of {f[2]['of']}", "features stay at the best strength"),
                   (f"{f[1]['strength']:.2f}", "best strength in cross-validation"),
                   (f"{f[1]['error']:.0f}", "typical error, scores go from 25 to 346")),
        ("Only some of the features matter.", "The effect of each feature is a straight line."),
        ("Scale the features first.", "Let LassoCV choose the strength.",
         "Linked features: try Elastic-Net."),
        ("Of two linked features it may drop either one.", "All weights become a little too small."),
        PATIENTS, "auto_examples/linear_model/plot_lasso_model_selection.html",
    ),
    "gaussian-processes": Topic(
        "Gaussian Processes",
        "Many curves fit the data. Keep them all, and see where they disagree.",
        "Real case: how far does diabetes go at each body mass index?",
        ("Kernel", r"$k(x,x')=\sigma^2\,\exp\left(-\frac{\|x-x'\|^2}{2\ell^2}\right)$"),
        (Plot("The best curve, and a band for the doubt", more.process(None)),
         Plot("Too short: nervous", more.process(1), "length 1, set by hand"),
         Plot("Too long: stiff", more.process(150), "length 150, set by hand"),
         Plot("The data choose the length", more.length_choice,
              lambda f: f"highest point: about {f['best']:.0f}")),
        lambda f: ((f"{f[0]['length']:.0f}", "length of the kernel, in BMI points"),
                   (f"± {f[0]['middle']:.0f}", "doubt where it knows many patients"),
                   (f"± {f[0]['edge']:.0f}", "doubt at the right edge, without patients")),
        ("Close inputs have close answers.", "The kernel says what close means."),
        ("Scale the inputs if there are several.", "Tell the model how noisy each point is.",
         "Great for small data and for planning the next experiment."),
        ("Slow above some thousand rows.", "A wrong kernel gives a wrong band."),
        PATIENTS + ", mean for each BMI",
        "auto_examples/gaussian_process/plot_gpr_noisy_targets.html",
    ),
}  # fmt: skip

COMPARISONS: dict[str, Comparison] = {
    "nine-classifiers": Comparison(
        "9 Classifiers, One Real Case",
        "The same 569 tumors and two measurements: worst radius and worst concave points.",
        "Real case: is this breast tumor benign or malignant?",
        _nine_classifiers(),
        "green number: right for new tumors, 5-fold cross-validation",
        lambda f: (
            f"All nine lie between {min(p['score'] for p in f):.0%} and "
            f"{max(p['score'] for p in f):.0%}. So try the simple model first."
        ),
        TUMORS,
        "auto_examples/classification/plot_classifier_comparison.html",
        more.TUMORS,
    ),
    "nine-regressors": Comparison(
        "9 Regressors, One Real Case",
        "442 patients. To the right: body mass index. Up: how far the disease went.",
        "Real case: how far will diabetes go within one year?",
        _nine_regressors(),
        "green number: R², the share of the ups and downs that is explained for new patients",
        lambda f: (
            f"The forest explains {f[5]['right']:.0%} for patients that it knows, "
            f"but only {f[5]['score']:.0%} for new ones."
        ),
        PATIENTS,
        "auto_examples/linear_model/plot_ols_ridge.html",
    ),
}
