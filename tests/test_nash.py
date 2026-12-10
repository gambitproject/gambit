"""Test of calls to Nash equilibrium and QRE solvers."""

import dataclasses
import functools
import threading
import typing

import pytest

import pygambit as gbt
from pygambit import Rational as Q

from . import games

TOL = 1e-13  # standard tol for floating point assertions; not used only when it is too small
TOL_LARGE = 1e-3  # larger tolerance for floating point assertions
TOL_HUGE = 1e-2  # huge tolerance for floating point assertions


def d(*probs) -> tuple:
    """Helper function to let us write d() to be suggestive of
    "probability distribution on simplex" ("Delta")
    """
    return tuple(probs)


def _action_prob(profile: gbt.MixedBehaviorProfile, history: gbt.History, label: str):
    """The probability profile assigns to the action labeled `label` at the
    information set identified by `history`."""
    return profile[gbt.H.path(*history.actions)][label]


def _equilibria(result: gbt.nash.NashResultBase) -> list:
    """Normalize a Nash result's found equilibria to a list, regardless of whether the
    underlying method can produce many (`result.equilibria`) or at most one
    (`result.equilibrium`).
    """
    if hasattr(result, "equilibria"):
        return result.equilibria
    return [result.equilibrium] if result.equilibrium is not None else []


@dataclasses.dataclass
class EquilibriumTestCase:
    """Summarising the data relevant for a test fixture of a call to an equilibrium solver."""

    factory: typing.Callable[[], gbt.Game]
    solver: typing.Callable[[gbt.Game], gbt.nash.NashResultBase]
    expected: list
    regret_tol: float | gbt.Rational = Q(0)
    prob_tol: float | gbt.Rational = Q(0)


@dataclasses.dataclass
class EquilibriumTestCaseWithStart:
    """Summarising the data relevant for a test fixture of a call to an equilibrium solver
    that needs a starting profile."""

    factory: typing.Callable[[], gbt.Game]
    solver: typing.Callable[[gbt.Game], gbt.nash.NashResultBase]
    start_data: None | list
    expected: list
    regret_tol: float | gbt.Rational = Q(0)
    prob_tol: float | gbt.Rational = Q(0)


@dataclasses.dataclass
class QREquilibriumTestCase:
    """Summarising the data relevant for a test fixture of a call to an QRE solver."""

    factory: typing.Callable[[], gbt.Game]
    solver: typing.Callable[[gbt.Game], gbt.qre.LogitQREMixedStrategyFitResult]
    expected: list
    prob_tol: float
    lam_tol: float


##################################################################################################
# NASH SOLVER IN PURE/MIXED STRATEGIES (as opposed to pure/mixed behaviors)
##################################################################################################

