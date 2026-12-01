
#
# This file is part of Gambit
# Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
#
# FILE: src/python/gambit/nash.py
# A set of utilities for computing Nash equilibria
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA 02111-1307, USA.
#
"""
A set of utilities for computing Nash equilibria

The result classes returned by the functions in this module (``EnumPureResult``,
``HPResult``, and so on) are defined in the compiled `pygambit.gambit` extension,
alongside the C++ solvers that populate them, and re-exported here for convenient,
documented access as ``pygambit.nash.XResult``.  This module itself only validates
and normalizes arguments before delegating to the extension.
"""

from __future__ import annotations

import pathlib
from collections.abc import Callable, Iterator
from numbers import Integral

import pygambit.gambit as libgbt
from pygambit.gambit import (
    BAGGMixedBehaviorEquilibriumSet as BAGGMixedBehaviorEquilibriumSet,
)
from pygambit.gambit import EnumMixedResult as EnumMixedResult
from pygambit.gambit import EnumPolyResult as EnumPolyResult
from pygambit.gambit import EnumPureResult as EnumPureResult
from pygambit.gambit import GNMResult as GNMResult
from pygambit.gambit import HPResult as HPResult
from pygambit.gambit import IPAResult as IPAResult
from pygambit.gambit import LcpBehaviorResult as LcpBehaviorResult
from pygambit.gambit import LcpStrategyResult as LcpStrategyResult
from pygambit.gambit import LiapResult as LiapResult
from pygambit.gambit import LogitResult as LogitResult
from pygambit.gambit import LpResult as LpResult
from pygambit.gambit import MixedBehaviorEquilibriumSet as MixedBehaviorEquilibriumSet
from pygambit.gambit import MixedStrategyEquilibriumSet as MixedStrategyEquilibriumSet
from pygambit.gambit import NashComponent as NashComponent
from pygambit.gambit import NashPolytope as NashPolytope
from pygambit.gambit import NashResultBase as NashResultBase
from pygambit.gambit import SimpdivResult as SimpdivResult

from . import nashlrs, nashphc, util


def _validate_stop_after(funcname: str, stop_after: int | None) -> None:
    """Shared validation for a `stop_after` keyword argument, accepted by `lcp_solve`/
    `enumpoly_solve`: `None` is always valid; otherwise must be a positive `int`
    (not `bool`).
    """
    if stop_after is not None and (
        isinstance(stop_after, bool)
        or not isinstance(stop_after, Integral)
        or stop_after <= 0
    ):
        raise ValueError(
            f"{funcname}(): stop_after argument must be a positive integer; got {stop_after}"
        )


def _normalize_perturbation(
        perturbation: libgbt.Game | libgbt.MixedStrategyProfile | libgbt.BAGGMixedBehaviorProfile,
        solver: str,
) -> tuple[libgbt.Game, libgbt.MixedStrategyProfileDouble | libgbt.BAGGMixedBehaviorProfileDouble]:
    """Shared normalization of a `perturbation` parameter, accepted by `ipa_solve`/
    `gnm_solve`: a `Game` becomes a profile with probability 1 on each player's first
    strategy and 0 elsewhere; a `MixedStrategyProfile` or `BAGGMixedBehaviorProfile` is
    converted to floating-point via `as_float()`.  On a Bayesian game only the profile is
    accepted.  Returns (game, perturbation).
    """
    game: libgbt.Game
    profile: libgbt.MixedStrategyProfileDouble | libgbt.BAGGMixedBehaviorProfileDouble
    if isinstance(perturbation, libgbt.BayesianActionGraphGame):
        _reject_game_as_profile(perturbation, "perturbation", solver)
    if isinstance(perturbation, libgbt._StrategicFormBase):
        game = perturbation
        strategic_profile = game.mixed_strategy_profile(rational=False)
        for player in game.get_players():
            strategies = game.get_strategies(player)
            strategic_profile[player] = {
                s: (1.0 if s == strategies[0] else 0.0) for s in strategies
            }
        profile = strategic_profile
    elif isinstance(perturbation, libgbt.MixedStrategyProfile | libgbt.BAGGMixedBehaviorProfile):
        game = perturbation.game
        profile = perturbation.as_float()
    else:
        raise TypeError(
            f"{solver}(): perturbation must be Game, MixedStrategyProfile or "
            f"BAGGMixedBehaviorProfile, not {perturbation.__class__.__name__}"
        )
    return game, profile


def _reject_game_as_profile(value: object, name: str, solver: str) -> None:
    """Raise `TypeError` if `value` is a game where a profile is required."""
    if isinstance(value, libgbt.BayesianActionGraphGame):
        raise TypeError(
            f"{solver}(): {name} must be a BAGGMixedBehaviorProfile "
            f"on a Bayesian game, not a game"
        )
    if isinstance(value, libgbt.Game):
        raise TypeError(f"{solver}(): {name} must be a mixed strategy profile, not a game")


