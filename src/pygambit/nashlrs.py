"""Interface to external standalone tool lrsnash.
"""

from __future__ import annotations

import itertools
import pathlib
import subprocess

import pygambit as gbt
import pygambit.gambit as libgbt
import pygambit.util as util


def _generate_lrs_input(
    game: libgbt.ExtensiveGame | libgbt.StrategicGame | libgbt.ActionGraphGame,
) -> str:
    p1, p2 = game.get_players()
    s1 = game.get_strategies(p1)
    s2 = game.get_strategies(p2)
    s = f"{len(s1)} {len(s2)}\n\n"
    for st1 in s1:
        s += " ".join(
            str(game.get_payoffs({p1: st1, p2: st2})[p1])
            for st2 in s2
        ) + "\n"
    s += "\n"
    for st1 in s1:
        s += " ".join(
            str(game.get_payoffs({p1: st1, p2: st2})[p2])
            for st2 in s2
        ) + "\n"
    return s


def _parse_lrs_output(
    game: libgbt.ExtensiveGame | libgbt.StrategicGame | libgbt.ActionGraphGame,
    txt: str,
) -> list[gbt.MixedStrategyProfileRational]:
    data = "\n".join([x for x in txt.splitlines() if not x.startswith("*")]).strip()
    eqa = []
    for component in data.split("\n\n"):
        profiles: dict[str, list[list[gbt.Rational]]] = {"1": [], "2": []}
        for line in component.strip().splitlines():
            profiles[line[0]].append([gbt.Rational(x) for x in line[1:].strip().split()[:-1]])
        for p1, p2 in itertools.product(profiles["1"], profiles["2"]):
            eqa.append(game.mixed_strategy_profile([p1, p2], rational=True))
    return eqa


def lrsnash_solve(game: gbt.Game,
                  lrsnash_path: pathlib.Path | str) -> list[gbt.MixedStrategyProfileRational]:
    game = util.reject_bayesian(game, "lrsnash_solve")
    if len(game.get_players()) != 2:
        raise RuntimeError("Method only valid for two-player games.")
    with util.make_temporary(_generate_lrs_input(game)) as infn:
        result = subprocess.run([lrsnash_path, infn], encoding="utf-8",
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if result.returncode != 0:
            raise ValueError(f"PHC run failed with return code {result.returncode}")
        return _parse_lrs_output(game, result.stdout)