ENUMPURE_CASES = [
    # Zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[
                [d(0, 0, 1, 0), d(1, 0, 0)],
                [d(0, 0, 1, 0), d(0, 1, 0)],
                [d(0, 0, 1, 0), d(0, 0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_2",
    ),
    # Non-zero-sum 2-player games
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_one_shot_trust_efg,
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[[d(0, 1), d(0, 1)]],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_one_shot_trust_efg, unique_NE_variant=True),
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[[d(1, 0), d(0, 1)]],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[
                [d(1, 0, 0), d(1, 0, 0)],
                [d(0, 1, 0), d(0, 1, 0)],
                [d(0, 0, 1), d(0, 0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq,
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_6",
    ),
    # 3-player game
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "profiles/three_player_reference.efg"),
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[
                [d(1, 0), d(1, 0), d(1, 0)],
                [d(0, 1), d(0, 1), d(1, 0)],
                [d(0, 1), d(1, 0), d(0, 1)],
                [d(1, 0), d(0, 1), d(0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_7",
    ),
    # 2x2x2 strategic form game based on local max cut -- 2 pure
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "profiles/local_max_cut_2x2x2.nfg"
            ),
            solver=functools.partial(gbt.nash.enumpure_solve),
            expected=[
                [d(1, 0), d(0, 1), d(1, 0)],
                [d(0, 1), d(1, 0), d(0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_8",
    ),
    # Action graph games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "agg/2x2.agg"),
            solver=gbt.nash.enumpure_solve,
            expected=[
                [d(1, 0), d(1, 0)],
                [d(0, 1), d(0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_9",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "agg/2x2_small_payoffs.agg"),
            solver=gbt.nash.enumpure_solve,
            expected=[
                [d(1, 0), d(1, 0)],
                [d(0, 1), d(0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_10",
    ),
]


ENUMMIXED_RATIONAL_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=True),
            expected=[
                [d(0, 0, 1, 0), d(1, 0, 0)],
                [d(0, 0, 1, 0), d(0, 1, 0)],
                [d(0, 0, 1, 0), d(0, 0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_rational_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=functools.partial(gbt.nash.enummixed_solve, rational=True),
            expected=[
                [d(Q("1/3"), Q("2/3"), 0, 0), d(Q("2/3"), Q("1/3"))],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_rational_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_one_shot_trust_efg,
            solver=functools.partial(gbt.nash.enummixed_solve, rational=True),
            expected=[
                [d(0, 1), d(Q("1/2"), Q("1/2"))],
                [d(0, 1), d(0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_rational_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=True),
            expected=[
                [d(1, 0, 0), d(1, 0, 0)],
                [d(Q("1/2"), Q("1/2"), 0), d(Q("1/2"), Q("1/2"), 0)],
                [d(Q("1/3"), Q("1/3"), Q("1/3")), d(Q("1/3"), Q("1/3"), Q("1/3"))],
                [d(Q("1/2"), 0, Q("1/2")), d(Q("1/2"), 0, Q("1/2"))],
                [d(0, 1, 0), d(0, 1, 0)],
                [d(0, Q("1/2"), Q("1/2")), d(0, Q("1/2"), Q("1/2"))],
                [d(0, 0, 1), d(0, 0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_rational_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq,
            solver=functools.partial(gbt.nash.enummixed_solve, rational=True),
            expected=[
                [
                    d(Q("1/30"), Q("1/6"), Q("3/10"), Q("3/10"), Q("1/6"), Q("1/30")),
                    d(Q("1/6"), Q("1/30"), Q("3/10"), Q("3/10"), Q("1/30"), Q("1/6")),
                ],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_rational_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                gbt.catalog.load, "journals/dcg/vonstengel1999/6x6_game_with_75_eq"
            ),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=True),
            expected=[
                [d("20/23", "3/23", 0, 0, 0, 0), d("4/19", "15/19", 0, 0, 0, 0)],
                [d("45/52", "7/52", 0, 0, 0, 0), d(0, "14/17", "3/17", 0, 0, 0)],
                [d("25/29", "4/29", 0, 0, 0, 0), d(0, 0, "5/9", "4/9", 0, 0)],
                [d("55/64", "9/64", 0, 0, 0, 0), d(0, 0, 0, "3/58", "55/58", 0)],
                [d("6/7", "1/7", 0, 0, 0, 0), d(0, 0, 0, 0, "6/7", "1/7")],
                [
                    d("300/443", "108/443", "30/443", "5/443", 0, 0),
                    d("30/97", "25/97", "15/97", "27/97", 0, 0),
                ],
                [
                    d("1540/2297", "567/2297", "162/2297", "28/2297", 0, 0),
                    d("70/347", "70/347", 0, "42/347", "165/347", 0),
                ],
                [
                    d("1232/1853", "462/1853", "135/1853", "24/1853", 0, 0),
                    d("7/199", "21/398", 0, 0, "297/398", "33/199"),
                ],
                [
                    d("1584/2425", "616/2425", "189/2425", "36/2425", 0, 0),
                    d(0, "7/841", "42/841", 0, "594/841", "198/841"),
                ],
                [
                    d("275/427", "110/427", "5/61", "1/61", 0, 0),
                    d(0, 0, "5/61", "1/61", "275/427", "110/427"),
                ],
                [
                    d("5775/9871", "2640/9871", "1050/9871", "336/9871", "70/9871", 0),
                    d("70/9871", 0, "1050/9871", "336/9871", "5775/9871", "2640/9871"),
                ],
                [
                    d("132/245", "66/245", "6/49", "12/245", "4/245", "1/245"),
                    d("4/245", "1/245", "6/49", "12/245", "132/245", "66/245"),
                ],
                [
                    d("420/571", "126/571", "70/1713", 0, 0, "5/1713"),
                    d("112/367", "84/367", "63/367", "108/367", 0, 0),
                ],
                [
                    d("154/211", "189/844", "9/211", 0, 0, "3/844"),
                    d("35/188", "63/376", 0, "45/376", "99/188", 0),
                ],
                [
                    d("1232/1699", "385/1699", "75/1699", 0, 0, "7/1699"),
                    d("140/4663", "189/4663", 0, 0, "3564/4663", "770/4663"),
                ],
                [
                    d("4752/6649", "1540/6649", "315/6649", 0, 0, "42/6649"),
                    d(0, "42/6649", "315/6649", 0, "4752/6649", "1540/6649"),
                ],
                [
                    d("594/841", "198/841", "42/841", 0, 0, "7/841"),
                    d(0, 0, "189/2425", "36/2425", "1584/2425", "616/2425"),
                ],
                [
                    d("525/626", "48/313", 0, 0, "5/626", 0),
                    d("56/227", 0, "75/227", "96/227", 0, 0),
                ],
                [
                    d("1925/2306", "180/1153", 0, 0, "21/2306", 0),
                    d("42/475", 0, 0, "48/475", "77/95", 0),
                ],
                [
                    d("385/463", "220/1389", 0, 0, "14/1389", 0),
                    d("14/1389", 0, 0, 0, "385/463", "220/1389"),
                ],
                [
                    d("105/131", "21/131", 0, 0, "5/262", "5/262"),
                    d("112/377", "70/377", "75/377", "120/377", 0, 0),
                ],
                [
                    d("770/971", "315/1942", 0, 0, "21/971", "45/1942"),
                    d("84/515", "63/515", 0, "12/103", "308/515", 0),
                ],
                [
                    d("11/14", "55/336", 0, 0, "1/42", "3/112"),
                    d("1/42", "3/112", 0, 0, "11/14", "55/336"),
                ],
                [
                    d("3564/4663", "770/4663", 0, 0, "140/4663", "189/4663"),
                    d(0, "7/1699", "75/1699", 0, "1232/1699", "385/1699"),
                ],
                [
                    d("297/398", "33/199", 0, 0, "7/199", "21/398"),
                    d(0, 0, "135/1853", "24/1853", "1232/1853", "462/1853"),
                ],
                [d("28/29", 0, 0, "1/29", 0, 0), d("7/32", "25/32", 0, 0, 0, 0)],
                [d("24/25", 0, 0, "1/25", 0, 0), d(0, "25/31", "6/31", 0, 0, 0)],
                [d("150/157", 0, 0, "7/157", 0, 0), d(0, 0, "9/16", "7/16", 0, 0)],
                [d("275/289", 0, 0, "14/289", 0, 0), d(0, 0, 0, "14/289", "275/289", 0)],
                [d("55/58", 0, 0, "3/58", 0, 0), d(0, 0, 0, 0, "55/64", "9/64")],
                [
                    d("525/626", 0, 0, "28/313", "45/626", 0),
                    d("63/265", 0, "18/53", "112/265", 0, 0),
                ],
                [
                    d("275/334", 0, 0, "16/167", "27/334", 0),
                    d("27/334", 0, 0, "16/167", "275/334", 0),
                ],
                [
                    d("77/95", 0, 0, "48/475", "42/475", 0),
                    d("21/2306", 0, 0, 0, "1925/2306", "180/1153"),
                ],
                [
                    d("21/32", 0, 0, "7/64", "9/64", "3/32"),
                    d("126/431", "75/431", "90/431", "140/431", 0, 0),
                ],
                [
                    d("385/617", 0, 0, "70/617", "189/1234", "135/1234"),
                    d("189/1234", "135/1234", 0, "70/617", "385/617", 0),
                ],
                [
                    d("308/515", 0, 0, "12/103", "84/515", "63/515"),
                    d("21/971", "45/1942", 0, 0, "770/971", "315/1942"),
                ],
                [
                    d("99/188", 0, 0, "45/376", "35/188", "63/376"),
                    d(0, "3/844", "9/211", 0, "154/211", "189/844"),
                ],
                [
                    d("165/347", 0, 0, "42/347", "70/347", "70/347"),
                    d(0, 0, "162/2297", "28/2297", "1540/2297", "567/2297"),
                ],
                [d(0, 1, 0, 0, 0, 0), d(0, 0, 0, 0, 0, 1)],
                [d(0, 0, "3/5", "2/5", 0, 0), d("3/13", "10/13", 0, 0, 0, 0)],
                [d(0, 0, "7/12", "5/12", 0, 0), d(0, "25/32", "7/32", 0, 0, 0)],
                [d(0, 0, "4/7", "3/7", 0, 0), d(0, 0, "4/7", "3/7", 0, 0)],
                [d(0, 0, "9/16", "7/16", 0, 0), d(0, 0, 0, "7/157", "150/157", 0)],
                [d(0, 0, "5/9", "4/9", 0, 0), d(0, 0, 0, 0, "25/29", "4/29")],
                [
                    d(0, "792/1541", "560/1541", "189/1541", 0, 0),
                    d(0, 0, "560/1541", "189/1541", 0, "792/1541"),
                ],
                [
                    d(0, "616/1171", "420/1171", "135/1171", 0, 0),
                    d(0, "175/1049", "280/1049", 0, 0, "594/1049"),
                ],
                [
                    d(0, "77/142", "25/71", "15/142", 0, 0),
                    d("80/321", "175/321", 0, 0, 0, "22/107"),
                ],
                [
                    d(0, 0, "70/199", "84/199", "45/199", 0),
                    d("45/199", 0, "70/199", "84/199", 0, 0),
                ],
                [
                    d(0, 0, "18/53", "112/265", "63/265", 0),
                    d("45/626", 0, 0, "28/313", "525/626", 0),
                ],
                [
                    d(0, 0, "75/227", "96/227", "56/227", 0),
                    d("5/626", 0, 0, 0, "525/626", "48/313"),
                ],
                [
                    d(0, "396/995", "70/199", "189/995", "12/199", 0),
                    d("12/199", 0, "70/199", "189/995", 0, "396/995"),
                ],
                [d(0, 0, "2/9", "1/3", "2/7", "10/63"), d("2/7", "10/63", "2/9", "1/3", 0, 0)],
                [
                    d(0, 0, "90/431", "140/431", "126/431", "75/431"),
                    d("9/64", "3/32", 0, "7/64", "21/32", 0),
                ],
                [
                    d(0, 0, "75/377", "120/377", "112/377", "70/377"),
                    d("5/262", "5/262", 0, 0, "105/131", "21/131"),
                ],
                [
                    d(0, 0, "63/367", "108/367", "112/367", "84/367"),
                    d(0, "5/1713", "70/1713", 0, "420/571", "126/571"),
                ],
                [
                    d(0, 0, "15/97", "27/97", "30/97", "25/97"),
                    d(0, 0, "30/443", "5/443", "300/443", "108/443"),
                ],
                [
                    d(0, "231/731", "700/2193", "315/1462", "80/731", "175/4386"),
                    d("80/731", "175/4386", "700/2193", "315/1462", 0, "231/731"),
                ],
                [d(0, 0, "1/3", 0, 0, "2/3"), d("1/4", "3/4", 0, 0, 0, 0)],
                [d(0, 0, "7/27", 0, 0, "20/27"), d(0, "20/27", "7/27", 0, 0, 0)],
                [d(0, 0, "7/32", 0, 0, "25/32"), d(0, 0, "7/12", "5/12", 0, 0)],
                [d(0, 0, "6/31", 0, 0, "25/31"), d(0, 0, 0, "1/25", "24/25", 0)],
                [d(0, 0, "3/17", 0, 0, "14/17"), d(0, 0, 0, 0, "45/52", "7/52")],
                [
                    d(0, "594/1049", "280/1049", 0, 0, "175/1049"),
                    d(0, 0, "420/1171", "135/1171", 0, "616/1171"),
                ],
                [d(0, "22/37", "10/37", 0, 0, "5/37"), d(0, "5/37", "10/37", 0, 0, "22/37")],
                [
                    d(0, "77/122", "50/183", 0, 0, "35/366"),
                    d("160/629", "315/629", 0, 0, 0, "154/629"),
                ],
                [d(0, 0, 0, 0, 1, 0), d(1, 0, 0, 0, 0, 0)],
                [d(0, "11/15", 0, 0, "4/15", 0), d("4/15", 0, 0, 0, 0, "11/15")],
                [d(0, 0, 0, 0, "2/7", "5/7"), d("2/7", "5/7", 0, 0, 0, 0)],
                [d(0, 0, 0, 0, "1/4", "3/4"), d(0, "2/3", "1/3", 0, 0, 0)],
                [d(0, 0, 0, 0, "3/13", "10/13"), d(0, 0, "3/5", "2/5", 0, 0)],
                [d(0, 0, 0, 0, "7/32", "25/32"), d(0, 0, 0, "1/29", "28/29", 0)],
                [d(0, 0, 0, 0, "4/19", "15/19"), d(0, 0, 0, 0, "20/23", "3/23")],
                [
                    d(0, "22/107", 0, 0, "80/321", "175/321"),
                    d(0, 0, "25/71", "15/142", 0, "77/142"),
                ],
                [
                    d(0, "154/629", 0, 0, "160/629", "315/629"),
                    d(0, "35/366", "50/183", 0, 0, "77/122"),
                ],
                [d(0, "77/246", 0, 0, "32/123", "35/82"), d("32/123", "35/82", 0, 0, 0, "77/246")],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_rational_6",
    ),
]


ENUMMIXED_DOUBLE_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [d(0, 0, 1, 0), d(1, 0, 0)],
                [d(0, 0, 1, 0), d(0, 1, 0)],
                [d(0, 0, 1, 0), d(0, 0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_double_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [d(Q("1/3"), Q("2/3"), 0, 0), d(Q("2/3"), Q("1/3"))],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_double_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_one_shot_trust_efg,
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [d(0, 1), d(Q("1/2"), Q("1/2"))],
                [d(0, 1), d(0, 1)],
            ],
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_double_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [d(1, 0, 0), d(1, 0, 0)],
                [d(Q("1/2"), Q("1/2"), 0), d(Q("1/2"), Q("1/2"), 0)],
                [d(Q("1/3"), Q("1/3"), Q("1/3")), d(Q("1/3"), Q("1/3"), Q("1/3"))],
                [d(Q("1/2"), 0, Q("1/2")), d(Q("1/2"), 0, Q("1/2"))],
                [d(0, 1, 0), d(0, 1, 0)],
                [d(0, Q("1/2"), Q("1/2")), d(0, Q("1/2"), Q("1/2"))],
                [d(0, 0, 1), d(0, 0, 1)],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_double_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq,
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [
                    d(Q("1/30"), Q("1/6"), Q("3/10"), Q("3/10"), Q("1/6"), Q("1/30")),
                    d(Q("1/6"), Q("1/30"), Q("3/10"), Q("3/10"), Q("1/30"), Q("1/6")),
                ],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_double_5",
    ),
    # Action graph games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "agg/2x2.agg"),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [d(1, 0), d(1, 0)],
                [d(0, 1), d(0, 1)],
                [
                    d("10/11", "1/11"),
                    d("10/11", "1/11"),
                ],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enummixed_double_7",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "agg/2x2_small_payoffs.agg"),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [d(1, 0), d(1, 0)],
                [d(0, 1), d(0, 1)],
                [
                    d("1/2", "1/2"),
                    d("1/2", "1/2"),
                ],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enummixed_double_8",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                gbt.catalog.load, "journals/dcg/vonstengel1999/6x6_game_with_75_eq"
            ),
            solver=functools.partial(gbt.nash.enummixed_solve, rational=False),
            expected=[
                [d("20/23", "3/23", 0, 0, 0, 0), d("4/19", "15/19", 0, 0, 0, 0)],
                [d("45/52", "7/52", 0, 0, 0, 0), d(0, "14/17", "3/17", 0, 0, 0)],
                [d("25/29", "4/29", 0, 0, 0, 0), d(0, 0, "5/9", "4/9", 0, 0)],
                [d("55/64", "9/64", 0, 0, 0, 0), d(0, 0, 0, "3/58", "55/58", 0)],
                [d("6/7", "1/7", 0, 0, 0, 0), d(0, 0, 0, 0, "6/7", "1/7")],
                [
                    d("300/443", "108/443", "30/443", "5/443", 0, 0),
                    d("30/97", "25/97", "15/97", "27/97", 0, 0),
                ],
                [
                    d("1540/2297", "567/2297", "162/2297", "28/2297", 0, 0),
                    d("70/347", "70/347", 0, "42/347", "165/347", 0),
                ],
                [
                    d("1232/1853", "462/1853", "135/1853", "24/1853", 0, 0),
                    d("7/199", "21/398", 0, 0, "297/398", "33/199"),
                ],
                [
                    d("1584/2425", "616/2425", "189/2425", "36/2425", 0, 0),
                    d(0, "7/841", "42/841", 0, "594/841", "198/841"),
                ],
                [
                    d("275/427", "110/427", "5/61", "1/61", 0, 0),
                    d(0, 0, "5/61", "1/61", "275/427", "110/427"),
                ],
                [
                    d("5775/9871", "2640/9871", "1050/9871", "336/9871", "70/9871", 0),
                    d("70/9871", 0, "1050/9871", "336/9871", "5775/9871", "2640/9871"),
                ],
                [
                    d("132/245", "66/245", "6/49", "12/245", "4/245", "1/245"),
                    d("4/245", "1/245", "6/49", "12/245", "132/245", "66/245"),
                ],
                [
                    d("420/571", "126/571", "70/1713", 0, 0, "5/1713"),
                    d("112/367", "84/367", "63/367", "108/367", 0, 0),
                ],
                [
                    d("154/211", "189/844", "9/211", 0, 0, "3/844"),
                    d("35/188", "63/376", 0, "45/376", "99/188", 0),
                ],
                [
                    d("1232/1699", "385/1699", "75/1699", 0, 0, "7/1699"),
                    d("140/4663", "189/4663", 0, 0, "3564/4663", "770/4663"),
                ],
                [
                    d("4752/6649", "1540/6649", "315/6649", 0, 0, "42/6649"),
                    d(0, "42/6649", "315/6649", 0, "4752/6649", "1540/6649"),
                ],
                [
                    d("594/841", "198/841", "42/841", 0, 0, "7/841"),
                    d(0, 0, "189/2425", "36/2425", "1584/2425", "616/2425"),
                ],
                [
                    d("525/626", "48/313", 0, 0, "5/626", 0),
                    d("56/227", 0, "75/227", "96/227", 0, 0),
                ],
                [
                    d("1925/2306", "180/1153", 0, 0, "21/2306", 0),
                    d("42/475", 0, 0, "48/475", "77/95", 0),
                ],
                [
                    d("385/463", "220/1389", 0, 0, "14/1389", 0),
                    d("14/1389", 0, 0, 0, "385/463", "220/1389"),
                ],
                [
                    d("105/131", "21/131", 0, 0, "5/262", "5/262"),
                    d("112/377", "70/377", "75/377", "120/377", 0, 0),
                ],
                [
                    d("770/971", "315/1942", 0, 0, "21/971", "45/1942"),
                    d("84/515", "63/515", 0, "12/103", "308/515", 0),
                ],
                [
                    d("11/14", "55/336", 0, 0, "1/42", "3/112"),
                    d("1/42", "3/112", 0, 0, "11/14", "55/336"),
                ],
                [
                    d("3564/4663", "770/4663", 0, 0, "140/4663", "189/4663"),
                    d(0, "7/1699", "75/1699", 0, "1232/1699", "385/1699"),
                ],
                [
                    d("297/398", "33/199", 0, 0, "7/199", "21/398"),
                    d(0, 0, "135/1853", "24/1853", "1232/1853", "462/1853"),
                ],
                [d("28/29", 0, 0, "1/29", 0, 0), d("7/32", "25/32", 0, 0, 0, 0)],
                [d("24/25", 0, 0, "1/25", 0, 0), d(0, "25/31", "6/31", 0, 0, 0)],
                [d("150/157", 0, 0, "7/157", 0, 0), d(0, 0, "9/16", "7/16", 0, 0)],
                [d("275/289", 0, 0, "14/289", 0, 0), d(0, 0, 0, "14/289", "275/289", 0)],
                [d("55/58", 0, 0, "3/58", 0, 0), d(0, 0, 0, 0, "55/64", "9/64")],
                [
                    d("525/626", 0, 0, "28/313", "45/626", 0),
                    d("63/265", 0, "18/53", "112/265", 0, 0),
                ],
                [
                    d("275/334", 0, 0, "16/167", "27/334", 0),
                    d("27/334", 0, 0, "16/167", "275/334", 0),
                ],
                [
                    d("77/95", 0, 0, "48/475", "42/475", 0),
                    d("21/2306", 0, 0, 0, "1925/2306", "180/1153"),
                ],
                [
                    d("21/32", 0, 0, "7/64", "9/64", "3/32"),
                    d("126/431", "75/431", "90/431", "140/431", 0, 0),
                ],
                [
                    d("385/617", 0, 0, "70/617", "189/1234", "135/1234"),
                    d("189/1234", "135/1234", 0, "70/617", "385/617", 0),
                ],
                [
                    d("308/515", 0, 0, "12/103", "84/515", "63/515"),
                    d("21/971", "45/1942", 0, 0, "770/971", "315/1942"),
                ],
                [
                    d("99/188", 0, 0, "45/376", "35/188", "63/376"),
                    d(0, "3/844", "9/211", 0, "154/211", "189/844"),
                ],
                [
                    d("165/347", 0, 0, "42/347", "70/347", "70/347"),
                    d(0, 0, "162/2297", "28/2297", "1540/2297", "567/2297"),
                ],
                [d(0, 1, 0, 0, 0, 0), d(0, 0, 0, 0, 0, 1)],
                [d(0, 0, "3/5", "2/5", 0, 0), d("3/13", "10/13", 0, 0, 0, 0)],
                [d(0, 0, "7/12", "5/12", 0, 0), d(0, "25/32", "7/32", 0, 0, 0)],
                [d(0, 0, "4/7", "3/7", 0, 0), d(0, 0, "4/7", "3/7", 0, 0)],
                [d(0, 0, "9/16", "7/16", 0, 0), d(0, 0, 0, "7/157", "150/157", 0)],
                [d(0, 0, "5/9", "4/9", 0, 0), d(0, 0, 0, 0, "25/29", "4/29")],
                [
                    d(0, "792/1541", "560/1541", "189/1541", 0, 0),
                    d(0, 0, "560/1541", "189/1541", 0, "792/1541"),
                ],
                [
                    d(0, "616/1171", "420/1171", "135/1171", 0, 0),
                    d(0, "175/1049", "280/1049", 0, 0, "594/1049"),
                ],
                [
                    d(0, "77/142", "25/71", "15/142", 0, 0),
                    d("80/321", "175/321", 0, 0, 0, "22/107"),
                ],
                [
                    d(0, 0, "70/199", "84/199", "45/199", 0),
                    d("45/199", 0, "70/199", "84/199", 0, 0),
                ],
                [
                    d(0, 0, "18/53", "112/265", "63/265", 0),
                    d("45/626", 0, 0, "28/313", "525/626", 0),
                ],
                [
                    d(0, 0, "75/227", "96/227", "56/227", 0),
                    d("5/626", 0, 0, 0, "525/626", "48/313"),
                ],
                [
                    d(0, "396/995", "70/199", "189/995", "12/199", 0),
                    d("12/199", 0, "70/199", "189/995", 0, "396/995"),
                ],
                [d(0, 0, "2/9", "1/3", "2/7", "10/63"), d("2/7", "10/63", "2/9", "1/3", 0, 0)],
                [
                    d(0, 0, "90/431", "140/431", "126/431", "75/431"),
                    d("9/64", "3/32", 0, "7/64", "21/32", 0),
                ],
                [
                    d(0, 0, "75/377", "120/377", "112/377", "70/377"),
                    d("5/262", "5/262", 0, 0, "105/131", "21/131"),
                ],
                [
                    d(0, 0, "63/367", "108/367", "112/367", "84/367"),
                    d(0, "5/1713", "70/1713", 0, "420/571", "126/571"),
                ],
                [
                    d(0, 0, "15/97", "27/97", "30/97", "25/97"),
                    d(0, 0, "30/443", "5/443", "300/443", "108/443"),
                ],
                [
                    d(0, "231/731", "700/2193", "315/1462", "80/731", "175/4386"),
                    d("80/731", "175/4386", "700/2193", "315/1462", 0, "231/731"),
                ],
                [d(0, 0, "1/3", 0, 0, "2/3"), d("1/4", "3/4", 0, 0, 0, 0)],
                [d(0, 0, "7/27", 0, 0, "20/27"), d(0, "20/27", "7/27", 0, 0, 0)],
                [d(0, 0, "7/32", 0, 0, "25/32"), d(0, 0, "7/12", "5/12", 0, 0)],
                [d(0, 0, "6/31", 0, 0, "25/31"), d(0, 0, 0, "1/25", "24/25", 0)],
                [d(0, 0, "3/17", 0, 0, "14/17"), d(0, 0, 0, 0, "45/52", "7/52")],
                [
                    d(0, "594/1049", "280/1049", 0, 0, "175/1049"),
                    d(0, 0, "420/1171", "135/1171", 0, "616/1171"),
                ],
                [d(0, "22/37", "10/37", 0, 0, "5/37"), d(0, "5/37", "10/37", 0, 0, "22/37")],
                [
                    d(0, "77/122", "50/183", 0, 0, "35/366"),
                    d("160/629", "315/629", 0, 0, 0, "154/629"),
                ],
                [d(0, 0, 0, 0, 1, 0), d(1, 0, 0, 0, 0, 0)],
                [d(0, "11/15", 0, 0, "4/15", 0), d("4/15", 0, 0, 0, 0, "11/15")],
                [d(0, 0, 0, 0, "2/7", "5/7"), d("2/7", "5/7", 0, 0, 0, 0)],
                [d(0, 0, 0, 0, "1/4", "3/4"), d(0, "2/3", "1/3", 0, 0, 0)],
                [d(0, 0, 0, 0, "3/13", "10/13"), d(0, 0, "3/5", "2/5", 0, 0)],
                [d(0, 0, 0, 0, "7/32", "25/32"), d(0, 0, 0, "1/29", "28/29", 0)],
                [d(0, 0, 0, 0, "4/19", "15/19"), d(0, 0, 0, 0, "20/23", "3/23")],
                [
                    d(0, "22/107", 0, 0, "80/321", "175/321"),
                    d(0, 0, "25/71", "15/142", 0, "77/142"),
                ],
                [
                    d(0, "154/629", 0, 0, "160/629", "315/629"),
                    d(0, "35/366", "50/183", 0, 0, "77/122"),
                ],
                [d(0, "77/246", 0, 0, "32/123", "35/82"), d("32/123", "35/82", 0, 0, 0, "77/246")],
            ],
            prob_tol=TOL_LARGE,
            regret_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_enummixed_strategy,
        id="test_enumixed_double_9",
    ),
]


ENUMPOLY_STRATEGY_CASES = [
    # 2-player games
    # 3x3 coordination game with 3 pure and 4 mixed equilibria
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None, use_strategic=True),
            expected=[
                [d(1, 0, 0), d(1, 0, 0)],
                [d(0, 1, 0), d(0, 1, 0)],
                [d(0, 0, 1), d(0, 0, 1)],
                [d("1/2", "1/2", 0), d("1/2", "1/2", 0)],
                [d("1/2", 0, "1/2"), d("1/2", 0, "1/2")],
                [d(0, "1/2", "1/2"), d(0, "1/2", "1/2")],
                [d("1/3", "1/3", "1/3"), d("1/3", "1/3", "1/3")],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_strategy,
        id="test_enumpoly_strategy_1",
    ),
    # 4x4 coordination game
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=4),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None, use_strategic=True),
            expected=[
                [d(1, 0, 0, 0), d(1, 0, 0, 0)],
                [d(0, 1, 0, 0), d(0, 1, 0, 0)],
                [d(0, 0, 1, 0), d(0, 0, 1, 0)],
                [d(0, 0, 0, 1), d(0, 0, 0, 1)],
                [d("1/2", "1/2", 0, 0), d("1/2", "1/2", 0, 0)],
                [d("1/2", 0, "1/2", 0), d("1/2", 0, "1/2", 0)],
                [d("1/2", 0, 0, "1/2"), d("1/2", 0, 0, "1/2")],
                [d(0, "1/2", "1/2", 0), d(0, "1/2", "1/2", 0)],
                [d(0, "1/2", 0, "1/2"), d(0, "1/2", 0, "1/2")],
                [d(0, 0, "1/2", "1/2"), d(0, 0, "1/2", "1/2")],
                [d("1/3", "1/3", "1/3", 0), d("1/3", "1/3", "1/3", 0)],
                [d("1/3", "1/3", 0, "1/3"), d("1/3", "1/3", 0, "1/3")],
                [d("1/3", 0, "1/3", "1/3"), d("1/3", 0, "1/3", "1/3")],
                [d(0, "1/3", "1/3", "1/3"), d(0, "1/3", "1/3", "1/3")],
                [d("1/4", "1/4", "1/4", "1/4"), d("1/4", "1/4", "1/4", "1/4")],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_strategy,
        id="test_enumpoly_strategy_2",
    ),
    # Figure 10.5 efg from Game Theory Basics
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(gbt.catalog.load, "books/vonstengel2022/fig10.5"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None, use_strategic=True),
            expected=[
                [d(1, 0), d(1, 0, 0, 0)],
                [d("1/2", "1/2"), d(0, "2/5", "3/5", 0)],
                [d("1/4", "3/4"), d(0, 0, "1/3", "2/3")],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_strategy,
        id="test_enumpoly_strategy_3",
    ),
    # 6x6 bimatrix game with 75 equilibria
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                gbt.catalog.load, "journals/dcg/vonstengel1999/6x6_game_with_75_eq"
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=10),
            expected=[
                [d(0, 1, 0, 0, 0, 0), d(0, 0, 0, 0, 0, 1)],
                [d(0, 0, 0, 0, 1, 0), d(1, 0, 0, 0, 0, 0)],
                [d("20/23", "3/23", 0, 0, 0, 0), d("4/19", "15/19", 0, 0, 0, 0)],
                [d("45/52", "7/52", 0, 0, 0, 0), d(0, "14/17", "3/17", 0, 0, 0)],
                [d("25/29", "4/29", 0, 0, 0, 0), d(0, 0, "5/9", "4/9", 0, 0)],
                [d("55/64", "9/64", 0, 0, 0, 0), d(0, 0, 0, "3/58", "55/58", 0)],
                [d("6/7", "1/7", 0, 0, 0, 0), d(0, 0, 0, 0, "6/7", "1/7")],
                [d("28/29", 0, 0, "1/29", 0, 0), d("7/32", "25/32", 0, 0, 0, 0)],
                [d("24/25", 0, 0, "1/25", 0, 0), d(0, "25/31", "6/31", 0, 0, 0)],
                [d("150/157", 0, 0, "7/157", 0, 0), d(0, 0, "9/16", "7/16", 0, 0)],
            ],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_enumpoly_strategy,
        id="test_enumpoly_strategy_4",
    ),
    #################################
    # 3-player games
    #################################
    # 2x2x2 strategic form game based on local max cut -- 2 pure and 1 mixed
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "profiles/local_max_cut_2x2x2.nfg"
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [d(1, 0), d(0, 1), d(1, 0)],
                [d(0, 1), d(1, 0), d(0, 1)],
                [d("1/2", "1/2"), d("1/2", "1/2"), d("1/2", "1/2")],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_strategy,
        id="test_enumpoly_strategy_5",
    ),
    # A three-player game with a unique Nash equilibrium in irrational mixed strategies
    # (nau2004 sec4 catalog game)
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(gbt.catalog.load, "journals/ijgt/nau2004/sec4"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [
                    d(0.6192325794725537, 0.3807674205274463),
                    d(0.4798042226776053, 0.5201957773223946),
                    d(0.3788253360656313, 0.6211746639343687),
                ],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_strategy,
        id="test_enumpoly_strategy_6",
    ),
    # A three-player 2x2x2 game with 3 pure, 2 incompletely mixed, and a
    # continuum of completely mixed Nash equilibria (nau2004 sec5 catalog game)
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(gbt.catalog.load, "journals/ijgt/nau2004/sec5"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [d(1, 0), d(0, 1), d(1, 0)],
                [d(0, 1), d(1, 0), d(1, 0)],
                [d(0, 1), d(0, 1), d(0, 1)],
            ],
            prob_tol=TOL,
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_strategy,
        id="test_enumpoly_strategy_7",
    ),
]


LP_STRATEGY_RATIONAL_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_2x2_zero_sum_efg,
            solver=functools.partial(gbt.nash.lp_solve, rational=True, use_strategic=True),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_rational_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=True, use_strategic=True),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_rational_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_stripped_down_poker_efg, nonterm_outcomes=False
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=True, use_strategic=True),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_rational_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lp_solve, rational=True, use_strategic=True),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_rational_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=functools.partial(gbt.nash.lp_solve, rational=True, use_strategic=True),
            expected=[games.kuhn_poker_lp_mixed_strategy_prof()],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_rational_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lp_solve, rational=True, use_strategic=True),
            expected=[games.kuhn_poker_lp_mixed_strategy_prof()],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_rational_6",
    ),
]