def enumpure_solve(
        game: libgbt.Game,
        nash_callback: Callable[
            [libgbt.MixedStrategyProfileRational | libgbt.BAGGMixedBehaviorProfileRational],
            None,
        ] | None = None,
) -> EnumPureResult:
    """Compute all :ref:`pure-strategy Nash equilibria <enumpure>` of game.

    .. versionchanged:: 16.5.0

       `use_strategic` parameter removed.  The old behavior in the case
        of `use_strategic=False` is now available as `enumpure_agent_solve`.

    .. versionchanged:: 17.0.0

       Added `nash_callback` parameter.  On a Bayesian action-graph game, solves the
       agent form and returns `BAGGMixedBehaviorProfile` equilibria.

    Parameters
    ----------
    game : Game
        The game to compute equilibria in.

    nash_callback : Callable[[MixedStrategyProfileRational | \
BAGGMixedBehaviorProfileRational], None], optional
        If specified, called with each equilibrium as it is found, before
        the method continues searching for any further equilibria.

    Returns
    -------
    res : EnumPureResult
        The result represented as an ``EnumPureResult`` object.

    See Also
    --------
    enumpure_agent_solve
    """
    return libgbt._enumpure_strategy_solve(game, nash_callback)


def enumpure_agent_solve(
        game: libgbt.Game,
        nash_callback: Callable[[libgbt.MixedBehaviorProfileRational], None] | None = None,
) -> EnumPureResult:
    """Compute all :ref:`pure-strategy agent Nash equilibria <gambit-enumpure>` of game.

    .. versionadded:: 16.5.0

       Formerly implemented as `enumpure_solve` with `use_strategic=False`.

    .. versionchanged:: 17.0.0

       Added `nash_callback` parameter.

    Parameters
    ----------
    game : Game
        The game to compute agent-Nash equilibria in.

    nash_callback : Callable[[MixedBehaviorProfileRational], None], optional
        If specified, called with each equilibrium as it is found, before
        the method continues searching for any further equilibria.

    Returns
    -------
    res : EnumPureResult
        The result represented as an ``EnumPureResult`` object.

    Raises
    ------
    UnsupportedForBayesianGameError
        If game is a Bayesian action-graph game.

        .. versionadded:: 17.0.0

    See Also
    --------
    enumpure_solve
    """
    util.reject_bayesian(game, "enumpure_agent_solve")
    return libgbt._enumpure_agent_solve(game, nash_callback)


def enummixed_solve(
        game: libgbt.Game,
        rational: bool = True,
        lrsnash_path: pathlib.Path | str | None = None,
        nash_callback: Callable[
            [libgbt.MixedStrategyProfile | libgbt.BAGGMixedBehaviorProfile], None
        ] | None = None,
        components: bool = False,
) -> EnumMixedResult:
    """Compute all :ref:`mixed-strategy Nash equilibria <enummixed>`
    of a two-player game using the strategic representation.

    Parameters
    ----------
    game : Game
        The game to compute equilibria in.

    rational : bool, default True
        Compute using rational numbers.  If `False`, using floating-point
        arithmetic.  Using rationals is more precise, but slower.

    lrsnash_path : pathlib.Path | str | None = None,
        If specified, use lrsnash to solve the systems of equations.
        This argument specifies the path to the lrsnash executable.

        .. versionadded:: 16.3.0

    nash_callback : Callable[[MixedStrategyProfile | BAGGMixedBehaviorProfile], None], optional
        If specified, called with each equilibrium as it is found, before
        the method continues searching for any further equilibria.  Not
        available when `lrsnash_path` is specified.

        .. versionadded:: 17.0.0

    components : bool, default False
        If specified and True, also compute the connected components of the set of
        extreme equilibria, returned as `res.components`.  Not available when
        `lrsnash_path` is specified.

        .. versionadded:: 17.0.0

    Returns
    -------
    res : EnumMixedResult
        The result represented as an ``EnumMixedResult`` object.

    Raises
    ------
    RuntimeError
        If game has more than two players.

    UnsupportedForBayesianGameError
        If game is a Bayesian action-graph game.

        .. versionadded:: 17.0.0

    ValueError
        If both `lrsnash_path` and `nash_callback` are specified, or both
        `lrsnash_path` and `components` are specified.

    Notes
    -----
    `lrsnash` is part of `lrslib`, available at http://cgm.cs.mcgill.ca/~avis/C/lrs.html
    """
    util.reject_bayesian(game, "enummixed_solve")
    if lrsnash_path is not None:
        if nash_callback is not None:
            raise ValueError(
                "enummixed_solve(): nash_callback cannot be used with lrsnash_path"
            )
        if components:
            raise ValueError(
                "enummixed_solve(): components cannot be used with lrsnash_path"
            )
        equilibria: MixedStrategyEquilibriumSet = list(
            nashlrs.lrsnash_solve(game, lrsnash_path=lrsnash_path)
        )
        return EnumMixedResult(
            game=game,
            rational=True,
            use_strategic=True,
            lrsnash_path=lrsnash_path,
            equilibria=equilibria,
            success=True,
        )
    if components:
        if rational:
            return libgbt._enummixed_strategy_solve_components_rational(game, nash_callback)
        return libgbt._enummixed_strategy_solve_components_double(game, nash_callback)
    if rational:
        return libgbt._enummixed_strategy_solve_rational(game, nash_callback)
    return libgbt._enummixed_strategy_solve_double(game, nash_callback)


