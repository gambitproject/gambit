#
# This file is part of Gambit
# Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
#
# FILE: src/pygambit/nash.pxi
# Cython wrapper for Nash equilibrium computations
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
import cython
import dataclasses
import enum
import pathlib
from libcpp.memory cimport shared_ptr, make_shared
from cython.operator cimport dereference as deref
from libcpp.list cimport list as stdlist
from libcpp.string cimport string


class GNMTerminationReason(enum.Enum):
    """Why a :ref:`global Newton method <gnm>` path-following run terminated."""
    NO_MORE_BOUNDARIES = 0
    NO_NEXT_BOUNDARY = 1
    NONFINITE_STRATEGY = 2
    LAMBDA_OUT_OF_RANGE = 3
    EXCESSIVE_ERROR = 4


@dataclasses.dataclass(frozen=True)
class GNMPerturbationEvent:
    """Reports the perturbation vector a GNM path is about to be traced from."""
    profile: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble


@dataclasses.dataclass(frozen=True)
class GNMStartEvent:
    """Reports the starting point of a GNM path, after following the perturbation ray."""
    profile: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble


@dataclasses.dataclass(frozen=True)
class GNMStepEvent:
    """Reports one predictor-corrector step taken while tracing a GNM path."""
    profile: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble
    lam: float


@dataclasses.dataclass(frozen=True)
class GNMTerminationEvent:
    """Reports why a GNM path-following run terminated."""
    reason: GNMTerminationReason
    message: str


@dataclasses.dataclass(frozen=True)
class HPStepEvent:
    """Reports one point traced along the HP homotopy path."""
    profile: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble
    t: float


@dataclasses.dataclass(frozen=True)
class LiapStartEvent:
    """Reports the starting point of a :ref:`Lyapunov function minimization <liap>` run."""
    profile: (MixedStrategyProfileDouble | MixedBehaviorProfileDouble
              | BAGGMixedBehaviorProfileDouble)


@dataclasses.dataclass(frozen=True)
class LiapEndEvent:
    """Reports the point, and regret attained, at the end of a
    :ref:`Lyapunov function minimization <liap>` run.
    """
    profile: (MixedStrategyProfileDouble | MixedBehaviorProfileDouble
              | BAGGMixedBehaviorProfileDouble)
    regret: float


@dataclasses.dataclass(frozen=True)
class SimpdivStartEvent:
    """Reports the starting point of a :ref:`simplicial subdivision <simpdiv>` run."""
    profile: MixedStrategyProfileRational | BAGGMixedBehaviorProfileRational


@dataclasses.dataclass(frozen=True)
class SimpdivRefinementEvent:
    """Reports the profile, grid size, and regret reached each time
    :ref:`simplicial subdivision <simpdiv>` refines its triangulation.
    """
    profile: MixedStrategyProfileRational | BAGGMixedBehaviorProfileRational
    grid_size: Rational
    regret: Rational


class IPATerminationReason(enum.Enum):
    """Why a call to :ref:`iterated polymatrix approximation <ipa>` terminated."""
    CONVERGED = 0
    MAX_ITERATIONS_REACHED = 1
    NONFINITE_STRATEGY = 2


@dataclasses.dataclass(frozen=True)
class IPAStepEvent:
    """Reports the state of the approximating strategy profile at the end of one
    :ref:`iterated polymatrix approximation <ipa>` iteration.
    """
    profile: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble
    iteration: int
    z_diff: float
    s_diff: float


@dataclasses.dataclass(frozen=True)
class IPATerminationEvent:
    """Reports why a call to :ref:`iterated polymatrix approximation <ipa>` terminated.

    Because IPA may internally restart the iteration from where it left off if it has
    not yet converged, this may be raised more than once in the course of solving.
    """
    reason: IPATerminationReason
    message: str


class HPTerminationReason(enum.Enum):
    """Why a call to :ref:`the homotopy method of Herings and Peeters <hp>` did not
    return an accepted equilibrium.
    """
    CONVERGED = 0
    TRACE_FAILED = 1
    POLISH_FAILED = 2
    REGRET_TARGET_NOT_REACHED = 3


class LiapTerminationReason(enum.Enum):
    """Why a call to :ref:`Lyapunov function minimization <liap>` did not return an
    accepted equilibrium.
    """
    CONVERGED = 0
    MINIMIZER_FAILED = 1
    REGRET_TARGET_NOT_REACHED = 2


class LogitTerminationReason(enum.Enum):
    """Why tracing the :ref:`logit QRE correspondence <logit>` to an equilibrium did
    not return an accepted equilibrium.
    """
    CONVERGED = 0
    REGRET_TARGET_NOT_REACHED = 1


@dataclasses.dataclass(frozen=True)
class LogitPathEvent:
    """Reports one point traced along the principal branch of the logit QRE
    correspondence.
    """
    qre: ("LogitQREMixedStrategyProfile | LogitQREMixedBehaviorProfile"
          " | BAGGLogitQREMixedBehaviorProfile")


@dataclasses.dataclass(frozen=True)
class LogitBifurcationEvent:
    """Reports a bifurcation the moment it is detected while tracing the logit QRE
    correspondence, bracketed by the last point before, and first point after, the
    change in branch orientation.
    """
    before: ("LogitQREMixedStrategyProfile | LogitQREMixedBehaviorProfile"
             " | BAGGLogitQREMixedBehaviorProfile")
    after: ("LogitQREMixedStrategyProfile | LogitQREMixedBehaviorProfile"
            " | BAGGLogitQREMixedBehaviorProfile")


@dataclasses.dataclass(frozen=True)
class LogitPerturbationEvent:
    """Reports the tracer switching a symmetry-breaking perturbation on or off while
    attempting to cross a suspected bifurcation.
    """
    active: bool
    qre: ("LogitQREMixedStrategyProfile | LogitQREMixedBehaviorProfile"
          " | BAGGLogitQREMixedBehaviorProfile")


@dataclasses.dataclass(frozen=True)
class LogitBifurcation:
    """Reports a bifurcation detected while tracing the logit QRE correspondence,
    bracketed by the last point before, and first point after, the change in branch
    orientation. Unlike `LogitBifurcationEvent`, this is not reported through
    `event_callback` but accumulated into `LogitResult.bifurcations`.
    """
    before: ("LogitQREMixedStrategyProfile | LogitQREMixedBehaviorProfile"
             " | BAGGLogitQREMixedBehaviorProfile")
    after: ("LogitQREMixedStrategyProfile | LogitQREMixedBehaviorProfile"
            " | BAGGLogitQREMixedBehaviorProfile")


@dataclasses.dataclass(frozen=True)
class _TracePathStats:
    """Counts and wall-clock timings from one run of the path tracer.

    Private and undocumented, pending a consistent design for reporting the performance
    of solution methods.
    """
    kind: str
    predictor_attempts: int
    accepted_steps: int
    rejected_distance: int
    rejected_contraction: int
    rejected_orientation: int
    corrector_iterations: int
    function_evals: int
    jacobian_evals: int
    factorizations: int
    function_seconds: float
    jacobian_seconds: float
    factorization_seconds: float
    newton_seconds: float
    terminate_seconds: float
    callback_seconds: float
    total_seconds: float


@dataclasses.dataclass(frozen=True)
class EnumPolyCandidateSupportEvent:
    """Reports a support profile examined by :ref:`enumpoly <enumpoly>` as a candidate
    to contain a totally-mixed equilibrium.
    """
    support: StrategySupportProfile | BehaviorSupportProfile


@dataclasses.dataclass(frozen=True)
class EnumPolySingularSupportEvent:
    """Reports a support profile skipped by :ref:`enumpoly <enumpoly>` because the
    system of equations over it was singular.
    """
    support: StrategySupportProfile | BehaviorSupportProfile


