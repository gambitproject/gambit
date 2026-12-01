#
# This file is part of Gambit
# Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
#
# FILE: src/pygambit/cli/liap.py
# Command-line driver program for Nash equilibrium computation via
# Lyapunov function minimization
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
"""Command-line driver program for Nash equilibrium computation via Lyapunov
function minimization.
"""

from __future__ import annotations

import click

import pygambit as gbt

from .common import (
    AnyProfile,
    handle_errors,
    load_game,
    render_profile_csv,
    render_profile_detail,
    resolve_behavior_starts,
    resolve_starts,
    version_option,
)

DESCRIPTION = "Compute Nash equilibria by minimizing the Lyapunov function"
PROG_NAME = "gambit-liap"

_DEFAULT_TRIES = 10


@click.command(
    context_settings={"help_option_names": ["-h", "--help"]},
    help=(
        f"{DESCRIPTION}.\n\n"
        "Reads a game from FILE, or from standard input if FILE is not specified. "
        "With no options, attempts to compute an equilibrium from randomly "
        "generated starting points."
    ),
)
@click.argument("file", required=False, default=None)
@click.option("-A", "--agent", is_flag=True, help="compute agent form equilibria")
@click.option(
    "-d",
    "decimals",
    default=6,
    show_default=True,
    type=int,
    help="print probabilities with DECIMALS digits",
)
@click.option(
    "-n",
    "n_tries",
    type=int,
    default=None,
    help="number of starting points to generate randomly (mutually exclusive with -s)",
)
@click.option(
    "-R",
    "seed",
    type=int,
    default=None,
    help="seed the random number generator used to generate starting points "
    "(default is to seed from system entropy); requires -n",
)
@click.option(
    "-i",
    "maxiter",
    default=1000,
    show_default=True,
    type=int,
    help="maximum number of iterations per point",
)
@click.option(
    "-m",
    "maxregret",
    default=1.0e-4,
    show_default=True,
    type=float,
    help="maximum regret acceptable as a proportion of the range of payoffs in the game",
)
@click.option(
    "-s",
    "start_file",
    type=str,
    default=None,
    help="file containing starting points (mutually exclusive with -n)",
)
@click.option("-D", "--detail", is_flag=True, help="print detailed information about equilibria")
@click.option("-q", "--quiet", is_flag=True, help="quiet mode (suppresses banner)")
@click.option(
    "-V",
    "--verbose",
    is_flag=True,
    help="verbose mode (shows intermediate output); default is to only show equilibria",
)
@version_option(DESCRIPTION)
@handle_errors
def main(
    file: str | None,
    agent: bool,
    decimals: int,
    n_tries: int | None,
    seed: int | None,
    maxiter: int,
    maxregret: float,
    start_file: str | None,
    detail: bool,
    quiet: bool,
    verbose: bool,
) -> None:
    game = load_game(quiet, DESCRIPTION, file, PROG_NAME)

    def render(profile: AnyProfile, label: str = "NE") -> None:
        if detail:
            click.echo(render_profile_detail(profile, decimals))
        else:
            click.echo(render_profile_csv(profile, label, decimals))

    def render_event(event: gbt.LiapStartEvent | gbt.LiapEndEvent) -> None:
        if not verbose:
            return
        if isinstance(event, gbt.LiapStartEvent):
            render(event.profile, "start")
        elif isinstance(event, gbt.LiapEndEvent):
            render(event.profile, "end")

    if agent and isinstance(game, gbt.ExtensiveGame):
        behavior_starts = resolve_behavior_starts(game, n_tries, seed, start_file, _DEFAULT_TRIES)
        for behavior_start in behavior_starts:
            gbt.nash.liap_agent_solve(
                behavior_start,
                maxregret=maxregret,
                maxiter=maxiter,
                nash_callback=render,
                event_callback=render_event,
            )
    else:
        starts = resolve_starts(game, n_tries, seed, start_file, _DEFAULT_TRIES)
        for start in starts:
            gbt.nash.liap_solve(
                start,
                maxregret=maxregret,
                maxiter=maxiter,
                nash_callback=render,
                event_callback=render_event,
            )


if __name__ == "__main__":
    main()