def lcp_solve(
        game: libgbt.Game,
        rational: bool = True,
        use_strategic: bool = False,
        stop_after: int | None = None,
        max_depth: int | None = None,
        nash_callback: Callable[
            [
                libgbt.MixedStrategyProfile
                | libgbt.MixedBehaviorProfile
                | libgbt.BAGGMixedBehaviorProfile
            ],
            None,
        ] | None = None,
) -> LcpStrategyResult | LcpBehaviorResult:
    """Compute Nash equilibria of a two-player game using :ref:`linear
    complementarity programming <lcp>`.

    Parameters
    ----------
    game : Game
        The game to compute equilibria in.

    rational : bool, default True
        Compute using rational numbers.  If `False`, using floating-point
        arithmetic.  Using rationals is more precise, but slower.

    use_strategic : bool, default False
        Whether to use the strategic form.  If `True`, always uses the strategic
        representation even if the game's native representation is extensive.

    stop_after : int, optional
        Maximum number of equilibria to compute when using the strategic representation.
        If not specified, computes all accessible equilibria.

    max_depth : int, optional
        Maximum depth of recursion when using the strategic representation.
        If specified, will limit the recursive search, but may result in some accessible
        equilibria not being found.

    nash_callback : Callable[[MixedStrategyProfile | MixedBehaviorProfile | \
BAGGMixedBehaviorProfile], None], optional
        If specified, called with each equilibrium as it is found, before
        the method continues searching for any further equilibria.

        .. versionadded:: 17.0.0

    Returns
    -------
    res : LcpStrategyResult or LcpBehaviorResult
        The result represented as an ``LcpStrategyResult`` object when solving on the
        strategic representation, or an ``LcpBehaviorResult`` object when solving on
        the extensive representation.

    Raises
    ------
    RuntimeError
        If game has more than two players.

    UnsupportedForBayesianGameError
        If game is a Bayesian action-graph game.

        .. versionadded:: 17.0.0

    ValueError
        If stop_after or max_depth are supplied for use on the tree representation.
    """
    util.reject_bayesian(game, "lcp_solve")
    if isinstance(game, libgbt.ExtensiveGame) and not use_strategic:
        if stop_after is not None:
            raise ValueError(
                "lcp_solve(): stop_after can only be used on the strategic representation"
            )
        if max_depth is not None:
            raise ValueError(
                "lcp_solve(): max_depth can only be used on the strategic representation"
            )
    _validate_stop_after("lcp_solve", stop_after)
    use_strategic = not isinstance(game, libgbt.ExtensiveGame) or use_strategic
    if use_strategic:
        if rational:
            return libgbt._lcp_strategy_solve_rational(
                game, stop_after, max_depth or 0, nash_callback
            )
        return libgbt._lcp_strategy_solve_double(game, stop_after, max_depth or 0, nash_callback)
    if rational:
        return libgbt._lcp_behavior_solve_rational(game, nash_callback)
    return libgbt._lcp_behavior_solve_double(game, nash_callback)


def lp_solve(
        game: libgbt.Game,
        rational: bool = True,
        use_strategic: bool = False,
        nash_callback: Callable[
            [
                libgbt.MixedStrategyProfile
                | libgbt.MixedBehaviorProfile
                | libgbt.BAGGMixedBehaviorProfile
            ],
            None,
        ] | None = None,
) -> LpResult:
    """Compute Nash equilibria of a two-player constant-sum game using :ref:`linear
    programming <lp>`.

    Parameters
    ----------
    game : Game
        The game to compute equilibria in.

    rational : bool, default True
        Compute using rational numbers.  If `False`, using floating-point
        arithmetic.  Using rationals is more precise, but slower.

    use_strategic : bool, default False
        Whether to use the strategic form.  If `True`, always uses the strategic
        representation even if the game's native representation is extensive.

    nash_callback : Callable[[MixedStrategyProfile | MixedBehaviorProfile | \
BAGGMixedBehaviorProfile], None], optional
        If specified, called with each equilibrium as it is found, before
        the method continues searching for any further equilibria.

        .. versionadded:: 17.0.0

    Returns
    -------
    res : LpResult
        The result represented as an ``LpResult`` object.

    Raises
    ------
    RuntimeError
        If game has more than two players or is not constant sum.

    UnsupportedForBayesianGameError
        If game is a Bayesian action-graph game.

        .. versionadded:: 17.0.0
    """
    util.reject_bayesian(game, "lp_solve")
    use_strategic = not isinstance(game, libgbt.ExtensiveGame) or use_strategic
    if use_strategic:
        if rational:
            return libgbt._lp_strategy_solve_rational(game, nash_callback)
        return libgbt._lp_strategy_solve_double(game, nash_callback)
    if rational:
        return libgbt._lp_behavior_solve_rational(game, nash_callback)
    return libgbt._lp_behavior_solve_double(game, nash_callback)