LP_STRATEGY_DOUBLE_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_2x2_zero_sum_efg,
            solver=functools.partial(gbt.nash.lp_solve, rational=False, use_strategic=True),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_double_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False, use_strategic=True),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_double_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_stripped_down_poker_efg, nonterm_outcomes=False
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False, use_strategic=True),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_double_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lp_solve, rational=False, use_strategic=True),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_double_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=functools.partial(gbt.nash.lp_solve, rational=False, use_strategic=True),
            expected=[games.kuhn_poker_lp_mixed_strategy_prof()],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_double_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lp_solve, rational=False, use_strategic=True),
            expected=[games.kuhn_poker_lp_mixed_strategy_prof()],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_strategy,
        id="test_lp_strategy_double_6",
    ),
]


LCP_STRATEGY_RATIONAL_CASES = [
    # Zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_2x2_zero_sum_efg, variant=None),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_01",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="with neutral outcome"
            ),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_stripped_down_poker_efg, nonterm_outcomes=False
            ),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=1
            ),
            expected=[games.kuhn_poker_lcp_first_mixed_strategy_prof()],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_6",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=1
            ),
            expected=[games.kuhn_poker_lcp_first_mixed_strategy_prof()],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_7",
    ),
    # Non-zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_one_shot_trust_efg,
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[[d(0, 1), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_8",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[
                [d(1, 0, 0), d(1, 0, 0)],
                [d("1/2", "1/2", 0), d("1/2", "1/2", 0)],
                [d(0, 1, 0), d(0, 1, 0)],
                [d(0, "1/2", "1/2"), d(0, "1/2", "1/2")],
                [d("1/3", "1/3", "1/3"), d("1/3", "1/3", "1/3")],
                [d("1/2", 0, "1/2"), d("1/2", 0, "1/2")],
                [d(0, 0, 1), d(0, 0, 1)],
            ],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_9",
    ),
    # 4x4 coordination game
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=4),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=1
            ),
            expected=[[d(1, 0, 0, 0), d(1, 0, 0, 0)]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_10",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq,
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[
                [
                    d("1/30", "1/6", "3/10", "3/10", "1/6", "1/30"),
                    d("1/6", "1/30", "3/10", "3/10", "1/30", "1/6"),
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_rational_11",
    ),
]


LCP_STRATEGY_DOUBLE_CASES = [
    # Zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_2x2_zero_sum_efg, variant=None),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_01",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="with neutral outcome"
            ),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/2", "1/2"), d("1/2", "1/2")]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_stripped_down_poker_efg, nonterm_outcomes=False
            ),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=1
            ),
            expected=[games.kuhn_poker_lcp_first_mixed_strategy_prof()],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_6",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=1
            ),
            expected=[games.kuhn_poker_lcp_first_mixed_strategy_prof()],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_7",
    ),
    # Non-zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_one_shot_trust_efg,
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[[d(0, 1), d("1/2", "1/2")]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_8",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[
                [d(1, 0, 0), d(1, 0, 0)],
                [d("1/2", "1/2", 0), d("1/2", "1/2", 0)],
                [d(0, 1, 0), d(0, 1, 0)],
                [d(0, "1/2", "1/2"), d(0, "1/2", "1/2")],
                [d("1/3", "1/3", "1/3"), d("1/3", "1/3", "1/3")],
                [d("1/2", 0, "1/2"), d("1/2", 0, "1/2")],
                [d(0, 0, 1), d(0, 0, 1)],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_9",
    ),
    # 4x4 coordination game
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=4),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=1
            ),
            expected=[[d(1, 0, 0, 0), d(1, 0, 0, 0)]],
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_10",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq,
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=False, use_strategic=True, stop_after=None
            ),
            expected=[
                [
                    d("1/30", "1/6", "3/10", "3/10", "1/6", "1/30"),
                    d("1/6", "1/30", "3/10", "3/10", "1/30", "1/6"),
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_11",
    ),
    # Action graph game, solved exactly (Rational arithmetic throughout).
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "agg/2x2.agg"),
            solver=functools.partial(
                gbt.nash.lcp_solve, rational=True, use_strategic=True, stop_after=None
            ),
            expected=[
                [d(1, 0), d(1, 0)],
                [
                    d("10/11", "1/11"),
                    d("10/11", "1/11"),
                ],
                [d(0, 1), d(0, 1)],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_strategy,
        id="test_lcp_strategy_double_12",
    ),
]


