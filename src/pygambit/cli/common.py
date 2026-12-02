#
# This file is part of Gambit
# Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
#
# FILE: src/pygambit/cli/common.py
# Infrastructure shared by Gambit's command-line tools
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
"""Infrastructure shared by Gambit's command-line tools."""

from __future__ import annotations

import csv
import functools
import io
import pathlib
import sys
import typing

import click
import numpy as np

import pygambit as gbt
import pygambit.util as util

AnyProfile: typing.TypeAlias = (
    gbt.MixedStrategyProfile | gbt.MixedBehaviorProfile | gbt.BAGGMixedBehaviorProfile
)

_GAME_FORMATS = (
    ("NFG", gbt.read_nfg),
    ("EFG", gbt.read_efg),
    ("#AGG", gbt.read_agg),
    ("#BAGG", gbt.read_bagg),
)


def _gambit_version() -> str:
    """The Gambit version string, in the same (not necessarily PEP 440-normalized)
    form as the C++ tools' ``VERSION`` macro, which is taken verbatim from
    `build_support/GAMBIT_VERSION`.
    """
    version_file = pathlib.Path(__file__).parents[3] / "build_support/GAMBIT_VERSION"
    if version_file.exists():
        return version_file.read_text().strip()
    return gbt.__version__


def open_game_file(path: str | None, prog_name: str) -> typing.BinaryIO:
    """Open `path` for reading, or return standard input if `path` is `None` or
    `"-"`.  A failure to open the file is reported the way the C++ tools' call to
    `perror()` does, and exits with status 1.
    """
    if path is None or path == "-":
        return sys.stdin.buffer
    try:
        return open(path, "rb")
    except OSError as exc:
        click.echo(f"{prog_name}: {path}: {exc.strerror}", err=True)
        sys.exit(1)


def read_game(source: typing.BinaryIO) -> gbt.Game:
    """Read a game from an open file (or standard input), auto-detecting its file
    format the way the underlying C++ tools' ``ReadGame()`` does: first as a
    ``.gbt`` workspace, and, failing that, by the leading token of the
    file, which identifies it as an NFG, EFG, AGG, or BAGG representation.
    """
    data = source.read()
    if isinstance(data, str):
        data = data.encode("utf-8")
    if not data.strip():
        raise ValueError("Empty file or string provided")
    try:
        return gbt.read_gbt(io.BytesIO(data))
    except Exception:
        pass
    text = data.decode("utf-8", errors="replace").lstrip()
    for tag, reader in _GAME_FORMATS:
        if text.startswith(tag):
            try:
                return reader(io.BytesIO(data))
            except Exception as exc:
                raise ValueError(f"Parse error in game file: {exc}") from None
    raise ValueError("Unrecognized file format")


def print_banner(description: str, extra_lines: tuple[str, ...] = ()) -> None:
    """Print the standard Gambit command-line tool banner to standard error.  Some
    tools (`gambit-gnm`, `gambit-ipa`) insert additional lines, such as a Gametracer
    credit, between the description and the Gambit version line; pass those as
    `extra_lines`.
    """
    click.echo(description, err=True)
    for line in extra_lines:
        click.echo(line, err=True)
    click.echo(
        f"Gambit version {_gambit_version()}, Copyright (C) 1994-2026, The Gambit Project",
        err=True,
    )
    click.echo("This is free software, distributed under the GNU GPL", err=True)
    click.echo(err=True)


def load_game(
    quiet: bool,
    description: str,
    file: str | None,
    prog_name: str,
    extra_lines: tuple[str, ...] = (),
) -> gbt.Game:
    """Standard tool startup, shared by every `gambit-*` CLI tool's `main()`: print
    the banner (see `print_banner`) unless `quiet`, then read the game from `file`
    (or standard input).
    """
    if not quiet:
        print_banner(description, extra_lines)
    return read_game(open_game_file(file, prog_name))


def version_option(
    description: str, extra_lines: tuple[str, ...] = ()
) -> typing.Callable[[typing.Callable[..., typing.Any]], typing.Callable[..., typing.Any]]:
    """A ``-v``/``--version`` option which prints the tool's banner and exits,
    matching the behavior of the C++ command-line tools.  See `print_banner` for
    the meaning of `extra_lines`.
    """

    def callback(ctx: click.Context, _param: click.Parameter, value: bool) -> None:
        if not value or ctx.resilient_parsing:
            return
        print_banner(description, extra_lines)
        ctx.exit(0)

    return click.option(
        "-v",
        "--version",
        is_flag=True,
        expose_value=False,
        is_eager=True,
        callback=callback,
        help="print version information",
    )