def liap_solve(
        start: libgbt.MixedStrategyProfile | libgbt.BAGGMixedBehaviorProfile,
        maxregret: float = 1.0e-4,
        maxiter: int = 1000,
        nash_callback: Callable[
            [libgbt.MixedStrategyProfileDouble | libgbt.BAGGMixedBehaviorProfileDouble],
            None,
        ] | None = None,
        event_callback: Callable[
            [libgbt.LiapStartEvent | libgbt.LiapEndEvent], None
        ] | None = None,
) -> LiapResult:
    """Compute an approximate Nash equilibrium of a game using
    :ref:`Lyapunov function minimization <liap>`.

    .. versionchanged:: 16.2.0

       Method now takes a starting point (as a mixed strategy or mixed behavior profile)
       instead of a game.  Implemented `maxregret` to specify acceptance criterion
       for approximation.

    .. versionchanged:: 16.5.0

       Computing agent Nash equilibria in the extensive game moved to
       `liap_agent_solve` for clarity.

    .. versionchanged:: 17.0.0

       `start` may now also be a `MixedStrategyProfileRational`; it is converted to
       floating-point via `~MixedStrategyProfile.as_float` before minimization.
       On a Bayesian action-graph game, `start` is a `BAGGMixedBehaviorProfile` and the
       equilibrium is returned as one.

    Parameters
    ----------
    start : MixedStrategyProfile or BAGGMixedBehaviorProfile
        The starting profile for function minimization.  Up to one equilibrium will be found
        from any starting profile, and the equilibrium found may (and generally will)
        depend on the initial profile chosen.  If a `MixedStrategyProfileRational` is
        given, it is converted to floating-point precision first.  On a Bayesian
        action-graph game, only a `BAGGMixedBehaviorProfile` is accepted; a game is rejected.

    maxregret : float, default 1e-4
        The acceptance criterion for approximate Nash equilibrium; the maximum
        regret of any player must be no more than `maxregret` times the
        difference of the maximum and minimum payoffs of any play of the game, as the
        game is represented (see :ref:`pygambit-nash-maxregret`)

        .. versionadded:: 16.2.0

    maxiter : int, default 1000
        Maximum number of iterations in function minimization.

        .. versionadded:: 16.2.0

    nash_callback : Callable[[MixedStrategyProfileDouble | \
BAGGMixedBehaviorProfileDouble], None], optional
        If specified, called with the equilibrium found, if any.

        .. versionadded:: 17.0.0

    event_callback : Callable[[LiapStartEvent | LiapEndEvent], None], optional
        If specified, called at the start of minimization (``LiapStartEvent``)
        and, once, with the point and regret reached at its end
        (``LiapEndEvent``).

        .. versionadded:: 17.0.0

    Returns
    -------
    res : LiapResult
        The result represented as a ``LiapResult`` object.
    """
    if maxregret <= 0.0:
        raise ValueError("liap_solve(): maxregret argument must be positive")
    _reject_game_as_profile(start, "start", "liap_solve")
    return libgbt._liap_strategy_solve(
        start.as_float(), maxregret=maxregret, maxiter=maxiter,
        nash_callback=nash_callback, event_callback=event_callback
    )


def liap_agent_solve(
        start: libgbt.MixedBehaviorProfile,
        maxregret: float = 1.0e-4,
        maxiter: int = 1000,
        nash_callback: Callable[[libgbt.MixedBehaviorProfileDouble], None] | None = None,
        event_callback: Callable[
            [libgbt.LiapStartEvent | libgbt.LiapEndEvent], None
        ] | None = None,
) -> LiapResult:
    """Compute an approximate agent Nash equilibrium of a game using
    :ref:`Lyapunov function minimization <gambit-liap>`.

    .. versionadded:: 16.5.0

       Moved from `liap_solve` passing a `MixedBehaviorProfileDouble` for additional
       clarity in the solution concept computed.

    .. versionchanged:: 17.0.0

       `start` may now also be a `MixedBehaviorProfileRational`; it is converted to
       floating-point via `~MixedBehaviorProfile.as_float` before minimization.

    .. versionchanged:: 17.0.0

       The function minimized is the Lyapunov function of the agent normal form, so information
       sets that are unreached at the start or at the minimizer are handled correctly, and agent
       Nash equilibria which leave an information set unreached can be found.  Acceptance is
       by the agent normal form's maximum regret (see `maxregret`).

    Parameters
    ----------
    start : MixedBehaviorProfile
        The starting profile for function minimization.  Up to one equilibrium will be found
        from any starting profile, and the equilibrium found may (and generally will)
        depend on the initial profile chosen.  If a `MixedBehaviorProfileRational` is
        given, it is converted to floating-point precision first.

    maxregret : float, default 1e-4
        The acceptance criterion for approximate agent Nash equilibrium; the maximum,
        over information sets, of the information set's probability of being reached times its
        regret must be no more than `maxregret` times the
        difference of the maximum and minimum payoffs of any play of the game, as the
        game is represented (see :ref:`pygambit-nash-maxregret`).

    maxiter : int, default 1000
        Maximum number of iterations in function minimization.

    nash_callback : Callable[[MixedBehaviorProfileDouble], None], optional
        If specified, called with the equilibrium found, if any.

        .. versionadded:: 17.0.0

    event_callback : Callable[[LiapStartEvent | LiapEndEvent], None], optional
        If specified, called at the start of minimization (``LiapStartEvent``)
        and, once, with the point and regret reached at its end
        (``LiapEndEvent``).

        .. versionadded:: 17.0.0

    Returns
    -------
    res : LiapResult
        The result represented as a ``LiapResult`` object.

    Raises
    ------
    UnsupportedForBayesianGameError
        If game is a Bayesian action-graph game.

        .. versionadded:: 17.0.0
    """
    util.reject_bayesian(start.game, "liap_agent_solve")
    if maxregret <= 0.0:
        raise ValueError("liap_agent_solve(): maxregret argument must be positive")
    return libgbt._liap_behavior_solve(
        start.as_float(), maxregret=maxregret, maxiter=maxiter,
        nash_callback=nash_callback, event_callback=event_callback
    )