@dataclasses.dataclass(frozen=True)
class EnumPolyBudgetExceededSupportEvent:
    """Reports a support profile on which :ref:`enumpoly <enumpoly>` exhausted its
    rectangle budget before completing the search for roots.
    """
    support: StrategySupportProfile | BehaviorSupportProfile


MixedStrategyEquilibriumSet = list[MixedStrategyProfile]
MixedBehaviorEquilibriumSet = list[MixedBehaviorProfile]
BAGGMixedBehaviorEquilibriumSet = list[BAGGMixedBehaviorProfile]


@dataclasses.dataclass(frozen=True, kw_only=True)
class NashResultBase:
    """Common attributes shared by every result of a method which computes Nash
    equilibria in a game.  Each solution method returns its own dataclass, derived
    from this one, whose additional attributes reflect that method's own parameters
    and the way it can succeed or fail.

    Attributes
    ----------
    game : Game
        The game on which the method was run.
    rational : bool
        Whether the calculation used exact rational arithmetic (True) or floating-point
        (False).
    use_strategic : bool
        Whether the method solved using the strategic representation (True) or the
        extensive representation (False).
    """
    game: Game = dataclasses.field(repr=False)
    rational: bool
    use_strategic: bool


@dataclasses.dataclass(frozen=True, kw_only=True)
class EnumPureResult(NashResultBase):
    """The result of enumerating pure-strategy Nash equilibria (`enumpure_solve`) or
    pure-strategy agent Nash equilibria (`enumpure_agent_solve`).

    Attributes
    ----------
    equilibria : MixedStrategyEquilibriumSet or MixedBehaviorEquilibriumSet or \
BAGGMixedBehaviorEquilibriumSet
        The pure-strategy equilibria found, represented as degenerate mixed profiles.
    success : bool
        Always True; enumeration always completes (an empty `equilibria` means the
        game genuinely has no pure-strategy equilibrium of this kind, not a failure).
    """
    equilibria: (MixedStrategyEquilibriumSet | MixedBehaviorEquilibriumSet
                 | BAGGMixedBehaviorEquilibriumSet)
    success: bool


@dataclasses.dataclass(frozen=True, kw_only=True)
class EnumMixedResult(NashResultBase):
    """The result of `enummixed_solve`.

    Attributes
    ----------
    equilibria : MixedStrategyEquilibriumSet
        The extreme equilibria found.
    success : bool
        Always True; enumeration always completes.
    lrsnash_path : pathlib.Path or str, optional
        Set if `lrsnash` was used to solve the systems of equations.
    components : list of NashComponent, optional
        Set if `components=True` was requested: the connected components of the
        set of extreme equilibria.
    """
    equilibria: MixedStrategyEquilibriumSet
    success: bool
    lrsnash_path: pathlib.Path | str | None = None
    components: list[NashComponent] | None = None


@dataclasses.dataclass(frozen=True, kw_only=True)
class LcpStrategyResult(NashResultBase):
    """The result of `lcp_solve` when solving on the strategic representation.

    Attributes
    ----------
    stop_after : int, optional
        The maximum number of equilibria which were to be computed, if specified.
    max_depth : int, optional
        The maximum depth of recursion in the search, if specified.
    equilibria : MixedStrategyEquilibriumSet
        The equilibria found.
    success : bool
        False if `max_depth` caused the search to be pruned before it could
        establish it had found all accessible equilibria; True otherwise.
    """
    stop_after: int | None
    max_depth: int | None
    equilibria: MixedStrategyEquilibriumSet
    success: bool


@dataclasses.dataclass(frozen=True, kw_only=True)
class LcpBehaviorResult(NashResultBase):
    """The result of `lcp_solve` when solving on the extensive representation.

    Attributes
    ----------
    equilibrium : MixedBehaviorProfile, optional
        The equilibrium found.  Lemke's algorithm on the extensive form always
        finds exactly one equilibrium, so this is never None.
    success : bool
        Always True.
    """
    equilibrium: MixedBehaviorProfile | None
    success: bool


@dataclasses.dataclass(frozen=True, kw_only=True)
class LpResult(NashResultBase):
    """The result of `lp_solve`.

    Attributes
    ----------
    equilibrium : MixedStrategyProfile or MixedBehaviorProfile, optional
        The equilibrium found.  Linear programming always finds exactly one
        equilibrium, so this is never None.
    success : bool
        Always True.
    """
    equilibrium: MixedStrategyProfile | MixedBehaviorProfile | None
    success: bool


@dataclasses.dataclass(frozen=True, kw_only=True)
class LiapResult(NashResultBase):
    """The result of `liap_solve` or `liap_agent_solve`.

    Attributes
    ----------
    start : MixedStrategyProfileDouble or MixedBehaviorProfileDouble or \
BAGGMixedBehaviorProfileDouble
        The starting profile function minimization was run from.
    maxregret : float
        The acceptance criterion for approximate Nash equilibrium which was used.
    maxiter : int
        The maximum number of iterations in function minimization which was allowed.
    equilibrium : MixedStrategyProfileDouble or MixedBehaviorProfileDouble or \
BAGGMixedBehaviorProfileDouble, optional
        The equilibrium found, or None if minimization did not reach an accepted
        equilibrium.
    success : bool
        Whether `equilibrium` was accepted.
    reason : LiapTerminationReason
        Why minimization did not reach an accepted equilibrium, if it did not.
    """
    start: (MixedStrategyProfileDouble | MixedBehaviorProfileDouble
            | BAGGMixedBehaviorProfileDouble)
    maxregret: float
    maxiter: int
    equilibrium: (MixedStrategyProfileDouble | MixedBehaviorProfileDouble
                  | BAGGMixedBehaviorProfileDouble | None)
    success: bool
    reason: LiapTerminationReason


@dataclasses.dataclass(frozen=True, kw_only=True)
class SimpdivResult(NashResultBase):
    """The result of `simpdiv_solve`.

    Attributes
    ----------
    start : MixedStrategyProfileRational or BAGGMixedBehaviorProfileRational
        The starting profile the algorithm was run from.
    maxregret : Rational
        The acceptance criterion for approximate Nash equilibrium which was used.
    refine : int
        The rate at which the triangulation was refined at each iteration.
    leash : int, optional
        The maximum number of grid steps the method was allowed to explore, if
        specified.
    equilibrium : MixedStrategyProfileRational or BAGGMixedBehaviorProfileRational, \
optional
        The equilibrium found.  Simplicial subdivision is guaranteed to converge,
        so this is never None unless `leash` caused the search to be cut short.
    success : bool
        False only if `leash` was reached before converging; True otherwise.
    """
    start: MixedStrategyProfileRational | BAGGMixedBehaviorProfileRational
    maxregret: Rational
    refine: int
    leash: int | None
    equilibrium: MixedStrategyProfileRational | BAGGMixedBehaviorProfileRational | None
    success: bool


@dataclasses.dataclass(frozen=True, kw_only=True)
class IPAResult(NashResultBase):
    """The result of `ipa_solve`.

    Attributes
    ----------
    perturbation : MixedStrategyProfileDouble or BAGGMixedBehaviorProfileDouble
        The perturbation vector the iteration was run from.
    equilibrium : MixedStrategyProfileDouble or BAGGMixedBehaviorProfileDouble, optional
        The equilibrium found, or None if iteration did not reach an accepted
        equilibrium.
    success : bool
        Whether `equilibrium` was accepted.
    reason : IPATerminationReason
        Why iteration did not reach an accepted equilibrium, if it did not.
    """
    perturbation: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble
    equilibrium: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble | None
    success: bool
    reason: IPATerminationReason