def handle_errors(f: typing.Callable[..., typing.Any]) -> typing.Callable[..., typing.Any]:
    """Decorator which reports errors the way the C++ command-line tools do:
    a message on standard error and exit code 1, instead of a Python traceback.
    """

    @functools.wraps(f)
    def wrapper(*args: typing.Any, **kwargs: typing.Any) -> None:
        try:
            f(*args, **kwargs)
        except (ValueError, RuntimeError, OSError) as exc:
            click.echo(f"Error: {exc}", err=True)
            sys.exit(1)

    return wrapper


def validate_stop_after(
    ctx: click.Context, param: click.Parameter, value: str | None
) -> int | None:
    """A click callback for a ``-e``/``stop_after``-style option: validates that `value`
    is a positive integer, matching the C++ tools' `std::from_chars`-based validation,
    reporting the same error text and exiting immediately (before the tool's banner)
    on failure.
    """
    if value is None:
        return None
    if not value.isdigit() or int(value) == 0:
        click.echo(f"Error: -e argument must be a positive integer; got '{value}'.", err=True)
        sys.exit(1)
    return int(value)


def format_value(
    value: gbt.Rational | float,
    decimals: int,
    fixed: bool = True,
    as_float: bool = False,
) -> str:
    """Format a probability or payoff value the way the C++ tools do: exactly, for a
    `Rational`, or, for a float, fixed-point with `decimals` digits after the point
    (`fixed=True`, matching `MixedStrategyProfileCSVRenderer`/`MixedBehaviorProfileCSVRenderer`),
    or with `decimals` significant digits, trimmed of trailing zeroes and switching to
    scientific notation as needed (`fixed=False`, matching `gambit-logit`'s own
    `PrintProfile`, which explicitly unsets `std::ios::fixed` before printing profile
    values).  If `as_float` is True, a `Rational` is first converted to a float and
    formatted the same way as a float would be, matching `gambit-simpdiv`'s
    `MixedStrategyCSVAsFloatRenderer`.
    """
    if isinstance(value, gbt.Rational) and not as_float:
        return str(value)
    value = float(value)
    return f"{value:.{decimals}f}" if fixed else f"{value:.{decimals}g}"


def render_profile_csv(
    profile: AnyProfile,
    label: str,
    decimals: int,
    fixed: bool = True,
    as_float: bool = False,
) -> str:
    """Render a strategy or behavior profile as a single comma-separated line,
    tagged with `label`, matching `MixedStrategyProfileCSVRenderer` and
    `MixedBehaviorProfileCSVRenderer` in the C++ tools.  See `format_value` for
    the meaning of `fixed` and `as_float`.
    """
    values: list[float | gbt.Rational]
    if isinstance(profile, gbt.MixedBehaviorProfile | gbt.BAGGMixedBehaviorProfile):
        values = [
            prob
            for player in profile.game.get_players()
            for _infoset, action in profile[player]
            for _label, prob in action
        ]
    else:
        values = [
            prob for player in profile.game.get_players() for _label, prob in profile[player]
        ]
    return ",".join([label, *(format_value(v, decimals, fixed, as_float) for v in values)])


def render_support_csv(
    support: gbt.StrategySupportProfile | gbt.BehaviorSupportProfile,
    label: str,
) -> str:
    """Render a strategy or behavior support profile as a single comma-separated line,
    tagged with `label`: one field per player (strategy support) or per information set
    (behavior support), each field a string of `1`/`0` digits marking membership in the
    support, matching `gambit-enumpoly`'s own `PrintSupport`.
    """
    if isinstance(support, gbt.BehaviorSupportProfile):
        fields = [
            "".join(
                "1" if action in action_support else "0"
                for action in support.game.get_actions(gbt.H.path(*history.actions))
            )
            for player in support.game.get_players()
            for history, action_support in zip(
                support.game.get_infosets(player),
                support[player],
                strict=True
            )
        ]
    else:
        fields = [
            "".join(
                "1" if strategy in support[player] else "0"
                for strategy in support.game.get_strategies(player)
            )
            for player in support.game.get_players()
        ]
    return ",".join([label, *fields])