def simpdiv_solve(
        start: libgbt.MixedStrategyProfileRational | libgbt.BAGGMixedBehaviorProfileRational,
        maxregret: libgbt.Rational | None = None,
        refine: int = 2,
        leash: int | None = None,
        nash_callback: Callable[
            [libgbt.MixedStrategyProfileRational | libgbt.BAGGMixedBehaviorProfileRational],
            None,
        ] | None = None,
        event_callback: Callable[
            [libgbt.SimpdivStartEvent | libgbt.SimpdivRefinementEvent], None
        ] | None = None,
) -> SimpdivResult:
    """Compute a Nash equilibrium of a game using :ref:`simplicial
    subdivision <simpdiv>`.

    .. versionchanged:: 16.2.0

       Method now takes a starting point, as a mixed strategy profile, instead of a game.

    .. versionchanged:: 17.0.0

       On a Bayesian action-graph game, `start` is a `BAGGMixedBehaviorProfileRational`
       and the equilibrium is returned as one.

    Parameters
    ----------
    start: MixedStrategyProfileRational or BAGGMixedBehaviorProfileRational
        The starting profile for the algorithm.  Up to one equilibrium will be found
        from any starting profile, and the equilibrium found may (and generally will)
        depend on the initial profile chosen.

    maxregret : Rational, default 1e-7
        The acceptance criterion for approximate Nash equilibrium; the maximum
        regret of any player must be no more than `maxregret` times the
        difference of the maximum and minimum payoffs of any play of the game, as the
        game is represented (see :ref:`pygambit-nash-maxregret`)

        .. versionadded:: 16.2.0

    refine : int, default 2
        This controls the rate at which the triangulation of the space of mixed strategy
        profiles is made more fine at each iteration.

    leash : int, optional
        Simplicial subdivision is guaranteed to converge to an (approximate) Nash equilibrium.
        The method may take arbitrarily long paths through the space of mixed strategies in
        doing so.  If specified, `leash` sets a maximum number of grid steps the method
        may explore.  This trades off the possibility of finding an equilibrium more
        quickly by giving up the guarantee than an equilibrium will necessarily be found.

    nash_callback : Callable[[MixedStrategyProfileRational | \
BAGGMixedBehaviorProfileRational], None], optional
        If specified, called with the equilibrium found, if any.

        .. versionadded:: 17.0.0

    event_callback : Callable[[SimpdivStartEvent | SimpdivRefinementEvent], None], optional
        If specified, called at the starting profile (``SimpdivStartEvent``) and each
        time the triangulation is refined (``SimpdivRefinementEvent``).

        .. versionadded:: 17.0.0

    Returns
    -------
    res : SimpdivResult
        The result represented as a ``SimpdivResult`` object.
    """
    _reject_game_as_profile(start, "start", "simpdiv_solve")
    if not isinstance(refine, int) or refine < 2:
        raise ValueError("simpdiv_solve(): refine must be an integer no less than 2")
    if leash is not None and (not isinstance(leash, int) or leash <= 0):
        raise ValueError("simpdiv_solve(): leash must be a non-negative integer")
    if maxregret is None:
        maxregret = libgbt.Rational(1, 10000000)
    elif maxregret < libgbt.Rational(0):
        raise ValueError("simpdiv_solve(): maxregret must be positive")
    return libgbt._simpdiv_strategy_solve(
        start, maxregret, refine, leash or 0, nash_callback, event_callback
    )


def ipa_solve(
        perturbation: libgbt.Game | libgbt.MixedStrategyProfile | libgbt.BAGGMixedBehaviorProfile,
        nash_callback: Callable[
            [libgbt.MixedStrategyProfileDouble | libgbt.BAGGMixedBehaviorProfileDouble],
            None,
        ] | None = None,
        event_callback: Callable[
            [libgbt.IPAStepEvent | libgbt.IPATerminationEvent], None
        ] | None = None,
) -> IPAResult:
    """Compute a Nash equilibrium of a game using :ref:`iterated polymatrix
    approximation <ipa>`.

    Parameters
    ----------
    perturbation : Game, MixedStrategyProfile or BAGGMixedBehaviorProfile
        The perturbation vector to apply to the game.  If a ``Game`` is
        passed, the perturbation vector is set to be 1 for the first
        strategy for each player and 0 for all other strategies.  If a
        `MixedStrategyProfileRational` is given, it is converted to
        floating-point precision first.  On a Bayesian action-graph game, only a
        `BAGGMixedBehaviorProfile` is accepted.

        .. versionchanged:: 16.2.0

           Allow selection of the perturbation vector

        .. versionchanged:: 17.0.0

           Accept a `MixedStrategyProfileRational`, converted to floating-point via
           `~MixedStrategyProfile.as_float`.

        .. versionchanged:: 17.0.0

           Accept a `BAGGMixedBehaviorProfile` on a Bayesian action-graph game, whose
           equilibria are returned as `BAGGMixedBehaviorProfile` objects.

    nash_callback : Callable[[MixedStrategyProfileDouble | \
BAGGMixedBehaviorProfileDouble], None], optional
        If specified, called with the equilibrium found, if any.

        .. versionadded:: 17.0.0

    event_callback : Callable[[IPAStepEvent | IPATerminationEvent], None], optional
        If specified, called with the state of the approximating strategy at
        the end of each iteration (``IPAStepEvent``) and, possibly more than
        once, with why an iteration terminated (``IPATerminationEvent``).

        .. versionadded:: 17.0.0

    Raises
    ------
    ValueError
        If the perturbation vector does not have a unique maximizer for
        each player

    Returns
    -------
    res : IPAResult
        The result represented as an ``IPAResult`` object.
    """
    _, perturbation = _normalize_perturbation(perturbation, "ipa_solve")
    return libgbt._ipa_strategy_solve(perturbation, nash_callback, event_callback)