LOGIT_STRATEGY_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=functools.partial(gbt.nash.logit_solve, use_strategic=True),
            expected=[[d("0.334", "0.667", 0, 0), d("0.667", "0.3324")]],
            # expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
            # [[[0.3342446335455467, 0.6657553666093431,
            # 1.2005988475699076e-296, 2.3913775890307135e-296],
            # [0.6675673092925399, 0.33243269085235666]]]
            prob_tol=TOL_HUGE,
            regret_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_logit_strategy,
        id="test_logic_strategy_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "bagg/bayesian_coffee_3_2_2_3.bagg"),
            solver=gbt.nash.logit_solve,
            expected=[
                [
                    [0.9124962637548039, 0.08750373624519617, 0.0, 0.0, 0.0, 0.0, 0.0],
                    [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                    [0.9124962637547669, 0.08750373624523317, 0.0, 0.0, 0.0, 0.0, 0.0],
                    [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                    [0.9124962637547208, 0.08750373624527921, 0.0, 0.0, 0.0, 0.0, 0.0],
                    [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                ]
            ],
            prob_tol=TOL_LARGE,
            regret_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_logit_strategy,
        id="test_logit_strategy_2",
    ),
]


IPA_STRATEGY_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=gbt.nash.ipa_solve,
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
            regret_tol=TOL,
        ),
        marks=pytest.mark.nash_ipa_strategy,
        id="test_ipa_1",
    ),
]


def _gnm_from_first_actions(game: gbt.Game):
    """`gnm_solve` on a Bayesian game from the perturbation that plays each type's first
    action, the default perturbation for a game with strategies."""
    perturbation = game.mixed_behavior_profile()
    for player in game.get_players():
        for infoset in game.get_infosets(player):
            actions = [action for action, _ in perturbation[player, infoset]]
            perturbation[player, infoset] = {a: float(a == actions[0]) for a in actions}
    return gbt.nash.gnm_solve(perturbation)


GNM_STRATEGY_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=gbt.nash.gnm_solve,
            expected=[[d("1/3", "2/3", 0, 0), d("2/3", "1/3")]],
            prob_tol=TOL_LARGE,
            regret_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_gnm_strategy,
        id="test_gnm_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "agg/2x2.agg"),
            solver=gbt.nash.gnm_solve,
            expected=[[d(1, 0), d(1, 0)]],
            prob_tol=TOL_LARGE,
            regret_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_gnm_strategy,
        id="test_gnm_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "bagg/2x2.bagg"),
            solver=_gnm_from_first_actions,
            expected=[[d(1, 0), d(1, 0)]],
            prob_tol=TOL_LARGE,
            regret_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_gnm_strategy,
        id="test_gnm_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "bagg/bayesian_coffee_3_2_2_3.bagg"),
            solver=_gnm_from_first_actions,
            expected=[
                [
                    d(1, 0, 0, 0, 0, 0, 0),
                    d(1, 0, 0, 0, 0, 0, 0),
                    d(1, 0, 0, 0, 0, 0, 0),
                    d(1, 0, 0, 0, 0, 0, 0),
                    d(0, 1, 0, 0, 0, 0, 0),
                    d(1, 0, 0, 0, 0, 0, 0),
                ]
            ],
            prob_tol=TOL_LARGE,
            regret_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_gnm_strategy,
        id="test_gnm_4",
    ),
]


CASES = []
CASES += ENUMPURE_CASES
CASES += ENUMMIXED_RATIONAL_CASES
CASES += ENUMMIXED_DOUBLE_CASES
CASES += ENUMPOLY_STRATEGY_CASES
CASES += LP_STRATEGY_RATIONAL_CASES
CASES += LP_STRATEGY_DOUBLE_CASES
CASES += LCP_STRATEGY_RATIONAL_CASES
CASES += LCP_STRATEGY_DOUBLE_CASES
CASES += LOGIT_STRATEGY_CASES
CASES += IPA_STRATEGY_CASES
CASES += GNM_STRATEGY_CASES


@pytest.mark.nash
@pytest.mark.parametrize("test_case", CASES, ids=lambda c: c.label)
def test_nash_strategy_solver(test_case: EquilibriumTestCase, subtests) -> None:
    """Test calls of Nash solvers.

    Subtests:
    - Max regret no more than `test_case.regret_tol`
    - Equilibria are output in the expected order.  Equilibria are deemed to match if the maximum
      difference in probabilities is no more than `test_case.prob_tol`
    """
    game = test_case.factory()
    result = test_case.solver(game)
    equilibria = _equilibria(result)
    with subtests.test("number of equilibria found"):
        assert len(equilibria) == len(test_case.expected)
    for i, (eq, exp) in enumerate(zip(equilibria, test_case.expected, strict=True)):
        with subtests.test(eq=i, check="max_regret"):
            assert eq.max_regret() <= test_case.regret_tol
        with subtests.test(eq=i, check="strategy_profile"):
            if isinstance(game, gbt.BayesianActionGraphGame):
                found = [
                    prob
                    for player in game.get_players()
                    for infoset in game.get_infosets(player)
                    for _, prob in eq[player, infoset]
                ]
                wanted = [prob for agent in exp for prob in agent]
                assert len(found) == len(wanted)
                assert all(
                    abs(f - w) <= test_case.prob_tol for f, w in zip(found, wanted, strict=True)
                )
                continue
            expected = game.mixed_strategy_profile(rational=True, data=exp)
            for player in game.get_players():
                for strategy in game.get_strategies(player):
                    eq_prob = eq[player][strategy]
                    exp_prob = expected[player][strategy]
                    assert abs(eq_prob - exp_prob) <= test_case.prob_tol


@pytest.mark.nash
@pytest.mark.parametrize("solver", [gbt.nash.ipa_solve, gbt.nash.gnm_solve])
def test_nash_strategy_solver_accepts_rational_perturbation(solver, subtests) -> None:
    """`ipa_solve` and `gnm_solve` accept a `MixedStrategyProfileRational` perturbation
    vector, converting it to floating-point precision internally, and give the same
    result as passing the equivalent floating-point perturbation directly.
    (gambitproject/gambit#721, #458)
    """
    game = games.create_stripped_down_poker_efg()

    def _one_hot_perturbation(rational: bool) -> gbt.MixedStrategyProfile:
        one = gbt.Rational(1) if rational else 1.0
        zero = gbt.Rational(0) if rational else 0.0
        perturbation = game.mixed_strategy_profile(rational=rational)
        for player in game.get_players():
            strategies = list(game.get_strategies(player))
            perturbation[player] = {
                s: (one if s == strategies[0] else zero) for s in strategies
            }
        return perturbation

    rational_result = solver(_one_hot_perturbation(rational=True))
    double_result = solver(_one_hot_perturbation(rational=False))
    rational_equilibria = _equilibria(rational_result)
    double_equilibria = _equilibria(double_result)
    with subtests.test("perturbation converted to double precision"):
        assert isinstance(rational_result.perturbation, gbt.MixedStrategyProfileDouble)
    with subtests.test("number of equilibria found"):
        assert len(rational_equilibria) == len(double_equilibria)
    for i, (rational_eq, double_eq) in enumerate(
        zip(rational_equilibria, double_equilibria, strict=True)
    ):
        with subtests.test(eq=i, check="strategy_profile"):
            for player in game.get_players():
                for strategy in game.get_strategies(player):
                    assert (
                        rational_eq[player][strategy]
                        == pytest.approx(double_eq[player][strategy])
                    )


##################################################################################################
# NASH SOLVERS WITH START PROFILES
##################################################################################################


LIAP_STRATEGY_CASES = [
    pytest.param(
        EquilibriumTestCaseWithStart(
            factory=games.create_stripped_down_poker_efg,
            solver=gbt.nash.liap_solve,
            start_data=dict(data=None, rational=False),
            expected=[[d(Q("1/3"), Q("2/3"), 0, 0), d(Q("2/3"), Q("1/3"))]],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_liap_strategy,
        id="test_liap_strategy_1",
    ),
    pytest.param(
        EquilibriumTestCaseWithStart(
            factory=games.create_stripped_down_poker_efg,
            solver=gbt.nash.liap_solve,
            start_data=dict(data=None, rational=True),
            expected=[[d(Q("1/3"), Q("2/3"), 0, 0), d(Q("2/3"), Q("1/3"))]],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_liap_strategy,
        id="test_liap_strategy_rational_start",
    ),
]


HP_STRATEGY_CASES = [
    pytest.param(
        EquilibriumTestCaseWithStart(
            factory=functools.partial(games.load_catalog, "journals/et/heringspeeters2001/fig1"),
            solver=gbt.nash.hp_solve,
            start_data=dict(data=[[0.5, 0.5], [2.0 / 3.0, 1.0 / 3.0]], rational=False),
            expected=[[d(0.0, 1.0), d(0.0, 1.0)]],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_hp_strategy,
        id="test_hp_herings_peeters_example",
    ),
    pytest.param(
        EquilibriumTestCaseWithStart(
            factory=functools.partial(games.load_catalog, "journals/et/heringspeeters2001/fig1"),
            solver=gbt.nash.hp_solve,
            start_data=dict(
                data=[[1.0 / 3.0, 2.0 / 3.0], [1.0 / 6.0, 5.0 / 6.0]], rational=False
            ),
            expected=[[d(0.0, 1.0), d(0.0, 1.0)]],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_hp_strategy,
        id="test_hp_hs_example_1",
    ),
]


SIMPDIV_CASES = [
    pytest.param(
        EquilibriumTestCaseWithStart(
            factory=games.create_stripped_down_poker_efg,
            solver=functools.partial(gbt.nash.simpdiv_solve),
            start_data=dict(data=None, rational=True),
            expected=[
                [
                    d(Q(174763, 524288), Q(349525, 524288), 0, 0),
                    d(Q(699051, 1048576), Q(349525, 1048576)),
                ]
            ],
            regret_tol=TOL_LARGE,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_simpdiv,
        id="test_simpdiv_1",
    ),
]

CASES = []
CASES += LIAP_STRATEGY_CASES
CASES += HP_STRATEGY_CASES
CASES += SIMPDIV_CASES


@pytest.mark.nash
@pytest.mark.parametrize("test_case", CASES, ids=lambda c: c.label)
def test_nash_strategy_solver_w_start(test_case: EquilibriumTestCaseWithStart, subtests) -> None:
    """Test calls of Nash solvers that start a starting profile.

    Subtests:
    - Max regret no more than `test_case.regret_tol`
    - Equilibria are output in the expected order.  Equilibria are deemed to match if the maximum
      difference in probabilities is no more than `test_case.prob_tol`
    """
    game = test_case.factory()
    start = game.mixed_strategy_profile(**test_case.start_data)
    result = test_case.solver(start)
    equilibria = _equilibria(result)
    with subtests.test("number of equilibria found"):
        assert len(equilibria) == len(test_case.expected)
    for i, (eq, exp) in enumerate(zip(equilibria, test_case.expected, strict=True)):
        with subtests.test(eq=i, check="max_regret"):
            assert eq.max_regret() <= test_case.regret_tol
        with subtests.test(eq=i, check="strategy_profile"):
            expected = game.mixed_strategy_profile(rational=True, data=exp)
            for player in game.get_players():
                for strategy in game.get_strategies(player):
                    eq_prob = eq[player][strategy]
                    exp_prob = expected[player][strategy]
                    assert abs(eq_prob - exp_prob) <= test_case.prob_tol


@pytest.mark.nash
@pytest.mark.nash_hp_strategy
def test_hp_degenerate_t0_prior_raises_error() -> None:
    """hp_solve() rejects a prior without a unique best response for some player at t=0,
    rather than picking one of the tied best responses arbitrarily.
    """
    game = games.load_catalog("journals/et/heringspeeters2001/fig1")
    prior = game.mixed_strategy_profile(
        data=[[2.0 / 3.0, 1.0 / 3.0], [1.0 / 3.0, 2.0 / 3.0]], rational=False
    )
    with pytest.raises(
        RuntimeError,
        match="Multiple best responses found for player 1. Only one best response is allowed.",
    ):
        gbt.nash.hp_solve(prior)


##################################################################################################
# NASH SOLVER IN MIXED BEHAVIORS
##################################################################################################


LP_BEHAVIOR_RATIONAL_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=gbt.nash.lp_solve,
            expected=[[[d(0, 1), d(1, 0)], [d(1, 0), d(1, 0)]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_01",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info_nonterm_outcomes.efg"
            ),
            solver=gbt.nash.lp_solve,
            expected=[[[d(0, 1), d(1, 0)], [d(1, 0), d(1, 0)]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=gbt.nash.lp_solve,
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="with neutral outcome"
            ),
            solver=gbt.nash.lp_solve,
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_2x2_zero_sum_efg, variant=None),
            solver=gbt.nash.lp_solve,
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_stripped_down_poker_efg, nonterm_outcomes=False
            ),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d(1, 0), d("1/3", "2/3")],
                    [d("2/3", "1/3")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_6",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d(1, 0), d("1/3", "2/3")],
                    [d("2/3", "1/3")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_7",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d(1, 0), d(1, 0), d(1, 0), d("2/3", "1/3"), d(1, 0), d(0, 1)],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_8",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d(1, 0), d(1, 0), d(1, 0), d("2/3", "1/3"), d(1, 0), d(0, 1)],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_9",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.load_catalog, "conf/stoc/kollermegiddovonstengel1994/fig1"
            ),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d(0, 1), d("2/3", "1/3"), d("1/3", "2/3")],
                    [d("5/6", "1/6"), d("5/9", "4/9")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_10",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/perfect_info_with_chance.efg"),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d(0, 1)],
                    [d(1, 0), d(1, 0)],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_11",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/two_player_chance.efg"),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("2/3", "1/3"), d("1/3", "2/3")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_12",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "chance/two_player_chance_nonterm_outcomes_missing_term_outcomes.efg",
            ),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("2/3", "1/3"), d("1/3", "2/3")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_13",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/large_payoffs.efg"),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d(1, 0), d(1, 0)],
                    [
                        d(0, 1),
                        d("9999999999999999999/10000000000000000000", "1/10000000000000000000"),
                    ],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_14",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/chance_in_middle.efg"),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_15",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "chance/chance_in_middle_nonterm_outcomes.efg"
            ),
            solver=gbt.nash.lp_solve,
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_16",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "equilibria/off_path_deviations_const_sum.efg",
            ),
            solver=gbt.nash.lp_solve,
            expected=[
                [[d(0, 1), d("1/5", "1/5", "1/5", "1/5", "1/5")], [d(0, 1)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_rational_17",
    ),
]


LP_BEHAVIOR_DOUBLE_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[[[d(0, 1), d(1, 0)], [d(1, 0), d(1, 0)]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_01",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info_nonterm_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[[[d(0, 1), d(1, 0)], [d(1, 0), d(1, 0)]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="with neutral outcome"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_2x2_zero_sum_efg, variant=None),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_stripped_down_poker_efg, nonterm_outcomes=False
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d(1, 0), d("1/3", "2/3")],
                    [d("2/3", "1/3")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_6",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d(1, 0), d("1/3", "2/3")],
                    [d("2/3", "1/3")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_7",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d("2/3", "1/3"), d(1, 0), d(1, 0), d("1/3", "2/3"), d(0, 1), d("1/2", "1/2")],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_8",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d("2/3", "1/3"), d(1, 0), d(1, 0), d("1/3", "2/3"), d(0, 1), d("1/2", "1/2")],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_9",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.load_catalog, "conf/stoc/kollermegiddovonstengel1994/fig1"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d(0, 1), d("2/3", "1/3"), d("1/3", "2/3")],
                    [d("5/6", "1/6"), d("5/9", "4/9")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_10",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/perfect_info_with_chance.efg"),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d(0, 1)],
                    [d(1, 0), d(1, 0)],
                ]
            ],
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_11",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/two_player_chance.efg"),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("2/3", "1/3"), d("1/3", "2/3")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_12",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "chance/two_player_chance_nonterm_outcomes_missing_term_outcomes.efg",
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("2/3", "1/3"), d("1/3", "2/3")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_13",
    ),
    # pytest.param(
    # EquilibriumTestCase(
    # factory=functools.partial(games.read_from_file, "equilibria/large_payoffs.efg"),
    # solver=functools.partial(gbt.nash.lp_solve, rational=False),
    # expected=[
    # [
    # [d(1, 0), d(1, 0)],
    # [
    # d(0, 1),
    # d("9999999999999999999/10000000000000000000", "1/10000000000000000000"),
    # ],
    # ]
    # ],
    # regret_tol=TOL,
    # prob_tol=TOL,
    # ),
    # marks=[
    # pytest.mark.nash_lp_behavior,
    # pytest.mark.xfail(reason="Problem with large payoffs when working in floats"),
    # ],
    # id="test_lp_behavior_double_14",
    # ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/chance_in_middle.efg"),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_15",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "chance/chance_in_middle_nonterm_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.lp_solve, rational=False),
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lp_behavior,
        id="test_lp_behavior_double_16",
    ),
]