@dataclasses.dataclass(frozen=True, kw_only=True)
class GNMResult(NashResultBase):
    """The result of `gnm_solve`.

    Attributes
    ----------
    perturbation : MixedStrategyProfileDouble or BAGGMixedBehaviorProfileDouble
        The perturbation vector the path-following run was traced from.
    end_lambda : float
        The value of the perturbation magnitude lambda at which tracing was set
        to terminate.
    steps : int
        The number of steps taken within a support cell which was used.
    local_newton_interval : int
        The frequency of local Newton method correction steps which was used.
    local_newton_maxits : int
        The maximum number of iterations in a local Newton method step which
        was allowed.
    equilibria : MixedStrategyEquilibriumSet or BAGGMixedBehaviorEquilibriumSet
        The equilibria found along the path.
    success : bool
        False if the run ended in a numerical breakdown (see `reason`); True if
        it ended normally (whether or not further equilibria might exist beyond
        where tracing stopped).
    reason : GNMTerminationReason
        Why path-following terminated.
    """
    perturbation: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble
    end_lambda: float
    steps: int
    local_newton_interval: int
    local_newton_maxits: int
    equilibria: MixedStrategyEquilibriumSet | BAGGMixedBehaviorEquilibriumSet
    success: bool
    reason: GNMTerminationReason


@dataclasses.dataclass(frozen=True, kw_only=True)
class EnumPolyResult(NashResultBase):
    """The result of `enumpoly_solve`.

    Attributes
    ----------
    stop_after : int, optional
        The maximum number of equilibria which were to be computed, if specified.
    maxregret : float
        The acceptance criterion for approximate Nash equilibrium which was used.
    max_rectangles : int, optional
        The maximum number of rectangles examined per support which was allowed.
        Not set when `phcpack_path` was used.
    phcpack_path : pathlib.Path or str, optional
        Set if PHCpack was used to solve the systems of equations.
    equilibria : MixedStrategyEquilibriumSet or MixedBehaviorEquilibriumSet or \
BAGGMixedBehaviorEquilibriumSet
        The equilibria found.
    success : bool
        Always True.  (A support being skipped as singular, or exhausting its
        rectangle budget, is reported only via `event_callback`; it is not yet
        reflected here.)
    """
    stop_after: int | None
    maxregret: float
    max_rectangles: int | None
    phcpack_path: pathlib.Path | str | None = None
    equilibria: (MixedStrategyEquilibriumSet | MixedBehaviorEquilibriumSet
                 | BAGGMixedBehaviorEquilibriumSet)
    success: bool


@dataclasses.dataclass(frozen=True, kw_only=True)
class LogitResult(NashResultBase):
    """The result of `logit_solve`.

    Attributes
    ----------
    maxregret : float
        The acceptance criterion for approximate Nash equilibrium which was used.
    first_step : float
        The arclength of the initial step which was used.
    max_accel : float
        The maximum rate at which the arclength step size was allowed to lengthen.
    equilibrium : MixedStrategyProfileDouble or MixedBehaviorProfileDouble or \
BAGGMixedBehaviorProfileDouble, optional
        The equilibrium found, or None if tracing did not reach an accepted
        equilibrium.
    success : bool
        Whether `equilibrium` was accepted.
    reason : LogitTerminationReason
        Why tracing did not reach an accepted equilibrium, if it did not.
    bifurcations : list of LogitBifurcation
        Any bifurcations detected while tracing towards `equilibrium`.
    """
    maxregret: float
    first_step: float
    max_accel: float
    equilibrium: (MixedStrategyProfileDouble | MixedBehaviorProfileDouble
                  | BAGGMixedBehaviorProfileDouble | None)
    success: bool
    reason: LogitTerminationReason
    bifurcations: list[LogitBifurcation]
    _trace_stats: list[_TracePathStats] = dataclasses.field(
        default_factory=list, repr=False, compare=False
    )


@dataclasses.dataclass(frozen=True, kw_only=True)
class HPResult(NashResultBase):
    """The result of `hp_solve`.

    Attributes
    ----------
    prior : MixedStrategyProfileDouble or BAGGMixedBehaviorProfileDouble
        The prior distribution the homotopy path was traced from.
    maxregret : float
        The acceptance criterion for approximate Nash equilibrium which was used.
    equilibrium : MixedStrategyProfileDouble or BAGGMixedBehaviorProfileDouble, optional
        The equilibrium found, or None if tracing did not reach an accepted
        equilibrium.
    success : bool
        Whether `equilibrium` was accepted.
    reason : HPTerminationReason
        Why tracing did not reach an accepted equilibrium, if it did not.
    """
    prior: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble
    maxregret: float
    equilibrium: MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble | None
    success: bool
    reason: HPTerminationReason
    _trace_stats: list[_TracePathStats] = dataclasses.field(
        default_factory=list, repr=False, compare=False
    )


@cython.cfunc
def _wrap_msp_d(profile: shared_ptr[c_MixedStrategyProfile[float]]) -> object:
    game: Game = Game._wrap(deref(profile).GetGame())
    return game._wrap_strategy_profile_double(profile)


@cython.cfunc
def _wrap_msp_r(profile: shared_ptr[c_MixedStrategyProfile[c_Rational]]) -> object:
    game: Game = Game._wrap(deref(profile).GetGame())
    return game._wrap_strategy_profile_rational(profile)


@cython.cfunc
def _wrap_qre_strategy(
        qre: shared_ptr[c_LogitQREMixedStrategyProfile]
) -> object:
    game: Game = Game._wrap(deref(qre).GetGame())
    return game._wrap_logit_qre_strategy(qre)