def gnm_solve(
        perturbation: libgbt.Game | libgbt.MixedStrategyProfile | libgbt.BAGGMixedBehaviorProfile,
        end_lambda: float = -10.0,
        steps: int = 100,
        local_newton_interval: int = 3,
        local_newton_maxits: int = 10,
        nash_callback: Callable[
            [libgbt.MixedStrategyProfileDouble | libgbt.BAGGMixedBehaviorProfileDouble],
            None,
        ] | None = None,
        event_callback: Callable[
            [
                libgbt.GNMPerturbationEvent
                | libgbt.GNMStartEvent
                | libgbt.GNMStepEvent
                | libgbt.GNMTerminationEvent
            ],
            None,
        ] | None = None,
) -> GNMResult:
    """Compute Nash equilibria of a game using :ref:`a global Newton
    method <gnm>`.

    Parameters
    ----------
    perturbation : Game, MixedStrategyProfile or BAGGMixedBehaviorProfile
        The perturbation vector to apply to the game.  If a ``Game`` is
        passed, the perturbation vector is set to be 1 for the first
        strategy for each player and 0 for all other strategies.  If a
        `MixedStrategyProfileRational` is given, it is converted to
        floating-point precision first.  On a Bayesian action-graph game, only a
        `BAGGMixedBehaviorProfile` is accepted.

        .. versionchanged:: 16.2.0

           Allow selection of the perturbation vector

        .. versionchanged:: 17.0.0

           Accept a `MixedStrategyProfileRational`, converted to floating-point via
           `~MixedStrategyProfile.as_float`.

        .. versionchanged:: 17.0.0

           Accept a `BAGGMixedBehaviorProfile` on a Bayesian action-graph game, whose
           equilibria are returned as `BAGGMixedBehaviorProfile` objects.

    end_lambda : float, default -10.0
        The value of the perturbation magnitude lambda at which to terminate
        tracing.  This must be a negative number.  This sets the point at
        which the algorithm assumes no further equilibria will be found along
        this ray.

        .. versionadded:: 16.2.0

    steps : int, default 100
        The number of steps to take within a support cell.  Lqrger values
        trade off speed for security in tracing the path.

        .. versionadded:: 16.2.0

    local_newton_interval : int, default 3
        The frequency to run a local Newton method step.  This is a
        correction step that reduces accumulated errors in the path-following.

        .. versionadded:: 16.2.0

    local_newton_maxits : int, default 10
        The maximum number of iterations in a local Newton method step.

        .. versionadded:: 16.2.0

    nash_callback : Callable[[MixedStrategyProfileDouble | \
BAGGMixedBehaviorProfileDouble], None], optional
        If specified, called with each equilibrium as it is found, before
        the method continues tracing the path.

        .. versionadded:: 17.0.0

    event_callback : Callable[[GNMPerturbationEvent | GNMStartEvent | GNMStepEvent | \
GNMTerminationEvent], None], optional
        If specified, called with each event of the path-following run: the
        perturbation vector traced from (``GNMPerturbationEvent``), the point
        reached after following the perturbation ray (``GNMStartEvent``),
        each predictor-corrector step taken while tracing the path
        (``GNMStepEvent``), and, once, why the run terminated
        (``GNMTerminationEvent``).  Distinguish which occurred with
        ``isinstance`` or ``match``.

        .. versionadded:: 17.0.0

    Raises
    ------
    ValueError
        If the perturbation vector does not have a unique maximizer for
        each player, or arguments controlling the behavior of the numerical
        tracing are not valid.

    Returns
    -------
    res : GNMResult
        The result represented as a ``GNMResult`` object.
    """
    _, perturbation = _normalize_perturbation(perturbation, "gnm_solve")
    if end_lambda >= 0.0:
        raise ValueError(f"end_lambda must be a negative number; got {end_lambda}")
    if steps <= 0:
        raise ValueError(f"steps must be a positive integer; got {steps}")
    if local_newton_interval <= 0:
        raise ValueError(
            f"local_newton_interval must be a positive integer; got {local_newton_interval}"
        )
    if local_newton_maxits <= 0:
        raise ValueError(
            f"local_newton_maxits must be a positive integer; got {local_newton_maxits}"
        )
    try:
        return libgbt._gnm_strategy_solve(
            perturbation, end_lambda, steps, local_newton_interval, local_newton_maxits,
            nash_callback, event_callback
        )
    except RuntimeError as e:
        if "at least one nonzero" in str(e):
            raise ValueError(str(e)) from None
        raise