LCP_BEHAVIOR_RATIONAL_CASES = [
    # Zero-sum games (also tested with lp solve)
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_2x2_zero_sum_efg, variant=None),
            solver=gbt.nash.lcp_solve,
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_01",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="with neutral outcome"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_02",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=gbt.nash.lcp_solve,
            expected=[[[d(1, 0), d("1/3", "2/3")], [d("2/3", "1/3")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d("2/3", "1/3"), d(1, 0), d(1, 0), d("1/3", "2/3"), d(0, 1), d("1/2", "1/2")],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d("2/3", "1/3"), d(1, 0), d(1, 0), d("1/3", "2/3"), d(0, 1), d("1/2", "1/2")],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_6",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/perfect_info_with_chance.efg"),
            solver=gbt.nash.lcp_solve,
            expected=[[[d(0, 1)], [d(0, 1), d(0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_7",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[[[d(0, 1), d(1, 0)], [d(0, 1), d("1/2", "1/2")]]],
            # 1/2-1/2 for l/r is determined by MixedBehaviorProfile.UndefinedToCentroid()
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_8",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info_nonterm_outcomes.efg"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[[[d(0, 1), d(1, 0)], [d(0, 1), d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_9",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/two_player_chance.efg"),
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("1/3", "2/3"), d("1/3", "2/3")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_10",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "chance/two_player_chance_nonterm_outcomes_missing_term_outcomes.efg",
            ),
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("1/3", "2/3"), d("1/3", "2/3")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_11",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/large_payoffs.efg"),
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d(1, 0), d(1, 0)],
                    [
                        d(0, 1),
                        d("9999999999999999999/10000000000000000000", "1/10000000000000000000"),
                    ],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_12",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/chance_in_middle.efg"),
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_13",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "chance/chance_in_middle_nonterm_outcomes.efg"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_14",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "equilibria/off_path_deviations_const_sum.efg",
            ),
            solver=gbt.nash.lcp_solve,
            expected=[
                [[d(0, 1), d("1/5", "1/5", "1/5", "1/5", "1/5")], [d(0, 1)]],
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_23",
    ),
    # Non-zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.load_catalog, "journals/cms/savanivonstengel2015/fig20"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[[[d(0, 0, 1, 0), d(1, 0)], [d(0, 1), d(0, 1), d(0, 1), d(0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_15",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq,
            solver=gbt.nash.lcp_solve,
            expected=[
                [
                    [d("1/30", "1/6", "3/10", "3/10", "1/6", "1/30")],
                    [d("1/6", "1/30", "3/10", "3/10", "1/30", "1/6")],
                ]
            ],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_16",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, 3),
            solver=gbt.nash.lcp_solve,
            expected=[[[d(0, 0, 1)], [d(0, 0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_17",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, 4),
            solver=gbt.nash.lcp_solve,
            expected=[[[d(0, 0, 0, 1)], [d(0, 0, 0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_18",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/entry_accommodation.efg"),
            solver=gbt.nash.lcp_solve,
            expected=[[[d("2/3", "1/3"), d(1, 0), d(1, 0)], [d("2/3", "1/3")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_19",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/entry_accommodation_nonterm_outcomes.efg"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[[[d("2/3", "1/3"), d(1, 0), d(1, 0)], [d("2/3", "1/3")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_20",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/non_const_sum.efg"),
            solver=gbt.nash.lcp_solve,
            expected=[[[d("1/3", "2/3")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_21",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/non_const_sum_missing_term_outcomes.efg"
            ),
            solver=gbt.nash.lcp_solve,
            expected=[[[d("1/3", "2/3")], [d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_rational_22",
    ),
]


LCP_BEHAVIOR_DOUBLE_CASES = [
    # Zero-sum games (also tested with lp solve)
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_2x2_zero_sum_efg, variant=None),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_01",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="with neutral outcome"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_02",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_2x2_zero_sum_efg, variant="missing term outcome"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d("1/2", "1/2")], [d("1/2", "1/2")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_stripped_down_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d(1, 0), d("1/3", "2/3")], [d("2/3", "1/3")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=False),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[
                [
                    [d("2/3", "1/3"), d(1, 0), d(1, 0), d("1/3", "2/3"), d(0, 1), d("1/2", "1/2")],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_kuhn_poker_efg, nonterm_outcomes=True),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[
                [
                    [d("2/3", "1/3"), d(1, 0), d(1, 0), d("1/3", "2/3"), d(0, 1), d("1/2", "1/2")],
                    [d(1, 0), d("2/3", "1/3"), d(0, 1), d(0, 1), d("2/3", "1/3"), d(1, 0)],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_6",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/perfect_info_with_chance.efg"),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d(0, 1)], [d(0, 1), d(0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_7",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d(0, 1), d(1, 0)], [d(0, 1), d("1/2", "1/2")]]],
            # 1/2-1/2 for l/r is determined by MixedBehaviorProfile.UndefinedToCentroid()
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_8",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info_nonterm_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d(0, 1), d(1, 0)], [d(0, 1), d("1/2", "1/2")]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_9",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/two_player_chance.efg"),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("1/3", "2/3"), d("1/3", "2/3")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_10",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "chance/two_player_chance_nonterm_outcomes_missing_term_outcomes.efg",
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[
                [
                    [d("1/3", 0, "2/3"), d("2/3", 0, "1/3")],
                    [d("2/3", "1/3"), d("1/3", "2/3"), d("1/3", "2/3")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_11",
    ),
    # pytest.param(
    # EquilibriumTestCase(
    # factory=functools.partial(games.read_from_file, "equilibria/large_payoffs.efg"),
    # solver=functools.partial(gbt.nash.lcp_solve, rational=False),
    # expected=[
    # [
    # [d(1, 0), d(1, 0)],
    # [
    # d(0, 1),
    # d("9999999999999999999/10000000000000000000", "1/10000000000000000000"),
    # ],
    # ]
    # ],
    # regret_tol=TOL,
    # prob_tol=TOL,
    # ),
    # marks=[
    # pytest.mark.nash_lcp_behavior,
    # pytest.mark.xfail(reason="Problem with large payoffs when working in floats"),
    # ],
    # id="test_lcp_behavior_double_12",
    # ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/chance_in_middle.efg"),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_13",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "chance/chance_in_middle_nonterm_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_14",
    ),
    # Non-zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.load_catalog, "journals/cms/savanivonstengel2015/fig20"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d(0, 0, 1, 0), d(1, 0)], [d(0, 1), d(0, 1), d(0, 1), d(0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_15",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq,
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[
                [
                    [d("1/30", "1/6", "3/10", "3/10", "1/6", "1/30")],
                    [d("1/6", "1/30", "3/10", "3/10", "1/30", "1/6")],
                ]
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_16",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, 3),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d(0, 0, 1)], [d(0, 0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_17",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, 4),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d(0, 0, 0, 1)], [d(0, 0, 0, 1)]]],
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_18",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/entry_accommodation.efg"),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d("2/3", "1/3"), d(1, 0), d(1, 0)], [d("2/3", "1/3")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_19",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/entry_accommodation_nonterm_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d("2/3", "1/3"), d(1, 0), d(1, 0)], [d("2/3", "1/3")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_20",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/non_const_sum.efg"),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d("1/3", "2/3")], [d("1/2", "1/2")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_21",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/non_const_sum_missing_term_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.lcp_solve, rational=False),
            expected=[[[d("1/3", "2/3")], [d("1/2", "1/2")]]],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_lcp_behavior,
        id="test_lcp_behavior_double_22",
    ),
]


ENUMPOLY_BEHAVIOR_CASES = [
    # 2-player zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d(1, 0), d("1/3", "2/3")], [d("2/3", "1/3")]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_1",
    ),
    # 2-player non-zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_one_shot_trust_efg,
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d(0, 1)], [d(0, 1)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_2",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_one_shot_trust_efg, unique_NE_variant=True),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d(1, 0)], [d(0, 1)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/non_const_sum.efg"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=1),
            expected=[
                [[d("1/3", "2/3")], [d("1/2", "1/2")]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/non_const_sum_missing_term_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=1),
            expected=[
                [[d("1/3", "2/3")], [d("1/2", "1/2")]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "chance/chance_in_middle.efg"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=1),
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ],
                # [[[1, 0], [1, 0], [1, 0], [0, 0], [0, 0]], [[0, 1], [1, 0]]],
                # [[[0, 1], [0, 0], [0, 0], [1, 0], [1, 0]], [[1, 0], [0, 1]]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_6",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "chance/chance_in_middle_nonterm_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=1),
            expected=[
                [
                    [d("3/11", "8/11"), d(1, 0), d(1, 0), d(1, 0), d(1, 0)],
                    [d(1, 0), d("6/11", "5/11")],
                ],
                # [[[1, 0], [1, 0], [1, 0], [0, 0], [0, 0]], [[0, 1], [1, 0]]],
                # [[[0, 1], [0, 0], [0, 0], [1, 0], [1, 0]], [[1, 0], [0, 1]]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_7",
    ),
    # 3x3 coordination game
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d("1/3", "1/3", "1/3")], [d("1/3", "1/3", "1/3")]],
                [[d("1/2", "1/2", 0)], [d("1/2", "1/2", 0)]],
                [[d("1/2", 0, "1/2")], [d("1/2", 0, "1/2")]],
                [[d(1, 0, 0)], [d(1, 0, 0)]],
                [[d(0, "1/2", "1/2")], [d(0, "1/2", "1/2")]],
                [[d(0, 1, 0)], [d(0, 1, 0)]],
                [[d(0, 0, 1)], [d(0, 0, 1)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_8",
    ),
    # 4x4 coordination game
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=4),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d("1/4", "1/4", "1/4", "1/4")], [d("1/4", "1/4", "1/4", "1/4")]],
                [[d("1/3", "1/3", "1/3", 0)], [d("1/3", "1/3", "1/3", 0)]],
                [[d("1/3", "1/3", 0, "1/3")], [d("1/3", "1/3", 0, "1/3")]],
                [[d("1/2", "1/2", 0, 0)], [d("1/2", "1/2", 0, 0)]],
                [[d("1/3", 0, "1/3", "1/3")], [d("1/3", 0, "1/3", "1/3")]],
                [[d("1/2", 0, "1/2", 0)], [d("1/2", 0, "1/2", 0)]],
                [[d("1/2", 0, 0, "1/2")], [d("1/2", 0, 0, "1/2")]],
                [[d(1, 0, 0, 0)], [d(1, 0, 0, 0)]],
                [[d(0, "1/3", "1/3", "1/3")], [d(0, "1/3", "1/3", "1/3")]],
                [[d(0, "1/2", "1/2", 0)], [d(0, "1/2", "1/2", 0)]],
                [[d(0, "1/2", 0, "1/2")], [d(0, "1/2", 0, "1/2")]],
                [[d(0, 1, 0, 0)], [d(0, 1, 0, 0)]],
                [[d(0, 0, "1/2", "1/2")], [d(0, 0, "1/2", "1/2")]],
                [[d(0, 0, 1, 0)], [d(0, 0, 1, 0)]],
                [[d(0, 0, 0, 1)], [d(0, 0, 0, 1)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_9",
    ),
    # Figure 10.5 efg from Game Theory Basics
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(gbt.catalog.load, "books/vonstengel2022/fig10.5"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d("1/2", "1/2")], [d("2/5", "3/5"), d(0, 1), d(1, 0)]],
                [[d("1/4", "3/4")], [d(0, 1), d(1, 0), d("1/3", "2/3")]],
                [[d(1, 0)], [d(1, 0), d(1, 0), d(1, 0)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_10",
    ),
    # 6x6 bimatrix game with 75 equilibria -- runs slow so only do first 2 equilibria
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_efg_corresponding_to_bimatrix_game,
                gbt.catalog.load("journals/dcg/vonstengel1999/6x6_game_with_75_eq"),
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=2),
            expected=[
                [
                    [d("132/245", "66/245", "6/49", "12/245", "4/245", "1/245")],
                    [d("4/245", "1/245", "6/49", "12/245", "132/245", "66/245")],
                ],
                [
                    [d("5775/9871", "2640/9871", "1050/9871", "336/9871", "70/9871", 0)],
                    [d("70/9871", 0, "1050/9871", "336/9871", "5775/9871", "2640/9871")],
                ],
            ],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_11",
    ),
    ########################################################################
    # 3-player games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/three_player.efg"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d(1, 0), d(1, 0)], [d(1, 0), d(1, 0)], [d(1, 0), d(1, 0)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_12",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/three_player_nonterm_outcomes.efg"
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d(1, 0), d(1, 0)], [d(1, 0), d(1, 0)], [d(1, 0), d(1, 0)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_13",
    ),
    # 3-player perfect info game to test behavior two off equilibrium path
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/off_path_deviations_three_player.efg"
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                # candidate,10,10,1000,10000
                [[d(1, 0)], [d(1, 0), d(1, 0, 0, 0)], [d(1, 0, 0, 0, 0)]],
                # candidate,01,00,0000,00000
                [[d(0, 1)], [d(1, 0), d(1, 0, 0, 0)], [d(1, 0, 0, 0, 0)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_14",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/off_path_deviations_three_player.efg"
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d(1, 0)], [d(1, 0), d(1, 0, 0, 0)], [d(1, 0, 0, 0, 0)]],
                [
                    [d(0, 1)],
                    [d(1, 0), d(1, 0, 0, 0)],
                    [d(1, 0, 0, 0, 0)],
                ],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_15",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "equilibria/off_path_deviations_three_player_strict_dominance.efg",
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [
                    [d(0, 1)],
                    [d(1, 0), d(1, 0, 0, 0)],
                    [d(1, 0, 0, 0, 0)],
                ],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_16",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file,
                "equilibria/off_path_deviations_const_sum.efg",
            ),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d(0, 1), d(1, 0, 0, 0, 0)], [d(1, 0)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_17",
    ),
    # 3-player game equivalent to a simultaneous-move 2x2x2 game (nine equilibria total,
    # including two totally-mixed ones); this previously required an unordered check due
    # to run-to-run variation in the order equilibria were found (see #589)
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "profiles/three_player_reference.efg"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=None),
            expected=[
                [[d("1/2", "1/2")], [d("2/5", "3/5")], [d("1/4", "3/4")]],
                [[d("2/5", "3/5")], [d("1/2", "1/2")], [d("1/3", "2/3")]],
                [[d("1/2", "1/2")], [d("1/2", "1/2")], [d(1, 0)]],
                [[d("1/3", "2/3")], [d(1, 0)], [d("1/4", "3/4")]],
                [[d(1, 0)], [d(1, 0)], [d(1, 0)]],
                [[d(1, 0)], [d(0, 1)], [d(0, 1)]],
                [[d(0, 1)], [d("1/4", "3/4")], [d("1/3", "2/3")]],
                [[d(0, 1)], [d(1, 0)], [d(0, 1)]],
                [[d(0, 1)], [d(0, 1)], [d(1, 0)]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_18",
    ),
]


LOGIT_BEHAVIOR_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=gbt.nash.logit_solve,
            expected=[
                [[d(1, 0), d("1/3", "2/3")], [d("2/3", "1/3")]],
            ],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_logit_behavior,
        id="test_logit_behavior_01",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "chance/chance_only.efg"
            ),
            solver=gbt.nash.logit_solve,
            expected=[
                [[]]  # Zero-dimension edge case (two players)
            ],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_logit_behavior,
        id="test_logit_behavior_degenerate",
    ),
]