def render_profile_detail(
    profile: AnyProfile,
    decimals: int,
    fixed: bool = True,
    as_float: bool = False,
) -> str:
    """Render a strategy or behavior profile as a human-readable description,
    matching `MixedStrategyProfileDetailRenderer` and
    `MixedBehaviorProfileDetailRenderer` in the C++ tools.  See `format_value` for
    the meaning of `fixed` and `as_float`.
    """
    if isinstance(profile, gbt.BAGGMixedBehaviorProfile):
        return _render_bagg_detail(profile, decimals, fixed, as_float)
    if isinstance(profile, gbt.MixedBehaviorProfile):
        return _render_behavior_detail(profile, decimals, fixed, as_float)
    return _render_strategy_detail(profile, decimals, fixed, as_float)


def _render_history(actions: tuple[str, ...]) -> str:
    # Comma-joining alone is ambiguous: action labels may themselves contain commas
    # (or quotes), so e.g. actions "A,B" then "C" and "A" then "B,C" would both render
    # as "A,B,C". CSV quote-when-needed is a standard, already-correct fix for exactly
    # this problem.
    buf = io.StringIO()
    csv.writer(buf, lineterminator="").writerow(actions)
    return buf.getvalue() or "(root)"


def _render_strategy_detail(
    profile: gbt.MixedStrategyProfile, decimals: int, fixed: bool = True, as_float: bool = False
) -> str:
    lines = []
    for player in profile.game.get_players():
        lines.append(f"Strategy profile for {player}:")
        lines.append("Strategy   Prob          Value")
        lines.append("--------   -----------   -----------")
        probs = profile[player]
        values = profile.strategy_values[player]
        for strategy in profile.game.get_strategies(player):
            prob = format_value(probs[strategy], decimals, fixed, as_float)
            value = format_value(values[strategy], decimals, fixed, as_float)
            lines.append(f"{strategy:>8}    {prob:>10}   {value:>11}")
    return "\n".join(lines)


def _render_bagg_detail(
    profile: gbt.BAGGMixedBehaviorProfile,
    decimals: int,
    fixed: bool = True,
    as_float: bool = False,
) -> str:
    lines = []
    action_values = profile.action_values
    for player in profile.game.get_players():
        lines.append(f"Behavior profile for {player}:")
        lines.append("Infoset    Action     Prob          Value")
        lines.append("-------    -------    -----------   -----------")
        values = action_values[player]
        for infoset, mixed_action in profile[player]:
            for action, prob in mixed_action:
                prob_text = format_value(prob, decimals, fixed, as_float)
                value_text = format_value(values[infoset][action], decimals, fixed, as_float)
                lines.append(f"{infoset:>7}    {action:>7}   {prob_text:>11}   {value_text:>11}")
        lines.append("")
    return "\n".join(lines).rstrip("\n")