def possible_nash_supports(game: libgbt.Game) -> Iterator[libgbt.StrategySupportProfile]:
    """Generate the support profiles which could possibly form the support
    of a totally-mixed Nash equilibrium.

    .. versionchanged:: 17.0.0

       Returns a generator instead of a list.

    Parameters
    ----------
    game : Game
        The game to compute the supports in.

    Yields
    ------
    StrategySupportProfile
        The next computed support profile.
    """
    yield from libgbt._nashsupport_strategy_solve(game)


def enumpoly_solve(
        game: libgbt.Game,
        use_strategic: bool = False,
        stop_after: int | None = None,
        maxregret: float = 1.0e-8,
        max_rectangles: int = 20_000,
        phcpack_path: pathlib.Path | str | None = None,
        nash_callback: Callable[
            [
                libgbt.MixedStrategyProfile
                | libgbt.MixedBehaviorProfile
                | libgbt.BAGGMixedBehaviorProfile
            ],
            None,
        ] | None = None,
        event_callback: Callable[
            [
                libgbt.EnumPolyCandidateSupportEvent
                | libgbt.EnumPolySingularSupportEvent
                | libgbt.EnumPolyBudgetExceededSupportEvent
            ],
            None,
        ] | None = None,
) -> EnumPolyResult:
    """:ref:`Compute Nash equilibria by enumerating all support profiles
    of strategies or actions, and for each support finding all totally-mixed equilibria of
    the game over that support. <enumpoly>`

    .. versionchanged:: 17.0.0

       On a Bayesian action-graph game, solves the agent form and returns
       `BAGGMixedBehaviorProfile` equilibria.

    Parameters
    ----------
    game : Game
        The game to compute equilibria in.

    use_strategic : bool, default False
        Whether to use the strategic form.  If `True`, always uses the strategic
        representation even if the game's native representation is extensive.

    stop_after : int, optional
        Maximum number of equilibria to compute.  If not specified, examines
        all support profiles of the game.

    maxregret : float, default 1e-8
        The acceptance criterion for approximate Nash equilibrium; the maximum
        regret of any player must be no more than `maxregret` times the
        difference of the maximum and minimum payoffs of any play of the game, as the
        game is represented (see :ref:`pygambit-nash-maxregret`)

    max_rectangles : int, default 20000
        The maximum number of rectangles to examine when searching for equilibria on a
        single support, before giving up on that support.  See the
        :ref:`algorithm description <enumpoly>` for why this is necessary.

        .. versionadded:: 17.0.0

    phcpack_path : str or pathlib.Path, optional
        If specified, use PHCpack to solve the systems of equations.
        This argument specifies the path to the PHCpack executable.
        With this method, only enumeration on the strategic game is supported.

    nash_callback : Callable[[MixedStrategyProfile | MixedBehaviorProfile | \
BAGGMixedBehaviorProfile], None], optional
        If specified, called with each equilibrium as it is found, before
        the method continues searching for any further equilibria.  Not
        available when `phcpack_path` is specified.

        .. versionadded:: 17.0.0

    event_callback : Callable[[EnumPolyCandidateSupportEvent | EnumPolySingularSupportEvent \
| EnumPolyBudgetExceededSupportEvent], None], optional
        If specified, called with each support profile examined as a candidate
        to contain a totally-mixed equilibrium (``EnumPolyCandidateSupportEvent``),
        skipped because its system of equations was singular
        (``EnumPolySingularSupportEvent``), or on which the rectangle budget was
        exhausted before completing the search for roots
        (``EnumPolyBudgetExceededSupportEvent``).  The ``support`` carried by
        each event is a ``StrategySupportProfile`` or ``BehaviorSupportProfile``
        according to which representation is being solved on.  Not available
        when `phcpack_path` is specified.

        .. versionadded:: 17.0.0

    Returns
    -------
    res : EnumPolyResult
        The result represented as an ``EnumPolyResult`` object.

    Raises
    ------
    UnsupportedForBayesianGameError
        If game is a Bayesian action-graph game and `phcpack_path` is specified.

        .. versionadded:: 17.0.0

    ValueError
        If either `nash_callback` or `event_callback` is specified along with
        `phcpack_path`.

    Notes
    -----
    PHCpack is available at https://homepages.math.uic.edu/~jan/PHCpack/phcpack.html
    """
    _validate_stop_after("enumpoly_solve", stop_after)
    if maxregret <= 0.0:
        raise ValueError(
            f"enumpoly_solve(): maxregret must be a positive number; got {maxregret}"
        )
    if max_rectangles <= 0:
        raise ValueError(
            f"enumpoly_solve(): "
            f"max_rectangles argument must be a positive number; got {max_rectangles}"
        )
    use_strategic = not isinstance(game, libgbt.ExtensiveGame) or use_strategic
    if phcpack_path is not None:
        util.reject_bayesian(game, "enumpoly_solve")
        if not use_strategic:
            raise ValueError(
                "enumpoly_solve(): only solving on the strategic representation is "
                "supported by the PHCpack implementation"
            )
        if nash_callback is not None or event_callback is not None:
            raise ValueError(
                "enumpoly_solve(): nash_callback and event_callback cannot be used "
                "with phcpack_path"
            )
        equilibria: MixedStrategyEquilibriumSet = list(
            nashphc.phcpack_solve(game, phcpack_path, maxregret)
        )
        return EnumPolyResult(
            game=game,
            rational=False,
            use_strategic=True,
            stop_after=stop_after,
            maxregret=maxregret,
            max_rectangles=None,
            phcpack_path=phcpack_path,
            equilibria=equilibria,
            success=True,
        )

    if use_strategic:
        return libgbt._enumpoly_strategy_solve(
            game, stop_after, maxregret, max_rectangles, nash_callback, event_callback
        )
    return libgbt._enumpoly_behavior_solve(
        game, stop_after, maxregret, max_rectangles, nash_callback, event_callback
    )