CASES = []
CASES += LP_BEHAVIOR_RATIONAL_CASES
CASES += LP_BEHAVIOR_DOUBLE_CASES
CASES += LCP_BEHAVIOR_RATIONAL_CASES
CASES += LCP_BEHAVIOR_DOUBLE_CASES
CASES += ENUMPOLY_BEHAVIOR_CASES
CASES += LOGIT_BEHAVIOR_CASES


@pytest.mark.nash
@pytest.mark.parametrize("test_case", CASES, ids=lambda c: c.label)
def test_nash_behavior_solver(test_case: EquilibriumTestCase, subtests) -> None:
    """Test calls of Nash solvers in EFGs in mixed behaviors

    Subtests:
    - Max regret no more than `test_case.regret_tol`
    - Agent max regret no more than max regret (+ `test_case.regret_tol`)
    - Equilibria are output in the expected order.  Equilibria are deemed to match if the maximum
      difference in probabilities is no more than `test_case.prob_tol`
    """
    game = test_case.factory()
    result = test_case.solver(game)
    equilibria = _equilibria(result)
    with subtests.test("number of equilibria found"):
        assert len(equilibria) == len(test_case.expected)
    for i, (eq, exp) in enumerate(zip(equilibria, test_case.expected, strict=True)):
        with subtests.test(eq=i, check="max_regret"):
            assert eq.max_regret() <= test_case.regret_tol
        with subtests.test(eq=i, check="max_regret"):
            assert eq.agent_max_regret() <= eq.max_regret() + test_case.regret_tol
        with subtests.test(eq=i, check="strategy_profile"):
            expected = game.mixed_behavior_profile(rational=True, data=exp)
            for player in game.get_players():
                for history in game.get_infosets(player):
                    for action in game.get_actions(gbt.H.path(*history.actions)):
                        assert abs(
                            _action_prob(eq, history, action)
                            - _action_prob(expected, history, action)
                        ) <= test_case.prob_tol


##################################################################################################
# BEHAVIOR SOLVER -- UNORDERED
##################################################################################################

ENUMPOLY_BEHAVIOR_UNORDERED_CASES = [
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "profiles/three_player_reference.efg"),
            solver=functools.partial(gbt.nash.enumpoly_solve, stop_after=9),
            expected=[
                [[["2/5", "3/5"]], [["1/2", "1/2"]], [["1/3", "2/3"]]],
                [[["1/2", "1/2"]], [["2/5", "3/5"]], [["1/4", "3/4"]]],
                [[["1/2", "1/2"]], [["1/2", "1/2"]], [[1, 0]]],
                [[["1/3", "2/3"]], [[1, 0]], [["1/4", "3/4"]]],
                [[[1, 0]], [[1, 0]], [[1, 0]]],
                [[[1, 0]], [[0, 1]], [[0, 1]]],
                [[[0, 1]], [["1/4", "3/4"]], [["1/3", "2/3"]]],
                [[[0, 1]], [[1, 0]], [[0, 1]]],
                [[[0, 1]], [[0, 1]], [[1, 0]]],
            ],
            regret_tol=TOL,
            prob_tol=TOL,
        ),
        marks=pytest.mark.nash_enumpoly_behavior,
        id="test_enumpoly_behavior_unordered_1",
    ),
]


@pytest.mark.nash
@pytest.mark.parametrize("test_case", ENUMPOLY_BEHAVIOR_UNORDERED_CASES, ids=lambda c: c.label)
def test_nash_behavior_solver_unordered(test_case: EquilibriumTestCase, subtests) -> None:
    """Test calls of Nash solvers in EFGs in mixed behaviors -- UNORDERED

    Subtests:
    - Agent max regret no more than `test_case.regret_tol`
    - Agent max regret no more than max regret (+ `test_case.regret_tol`)
    - Equilibria that are output are distinct and all appear in the expected set
      Equilibria are deemed to match if the maximum difference in probabilities is no more
      than `test_case.prob_tol`
    """

    def are_the_same(game, found, candidate):
        for p in game.get_players():
            for history in game.get_infosets(p):
                for a in game.get_actions(gbt.H.path(*history.actions)):
                    if not abs(
                        _action_prob(found, history, a) - _action_prob(candidate, history, a)
                    ) <= TOL:
                        return False
        return True

    game = test_case.factory()
    result = test_case.solver(game)
    equilibria = _equilibria(result)
    with subtests.test("number of equilibria found"):
        assert len(equilibria) == len(test_case.expected)
    for i, eq in enumerate(equilibria):
        with subtests.test(eq=i, check="agent_max_regret"):
            assert eq.max_regret() <= test_case.regret_tol
        with subtests.test(eq=i, check="max_regret"):
            assert eq.agent_max_regret() <= eq.max_regret() + test_case.regret_tol
        with subtests.test(eq=i, check="strategy_profile"):
            found = False
            for exp in test_case.expected[:]:
                expected = game.mixed_behavior_profile(rational=True, data=exp)
                if are_the_same(game, eq, expected):
                    test_case.expected.remove(exp)
                    found = True
                    break
            assert found


##################################################################################################
# AGENTS NASH SOLVERS (IN MIXED BEHAVIORS)
##################################################################################################


ENUMPURE_AGENT_CASES = [
    # #############################################################
    # Examples where Nash pure behaviors and agent-form pure equillibrium behaviors coincide
    # #############################################################
    # Zero-sum games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.read_from_file, "equilibria/win_lose_perfect_info.efg"
            ),
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[
                [[d(1, 0), d(1, 0)], [d(0, 1), d(1, 0)]],
                [[d(0, 1), d(1, 0)], [d(1, 0), d(1, 0)]],
                [[d(0, 1), d(1, 0)], [d(1, 0), d(0, 1)]],
                [[d(0, 1), d(1, 0)], [d(0, 1), d(1, 0)]],
                [[d(0, 1), d(1, 0)], [d(0, 1), d(0, 1)]],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_1",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_stripped_down_poker_efg,
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_2",
    ),
    # Non-zero-sum 2-player games
    pytest.param(
        EquilibriumTestCase(
            factory=games.create_one_shot_trust_efg,
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[
                [[d(0, 1)], [d(0, 1)]],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_3",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_one_shot_trust_efg, unique_NE_variant=True),
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[
                [[d(1, 0)], [d(0, 1)]],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_4",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.create_EFG_for_nxn_bimatrix_coordination_game, n=3),
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[
                [[d(1, 0, 0)], [d(1, 0, 0)]],
                [[d(0, 1, 0)], [d(0, 1, 0)]],
                [[d(0, 0, 1)], [d(0, 0, 1)]],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_5",
    ),
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(
                games.create_EFG_for_6x6_bimatrix_with_long_LH_paths_and_unique_eq
            ),
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_6",
    ),
    # 3-player games
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "profiles/three_player_reference.efg"),
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[
                [[d(1, 0)], [d(1, 0)], [d(1, 0)]],
                [[d(1, 0)], [d(0, 1)], [d(0, 1)]],
                [[d(0, 1)], [d(1, 0)], [d(0, 1)]],
                [[d(0, 1)], [d(0, 1)], [d(1, 0)]],
            ],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_7",
    ),
    #############################################################
    # Examples where the are agent-form pure equillibrium behaviors that are not Nash eq
    pytest.param(
        EquilibriumTestCase(
            factory=functools.partial(gbt.catalog.load, "books/myerson1991/fig4_2"),
            solver=functools.partial(gbt.nash.enumpure_agent_solve),
            expected=[[[d(1, 0), d(0, 1)], [d(0, 1)]], [[d(0, 1), d(0, 1)], [d(1, 0)]]],
        ),
        marks=pytest.mark.nash_enumpure_strategy,
        id="test_enumpure_agent_8",
    ),
]


AGENT_CASES = []
AGENT_CASES += ENUMPURE_AGENT_CASES


@pytest.mark.nash
@pytest.mark.parametrize("test_case", AGENT_CASES, ids=lambda c: c.label)
def test_nash_agent_solver(test_case: EquilibriumTestCase, subtests) -> None:
    """Test calls of Nash solvers in EFGs using "agent" versions.

    Subtests:
    - Agent max regret no more than `test_case.regret_tol`
    - Agent max regret no more than max regret (+ `test_case.regret_tol`)
    - Equilibria are output in the expected order.  Equilibria are deemed to match if the maximum
      difference in probabilities is no more than `test_case.prob_tol`
    """
    game = test_case.factory()
    result = test_case.solver(game)
    equilibria = _equilibria(result)
    with subtests.test("number of equilibria found"):
        assert len(equilibria) == len(test_case.expected)
    for i, (eq, exp) in enumerate(zip(equilibria, test_case.expected, strict=True)):
        with subtests.test(eq=i, check="agent_max_regret"):
            assert eq.agent_max_regret() <= test_case.regret_tol
        with subtests.test(eq=i, check="max_regret"):
            assert eq.agent_max_regret() <= eq.max_regret() + test_case.regret_tol
        with subtests.test(eq=i, check="strategy_profile"):
            expected = game.mixed_behavior_profile(rational=True, data=exp)
            for player in game.get_players():
                for history in game.get_infosets(player):
                    for action in game.get_actions(gbt.H.path(*history.actions)):
                        assert abs(
                            _action_prob(eq, history, action)
                            - _action_prob(expected, history, action)
                        ) <= test_case.prob_tol


##################################################################################################
# AGENTS NASH SOLVERS WITH START PROFILE
##################################################################################################