def _render_behavior_detail(
    profile: gbt.MixedBehaviorProfile, decimals: int, fixed: bool = True, as_float: bool = False
) -> str:
    lines = []
    action_values = profile.action_values
    beliefs = profile.beliefs
    realiz_probs = profile.realiz_probs
    for player in profile.game.get_players():
        lines.append(f"Behavior profile for {player}:")
        lines.append("Infoset    Action     Prob          Value")
        lines.append("-------    -------    -----------   -----------")
        # Numbered by position among the player's information sets -- a compact key
        # matched against the same numbering in the History table below, rather than
        # a description; see that table's own comment.
        for infoset_number, (history, (_, mixed_action)) in enumerate(
            zip(profile.game.get_infosets(player), profile[player], strict=True),
            start=1
        ):
            selector = gbt.H.path(*history.actions)
            values = action_values[selector]
            for action in profile.game.get_actions(selector):
                prob = mixed_action[action]
                value = values[action]
                value_text = (
                    format_value(value, decimals, fixed, as_float) if value is not None else ""
                )
                lines.append(
                    f"{infoset_number:>7}    {action:>7}   "
                    f"{format_value(prob, decimals, fixed, as_float):>11}   {value_text:>11}"
                )
        lines.append("")
        # One row per member of each of the player's information sets, identified by
        # its History (see `_render_history`) rather than an engine-assigned node
        # number: the `Infoset` column is still the same encounter-order index as the
        # table above (a compact key for matching rows across the two tables, not a
        # description -- the first member listed under each infoset number is always
        # its canonical one, so its own History is already visible there for anyone
        # who wants it).
        rows = [
            (infoset_number, _render_history(member.actions), beliefs[member],
             realiz_probs[member])
            for infoset_number, history in enumerate(profile.game.get_infosets(player), start=1)
            for member in profile.game.get_members(gbt.H.path(*history.actions))
        ]
        history_width = max([len("History")] + [len(row[1]) for row in rows])
        lines.append(f"Infoset    {'History':<{history_width}}    Belief        Prob")
        lines.append(f"-------    {'-' * history_width}    -----------   -----------")
        for infoset_number, history_text, belief, realiz in rows:
            belief_text = (
                format_value(belief, decimals, fixed, as_float) if belief is not None else ""
            )
            lines.append(
                f"{infoset_number:>7}    {history_text:<{history_width}}    "
                f"{belief_text:>11}   {format_value(realiz, decimals, fixed, as_float):>11}"
            )
        lines.append("")
    # The probability distribution over plays: not player-specific (unlike the tables
    # above), so printed once for the whole profile rather than once per player.
    plays = [
        (_render_history(play.actions), realiz_probs[play])
        for play in profile.game.get_histories(gbt.H.plays)
    ]
    play_width = max([len("Play")] + [len(text) for text, _ in plays])
    lines.append("Probability distribution over full histories:")
    lines.append(f"{'Play':<{play_width}}    Prob")
    lines.append(f"{'-' * play_width}    -----------")
    for play_text, prob in plays:
        prob_text = format_value(prob, decimals, fixed, as_float)
        lines.append(f"{play_text:<{play_width}}    {prob_text:>11}")
    return "\n".join(lines)


def read_strategy_profiles_csv(
    path: str,
    game: gbt.ExtensiveGame | gbt.StrategicGame | gbt.ActionGraphGame,
) -> list[gbt.MixedStrategyProfileRational]:
    """Read one mixed strategy profile per line from `path`, each a flat comma-separated
    list of probabilities in the same order as a profile's CSV row (excluding any
    leading label), matching the C++ tools' `ReadStrategyProfiles`/`ReadProfiles`.
    Values are parsed as exact rationals; a method which requires floating-point
    starting points converts the result via `~MixedStrategyProfile.as_float`.
    """
    strategies = [
        strategy for player in game.get_players() for strategy in game.get_strategies(player)
    ]
    profiles = []
    for line in pathlib.Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        fields = line.split(",")
        try:
            values = iter([gbt.Rational(fields[i]) for i in range(len(strategies))])
        except (ValueError, IndexError) as exc:
            raise ValueError(f"Error reading strategy profile from '{path}': {exc}") from None
        profile = game.mixed_strategy_profile(rational=True)
        for player in game.get_players():
            profile[player] = {s: next(values) for s in game.get_strategies(player)}
        profiles.append(profile)
    return profiles


class BAGGSlot(typing.NamedTuple):
    """One (player, type) pair of a Bayesian action-graph game and its action labels."""

    player: str
    infoset: str
    actions: list[str]


def bagg_slots(game: gbt.BayesianActionGraphGame) -> list[BAGGSlot]:
    """The player-type slots of a Bayesian action-graph game.

    Parameters
    ----------
    game : BayesianActionGraphGame
        The game to enumerate.

    Returns
    -------
    list of BAGGSlot
        One entry per player and type, in the order a behavior profile lists them.
    """
    profile = game.mixed_behavior_profile()
    return [
        BAGGSlot(
            player,
            infoset,
            [label for label, _prob in profile[player][infoset]],
        )
        for player in game.get_players()
        for infoset in game.get_infosets(player)
    ]


@typing.overload
def read_behavior_profiles_csv(
    path: str, game: gbt.ExtensiveGame
) -> list[gbt.MixedBehaviorProfile]: ...


@typing.overload
def read_behavior_profiles_csv(
    path: str, game: gbt.BayesianActionGraphGame
) -> list[gbt.BAGGMixedBehaviorProfile]: ...