def logit_solve(
        game: libgbt.Game,
        use_strategic: bool = False,
        maxregret: float = 1.0e-8,
        first_step: float = .03,
        max_accel: float = 1.1,
        event_callback: Callable[
            [libgbt.LogitPathEvent | libgbt.LogitBifurcationEvent | libgbt.LogitPerturbationEvent],
            None,
        ] | None = None,
) -> LogitResult:
    """Compute a Nash equilibrium of a game using :ref:`the logit quantal response
    equilibrium correspondence <logit>`.

    Returns an approximation to the limiting point on the principal branch of
    the correspondence for the game.

    On a Bayesian action-graph game the correspondence traced is the type-level
    (Bayesian) QRE: every type of every player responds with the same precision
    `lam`, as in the agent QRE of an extensive game.  It is not the QRE of the strategic
    form of the Bayesian game, which would give a type with prior probability ``P(t)``
    the precision ``lam * P(t)``.  Both reach Nash equilibria as `lam` tends to infinity.
    The equilibrium is a `BAGGMixedBehaviorProfile`, and the points of the path
    reported to `event_callback` are `BAGGLogitQREMixedBehaviorProfile` objects.

    Parameters
    ----------
    game : Game
        The game to compute equilibria in.

    use_strategic : bool, default False
        Whether to use the strategic form.  If True, always uses the strategic
        representation even if the game's native representation is extensive.

    maxregret : float, default 1e-8
        The acceptance criterion for approximate Nash equilibrium; the maximum
        regret of any player must be no more than `maxregret` times the
        difference of the maximum and minimum payoffs of any play of the game, as the
        game is represented (see :ref:`pygambit-nash-maxregret`)

        .. versionadded:: 16.2.0

    first_step : float, default .03
        The arclength of the initial step.

        .. versionadded:: 16.2.0

    max_accel : float, default 1.1
        The maximum rate at which to lengthen the arclength step size.

        .. versionadded:: 16.2.0

    event_callback : Callable[[LogitPathEvent | LogitBifurcationEvent | \
LogitPerturbationEvent], None], optional
        If specified, called with each point traced along the principal branch on the
        way to the returned equilibrium (``LogitPathEvent``), the moment a bifurcation
        is detected (``LogitBifurcationEvent``), and each time the tracer switches a
        symmetry-breaking perturbation on or off while crossing one
        (``LogitPerturbationEvent``).

        .. versionadded:: 17.0.0

    Returns
    -------
    res : LogitResult
        The result represented as a ``LogitResult`` object. Any bifurcations detected
        while tracing are also available afterward via ``res.bifurcations``.
    """
    if maxregret <= 0.0:
        raise ValueError("logit_solve(): maxregret argument must be positive")
    if first_step <= 0.0:
        raise ValueError("logit_solve(): first_step argument must be positive")
    if max_accel < 1.0:
        raise ValueError("logit_solve(): max_accel argument must be at least 1.0")
    use_strategic = not isinstance(game, libgbt.ExtensiveGame) or use_strategic
    if use_strategic:
        return libgbt._logit_strategy_solve(game, maxregret, first_step, max_accel, event_callback)
    return libgbt._logit_behavior_solve(game, maxregret, first_step, max_accel, event_callback)


def hp_solve(
        prior: libgbt.MixedStrategyProfileDouble | libgbt.BAGGMixedBehaviorProfileDouble,
        maxregret: float = 1.0e-8,
        event_callback: Callable[[libgbt.HPStepEvent], None] | None = None,
) -> HPResult:
    """Compute a Nash equilibrium of a game using :cite:p:`HerPee01`

    Returns an approximation to the limiting point on the principal branch of
    the homotopy path for the game.

    Parameters
    ----------
    prior : MixedStrategyProfileDouble or BAGGMixedBehaviorProfileDouble
        The prior distribution over strategies.  On a Bayesian action-graph game this
        is a `BAGGMixedBehaviorProfileDouble`, and the equilibrium is returned as one.

        .. versionchanged:: 17.0.0

           Accept a `BAGGMixedBehaviorProfileDouble`.

    maxregret : float, default 1e-8
        The acceptance criterion for approximate Nash equilibrium; the maximum
        regret of any player must be no more than `maxregret` times the
        difference of the maximum and minimum payoffs of any play of the game, as the
        game is represented (see :ref:`pygambit-nash-maxregret`)

    event_callback : Callable[[HPStepEvent], None], optional
        If specified, called with each point traced along the homotopy path,
        and the homotopy parameter ``t`` at which it was reached, on the way
        to the returned equilibrium.

        .. versionadded:: 17.0.0

    Returns
    -------
    res : HPResult
        The result represented as an ``HPResult`` object.
    """
    if maxregret <= 0.0:
        raise ValueError("hp_solve(): maxregret argument must be positive")
    _reject_game_as_profile(prior, "prior", "hp_solve")
    return libgbt._hp_strategy_solve(prior, maxregret, event_callback)