LIAP_AGENT_CASES = [
    pytest.param(
        EquilibriumTestCaseWithStart(
            factory=games.create_stripped_down_poker_efg,
            solver=gbt.nash.liap_agent_solve,
            start_data=dict(data=None, rational=False),
            expected=[[[d(1, 0), d("1/3", "2/3")], [d("2/3", "1/3")]]],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_liap_agent,
        id="test_liap_agent_1",
    ),
    pytest.param(
        EquilibriumTestCaseWithStart(
            factory=games.create_stripped_down_poker_efg,
            solver=gbt.nash.liap_agent_solve,
            start_data=dict(data=None, rational=True),
            expected=[[[d(1, 0), d("1/3", "2/3")], [d("2/3", "1/3")]]],
            regret_tol=TOL_LARGE,
            prob_tol=TOL_LARGE,
        ),
        marks=pytest.mark.nash_liap_agent,
        id="test_liap_agent_rational_start",
    ),
]

AGENT_WITH_START_CASES = []
AGENT_WITH_START_CASES += LIAP_AGENT_CASES


@pytest.mark.nash
@pytest.mark.parametrize("test_case", AGENT_WITH_START_CASES, ids=lambda c: c.label)
def test_nash_agent_w_start_solver(test_case: EquilibriumTestCase, subtests) -> None:
    """Test calls of Nash solvers with starting profile in EFGs using "agent" versions.

    Subtests:
    - Agent max regret no more than `test_case.regret_tol`
    - Agent max regret no more than max regret (+ `test_case.regret_tol`)
    - Equilibria are output in the expected order.  Equilibria are deemed to match if the maximum
      difference in probabilities is no more than `test_case.prob_tol`
    """
    game = test_case.factory()
    start = game.mixed_behavior_profile(**test_case.start_data)
    result = test_case.solver(start)
    equilibria = _equilibria(result)
    with subtests.test("number of equilibria found"):
        assert len(equilibria) == len(test_case.expected)
    for i, (eq, exp) in enumerate(zip(equilibria, test_case.expected, strict=True)):
        with subtests.test(eq=i, check="agent_max_regret"):
            assert eq.agent_max_regret() <= test_case.regret_tol
        with subtests.test(eq=i, check="max_regret"):
            assert eq.agent_max_regret() <= eq.max_regret() + test_case.regret_tol
        with subtests.test(eq=i, check="strategy_profile"):
            expected = game.mixed_behavior_profile(rational=True, data=exp)
            for player in game.get_players():
                for history in game.get_infosets(player):
                    for action in game.get_actions(gbt.H.path(*history.actions)):
                        assert abs(
                            _action_prob(eq, history, action)
                            - _action_prob(expected, history, action)
                        ) <= test_case.prob_tol


@pytest.mark.nash
@pytest.mark.nash_liap_agent
def test_liap_agent_start_with_unreached_infoset() -> None:
    """A start at which an information set has reach zero is a valid input, not an error."""
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    start = game.mixed_behavior_profile(data=[[[1, 0], [0.5, 0.5]], [[0.5, 0.5]]])
    result = gbt.nash.liap_agent_solve(start)
    equilibria = _equilibria(result)
    assert len(equilibria) == 1
    assert equilibria[0].agent_max_regret() <= TOL_LARGE


@pytest.mark.nash
@pytest.mark.nash_liap_agent
def test_liap_agent_equilibrium_with_unreached_infoset() -> None:
    """From near (Exit, Bad), an agent Nash equilibrium which leaves the second information
    set unreached, minimization ends there instead of running away to (Continue, Good)."""
    game = games.read_from_file("equilibria/exit_or_continue.efg")
    start = game.mixed_behavior_profile(data=[[[0.999, 0.001], [0.001, 0.999]]])
    result = gbt.nash.liap_agent_solve(start)
    equilibria = _equilibria(result)
    assert len(equilibria) == 1
    assert equilibria[0][gbt.H.path()]["Exit"] > 0.999
    assert equilibria[0][gbt.H.path("Continue")]["Good"] < 0.5


##################################################################################################
# QRE solvers
##################################################################################################


LOGIT_BRANCH_CASES = [
    pytest.param(
        QREquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/const_sum_2x2.nfg"),
            solver=functools.partial(
                gbt.qre.logit_solve_branch, maxregret=0.2, first_step=0.2, max_accel=1
            ),
            expected=[{"idx": 0, "lam": 0, "profile": [d(0.5, 0.5), d(0.5, 0.5)]}],
            prob_tol=TOL_LARGE,
            lam_tol=TOL_LARGE,
        ),
        marks=pytest.mark.qre_logit,
        id="test_logit_branch_1",
    ),
]


LOGIT_LAMBDA_CASES = [
    pytest.param(
        QREquilibriumTestCase(
            factory=functools.partial(games.read_from_file, "equilibria/const_sum_2x2.nfg"),
            solver=functools.partial(
                gbt.qre.logit_solve_lambda, lam=[1, 2, 3], first_step=0.2, max_accel=1
            ),
            expected=[
                {"idx": 0, "lam": 1, "profile": [d(0.643, 0.357), d(0.5883, 0.41168)]},
                {"idx": 1, "lam": 2, "profile": [d(0.7727, 0.2273), d(0.6117, 0.3883)]},
                {"idx": 2, "lam": 3, "profile": [d(0.8595, 0.1405), d(0.6038, 0.39618)]},
            ],
            prob_tol=TOL_LARGE,
            lam_tol=TOL_LARGE,
        ),
        marks=pytest.mark.qre_logit,
        id="test_logit_lambda_1",
    ),
]


CASES = []
CASES += LOGIT_BRANCH_CASES
CASES += LOGIT_LAMBDA_CASES


@pytest.mark.nash
@pytest.mark.parametrize("test_case", CASES, ids=lambda c: c.label)
def test_qre_solver(test_case: QREquilibriumTestCase, subtests) -> None:
    """Test calls of QRE solvers.

    Subtests:
    - Expected value of lambda for given idx,
        difference in lambda not more than `test_case.lam_tol`
    - Expected profile for given idx and lambda,
        difference in probabilities is no more than `test_case.prob_tol`
    """
    game = test_case.factory()
    result = test_case.solver(game)

    for i, exp in enumerate(test_case.expected):
        found = result[exp["idx"]]
        with subtests.test(eq=i, check="lambda"):
            assert abs(exp["lam"] - found.lam) <= test_case.lam_tol
        with subtests.test(eq=i, check="strategy_profile"):
            exp_profile = game.mixed_strategy_profile(rational=True, data=exp["profile"])
            for player in game.get_players():
                for s in game.get_strategies(player):
                    found_prob = found.profile[player][s]
                    exp_prob = exp_profile[player][s]
                    assert abs(found_prob - exp_prob) <= test_case.prob_tol


##################################################################################################
# The remaining tests check for raising errors
##################################################################################################


def test_enumpoly_solve_error_with_invalid_stop_after():
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=0)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=-1)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=False)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=True)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=1.0)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=0.5)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=1.2)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.enumpoly_solve(game, stop_after=float("inf"))


def test_lcp_solve_error_with_invalid_stop_after():
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=0)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=-1)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=False)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=True)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=1.0)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=0.5)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=1.2)
    with pytest.raises(ValueError, match="must be a positive integer"):
        gbt.nash.lcp_solve(game, stop_after=float("inf"))


def test_logit_solve_branch_error_with_invalid_maxregret():
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    with pytest.raises(ValueError, match="must be positive"):
        gbt.qre.logit_solve_branch(game=game, maxregret=0)
    with pytest.raises(ValueError, match="must be positive"):
        gbt.qre.logit_solve_branch(game=game, maxregret=-0.3)


def test_logit_solve_branch_error_with_invalid_first_step():
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    with pytest.raises(ValueError, match="must be positive"):
        gbt.qre.logit_solve_branch(game=game, first_step=0)
    with pytest.raises(ValueError, match="must be positive"):
        gbt.qre.logit_solve_branch(game=game, first_step=-0.3)


def test_logit_solve_branch_error_with_invalid_max_accel():
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    with pytest.raises(ValueError, match="at least 1.0"):
        gbt.qre.logit_solve_branch(game=game, max_accel=0)
    with pytest.raises(ValueError, match="at least 1.0"):
        gbt.qre.logit_solve_branch(game=game, max_accel=0.1)


def test_logit_solve_lambda_error_with_invalid_first_step():
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    with pytest.raises(ValueError, match="must be positive"):
        gbt.qre.logit_solve_lambda(game=game, lam=[1, 2, 3], first_step=0)
    with pytest.raises(ValueError, match="must be positive"):
        gbt.qre.logit_solve_lambda(game=game, lam=[1, 2, 3], first_step=-1)


def test_logit_solve_lambda_error_with_invalid_max_accel():
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    with pytest.raises(ValueError, match="at least 1.0"):
        gbt.qre.logit_solve_lambda(game=game, lam=[1, 2, 3], max_accel=0)
    with pytest.raises(ValueError, match="at least 1.0"):
        gbt.qre.logit_solve_lambda(game=game, lam=[1, 2, 3], max_accel=0.1)


def test_logit_solve_branch_and_lambda_on_extensive_game():
    """`logit_solve_branch`/`logit_solve_lambda`, on a tree game with `use_strategic`
    left at its default `False`, dispatch to the behavior-form (`LogitQREMixedBehaviorProfile`)
    code path rather than the strategy-form one exercised by the other tests in this module."""
    game = games.create_stripped_down_poker_efg()
    branch = gbt.qre.logit_solve_branch(game, maxregret=0.01, first_step=0.1, max_accel=1.1)
    assert len(branch) > 0
    assert all(isinstance(p, gbt.LogitQREMixedBehaviorProfile) for p in branch)

    events = []
    lam_results = gbt.qre.logit_solve_lambda(
        game, lam=[0.5, 1.0], first_step=0.1, max_accel=1.1,
        event_callback=lambda ev: events.append(ev),
    )
    assert [p.lam for p in lam_results] == pytest.approx([0.5, 1.0])
    assert all(isinstance(p, gbt.LogitQREMixedBehaviorProfile) for p in lam_results)
    assert len(events) > 0


def test_logit_solve_lambda_reports_bifurcation_and_perturbation_events():
    """The 2x2 symmetric coordination game's logit QRE correspondence has a
    well-known bifurcation; tracing far enough past it should report it via
    `event_callback` as a `LogitBifurcationEvent`, bracketed by matching
    `LogitPerturbationEvent(active=True)`/`(active=False)` events around it,
    interleaved with the ordinary `LogitPathEvent`s traced along the way."""
    game = games.create_2x2_symmetric_coordination_nfg()
    events = []
    gbt.qre.logit_solve_lambda(game, lam=20.0, event_callback=events.append)

    bifurcations = [e for e in events if isinstance(e, gbt.LogitBifurcationEvent)]
    perturbations = [e for e in events if isinstance(e, gbt.LogitPerturbationEvent)]
    assert any(isinstance(e, gbt.LogitPathEvent) for e in events)
    assert len(bifurcations) == 1
    assert [p.active for p in perturbations] == [True, False]
    assert bifurcations[0].before.lam < bifurcations[0].after.lam
    assert perturbations[0].qre.lam == pytest.approx(bifurcations[0].before.lam)
    # Detected in the order it happened, not just collected unordered.
    assert events.index(bifurcations[0]) < events.index(perturbations[1])


def test_lp_solve_reports_use_strategic_for_native_strategic_game():
    """A game that is natively strategic (not a `gbt.ExtensiveGame`) is always solved on
    the strategic representation, regardless of the `use_strategic` argument -- the
    reported `use_strategic` on the result must reflect that, not just echo the
    argument as passed."""
    game = games.read_from_file("equilibria/const_sum_2x2.nfg")
    assert not isinstance(game, gbt.ExtensiveGame)
    res = gbt.nash.lp_solve(game, use_strategic=False)
    assert res.use_strategic is True


def test_enumpoly_solve_phcpack_reports_use_strategic_true(monkeypatch):
    """`enumpoly_solve(..., phcpack_path=...)` always solves on the strategic
    representation (enforced by the check just above the PHCpack call) -- the
    reported `use_strategic` must say so, not hardcode a stale `False`."""
    import pathlib

    game = gbt.StrategicGame([2, 2])
    game.make_outcome({"1": "1", "2": "1"}, {"1": 1, "2": -1}, "a")
    game.make_outcome({"1": "1", "2": "2"}, {"1": -1, "2": 1}, "b")
    game.make_outcome({"1": "2", "2": "1"}, {"1": -1, "2": 1}, "c")
    game.make_outcome({"1": "2", "2": "2"}, {"1": 1, "2": -1}, "d")
    phc_output = (
        "THE SOLUTIONS :\n\n"
        "solution 1 :\n"
        " a0 :  5.0E-01 0.0E+00\n"
        " a1 :  5.0E-01 0.0E+00\n"
        " b0 :  5.0E-01 0.0E+00\n"
        " b1 :  5.0E-01 0.0E+00\n"
        "TIMING INFORMATION\n"
    )

    def _fake_run(cmd, **kwargs):
        pathlib.Path(cmd[3]).write_text(phc_output)
        return type("Result", (), {"returncode": 0})()

    monkeypatch.setattr("pygambit.nashphc.subprocess.run", _fake_run)
    res = gbt.nash.enumpoly_solve(game, phcpack_path="./phc")
    assert res.use_strategic is True


@pytest.mark.parametrize(
    "solver",
    [
        pytest.param(
            functools.partial(gbt.nash.lcp_solve, rational=True),
            marks=pytest.mark.nash_lcp_strategy,
            id="lcp",
        ),
        pytest.param(
            functools.partial(gbt.nash.enummixed_solve, rational=True),
            marks=pytest.mark.nash_enummixed_strategy,
            id="enummixed",
        ),
    ],
)
def test_two_player_solver_payoff_range_exceeding_int_max(solver):
    """The equilibria of a two-player game do not depend on the scale of its payoffs, including
    a payoff range larger than the range of a 32-bit integer."""
    p1 = [[2, 0], [0, 1]]
    p2 = [[0, 1], [1, 0]]
    scale = 3_000_000_000
    small = gbt.StrategicGame.from_arrays(p1, p2)
    large = gbt.StrategicGame.from_arrays(
        [[scale * x for x in row] for row in p1],
        [[scale * x for x in row] for row in p2],
    )
    expected = [list(eq) for eq in _equilibria(solver(small))]
    assert expected == [
        [
            {"1": Q(1, 2), "2": Q(1, 2)},
            {"1": Q(1, 3), "2": Q(2, 3)},
        ]
    ]
    assert [list(eq) for eq in _equilibria(solver(large))] == expected


@pytest.mark.parametrize("rational", [True, False])
def test_enummixed_solve_components_structure(rational):
    """`enummixed_solve(..., components=True)` on a game with a single, isolated
    equilibrium should report exactly one component containing exactly one
    polytope whose vertex is that equilibrium."""
    game = gbt.StrategicGame.from_arrays([[1, -1], [-1, 1]], [[-1, 1], [1, -1]])

    res = gbt.nash.enummixed_solve(game, rational=rational, components=True)

    assert len(res.equilibria) == 1
    assert len(res.components) == 1
    component = res.components[0]
    assert isinstance(component, gbt.nash.NashComponent)
    assert len(component.polytopes) == 1
    polytope = component.polytopes[0]
    assert isinstance(polytope, gbt.nash.NashPolytope)
    assert polytope.vertices == res.equilibria
    assert component.vertices == res.equilibria
    for player in game.get_players():
        assert polytope[player] == [res.equilibria[0][player]]