cdef public string InvokeStrategyCallbackDouble(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]]
):
    try:
        callback(_wrap_msp_d(profile))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeStrategyCallbackRational(
        callback, profile: shared_ptr[c_MixedStrategyProfile[c_Rational]]
):
    try:
        callback(_wrap_msp_r(profile))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeBehaviorCallbackDouble(
        callback, profile: shared_ptr[c_MixedBehaviorProfile[float]]
):
    try:
        callback(MixedBehaviorProfileDouble.wrap(profile))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeBehaviorCallbackRational(
        callback, profile: shared_ptr[c_MixedBehaviorProfile[c_Rational]]
):
    try:
        callback(MixedBehaviorProfileRational.wrap(profile))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLogitStrategyPathEventCallback(
        callback, qre: shared_ptr[c_LogitQREMixedStrategyProfile]
):
    try:
        callback(LogitPathEvent(qre=_wrap_qre_strategy(qre)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLogitBehaviorPathEventCallback(
        callback, qre: shared_ptr[c_LogitQREMixedBehaviorProfile]
):
    try:
        callback(LogitPathEvent(qre=LogitQREMixedBehaviorProfile.wrap(qre)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLogitStrategyBifurcationEventCallback(
        callback, before: shared_ptr[c_LogitQREMixedStrategyProfile],
        after: shared_ptr[c_LogitQREMixedStrategyProfile]
):
    try:
        callback(LogitBifurcationEvent(
            before=_wrap_qre_strategy(before),
            after=_wrap_qre_strategy(after),
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLogitBehaviorBifurcationEventCallback(
        callback, before: shared_ptr[c_LogitQREMixedBehaviorProfile],
        after: shared_ptr[c_LogitQREMixedBehaviorProfile]
):
    try:
        callback(LogitBifurcationEvent(
            before=LogitQREMixedBehaviorProfile.wrap(before),
            after=LogitQREMixedBehaviorProfile.wrap(after),
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLogitStrategyPerturbationEventCallback(
        callback, active: bool, qre: shared_ptr[c_LogitQREMixedStrategyProfile]
):
    try:
        callback(LogitPerturbationEvent(
            active=active, qre=_wrap_qre_strategy(qre)
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLogitBehaviorPerturbationEventCallback(
        callback, active: bool, qre: shared_ptr[c_LogitQREMixedBehaviorProfile]
):
    try:
        callback(LogitPerturbationEvent(
            active=active, qre=LogitQREMixedBehaviorProfile.wrap(qre)
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeHPStrategyEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]], t: float
):
    try:
        callback(HPStepEvent(profile=_wrap_msp_d(profile), t=t))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeGNMPerturbationEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]]
):
    try:
        callback(GNMPerturbationEvent(profile=_wrap_msp_d(profile)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeGNMStartEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]]
):
    try:
        callback(GNMStartEvent(profile=_wrap_msp_d(profile)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeGNMStepEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]], lam: float
):
    try:
        callback(GNMStepEvent(profile=_wrap_msp_d(profile), lam=lam))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeGNMTerminationEventCallback(
        callback, reason: cython.int, message: string
):
    try:
        callback(GNMTerminationEvent(
            reason=GNMTerminationReason(reason), message=message.decode("utf-8")
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLiapStrategyStartEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]]
):
    try:
        callback(LiapStartEvent(profile=_wrap_msp_d(profile)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLiapStrategyEndEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]], regret: float
):
    try:
        callback(LiapEndEvent(profile=_wrap_msp_d(profile), regret=regret))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLiapBehaviorStartEventCallback(
        callback, profile: shared_ptr[c_MixedBehaviorProfile[float]]
):
    try:
        callback(LiapStartEvent(profile=MixedBehaviorProfileDouble.wrap(profile)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeLiapBehaviorEndEventCallback(
        callback, profile: shared_ptr[c_MixedBehaviorProfile[float]], regret: float
):
    try:
        callback(LiapEndEvent(profile=MixedBehaviorProfileDouble.wrap(profile), regret=regret))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeSimpdivStartEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[c_Rational]]
):
    try:
        callback(SimpdivStartEvent(profile=_wrap_msp_r(profile)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeSimpdivRefinementEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[c_Rational]],
        grid_size: c_Rational, regret: c_Rational
):
    try:
        callback(SimpdivRefinementEvent(
            profile=_wrap_msp_r(profile),
            grid_size=rat_to_py(grid_size), regret=rat_to_py(regret)
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeIPAStepEventCallback(
        callback, profile: shared_ptr[c_MixedStrategyProfile[float]],
        iteration: cython.int, z_diff: float, s_diff: float
):
    try:
        callback(IPAStepEvent(
            profile=_wrap_msp_d(profile),
            iteration=iteration, z_diff=z_diff, s_diff=s_diff
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeIPATerminationEventCallback(
        callback, reason: cython.int, message: string
):
    try:
        callback(IPATerminationEvent(
            reason=IPATerminationReason(reason), message=message.decode("utf-8")
        ))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeEnumPolyStrategyCandidateSupportEventCallback(
        callback, support: shared_ptr[c_StrategySupportProfile]
):
    try:
        callback(EnumPolyCandidateSupportEvent(support=StrategySupportProfile.wrap(support)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeEnumPolyStrategySingularSupportEventCallback(
        callback, support: shared_ptr[c_StrategySupportProfile]
):
    try:
        callback(EnumPolySingularSupportEvent(support=StrategySupportProfile.wrap(support)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeEnumPolyStrategyBudgetExceededSupportEventCallback(
        callback, support: shared_ptr[c_StrategySupportProfile]
):
    try:
        callback(
            EnumPolyBudgetExceededSupportEvent(support=StrategySupportProfile.wrap(support))
        )
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeEnumPolyBehaviorCandidateSupportEventCallback(
        callback, support: shared_ptr[c_BehaviorSupportProfile]
):
    try:
        callback(EnumPolyCandidateSupportEvent(support=BehaviorSupportProfile.wrap(support)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeEnumPolyBehaviorSingularSupportEventCallback(
        callback, support: shared_ptr[c_BehaviorSupportProfile]
):
    try:
        callback(EnumPolySingularSupportEvent(support=BehaviorSupportProfile.wrap(support)))
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


cdef public string InvokeEnumPolyBehaviorBudgetExceededSupportEventCallback(
        callback, support: shared_ptr[c_BehaviorSupportProfile]
):
    try:
        callback(
            EnumPolyBudgetExceededSupportEvent(support=BehaviorSupportProfile.wrap(support))
        )
    except BaseException as e:
        return f"{type(e).__name__}: {e}".encode("utf-8")
    return b""


@cython.cfunc
def _convert_mspd(
        inlist: stdlist[c_MixedStrategyProfile[float]]
) -> list:
    return [_wrap_msp_d(profile)
            for profile in make_list_of_pointer(inlist)]


@cython.cfunc
def _convert_mspr(
        inlist: stdlist[c_MixedStrategyProfile[c_Rational]]
) -> list:
    return [_wrap_msp_r(profile)
            for profile in make_list_of_pointer(inlist)]


@cython.cfunc
def _convert_mbpd(
        inlist: stdlist[c_MixedBehaviorProfile[float]]
) -> list[MixedBehaviorProfile[double]]:
    return [MixedBehaviorProfileDouble.wrap(profile)
            for profile in make_list_of_pointer(inlist)]


@cython.cfunc
def _convert_mbpr(
        inlist: stdlist[c_MixedBehaviorProfile[c_Rational]]
) -> list[MixedBehaviorProfile[c_Rational]]:
    return [MixedBehaviorProfileRational.wrap(profile)
            for profile in make_list_of_pointer(inlist)]


@cython.cfunc
def _convert_msp_opt_d(
        opt: optional[c_MixedStrategyProfile[float]]
) -> object:
    if not opt.has_value():
        return None
    return _wrap_msp_d(
        make_shared[c_MixedStrategyProfile[double]](opt.value())
    )


@cython.cfunc
def _convert_msp_opt_r(
        opt: optional[c_MixedStrategyProfile[c_Rational]]
) -> object:
    if not opt.has_value():
        return None
    return _wrap_msp_r(
        make_shared[c_MixedStrategyProfile[c_Rational]](opt.value())
    )


@cython.cfunc
def _convert_mbp_opt_d(
        opt: optional[c_MixedBehaviorProfile[float]]
) -> MixedBehaviorProfile[double] | None:
    if not opt.has_value():
        return None
    return MixedBehaviorProfileDouble.wrap(
        make_shared[c_MixedBehaviorProfile[double]](opt.value())
    )


@cython.cfunc
def _convert_mbp_opt_r(
        opt: optional[c_MixedBehaviorProfile[c_Rational]]
) -> MixedBehaviorProfile[c_Rational] | None:
    if not opt.has_value():
        return None
    return MixedBehaviorProfileRational.wrap(
        make_shared[c_MixedBehaviorProfile[c_Rational]](opt.value())
    )


@cython.cfunc
def _convert_logit_bifurcations_strategy(
        bifurcations: stdvector[c_LogitBifurcationStrategy]
) -> list:
    # Indexed rather than a `for b in bifurcations` loop: Cython would declare a
    # by-value loop variable of type c_LogitBifurcationStrategy, which (like QRE
    # itself) has no default constructor.
    return [
        LogitBifurcation(
            before=_wrap_qre_strategy(
                make_shared[c_LogitQREMixedStrategyProfile](bifurcations[i].before)
            ),
            after=_wrap_qre_strategy(
                make_shared[c_LogitQREMixedStrategyProfile](bifurcations[i].after)
            ),
        )
        for i in range(bifurcations.size())
    ]


@cython.cfunc
def _convert_logit_bifurcations_behavior(
        bifurcations: stdvector[c_LogitBifurcationBehavior]
) -> list:
    return [
        LogitBifurcation(
            before=LogitQREMixedBehaviorProfile.wrap(
                make_shared[c_LogitQREMixedBehaviorProfile](bifurcations[i].before)
            ),
            after=LogitQREMixedBehaviorProfile.wrap(
                make_shared[c_LogitQREMixedBehaviorProfile](bifurcations[i].after)
            ),
        )
        for i in range(bifurcations.size())
    ]


@cython.cfunc
def _convert_trace_stats(stats: stdvector[c_TracePathStats], kinds: tuple = ("trace",)) -> list:
    # Entries beyond the length of `kinds` take its last element.
    return [
        _TracePathStats(
            kind=kinds[min(i, len(kinds) - 1)],
            predictor_attempts=stats[i].predictor_attempts,
            accepted_steps=stats[i].accepted_steps,
            rejected_distance=stats[i].rejected_distance,
            rejected_contraction=stats[i].rejected_contraction,
            rejected_orientation=stats[i].rejected_orientation,
            corrector_iterations=stats[i].corrector_iterations,
            function_evals=stats[i].function_evals,
            jacobian_evals=stats[i].jacobian_evals,
            factorizations=stats[i].factorizations,
            function_seconds=stats[i].function_seconds,
            jacobian_seconds=stats[i].jacobian_seconds,
            factorization_seconds=stats[i].factorization_seconds,
            newton_seconds=stats[i].newton_seconds,
            terminate_seconds=stats[i].terminate_seconds,
            callback_seconds=stats[i].callback_seconds,
            total_seconds=stats[i].total_seconds,
        )
        for i in range(stats.size())
    ]


_StrategyProfileDouble = MixedStrategyProfileDouble | BAGGMixedBehaviorProfileDouble
_StrategyProfileRational = MixedStrategyProfileRational | BAGGMixedBehaviorProfileRational
_StrategyCallbackDouble = typing.Callable[[_StrategyProfileDouble], None] | None
_StrategyCallbackRational = typing.Callable[[_StrategyProfileRational], None] | None
_BehaviorCallbackDouble = typing.Callable[[MixedBehaviorProfileDouble], None] | None
_BehaviorCallbackRational = typing.Callable[[MixedBehaviorProfileRational], None] | None
_LiapEventCallback = typing.Callable[[LiapStartEvent | LiapEndEvent], None] | None
_SimpdivEventCallback = (
    typing.Callable[[SimpdivStartEvent | SimpdivRefinementEvent], None] | None
)
_IPAEventCallback = typing.Callable[[IPAStepEvent | IPATerminationEvent], None] | None
_GNMEventCallback = typing.Callable[
    [GNMPerturbationEvent | GNMStartEvent | GNMStepEvent | GNMTerminationEvent], None
] | None
_EnumPolyEventCallback = typing.Callable[
    [
        EnumPolyCandidateSupportEvent
        | EnumPolySingularSupportEvent
        | EnumPolyBudgetExceededSupportEvent
    ],
    None,
] | None
_LogitEventCallback = typing.Callable[
    [LogitPathEvent | LogitBifurcationEvent | LogitPerturbationEvent], None
] | None
_HPEventCallback = typing.Callable[[HPStepEvent], None] | None


def _enumpure_strategy_solve(
        game: Game, nash_callback: _StrategyCallbackRational = None
) -> EnumPureResult:
    result: c_EnumPureStrategyResult = EnumPureStrategySolve(
        game.game, MakeStrategyCallback[c_Rational](nash_callback)
    )
    return EnumPureResult(
        game=game, rational=True, use_strategic=True,
        equilibria=_convert_mspr(result.equilibria), success=result.success,
    )


def _enumpure_agent_solve(
        game: Game, nash_callback: _BehaviorCallbackRational = None
) -> EnumPureResult:
    result: c_EnumPureAgentResult = EnumPureAgentSolve(
        game.game, MakeBehaviorCallback[c_Rational](nash_callback)
    )
    return EnumPureResult(
        game=game, rational=True, use_strategic=False,
        equilibria=_convert_mbpr(result.equilibria), success=result.success,
    )


def _enummixed_strategy_solve_double(
        game: Game, nash_callback: _StrategyCallbackDouble = None
) -> EnumMixedResult:
    result: c_EnumMixedStrategyResult[float] = EnumMixedStrategySolve[double](
        game.game, MakeStrategyCallback[double](nash_callback)
    )
    return EnumMixedResult(
        game=game, rational=False, use_strategic=True,
        equilibria=_convert_mspd(result.equilibria), success=result.success,
    )


def _enummixed_strategy_solve_rational(
        game: Game, nash_callback: _StrategyCallbackRational = None
) -> EnumMixedResult:
    result: c_EnumMixedStrategyResult[c_Rational] = EnumMixedStrategySolve[c_Rational](
        game.game, MakeStrategyCallback[c_Rational](nash_callback)
    )
    return EnumMixedResult(
        game=game, rational=True, use_strategic=True,
        equilibria=_convert_mspr(result.equilibria), success=result.success,
    )


@cython.cfunc
def _convert_polytope_d(game: Game, polytope: c_NashPolytopeData[float]) -> NashPolytope:
    factors: dict = {}
    k: cython.size_t
    for factor in polytope.factors:
        player = factor.player.decode("utf-8")
        strategies = game.get_strategies(player)
        factors[player] = [
            MixedStrategy.wrap(player, {s: vertex.probs[k] for k, s in enumerate(strategies)})
            for vertex in factor.vertices
        ]
    return NashPolytope(factors, _convert_mspd(polytope.vertices))


@cython.cfunc
def _convert_polytope_r(game: Game, polytope: c_NashPolytopeData[c_Rational]) -> NashPolytope:
    factors: dict = {}
    k: cython.size_t
    for factor in polytope.factors:
        player = factor.player.decode("utf-8")
        strategies = game.get_strategies(player)
        factors[player] = [
            MixedStrategy.wrap(
                player, {s: rat_to_py(vertex.probs[k]) for k, s in enumerate(strategies)}
            )
            for vertex in factor.vertices
        ]
    return NashPolytope(factors, _convert_mspr(polytope.vertices))


def _enummixed_strategy_solve_components_double(
        game: Game, nash_callback: _StrategyCallbackDouble = None
) -> EnumMixedResult:
    data: c_EnumMixedStrategyComponentsResult[float] = (
        EnumMixedStrategySolveComponentsWrapper[double](
            game.game, MakeStrategyCallback[double](nash_callback)
        )
    )
    return EnumMixedResult(
        game=game, rational=False, use_strategic=True,
        equilibria=_convert_mspd(data.result.equilibria),
        success=data.result.success,
        components=[
            NashComponent([_convert_polytope_d(game, polytope)
                           for polytope in component.polytopes])
            for component in data.components
        ],
    )


def _enummixed_strategy_solve_components_rational(
        game: Game, nash_callback: _StrategyCallbackRational = None
) -> EnumMixedResult:
    data: c_EnumMixedStrategyComponentsResult[c_Rational] = (
        EnumMixedStrategySolveComponentsWrapper[c_Rational](
            game.game, MakeStrategyCallback[c_Rational](nash_callback)
        )
    )
    return EnumMixedResult(
        game=game, rational=True, use_strategic=True,
        equilibria=_convert_mspr(data.result.equilibria),
        success=data.result.success,
        components=[
            NashComponent([_convert_polytope_r(game, polytope)
                           for polytope in component.polytopes])
            for component in data.components
        ],
    )


def _lcp_behavior_solve_double(
        game: Game, nash_callback: _BehaviorCallbackDouble = None
) -> LcpBehaviorResult:
    result: c_LcpBehaviorResult[float] = LcpBehaviorSolve[double](
        game.game, MakeBehaviorCallback[double](nash_callback)
    )
    return LcpBehaviorResult(
        game=game, rational=False, use_strategic=False,
        equilibrium=_convert_mbp_opt_d(result.equilibrium), success=result.success,
    )


def _lcp_behavior_solve_rational(
        game: Game, nash_callback: _BehaviorCallbackRational = None
) -> LcpBehaviorResult:
    result: c_LcpBehaviorResult[c_Rational] = LcpBehaviorSolve[c_Rational](
        game.game, MakeBehaviorCallback[c_Rational](nash_callback)
    )
    return LcpBehaviorResult(
        game=game, rational=True, use_strategic=False,
        equilibrium=_convert_mbp_opt_r(result.equilibrium), success=result.success,
    )


def _lcp_strategy_solve_double(
        game: Game, stop_after: int | None, max_depth: int,
        nash_callback: _StrategyCallbackDouble = None
) -> LcpStrategyResult:
    cdef optional[size_t] c_stop_after
    if stop_after is not None:
        c_stop_after = <size_t>stop_after
    result: c_LcpStrategyResult[float] = LcpStrategySolve[double](
        game.game, c_stop_after, max_depth, MakeStrategyCallback[double](nash_callback)
    )
    return LcpStrategyResult(
        game=game, rational=False, use_strategic=True,
        stop_after=stop_after, max_depth=max_depth or None,
        equilibria=_convert_mspd(result.equilibria), success=result.success,
    )


def _lcp_strategy_solve_rational(
        game: Game, stop_after: int | None, max_depth: int,
        nash_callback: _StrategyCallbackRational = None
) -> LcpStrategyResult:
    cdef optional[size_t] c_stop_after
    if stop_after is not None:
        c_stop_after = <size_t>stop_after
    result: c_LcpStrategyResult[c_Rational] = LcpStrategySolve[c_Rational](
        game.game, c_stop_after, max_depth, MakeStrategyCallback[c_Rational](nash_callback)
    )
    return LcpStrategyResult(
        game=game, rational=True, use_strategic=True,
        stop_after=stop_after, max_depth=max_depth or None,
        equilibria=_convert_mspr(result.equilibria), success=result.success,
    )


def _lp_behavior_solve_double(
        game: Game, nash_callback: _BehaviorCallbackDouble = None
) -> LpResult:
    result: c_LpBehaviorResult[float] = LpBehaviorSolve[double](
        game.game, MakeBehaviorCallback[double](nash_callback)
    )
    return LpResult(
        game=game, rational=False, use_strategic=False,
        equilibrium=_convert_mbp_opt_d(result.equilibrium), success=result.success,
    )


def _lp_behavior_solve_rational(
        game: Game, nash_callback: _BehaviorCallbackRational = None
) -> LpResult:
    result: c_LpBehaviorResult[c_Rational] = LpBehaviorSolve[c_Rational](
        game.game, MakeBehaviorCallback[c_Rational](nash_callback)
    )
    return LpResult(
        game=game, rational=True, use_strategic=False,
        equilibrium=_convert_mbp_opt_r(result.equilibrium), success=result.success,
    )


def _lp_strategy_solve_double(
        game: Game, nash_callback: _StrategyCallbackDouble = None
) -> LpResult:
    result: c_LpStrategyResult[float] = LpStrategySolve[double](
        game.game, MakeStrategyCallback[double](nash_callback)
    )
    return LpResult(
        game=game, rational=False, use_strategic=True,
        equilibrium=_convert_msp_opt_d(result.equilibrium), success=result.success,
    )


def _lp_strategy_solve_rational(
        game: Game, nash_callback: _StrategyCallbackRational = None
) -> LpResult:
    result: c_LpStrategyResult[c_Rational] = LpStrategySolve[c_Rational](
        game.game, MakeStrategyCallback[c_Rational](nash_callback)
    )
    return LpResult(
        game=game, rational=True, use_strategic=True,
        equilibrium=_convert_msp_opt_r(result.equilibrium), success=result.success,
    )


@cython.cfunc
def _strategic_profile_d(
        profile: object, name: str
) -> shared_ptr[c_MixedStrategyProfile[float]]:
    """The C++ floating-point strategic profile behind a `MixedStrategyProfileDouble` or a
    `BAGGMixedBehaviorProfileDouble`."""
    if isinstance(profile, BAGGMixedBehaviorProfileDouble):
        return cython.cast(BAGGMixedBehaviorProfileDouble, profile).profile
    if isinstance(profile, MixedStrategyProfileDouble):
        return cython.cast(MixedStrategyProfileDouble, profile).profile
    raise TypeError(
        f"{name} must be a MixedStrategyProfileDouble or BAGGMixedBehaviorProfileDouble, "
        f"not {profile.__class__.__name__}"
    )


@cython.cfunc
def _strategic_profile_r(
        profile: object, name: str
) -> shared_ptr[c_MixedStrategyProfile[c_Rational]]:
    """The C++ exact strategic profile behind a `MixedStrategyProfileRational` or a
    `BAGGMixedBehaviorProfileRational`."""
    if isinstance(profile, BAGGMixedBehaviorProfileRational):
        return cython.cast(BAGGMixedBehaviorProfileRational, profile).profile
    if isinstance(profile, MixedStrategyProfileRational):
        return cython.cast(MixedStrategyProfileRational, profile).profile
    raise TypeError(
        f"{name} must be a MixedStrategyProfileRational or BAGGMixedBehaviorProfileRational, "
        f"not {profile.__class__.__name__}"
    )


def _liap_strategy_solve(
        start: _StrategyProfileDouble, maxregret: float, maxiter: int,
        nash_callback: _StrategyCallbackDouble = None, event_callback: _LiapEventCallback = None
) -> LiapResult:
    result: c_LiapStrategyResult = LiapStrategySolve(
        deref(_strategic_profile_d(start, "start")), maxregret, maxiter,
        MakeStrategyCallback[double](nash_callback),
        MakeLiapEventCallback[c_MixedStrategyProfile[double]](event_callback)
    )
    return LiapResult(
        game=start.game, rational=False, use_strategic=True,
        start=start, maxregret=maxregret, maxiter=maxiter,
        equilibrium=_convert_msp_opt_d(result.equilibrium), success=result.success,
        reason=LiapTerminationReason(<int>result.reason),
    )


def _liap_behavior_solve(
        start: MixedBehaviorProfileDouble, maxregret: float, maxiter: int,
        nash_callback: _BehaviorCallbackDouble = None, event_callback: _LiapEventCallback = None
) -> LiapResult:
    result: c_LiapAgentResult = LiapAgentSolve(
        deref(start.profile), maxregret, maxiter,
        MakeBehaviorCallback[double](nash_callback),
        MakeLiapEventCallback[c_MixedBehaviorProfile[double]](event_callback)
    )
    return LiapResult(
        game=start.game, rational=False, use_strategic=False,
        start=start, maxregret=maxregret, maxiter=maxiter,
        equilibrium=_convert_mbp_opt_d(result.equilibrium), success=result.success,
        reason=LiapTerminationReason(<int>result.reason),
    )


def _simpdiv_strategy_solve(
        start: _StrategyProfileRational, maxregret: Rational, gridstep: int, leash: int,
        nash_callback: _StrategyCallbackRational = None,
        event_callback: _SimpdivEventCallback = None
) -> SimpdivResult:
    result: c_SimpdivStrategyResult = SimpdivStrategySolve(
        deref(_strategic_profile_r(start, "start")),
        to_rational(str(maxregret).encode("ascii")), gridstep, leash,
        MakeStrategyCallback[c_Rational](nash_callback), MakeSimpdivEventCallback(event_callback)
    )
    return SimpdivResult(
        game=start.game, rational=True, use_strategic=True,
        start=start, maxregret=maxregret, refine=gridstep, leash=leash or None,
        equilibrium=_convert_msp_opt_r(result.equilibrium), success=result.success,
    )


def _ipa_strategy_solve(
        pert: _StrategyProfileDouble, nash_callback: _StrategyCallbackDouble = None,
        event_callback: _IPAEventCallback = None
) -> IPAResult:
    try:
        result: c_IPAStrategyResult = IPAStrategySolve(
            deref(_strategic_profile_d(pert, "perturbation")),
            MakeStrategyCallback[double](nash_callback), MakeIPAEventCallback(event_callback)
        )
        return IPAResult(
            game=pert.game, rational=False, use_strategic=True,
            perturbation=pert,
            equilibrium=_convert_msp_opt_d(result.equilibrium), success=result.success,
            reason=IPATerminationReason(<int>result.reason),
        )
    except RuntimeError as e:
        if "does not have unique maximizer" in str(e):
            raise ValueError(str(e)) from None
        raise


def _gnm_strategy_solve(
        pert: _StrategyProfileDouble,
        end_lambda: float,
        steps: int,
        local_newton_interval: int,
        local_newton_maxits: int,
        nash_callback: _StrategyCallbackDouble = None,
        event_callback: _GNMEventCallback = None,
) -> GNMResult:
    try:
        result: c_GNMStrategyResult = GNMStrategySolve(
            deref(_strategic_profile_d(pert, "perturbation")), end_lambda, steps,
            local_newton_interval, local_newton_maxits,
            MakeStrategyCallback[double](nash_callback), MakeGNMEventCallback(event_callback)
        )
        return GNMResult(
            game=pert.game, rational=False, use_strategic=True,
            perturbation=pert, end_lambda=end_lambda, steps=steps,
            local_newton_interval=local_newton_interval,
            local_newton_maxits=local_newton_maxits,
            equilibria=_convert_mspd(result.equilibria), success=result.success,
            reason=GNMTerminationReason(<int>result.reason),
        )
    except RuntimeError as e:
        if "does not have unique maximizer" in str(e):
            raise ValueError(str(e)) from None
        raise


def _nashsupport_strategy_solve(
        game: Game
) -> typing.Generator[StrategySupportProfile]:
    generator: shared_ptr[c_PossibleNashStrategySupports] = (
        shared_ptr[c_PossibleNashStrategySupports](
            new c_PossibleNashStrategySupports(game.game)
        )
    )
    result: optional[c_StrategySupportProfile]
    while True:
        result = deref(generator).Next()
        if not result.has_value():
            return
        yield StrategySupportProfile.wrap(make_shared[c_StrategySupportProfile](result.value()))


def _enumpoly_strategy_solve(
        game: Game,
        stop_after: int | None,
        maxregret: float,
        max_rectangles: int,
        nash_callback: _StrategyCallbackDouble = None,
        event_callback: _EnumPolyEventCallback = None,
) -> EnumPolyResult:
    cdef optional[size_t] c_stop_after
    if stop_after is not None:
        c_stop_after = <size_t>stop_after
    result: c_EnumPolyStrategyResult = EnumPolyStrategySolve(
        game.game, c_stop_after, maxregret, max_rectangles,
        MakeStrategyCallback[double](nash_callback),
        MakeEnumPolyEventCallback[c_StrategySupportProfile](event_callback)
    )
    return EnumPolyResult(
        game=game, rational=False, use_strategic=True,
        stop_after=stop_after, maxregret=maxregret, max_rectangles=max_rectangles,
        equilibria=_convert_mspd(result.equilibria), success=result.success,
    )


def _enumpoly_behavior_solve(
        game: Game,
        stop_after: int | None,
        maxregret: float,
        max_rectangles: int,
        nash_callback: _BehaviorCallbackDouble = None,
        event_callback: _EnumPolyEventCallback = None,
) -> EnumPolyResult:
    cdef optional[size_t] c_stop_after
    if stop_after is not None:
        c_stop_after = <size_t>stop_after
    result: c_EnumPolyBehaviorResult = EnumPolyBehaviorSolve(
        game.game, c_stop_after, maxregret, max_rectangles,
        MakeBehaviorCallback[double](nash_callback),
        MakeEnumPolyEventCallback[c_BehaviorSupportProfile](event_callback)
    )
    return EnumPolyResult(
        game=game, rational=False, use_strategic=False,
        stop_after=stop_after, maxregret=maxregret, max_rectangles=max_rectangles,
        equilibria=_convert_mbpd(result.equilibria), success=result.success,
    )


def _logit_strategy_solve(
        game: Game, maxregret: float, first_step: float, max_accel: float,
        event_callback: _LogitEventCallback = None,
) -> LogitResult:
    result: c_LogitStrategyResult = LogitStrategySolveEquilibrium(
        deref(make_shared[c_LogitQREMixedStrategyProfile](game.game)),
        maxregret, first_step, max_accel,
        MakeLogitEventCallback[c_LogitQREMixedStrategyProfile](event_callback)
    )
    return LogitResult(
        game=game, rational=False, use_strategic=True,
        maxregret=maxregret, first_step=first_step, max_accel=max_accel,
        equilibrium=_convert_msp_opt_d(result.equilibrium), success=result.success,
        reason=LogitTerminationReason(<int>result.reason),
        bifurcations=_convert_logit_bifurcations_strategy(result.bifurcations),
        _trace_stats=_convert_trace_stats(result.stats),
    )


def _logit_behavior_solve(
        game: Game, maxregret: float, first_step: float, max_accel: float,
        event_callback: _LogitEventCallback = None,
) -> LogitResult:
    result: c_LogitBehaviorResult = LogitBehaviorSolveEquilibrium(
        deref(make_shared[c_LogitQREMixedBehaviorProfile](game.game)),
        maxregret, first_step, max_accel,
        MakeLogitEventCallback[c_LogitQREMixedBehaviorProfile](event_callback)
    )
    return LogitResult(
        game=game, rational=False, use_strategic=False,
        maxregret=maxregret, first_step=first_step, max_accel=max_accel,
        equilibrium=_convert_mbp_opt_d(result.equilibrium), success=result.success,
        reason=LogitTerminationReason(<int>result.reason),
        bifurcations=_convert_logit_bifurcations_behavior(result.bifurcations),
        _trace_stats=_convert_trace_stats(result.stats),
    )


@cython.cclass
class LogitQREMixedStrategyProfile:
    thisptr = cython.declare(shared_ptr[c_LogitQREMixedStrategyProfile])

    def __init__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        raise ValueError("Cannot create a LogitQREMixedStrategyProfile outside a Game.")

    @staticmethod
    @cython.cfunc
    def wrap(profile: shared_ptr[c_LogitQREMixedStrategyProfile]) -> LogitQREMixedStrategyProfile:
        obj: LogitQREMixedStrategyProfile = (
            LogitQREMixedStrategyProfile.__new__(LogitQREMixedStrategyProfile)
        )
        obj.thisptr = profile
        return obj

    def __repr__(self) -> str:
        return "LogitQREMixedStrategyProfile(lam=%f,profile=%s)" % (self.lam, self.profile)

    def __len__(self) -> int:
        return deref(self.thisptr).size()

    def __getitem__(self, i: cython.int) -> float:
        return deref(self.thisptr).getitem(i+1)

    @property
    def game(self) -> ExtensiveGame | StrategicGame | ActionGraphGame:
        """The game on which this mixed strategy profile is defined."""
        return Game._wrap(deref(self.thisptr).GetGame())

    @property
    def lam(self) -> double:
        """The value of the precision parameter."""
        return deref(self.thisptr).GetLambda()

    @property
    def log_like(self) -> double:
        """The log-likelihood of the data."""
        return deref(self.thisptr).GetLogLike()

    @property
    def profile(self) -> MixedStrategyProfileDouble:
        """The mixed strategy profile."""
        return _wrap_msp_d(
            make_shared[c_MixedStrategyProfile[double]](deref(self.thisptr).GetProfile())
        )


_LogitQREStrategy = LogitQREMixedStrategyProfile | BAGGLogitQREMixedBehaviorProfile


def _logit_strategy_estimate(profile: MixedStrategyProfileDouble,
                             local_max: bool = False,
                             first_step: float = .03,
                             max_accel: float = 1.1,
                             event_callback: _LogitEventCallback = None
                             ) -> LogitQREMixedStrategyProfile:
    """Estimate QRE corresponding to mixed strategy profile using
    maximum likelihood along the principal branch.
    """
    return _wrap_qre_strategy(
        LogitStrategyEstimateWrapper(
            profile.profile, local_max, first_step, max_accel,
            MakeLogitEventCallback[c_LogitQREMixedStrategyProfile](event_callback)
        )
    )


def _logit_strategy_lambda(game: Game,
                           lam: float | list[float],
                           first_step: float = .03,
                           max_accel: float = 1.1,
                           event_callback: _LogitEventCallback = None
                           ) -> tuple[list[_LogitQREStrategy], list[_TracePathStats]]:
    """Compute the first QRE encountered along the principal branch of the strategic
    game corresponding to lambda value `lam`.

    Return a pair of the list of QREs and the list of path-tracing statistics, one per
    value of `lam`.
    """
    try:
        iter(lam)
    except TypeError:
        lam = [lam]
    result: pair[
        stdlist[shared_ptr[c_LogitQREMixedStrategyProfile]], stdvector[c_TracePathStats]
    ] = LogitStrategyAtLambdaWrapper(
        game.game, lam, first_step, max_accel,
        MakeLogitEventCallback[c_LogitQREMixedStrategyProfile](event_callback)
    )
    profiles = [_wrap_qre_strategy(profile) for profile in result.first]
    return profiles, _convert_trace_stats(result.second)


def _logit_strategy_branch(game: Game,
                           maxregret: float,
                           first_step: float,
                           max_accel: float
                           ) -> tuple[list[_LogitQREStrategy], list[_TracePathStats]]:
    """Trace the principal branch of the strategic game.

    Return a pair of the list of QREs along the branch and the list of path-tracing
    statistics.
    """
    result: pair[
        stdlist[c_LogitQREMixedStrategyProfile], stdvector[c_TracePathStats]
    ] = LogitStrategyPrincipalBranchWrapper(game.game, maxregret, first_step, max_accel)
    profiles = [_wrap_qre_strategy(profile)
                for profile in make_list_of_pointer(result.first)]
    return profiles, _convert_trace_stats(result.second)


@cython.cclass
class LogitQREMixedBehaviorProfile:
    thisptr = cython.declare(shared_ptr[c_LogitQREMixedBehaviorProfile])

    def __init__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        raise ValueError("Cannot create a LogitQREMixedBehaviorProfile outside a Game.")

    @staticmethod
    @cython.cfunc
    def wrap(profile: shared_ptr[c_LogitQREMixedBehaviorProfile]) -> LogitQREMixedBehaviorProfile:
        obj: LogitQREMixedBehaviorProfile = (
            LogitQREMixedBehaviorProfile.__new__(LogitQREMixedBehaviorProfile)
        )
        obj.thisptr = profile
        return obj

    def __repr__(self) -> str:
        return f"LogitQREMixedBehaviorProfile(lam={self.lam},profile={self.profile})"

    def __len__(self) -> int:
        return deref(self.thisptr).size()

    def __getitem__(self, i: cython.int) -> float:
        return deref(self.thisptr).getitem(i+1)

    @property
    def game(self) -> ExtensiveGame:
        """The game on which this mixed strategy profile is defined."""
        return Game._wrap(deref(self.thisptr).GetGame())

    @property
    def lam(self) -> double:
        """The value of the precision parameter."""
        return deref(self.thisptr).GetLambda()

    @property
    def log_like(self) -> double:
        """The log-likelihood of the data."""
        return deref(self.thisptr).GetLogLike()

    @property
    def profile(self) -> MixedBehaviorProfileDouble:
        """The mixed strategy profile."""
        return MixedBehaviorProfileDouble.wrap(
            make_shared[c_MixedBehaviorProfile[double]](deref(self.thisptr).GetProfile())
        )


def _logit_behavior_estimate(profile: MixedBehaviorProfileDouble,
                             local_max: bool = False,
                             first_step: float = .03,
                             max_accel: float = 1.1,
                             event_callback: _LogitEventCallback = None
                             ) -> LogitQREMixedBehaviorProfile:
    """Estimate QRE corresponding to mixed behavior profile using
    maximum likelihood along the principal branch.
    """
    return LogitQREMixedBehaviorProfile.wrap(
        LogitBehaviorEstimateWrapper(
            profile.profile, local_max, first_step, max_accel,
            MakeLogitEventCallback[c_LogitQREMixedBehaviorProfile](event_callback)
        )
    )


def _logit_behavior_lambda(game: Game,
                           lam: float | list[float],
                           first_step: float = .03,
                           max_accel: float = 1.1,
                           event_callback: _LogitEventCallback = None
                           ) -> tuple[list[LogitQREMixedBehaviorProfile], list[_TracePathStats]]:
    """Compute the first QRE encountered along the principal branch of the extensive
    game corresponding to lambda value `lam`.

    Return a pair of the list of QREs and the list of path-tracing statistics, one per
    value of `lam`.
    """
    try:
        iter(lam)
    except TypeError:
        lam = [lam]
    result: pair[
        stdlist[shared_ptr[c_LogitQREMixedBehaviorProfile]], stdvector[c_TracePathStats]
    ] = LogitBehaviorAtLambdaWrapper(
        game.game, lam, first_step, max_accel,
        MakeLogitEventCallback[c_LogitQREMixedBehaviorProfile](event_callback)
    )
    profiles = [LogitQREMixedBehaviorProfile.wrap(profile) for profile in result.first]
    return profiles, _convert_trace_stats(result.second)


def _logit_behavior_branch(game: Game,
                           maxregret: float,
                           first_step: float,
                           max_accel: float
                           ) -> tuple[list[LogitQREMixedBehaviorProfile], list[_TracePathStats]]:
    """Trace the principal branch of the extensive game.

    Return a pair of the list of QREs along the branch and the list of path-tracing
    statistics.
    """
    result: pair[
        stdlist[c_LogitQREMixedBehaviorProfile], stdvector[c_TracePathStats]
    ] = LogitBehaviorPrincipalBranchWrapper(game.game, maxregret, first_step, max_accel)
    profiles = [LogitQREMixedBehaviorProfile.wrap(profile)
                for profile in make_list_of_pointer(result.first)]
    return profiles, _convert_trace_stats(result.second)


def _hp_strategy_solve(
        prior: _StrategyProfileDouble,
        maxregret: float,
        event_callback: _HPEventCallback = None,
) -> HPResult:
    result: c_HPStrategyResult = HPStrategySolve(
        deref(_strategic_profile_d(prior, "prior")), maxregret, MakeStrategyCallback[double](None),
        MakeHPEventCallback(event_callback)
    )
    return HPResult(
        game=prior.game, rational=False, use_strategic=True,
        prior=prior, maxregret=maxregret,
        equilibrium=_convert_msp_opt_d(result.equilibrium), success=result.success,
        reason=HPTerminationReason(<int>result.reason),
        _trace_stats=_convert_trace_stats(result.stats, ("trace", "polish")),
    )