def read_behavior_profiles_csv(
    path: str, game: gbt.ExtensiveGame | gbt.BayesianActionGraphGame
) -> list[typing.Any]:
    """Read one mixed behavior profile per line from `path`, each a flat comma-separated
    list of probabilities in the same order as a profile's CSV row (excluding any
    leading label), matching the C++ tools' `ReadBehaviorProfiles`.  Values are parsed
    as exact rationals; a method which requires floating-point starting points converts
    the result via `~MixedBehaviorProfile.as_float`.
    """
    slots = bagg_slots(game) if isinstance(game, gbt.BayesianActionGraphGame) else []
    if isinstance(game, gbt.BayesianActionGraphGame):
        count = sum(len(slot.actions) for slot in slots)
    else:
        count = sum(
            len(game.get_actions(gbt.H.path(*history.actions)))
            for player in game.get_players()
            for history in game.get_infosets(player)
        )
    profiles: list[gbt.MixedBehaviorProfile | gbt.BAGGMixedBehaviorProfile] = []
    for line in pathlib.Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        fields = line.split(",")
        try:
            values = iter([gbt.Rational(fields[i]) for i in range(count)])
        except (ValueError, IndexError) as exc:
            raise ValueError(f"Error reading behavior profile from '{path}': {exc}") from None
        if isinstance(game, gbt.BayesianActionGraphGame):
            bagg_profile = game.mixed_behavior_profile(rational=True)
            for slot in slots:
                bagg_profile[slot.player, slot.infoset] = {a: next(values) for a in slot.actions}
            profiles.append(bagg_profile)
        else:
            profile = game.mixed_behavior_profile(rational=True)
            for player in game.get_players():
                for history in game.get_infosets(player):
                    selector = gbt.H.path(*history.actions)
                    profile[selector] = {a: next(values) for a in game.get_actions(selector)}
            profiles.append(profile)
    return profiles


def _validate_random_start_options(
    n: int | None, seed: int | None, start_file: str | None
) -> None:
    """Shared validation for the `-n`/`-R`/`-s` starting-point options common to
    gambit-gnm, gambit-ipa, and gambit-liap: `-n` and `-s` are mutually exclusive,
    and `-R` requires `-n`.
    """
    if n is not None and start_file is not None:
        raise ValueError("The -n and -s options are mutually exclusive.")
    if seed is not None and n is None:
        raise ValueError("The -R option requires -n.")


def resolve_starts(
    game: gbt.Game,
    n: int | None,
    seed: int | None,
    start_file: str | None,
    default_count: int = 1,
) -> typing.Sequence[gbt.MixedStrategyProfile | gbt.BAGGMixedBehaviorProfile]:
    """Resolve strategy starting points for a `-n`/`-R`/`-s`-style tool: read from
    `start_file` if given, otherwise `n` uniform-random draws (`default_count` if `n`
    is not given), seeded by `seed`. Shared by gambit-gnm, gambit-ipa, gambit-hp and
    gambit-liap's non-agent form.  For a Bayesian action-graph game, whose profiles are
    behavior profiles over players and types, the starting points are such profiles.
    """
    if isinstance(game, gbt.BayesianActionGraphGame):
        return resolve_behavior_starts(game, n, seed, start_file, default_count)
    game = util.reject_bayesian(game, "resolve_starts")
    _validate_random_start_options(n, seed, start_file)
    if start_file is not None:
        return read_strategy_profiles_csv(start_file, game)
    gen = np.random.default_rng(seed)
    return [
        game.random_strategy_profile(gen=gen) for _ in range(n if n is not None else default_count)
    ]


@typing.overload
def resolve_behavior_starts(
    game: gbt.ExtensiveGame,
    n: int | None,
    seed: int | None,
    start_file: str | None,
    default_count: int = 1,
) -> list[gbt.MixedBehaviorProfile]: ...


@typing.overload
def resolve_behavior_starts(
    game: gbt.BayesianActionGraphGame,
    n: int | None,
    seed: int | None,
    start_file: str | None,
    default_count: int = 1,
) -> list[gbt.BAGGMixedBehaviorProfile]: ...


def resolve_behavior_starts(
    game: gbt.ExtensiveGame | gbt.BayesianActionGraphGame,
    n: int | None,
    seed: int | None,
    start_file: str | None,
    default_count: int = 1,
) -> list[typing.Any]:
    """Behavior-profile counterpart to `resolve_starts`; see there for the
    shared `-n`/`-R`/`-s` semantics. Used by gambit-liap's agent form.
    """
    _validate_random_start_options(n, seed, start_file)
    if start_file is not None:
        return read_behavior_profiles_csv(start_file, game)
    gen = np.random.default_rng(seed)
    return [
        game.random_behavior_profile(gen=gen) for _ in range(n if n is not None else default_count)
    ]
