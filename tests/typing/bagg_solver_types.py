"""Static checks of pygambit's published types, run by mypy rather than pytest.

On a Bayesian action-graph game the strategy-form solvers return, and report through
their events, BAGG mixed behavior profiles (see `tests/test_bagg_solvers.py`).  Each
function below builds an event, or replaces a result field, with a value of that BAGG
type, so mypy fails here if a field's annotation stops admitting it.
"""

import dataclasses

import pygambit as gbt


def enumeration_results(
    pure: gbt.nash.EnumPureResult,
    poly: gbt.nash.EnumPolyResult,
    exact: gbt.BAGGMixedBehaviorProfileRational,
    double: gbt.BAGGMixedBehaviorProfileDouble,
) -> None:
    exact_set: gbt.nash.BAGGMixedBehaviorEquilibriumSet = [exact]
    double_set: gbt.nash.BAGGMixedBehaviorEquilibriumSet = [double]
    dataclasses.replace(pure, equilibria=exact_set)
    dataclasses.replace(poly, equilibria=double_set)


def start_results(
    liap: gbt.nash.LiapResult,
    simpdiv: gbt.nash.SimpdivResult,
    ipa: gbt.nash.IPAResult,
    gnm: gbt.nash.GNMResult,
    hp: gbt.nash.HPResult,
    logit: gbt.nash.LogitResult,
    exact: gbt.BAGGMixedBehaviorProfileRational,
    double: gbt.BAGGMixedBehaviorProfileDouble,
) -> None:
    double_set: gbt.nash.BAGGMixedBehaviorEquilibriumSet = [double]
    dataclasses.replace(liap, start=double, equilibrium=double)
    dataclasses.replace(simpdiv, start=exact, equilibrium=exact)
    dataclasses.replace(ipa, perturbation=double, equilibrium=double)
    dataclasses.replace(gnm, perturbation=double, equilibria=double_set)
    dataclasses.replace(hp, prior=double, equilibrium=double)
    dataclasses.replace(logit, equilibrium=double)


def events(
    exact: gbt.BAGGMixedBehaviorProfileRational,
    double: gbt.BAGGMixedBehaviorProfileDouble,
    qre: gbt.BAGGLogitQREMixedBehaviorProfile,
) -> None:
    gbt.GNMPerturbationEvent(profile=double)
    gbt.GNMStartEvent(profile=double)
    gbt.GNMStepEvent(profile=double, lam=0.0)
    gbt.HPStepEvent(profile=double, t=0.0)
    gbt.LiapStartEvent(profile=double)
    gbt.LiapEndEvent(profile=double, regret=0.0)
    gbt.SimpdivStartEvent(profile=exact)
    gbt.SimpdivRefinementEvent(profile=exact, grid_size=gbt.Rational(1), regret=gbt.Rational(0))
    gbt.IPAStepEvent(profile=double, iteration=0, z_diff=0.0, s_diff=0.0)
    gbt.LogitPathEvent(qre=qre)
    gbt.LogitPerturbationEvent(active=True, qre=qre)
    gbt.LogitBifurcationEvent(before=qre, after=qre)