def test_enummixed_solve_components_groups_polytopes_sharing_a_vertex():
    """A component can be the union of more than one maximal-clique polytope,
    glued together at a shared vertex; grouping by connectedness should collapse
    those polytopes into a single `NashComponent` rather than reporting them as
    unrelated cliques.  This game (found by random search) has three pure-strategy
    equilibria that lie in one connected component made of two polytopes sharing
    the equilibrium (player 1 plays strategy 3, player 2 plays strategy 1)."""
    payoffs1 = [[1, 0, -2], [0, 2, -2], [1, 2, 0]]
    payoffs2 = [[-1, -1, -2], [0, -2, -1], [0, -1, 0]]
    game = gbt.StrategicGame.from_arrays(payoffs1, payoffs2)

    res = gbt.nash.enummixed_solve(game, rational=True, components=True)

    assert len(res.equilibria) == 3
    assert len(res.components) == 1
    component = res.components[0]
    assert len(component.polytopes) == 2

    shared = [v for v in component.polytopes[0].vertices if v in component.polytopes[1].vertices]
    assert len(shared) == 1

    # The union of vertices across the two polytopes, deduplicated at the shared
    # vertex, reproduces the full set of extreme equilibria.
    assert len(component.vertices) == len(res.equilibria)
    assert all(eq in component.vertices for eq in res.equilibria)


def _profile_key(profile, digits=9):
    return tuple(
        tuple((str(strategy), round(float(prob), digits)) for strategy, prob in player)
        for player in profile
    )


def _check_components(result):
    """Assert the properties of `enummixed_solve(..., components=True)` that do not depend on
    the order in which components, polytopes or vertices are reported."""
    equilibria = {_profile_key(eq) for eq in result.equilibria}
    assert len(equilibria) == len(result.equilibria)
    # The extreme equilibria as a bipartite graph between the players' strategies
    strategies1 = {eq[:1] for eq in equilibria}
    strategies2 = {eq[1:] for eq in equilibria}

    def strategies(polytope):
        players = result.game.get_players()
        assert list(polytope.factors) == players
        s1, s2 = ([_profile_key([s]) for s in polytope[player]] for player in players)
        assert len(set(s1)) == len(s1)
        assert len(set(s2)) == len(s2)
        # A polytope's vertices are the product of its players' polytopes' vertices
        keys = [_profile_key(v) for v in polytope.vertices]
        assert keys == [a + b for a in s1 for b in s2]
        assert set(keys) <= equilibria
        # Maximality: no other extreme equilibrium strategy can be added to either factor
        for x in strategies1 - set(s1):
            assert not all(x + y in equilibria for y in s2)
        for y in strategies2 - set(s2):
            assert not all(x + y in equilibria for x in s1)
        return set(s1), set(s2)

    owners: dict = {}
    for index, component in enumerate(result.components):
        sets = [strategies(polytope) for polytope in component.polytopes]
        assert len({(frozenset(s1), frozenset(s2)) for s1, s2 in sets}) == len(sets)
        for key in {_profile_key(v) for p in component.polytopes for v in p.vertices}:
            owners.setdefault(key, set()).add(index)
        # Connectedness: polytopes are linked through shared strategies
        reached, frontier = {0}, [0]
        while frontier:
            i = frontier.pop()
            for j, (b1, b2) in enumerate(sets):
                if j not in reached and (sets[i][0] & b1 or sets[i][1] & b2):
                    reached.add(j)
                    frontier.append(j)
        assert reached == set(range(len(sets)))
    # Every extreme equilibrium lies in exactly one component
    assert set(owners) == equilibria
    assert all(len(indices) == 1 for indices in owners.values())

    # Different components share no strategy of either player
    per_component = []
    for component in result.components:
        s1, s2 = set(), set()
        for polytope in component.polytopes:
            p1, p2 = strategies(polytope)
            s1 |= p1
            s2 |= p2
        per_component.append((s1, s2))
    for i, (a1, a2) in enumerate(per_component):
        for b1, b2 in per_component[i + 1 :]:
            assert not (a1 & b1) and not (a2 & b2)


_COMPONENT_GAMES = {
    "matching_pennies": ([[1, -1], [-1, 1]], [[-1, 1], [1, -1]], [1]),
    "shared_vertex": (
        [[1, 0, -2], [0, 2, -2], [1, 2, 0]],
        [[-1, -1, -2], [0, -2, -1], [0, -1, 0]],
        [2],
    ),
    # Two components, one of which has two polytopes
    "two_components": (
        [[2, -1, 0], [-1, -1, 1], [0, -2, 1]],
        [[2, -2, -1], [0, -2, 0], [2, 1, 2]],
        [1, 2],
    ),
    # A polytope of three vertices (one player has three strategies)
    "three_vertex_polytope": (
        [[1, 2, -2], [-1, 2, 1], [0, 1, -2]],
        [[1, -2, 0], [2, 2, 2], [1, -1, -1]],
        [1, 1],
    ),
    "constant_4x4": ([[1] * 4] * 4, [[1] * 4] * 4, [1]),
    # Player 2 is indifferent among all strategies against (0, 1/2, 1/2), a vertex with
    # more tight constraints than dimensions, and so reached from more than one basis
    "degenerate_vertex": (
        [[0, 0, 1], [1, 0, -1], [1, -1, 0]],
        [[1, 0, 0], [0, -1, 1], [0, 1, -1]],
        [1],
    ),
    # A path of three polytopes, the middle one covered by the other two
    "covered_path": ([[1, 1, 0], [0, 1, 1]], [[1, 1, 0], [0, 1, 1]], [3]),
    # Two polytopes meeting at a vertex, each containing non-maximal polytopes
    "cross": (
        [[1, 1, 1], [1, 0, 0], [1, 0, 0]],
        [[1, 1, 1], [1, 0, 0], [1, 0, 0]],
        [2],
    ),
    # One polytope whose five player 1 vertices are all mixed
    "mixed_polytope_5x6": (
        [
            [1, 0, 1, 0, 0, 0],
            [1, 0, 0, 1, 0, 0],
            [1, 0, 0, 0, 1, 0],
            [1, 0, 0, 0, 0, 1],
            [1, 1, 0, 0, 0, 0],
        ],
        [
            [2, 9, 0, 0, 0, 0],
            [2, 0, 9, 0, 0, 0],
            [2, 0, 0, 9, 0, 0],
            [2, 0, 0, 0, 9, 0],
            [2, 0, 0, 0, 0, 9],
        ],
        [1],
    ),
}


@pytest.mark.parametrize("rational", [True, False])
def test_enummixed_solve_components_polytope_factors(rational):
    """In a game in which every profile is an equilibrium, the set of equilibria is a single
    polytope, and each player's factor has that player's pure strategies as its vertices."""
    game = gbt.StrategicGame.from_arrays([[1] * 3] * 3, [[1] * 3] * 3)
    res = gbt.nash.enummixed_solve(game, rational=rational, components=True)
    (component,) = res.components
    (polytope,) = component.polytopes
    for player in game.get_players():
        strategies = game.get_strategies(player)
        assert sorted(
            [label for label, prob in vertex if prob == 1] for vertex in polytope[player]
        ) == [[label] for label in strategies]
    assert len(polytope.vertices) == 9
    with pytest.raises(KeyError):
        polytope["nobody"]


@pytest.mark.parametrize("rational", [True, False])
@pytest.mark.parametrize("name", list(_COMPONENT_GAMES))
def test_enummixed_solve_components_invariants(name, rational):
    p1, p2, polytopes_per_component = _COMPONENT_GAMES[name]
    game = gbt.StrategicGame.from_arrays(p1, p2)
    result = gbt.nash.enummixed_solve(game, rational=rational, components=True)
    _check_components(result)
    assert sorted(len(c.polytopes) for c in result.components) == sorted(polytopes_per_component)


@pytest.mark.parametrize("rational", [True, False])
@pytest.mark.parametrize("name", list(_COMPONENT_GAMES))
def test_enummixed_solve_components_in_small_thread_stack(name, rational):
    """Computing the components must not need a large thread stack."""
    p1, p2, _ = _COMPONENT_GAMES[name]
    game = gbt.StrategicGame.from_arrays(p1, p2)
    outcome = {}

    def solve():
        try:
            outcome["result"] = gbt.nash.enummixed_solve(game, rational=rational, components=True)
        except BaseException as error:  # noqa: BLE001
            outcome["error"] = error

    previous = threading.stack_size(512 * 1024)
    try:
        thread = threading.Thread(target=solve)
        thread.start()
    finally:
        threading.stack_size(previous)
    thread.join()
    assert "error" not in outcome
    _check_components(outcome["result"])


@pytest.mark.parametrize("rational", [True, False])
def test_enummixed_solve_reports_degenerate_vertex_once(rational):
    p1, p2, _ = _COMPONENT_GAMES["degenerate_vertex"]
    game = gbt.StrategicGame.from_arrays(p1, p2)
    result = gbt.nash.enummixed_solve(game, rational=rational, components=True)
    assert len(result.equilibria) == 2
    (component,) = result.components
    (polytope,) = component.polytopes
    assert len(polytope["1"]) == 1
    assert len(polytope["2"]) == 2


def test_enummixed_solve_components_constant_game_is_one_polytope():
    game = gbt.StrategicGame.from_arrays([[1] * 4] * 4, [[1] * 4] * 4)
    result = gbt.nash.enummixed_solve(game, rational=True, components=True)
    assert len(result.components) == 1
    assert len(result.components[0].polytopes) == 1
    assert len(result.components[0].polytopes[0].vertices) == 16
    assert len(result.equilibria) == 16


def test_enummixed_solve_components_three_strategy_polytope():
    p1, p2, _ = _COMPONENT_GAMES["three_vertex_polytope"]
    game = gbt.StrategicGame.from_arrays(p1, p2)
    result = gbt.nash.enummixed_solve(game, rational=True, components=True)
    sizes = sorted(len(p.vertices) for c in result.components for p in c.polytopes)
    assert sizes == [1, 3]


# Exact components of some games in `_COMPONENT_GAMES`.  Each polytope is a pair (S1, S2) of
# sets of extreme strategies, as vectors of probabilities; its vertices are the pairs in S1 x S2.
_EXACT_COMPONENTS = {
    # Each vertex of the middle polytope is also a vertex of another polytope in the same component
    "covered_path": [
        [
            ({(1, 0)}, {(1, 0, 0), (0, 1, 0)}),
            ({(1, 0), (0, 1)}, {(0, 1, 0)}),
            ({(0, 1)}, {(0, 1, 0), (0, 0, 1)}),
        ],
    ],
    # Smallest case in which the enumeration could wrongly report a non-maximal polytope, e.g.
    # {(1, 0, 0)} x {(1, 0, 0), (0, 0, 1)}
    "cross": [
        [
            ({(1, 0, 0)}, {(1, 0, 0), (0, 1, 0), (0, 0, 1)}),
            ({(1, 0, 0), (0, 1, 0), (0, 0, 1)}, {(1, 0, 0)}),
        ],
    ],
    # Two components; a mixed extreme strategy
    "two_components": [
        [
            ({(1, 0, 0)}, {(1, 0, 0)}),
        ],
        [
            ({(0, 1, 0), (0, 0, 1)}, {(0, 0, 1)}),
            ({(0, 0, 1)}, {(0, 0, 1), (Q(1, 3), 0, Q(2, 3))}),
        ],
    ],
    # All of player 1's extreme strategies are mixed
    "mixed_polytope_5x6": [
        [
            (
                {
                    (Q(1, 9), Q(2, 9), Q(2, 9), Q(2, 9), Q(2, 9)),
                    (Q(2, 9), Q(1, 9), Q(2, 9), Q(2, 9), Q(2, 9)),
                    (Q(2, 9), Q(2, 9), Q(1, 9), Q(2, 9), Q(2, 9)),
                    (Q(2, 9), Q(2, 9), Q(2, 9), Q(1, 9), Q(2, 9)),
                    (Q(2, 9), Q(2, 9), Q(2, 9), Q(2, 9), Q(1, 9)),
                },
                {(1, 0, 0, 0, 0, 0)},
            ),
        ],
    ],
}


def _strategy_key(probs, rational):
    """A hashable key for a mixed strategy given by its probabilities: exact if `rational`,
    otherwise rounded so that floating-point results compare equal to the exact values."""
    return tuple(Q(p) if rational else round(float(p), 9) for p in probs)


def _product_components(result, rational):
    """The components of `result`, each as a set of polytopes (S1, S2) of strategy keys.
    Fails unless the vertices of each polytope are exactly the pairs in S1 x S2, each once."""
    components = set()
    for component in result.components:
        polytopes = set()
        for polytope in component.polytopes:
            vertices = [
                tuple(_strategy_key([prob for _, prob in player], rational) for player in vertex)
                for vertex in polytope.vertices
            ]
            s1 = frozenset(v1 for v1, _ in vertices)
            s2 = frozenset(v2 for _, v2 in vertices)
            assert len(vertices) == len(set(vertices)) == len(s1) * len(s2)
            polytopes.add((s1, s2))
        components.add(frozenset(polytopes))
    return components


@pytest.mark.parametrize("rational", [True, False])
@pytest.mark.parametrize("name", list(_EXACT_COMPONENTS))
def test_enummixed_solve_components_exact_products(name, rational):
    """The components reported for each game in `_EXACT_COMPONENTS` are exactly as listed,
    and each polytope has as its vertices exactly the product of its two strategy sets."""
    p1, p2, _ = _COMPONENT_GAMES[name]
    game = gbt.StrategicGame.from_arrays(p1, p2)
    result = gbt.nash.enummixed_solve(game, rational=rational, components=True)
    expected = {
        frozenset(
            (
                frozenset(_strategy_key(s, rational) for s in s1),
                frozenset(_strategy_key(s, rational) for s in s2),
            )
            for s1, s2 in component
        )
        for component in _EXACT_COMPONENTS[name]
    }
    assert _product_components(result, rational) == expected
