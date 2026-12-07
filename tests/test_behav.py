import time
import typing
from itertools import product

import pytest

import pygambit as gbt

from . import games

TOL = 1e-13  # tolerance for floating point assertions
ZERO = gbt.Rational(0)  # tolerance for rational assertions


def _set_action_probs(profile: gbt.MixedBehaviorProfile, probs: list, rational_flag: bool):
    """Set the action probabilities in a behavior profile called ```profile``` according to a
    list with probabilities in the order of ```profile.game.actions``` (grouped by information
    set, matching how ```game.actions``` itself is ordered).
    """
    convert = (lambda p: gbt.Rational(p)) if rational_flag else (lambda p: p)
    probs_iter = iter(probs)
    game = profile.game
    for infoset in games.all_infosets(game):
        selector = gbt.H.path(*infoset.actions)
        profile[selector] = {
            a: convert(next(probs_iter)) for a in game.get_actions(selector)
        }


def _infoset_history(game: gbt.Game, label: str) -> tuple:
    """The History of the representative member of the infoset historically
    identified by `label`, matching the removed `Infoset`'s by-label lookup."""
    return games._INFOSET_LABEL_HISTORIES[(game.title, label)]


def _member_selector(game: gbt.Game, label: str) -> gbt.Selector:
    """A `Selector` for some member of the infoset historically identified by
    `label` -- not necessarily the representative one, so profile indexing is
    verified to work from any member, not just the canonical one."""
    history = _infoset_history(game, label)
    member = next(iter(game.get_members(gbt.H.path(*history))))
    return gbt.H.path(*member.actions)


@pytest.mark.parametrize(
    "game,rational_flag,payoffs",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False, (3.0, 3.0, 3.25)),
        (games.read_from_file("profiles/three_player_reference.efg"), True, (3, 3, "13/4")),
        (games.create_stripped_down_poker_efg(), False, (-0.25, 0.25)),
        (games.create_stripped_down_poker_efg(), True, ("-1/4", "1/4")),
    ],
)
def test_payoffs_reference(game: gbt.Game, rational_flag: bool, payoffs: tuple):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for payoff, player in zip(payoffs, game.get_players(), strict=True):
        payoff = gbt.Rational(payoff) if rational_flag else payoff
        assert profile.payoffs[player] == payoff


@pytest.mark.parametrize(
    "game,player_label,infoset_label,action_label,prob,rational_flag",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            "U1",
            0.5,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            "D1",
            0.5,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            "U2",
            0.5,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            "D2",
            0.5,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            "U3",
            0.5,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            "D3",
            0.5,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            "U1",
            "1/2",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            "D1",
            "1/2",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            "U2",
            "1/2",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            "D2",
            "1/2",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            "U3",
            "1/2",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            "D3",
            "1/2",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            "Bet",
            0.5,
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            "Fold",
            0.5,
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            "Bet",
            0.5,
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            "Fold",
            0.5,
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            "Call",
            0.5,
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            "Fold",
            0.5,
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            "Bet",
            "1/2",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            "Fold",
            "1/2",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            "Bet",
            "1/2",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            "Fold",
            "1/2",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            "Call",
            "1/2",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            "Fold",
            "1/2",
            True,
        ),
    ],
)
def test_profile_indexing_by_player_infoset_action_reference(
    game: gbt.Game,
    player_label: str,
    infoset_label: str,
    action_label: str,
    prob: str | float,
    rational_flag: bool,
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    history = _infoset_history(game, infoset_label)
    assert game.get_player(gbt.H.path(*history)) == player_label
    prob = gbt.Rational(prob) if rational_flag else prob
    assert profile[_member_selector(game, infoset_label)][action_label] == prob


@pytest.mark.parametrize(
    "game,player_label,infoset_label,probs,rational_flag",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            [0.5, 0.5],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            [0.5, 0.5],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            [0.5, 0.5],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            ["1/2", "1/2"],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            ["1/2", "1/2"],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            ["1/2", "1/2"],
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            [0.5, 0.5],
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            [0.5, 0.5],
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            [0.5, 0.5],
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            ["1/2", "1/2"],
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            ["1/2", "1/2"],
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            ["1/2", "1/2"],
            True,
        ),
    ],
)
def test_profile_indexing_by_selector_reference(
    game: gbt.Game, player_label: str, infoset_label: str, probs: list, rational_flag: bool
):
    """profile[selector] and profile[player_label][selector] resolve to the same
    MixedAction."""
    profile = game.mixed_behavior_profile(rational=rational_flag)
    history = _infoset_history(game, infoset_label)
    assert game.get_player(gbt.H.path(*history)) == player_label
    selector = _member_selector(game, infoset_label)
    probs = [gbt.Rational(prob) for prob in probs] if rational_flag else probs
    expected = dict(zip(game.get_actions(gbt.H.path(*history)), probs, strict=True))
    assert profile[player_label][selector] == expected
    assert profile[selector] == expected


@pytest.mark.parametrize(
    "game,player_label,other_player_label",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), "Player 1", "Player 2"),
        (games.create_stripped_down_poker_efg(), "Professor", "Student"),
    ],
)
def test_behavior_indexing_rejects_selector_from_different_player(
    game: gbt.Game, player_label: str, other_player_label: str
):
    """MixedBehavior rejects a Selector whose information set belongs to a
    different player than the one being indexed.
    """
    profile = game.mixed_behavior_profile()
    other_infoset = games.player_infosets(game, other_player_label)[0]
    other_selector = gbt.H.path(*other_infoset.actions)
    with pytest.raises(gbt.MismatchError):
        profile[player_label][other_selector]


@pytest.mark.parametrize(
    "game,player_label,behav_data,rational_flag",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            [[0.5, 0.5]],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            [[0.5, 0.5]],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            [[0.5, 0.5]],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            [["1/2", "1/2"]],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            [["1/2", "1/2"]],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            [["1/2", "1/2"]],
            True,
        ),
        (games.create_stripped_down_poker_efg(), "Professor", [[0.5, 0.5], [0.5, 0.5]], False),
        (games.create_stripped_down_poker_efg(), "Student", [[0.5, 0.5]], False),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            [["1/2", "1/2"], ["1/2", "1/2"]],
            True,
        ),
        (games.create_stripped_down_poker_efg(), "Student", [["1/2", "1/2"]], True),
    ],
)
def test_profile_indexing_by_player_label_reference(
    game: gbt.Game, player_label: str, behav_data: list, rational_flag: bool
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    if rational_flag:
        behav_data = [[gbt.Rational(prob) for prob in probs] for probs in behav_data]
    expected = [
        dict(zip(game.get_actions(gbt.H.path(*infoset.actions)), probs, strict=True))
        for infoset, probs in zip(
            games.player_infosets(game, player_label), behav_data, strict=True
        )
    ]
    assert profile[player_label] == expected


@pytest.mark.parametrize(
    "game,infoset_label,action_label,prob,rational_flag",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 1:1",
            "U1",
            0.72,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 1:1",
            "D1",
            0.28,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 2:1",
            "U2",
            0.42,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 2:1",
            "D2",
            0.58,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 3:1",
            "U3",
            0.02,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 3:1",
            "D3",
            0.98,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 1:1",
            "U1",
            "2/9",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 1:1",
            "D1",
            "7/9",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 2:1",
            "U2",
            "4/13",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 2:1",
            "D2",
            "9/13",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 3:1",
            "U3",
            "1/98",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Infoset 3:1",
            "D3",
            "97/98",
            True,
        ),
        (games.create_stripped_down_poker_efg(), "Professor has King", "Bet", 0.1, False),
        (games.create_stripped_down_poker_efg(), "Professor has King", "Fold", 0.2, False),
        (games.create_stripped_down_poker_efg(), "Professor has Queen", "Bet", 0.3, False),
        (games.create_stripped_down_poker_efg(), "Professor has Queen", "Fold", 0.4, False),
        (games.create_stripped_down_poker_efg(), "Student's response", "Call", 0.5, False),
        (games.create_stripped_down_poker_efg(), "Student's response", "Fold", 0.6, False),
        (games.create_stripped_down_poker_efg(), "Professor has King", "Bet", "1/10", True),
        (games.create_stripped_down_poker_efg(), "Professor has King", "Fold", "2/10", True),
        (games.create_stripped_down_poker_efg(), "Professor has Queen", "Bet", "3/10", True),
        (games.create_stripped_down_poker_efg(), "Professor has Queen", "Fold", "4/10", True),
        (games.create_stripped_down_poker_efg(), "Student's response", "Call", "5/10", True),
        (games.create_stripped_down_poker_efg(), "Student's response", "Fold", "6/10", True),
    ],
)
def test_set_probabilities_action(
    game: gbt.Game, infoset_label: str, action_label: str, prob: str | float, rational_flag: bool
):
    """A sparse one-action distribution leaves the infoset's other actions at weight zero."""
    profile = game.mixed_behavior_profile(rational=rational_flag)
    prob = gbt.Rational(prob) if rational_flag else prob
    selector = _member_selector(game, infoset_label)
    profile[selector] = {action_label: prob}
    assert profile[selector][action_label] == prob


@pytest.mark.parametrize(
    "game,player_label,infoset_label,probs,rational_flag",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            [0.72, 0.28],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            [0.42, 0.58],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            [0.02, 0.98],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            "Infoset 1:1",
            ["7/9", "2/9"],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            "Infoset 2:1",
            ["4/13", "9/13"],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            "Infoset 3:1",
            ["1/98", "97/98"],
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            [0.1, 0.9],
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            [0.2, 0.8],
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            [0.3, 0.7],
            False,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has King",
            ["1/10", "9/10"],
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            "Professor has Queen",
            ["2/10", "8/10"],
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            "Student",
            "Student's response",
            ["3/10", "7/10"],
            True,
        ),
    ],
)
def test_set_probabilities_infoset(
    game: gbt.Game, player_label: str, infoset_label: str, probs: list, rational_flag: bool
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    if rational_flag:
        probs = [gbt.Rational(p) for p in probs]
    history = _infoset_history(game, infoset_label)
    assert game.get_player(gbt.H.path(*history)) == player_label
    selector = _member_selector(game, infoset_label)
    expected = dict(zip(game.get_actions(gbt.H.path(*history)), probs, strict=True))
    profile[selector] = expected
    assert profile[selector] == expected


@pytest.mark.parametrize(
    "game,player_label,behav_data,rational_flag",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            [[0.72, 0.28]],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            [[0.42, 0.58]],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            [[0.02, 0.98]],
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 1",
            [["7/9", "2/9"]],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 2",
            [["4/13", "9/13"]],
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            "Player 3",
            [["1/98", "97/98"]],
            True,
        ),
        (games.create_stripped_down_poker_efg(), "Professor", [[0.1, 0.9], [0.5, 0.5]], False),
        (games.create_stripped_down_poker_efg(), "Student", [[0.6, 0.4]], False),
        (
            games.create_stripped_down_poker_efg(),
            "Professor",
            [["1/3", "2/3"], ["1/2", "1/2"]],
            True,
        ),
        (games.create_stripped_down_poker_efg(), "Student", [["2/3", "1/3"]], True),
    ],
)
def test_set_probabilities_player_by_label(
    game: gbt.Game, player_label: str, behav_data: list, rational_flag: bool
):
    """A whole player's behavior is set information-set by information set: there is no
    single-call whole-player setter, since (unlike a whole player's mixed strategy) there
    is no meaningful atomic unit larger than one information set's distribution.
    """
    profile = game.mixed_behavior_profile(rational=rational_flag)
    if rational_flag:
        behav_data = [[gbt.Rational(prob) for prob in probs] for probs in behav_data]
    expected = [
        dict(zip(game.get_actions(gbt.H.path(*infoset.actions)), probs, strict=True))
        for infoset, probs in zip(
            games.player_infosets(game, player_label), behav_data, strict=True
        )
    ]
    for infoset, distribution in zip(
        games.player_infosets(game, player_label), expected, strict=True
    ):
        profile[gbt.H.path(*infoset.actions)] = distribution
    assert profile[player_label] == expected


def _p1_selector(game: gbt.Game) -> gbt.Selector:
    """A Selector for Player 1's first information set."""
    return gbt.H.path(*games.player_infosets(game, "Player 1")[0].actions)


def test_behavior_setitem_allows_sparse_distribution():
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    selector = _p1_selector(game)
    profile[selector] = {"U1": 1}
    assert profile[selector] == {"U1": 1, "D1": 0}


def test_set_mixed_action_sparse_matches_setitem():
    game = games.read_from_file("profiles/three_player_reference.efg")
    selector = _p1_selector(game)
    sparse_profile = game.mixed_behavior_profile()
    sparse_profile.set_mixed_action(selector, {"U1": 1}, sparse=True)
    setitem_profile = game.mixed_behavior_profile()
    setitem_profile[selector] = {"U1": 1}
    assert sparse_profile[selector] == setitem_profile[selector]


def test_set_mixed_action_defaults_to_requiring_every_label():
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    selector = _p1_selector(game)
    with pytest.raises(ValueError, match="exactly one weight"):
        profile.set_mixed_action(selector, {"U1": 1})


@pytest.mark.parametrize("sparse", [False, True])
def test_setitem_and_set_mixed_action_reject_unknown_action_label(sparse: bool):
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    selector = _p1_selector(game)
    with pytest.raises(ValueError, match="not an action label"):
        profile.set_mixed_action(selector, {"not-an-action": 1}, sparse=sparse)
    with pytest.raises(ValueError, match="not an action label"):
        profile[selector] = {"not-an-action": 1}


def test_behavior_setitem_empty_distribution_is_all_zero_error():
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    selector = _p1_selector(game)
    with pytest.raises(ValueError, match="zero"):
        profile[selector] = {}


@pytest.mark.parametrize("sparse", [False, True])
def test_setitem_and_set_mixed_action_reject_non_mapping(sparse: bool):
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    selector = _p1_selector(game)
    with pytest.raises(TypeError, match="Mapping"):
        profile.set_mixed_action(selector, [1, 0], sparse=sparse)
    with pytest.raises(TypeError, match="Mapping"):
        profile[selector] = [1, 0]


@pytest.mark.parametrize("sparse", [False, True])
def test_setitem_and_set_mixed_action_reject_uncoercible_weight(sparse: bool):
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    selector = _p1_selector(game)
    full_distribution = {"U1": "abc", "D1": 0}
    with pytest.raises(ValueError, match="convert"):
        profile.set_mixed_action(selector, full_distribution, sparse=sparse)
    with pytest.raises(ValueError, match="convert"):
        profile[selector] = full_distribution


def test_behavior_setitem_sparse_rejects_negative_weight():
    """Negativity is checked even for weights given under a sparse distribution."""
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    selector = _p1_selector(game)
    with pytest.raises(ValueError, match="negative"):
        profile[selector] = {"U1": -1}


@pytest.mark.parametrize("sparse", [False, True])
def test_behavior_indexing_rejects_history(sparse: bool):
    """MixedBehaviorProfile's indexing is Selector-only; a bare `History` tuple is
    not accepted, following the same pattern as `Game.get_minimal_subgame`.
    """
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile()
    history = games.player_infosets(game, "Player 1")[0]
    with pytest.raises(TypeError):
        profile[history]
    with pytest.raises(TypeError):
        profile[history] = {"U1": 1}
    with pytest.raises(TypeError):
        profile.set_mixed_action(history, {"U1": 1}, sparse=sparse)


@pytest.mark.parametrize("rational_flag", [False, True])
def test_mixed_action_and_behavior_are_frozen_snapshots(rational_flag: bool):
    """MixedAction/MixedBehavior are snapshots taken at retrieval time: they do not
    reflect later mutations to the profile they came from.
    """
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile(rational=rational_flag)
    selector = _p1_selector(game)
    action_before = profile[selector]
    behavior_before = profile["Player 1"]
    profile[selector] = {"U1": 1, "D1": 0}
    assert dict(action_before) == {"U1": 0.5, "D1": 0.5}
    assert dict(behavior_before[selector]) == {"U1": 0.5, "D1": 0.5}
    assert dict(profile[selector]) == {"U1": 1, "D1": 0}


@pytest.mark.parametrize("rational_flag", [False, True])
def test_behavior_copy_mutating_copy_does_not_affect_original(rational_flag: bool):
    game = games.read_from_file("profiles/three_player_reference.efg")
    original = game.mixed_behavior_profile(rational=rational_flag)
    selector = _p1_selector(game)
    original_before = dict(original[selector])
    copy = original.copy()
    copy[selector] = {"U1": 1, "D1": 0}
    assert dict(original[selector]) == original_before
    assert dict(copy[selector]) == {"U1": 1, "D1": 0}


@pytest.mark.parametrize("rational_flag", [False, True])
def test_behavior_copy_mutating_original_does_not_affect_copy(rational_flag: bool):
    game = games.read_from_file("profiles/three_player_reference.efg")
    original = game.mixed_behavior_profile(rational=rational_flag)
    selector = _p1_selector(game)
    copy = original.copy()
    copy_before = dict(copy[selector])
    original[selector] = {"U1": 1, "D1": 0}
    assert dict(copy[selector]) == copy_before
    assert dict(original[selector]) == {"U1": 1, "D1": 0}


@pytest.mark.parametrize("rational_flag", [False, True])
def test_as_float_returns_double(rational_flag: bool):
    game = games.read_from_file("profiles/three_player_reference.efg")
    result = game.mixed_behavior_profile(rational=rational_flag).as_float()
    assert isinstance(result, gbt.MixedBehaviorProfileDouble)


def test_as_float_converts_rational_probabilities():
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile(rational=True)
    selector = _p1_selector(game)
    profile[selector] = {"U1": "1/3", "D1": "2/3"}
    result = profile.as_float()
    assert dict(result[selector]) == {"U1": pytest.approx(1 / 3), "D1": pytest.approx(2 / 3)}


def test_as_float_is_independent_copy():
    game = games.read_from_file("profiles/three_player_reference.efg")
    profile = game.mixed_behavior_profile(rational=False)
    selector = _p1_selector(game)
    result = profile.as_float()
    assert result == profile
    result[selector] = {"U1": 1.0, "D1": 0.0}
    assert dict(profile[selector]) != dict(result[selector])


@pytest.mark.parametrize(
    "game,path,realiz_prob,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), [], "1", True),
        (games.read_from_file("profiles/three_player_reference.efg"), ["U1"], "1/2", True),
        (games.read_from_file("profiles/three_player_reference.efg"), ["U1", "U2"], "1/4", True),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "U2", "U3"],
            "1/8",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "U2", "D3"],
            "1/8",
            True,
        ),
        (games.read_from_file("profiles/three_player_reference.efg"), ["U1", "D2"], "1/4", True),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "D2", "U3"],
            "1/8",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "D2", "D3"],
            "1/8",
            True,
        ),
        (games.read_from_file("profiles/three_player_reference.efg"), ["D1"], "1/2", True),
        (games.read_from_file("profiles/three_player_reference.efg"), ["D1", "U2"], "1/4", True),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "U2", "U3"],
            "1/8",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "U2", "D3"],
            "1/8",
            True,
        ),
        (games.read_from_file("profiles/three_player_reference.efg"), ["D1", "D2"], "1/4", True),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "D2", "U3"],
            "1/8",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "D2", "D3"],
            "1/8",
            True,
        ),
        (games.read_from_file("profiles/three_player_reference.efg"), [], 1.0, False),
        (games.read_from_file("profiles/three_player_reference.efg"), ["U1"], 0.5, False),
        (games.read_from_file("profiles/three_player_reference.efg"), ["U1", "U2"], 0.25, False),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "U2", "U3"],
            0.125,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "U2", "D3"],
            0.125,
            False,
        ),
        (games.read_from_file("profiles/three_player_reference.efg"), ["U1", "D2"], 0.25, False),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "D2", "U3"],
            0.125,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["U1", "D2", "D3"],
            0.125,
            False,
        ),
        (games.read_from_file("profiles/three_player_reference.efg"), ["D1"], 0.5, False),
        (games.read_from_file("profiles/three_player_reference.efg"), ["D1", "U2"], 0.25, False),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "U2", "U3"],
            0.125,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "U2", "D3"],
            0.125,
            False,
        ),
        (games.read_from_file("profiles/three_player_reference.efg"), ["D1", "D2"], 0.25, False),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "D2", "U3"],
            0.125,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["D1", "D2", "D3"],
            0.125,
            False,
        ),
        (games.create_stripped_down_poker_efg(), [], "1", True),
        (games.create_stripped_down_poker_efg(), ["King"], "1/2", True),
        (games.create_stripped_down_poker_efg(), ["King", "Bet"], "1/4", True),
        (games.create_stripped_down_poker_efg(), ["King", "Bet", "Call"], "1/8", True),
        (games.create_stripped_down_poker_efg(), ["King", "Bet", "Fold"], "1/8", True),
        (games.create_stripped_down_poker_efg(), ["King", "Fold"], "1/4", True),
        (games.create_stripped_down_poker_efg(), ["Queen"], "1/2", True),
        (games.create_stripped_down_poker_efg(), ["Queen", "Bet"], "1/4", True),
        (games.create_stripped_down_poker_efg(), ["Queen", "Bet", "Call"], "1/8", True),
        (games.create_stripped_down_poker_efg(), ["Queen", "Bet", "Fold"], "1/8", True),
        (games.create_stripped_down_poker_efg(), ["Queen", "Fold"], "1/4", True),
        (games.create_stripped_down_poker_efg(), [], 1.0, False),
        (games.create_stripped_down_poker_efg(), ["King"], 0.5, False),
        (games.create_stripped_down_poker_efg(), ["King", "Bet"], 0.25, False),
        (games.create_stripped_down_poker_efg(), ["King", "Bet", "Call"], 0.125, False),
        (games.create_stripped_down_poker_efg(), ["King", "Bet", "Fold"], 0.125, False),
        (games.create_stripped_down_poker_efg(), ["King", "Fold"], 0.25, False),
        (games.create_stripped_down_poker_efg(), ["Queen"], 0.5, False),
        (games.create_stripped_down_poker_efg(), ["Queen", "Bet"], 0.25, False),
        (games.create_stripped_down_poker_efg(), ["Queen", "Bet", "Call"], 0.125, False),
        (games.create_stripped_down_poker_efg(), ["Queen", "Bet", "Fold"], 0.125, False),
        (games.create_stripped_down_poker_efg(), ["Queen", "Fold"], 0.25, False),
    ],
)
def test_realiz_prob_nodes_reference(
    game: gbt.Game, path: list[str], realiz_prob: str | float, rational_flag: bool
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    realiz_prob = gbt.Rational(realiz_prob) if rational_flag else realiz_prob
    history = game.get_histories(gbt.H.path(*path))[0]
    assert profile.realiz_probs[history] == realiz_prob


@pytest.mark.parametrize(
    "game,rational_flag,infoset_probs",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False, (1.0, 1.0, 1.0)),
        (games.read_from_file("profiles/three_player_reference.efg"), True, (1, 1, 1)),
        (games.create_stripped_down_poker_efg(), False, (0.5, 0.5, 0.5)),
        (games.create_stripped_down_poker_efg(), True, ("1/2", "1/2", "1/2")),
    ],
)
def test_infoset_probs_reference(game: gbt.Game, rational_flag: bool, infoset_probs: tuple):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for prob, infoset in zip(infoset_probs, games.all_infosets(game), strict=True):
        prob = gbt.Rational(prob) if rational_flag else prob
        assert profile.infoset_probs[gbt.H.path(*infoset.actions)] == prob


@pytest.mark.parametrize(
    "game,infoset_label,prob,rational_flag",
    [
        # P1 infoset 1 is absent-minded (root + one reentry)
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            "Absent-minded",
            1.0,
            False,
        ),
        (games.read_from_file("absent_mindedness/driver_one_player.efg"), "Second", 0.5, False),
        (games.read_from_file("absent_mindedness/driver_one_player.efg"), "Third", 0.125, False),
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            "Absent-minded",
            "1",
            True,
        ),
        (games.read_from_file("absent_mindedness/driver_one_player.efg"), "Second", "1/2", True),
        (games.read_from_file("absent_mindedness/driver_one_player.efg"), "Third", "1/8", True),
        # P1 infoset 1 has 3 members (root + both children are reentries)
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Absent-minded",
            1.0,
            False,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 1",
            0.25,
            False,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 2",
            0.25,
            False,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 3",
            0.25,
            False,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 4",
            0.25,
            False,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Absent-minded",
            "1",
            True,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 1",
            "1/4",
            True,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 2",
            "1/4",
            True,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 3",
            "1/4",
            True,
        ),
        (
            games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
            "Response 4",
            "1/4",
            True,
        ),
        # # P1 infoset 1 has 3 members (3-node chain with the last member being
        # # behavioral-strategy-reachable, but not pure-strategy-reachable)
        (games.read_from_file("absent_mindedness/three_chain.efg"), "Absent-minded", 1.0, False),
        (games.read_from_file("absent_mindedness/three_chain.efg"), "Second", 0.5, False),
        (games.read_from_file("absent_mindedness/three_chain.efg"), "Player 2", 0.0625, False),
        (games.read_from_file("absent_mindedness/three_chain.efg"), "Absent-minded", "1", True),
        (games.read_from_file("absent_mindedness/three_chain.efg"), "Second", "1/2", True),
        (games.read_from_file("absent_mindedness/three_chain.efg"), "Player 2", "1/16", True),
    ],
)
def test_absent_minded_infoset_prob(
    game: gbt.Game, infoset_label: str, prob: str | float, rational_flag: bool
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    ip = profile.infoset_probs[_member_selector(game, infoset_label)]
    assert ip == (gbt.Rational(prob) if rational_flag else prob)


@pytest.mark.parametrize("rational_flag", [False, True])
def test_nature_rooted_game_root_reached_with_certainty(rational_flag: bool):
    """The chance event at the root is reached with probability one."""
    game = gbt.catalog.load("journals/geb/gilboa1997/fig2")
    profile = game.mixed_behavior_profile(rational=rational_flag)
    one = gbt.Rational(1) if rational_flag else 1.0
    assert profile.realiz_probs[()] == one
    assert profile.event_probs[gbt.H.path()] == one


@pytest.mark.parametrize("rational_flag", [False, True])
def test_infoset_probs_and_event_probs_partition_by_kind(rational_flag: bool):
    """`infoset_probs` covers exactly the personal players' information sets and
    `event_probs` exactly the chance player's events; each rejects the other kind."""
    game = games.create_stripped_down_poker_efg()
    profile = game.mixed_behavior_profile(rational=rational_flag)
    infoset_probs = profile.infoset_probs
    event_probs = profile.event_probs
    assert isinstance(event_probs, gbt.EventProbVector)
    assert len(list(infoset_probs)) == len(games.all_infosets(game))
    assert len(list(event_probs)) == len(game.get_events())
    (event_node,) = game.get_events()
    personal_node = games.all_infosets(game)[0]
    with pytest.raises(KeyError, match="no information set for"):
        infoset_probs[gbt.H.path(*event_node.actions)]
    with pytest.raises(KeyError, match="no event for"):
        event_probs[gbt.H.path(*personal_node.actions)]


@pytest.mark.parametrize(
    "game,rational_flag,infoset_values",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False, (3.0, 3.0, 3.25)),
        (games.read_from_file("profiles/three_player_reference.efg"), True, (3, 3, "13/4")),
        (games.create_stripped_down_poker_efg(), False, (0.25, -0.75, -0.5)),
        (games.create_stripped_down_poker_efg(), True, ("1/4", "-3/4", "-1/2")),
    ],
)
def test_infoset_values_reference(game: gbt.Game, rational_flag: bool, infoset_values: tuple):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for payoff, infoset in zip(infoset_values, games.all_infosets(game), strict=True):
        payoff = gbt.Rational(payoff) if rational_flag else payoff
        assert profile.infoset_values[gbt.H.path(*infoset.actions)] == payoff


@pytest.mark.parametrize(
    "game,rational_flag,action_values",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            False,
            ((3.0, 3.0), (3.0, 3.0), (3.5, 3.0)),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            True,
            ((3, 3), (3, 3), ("7/2", 3)),
        ),
        (games.create_stripped_down_poker_efg(), False, ((1.5, -1), (-0.5, -1), (0, -1))),
        (
            games.create_stripped_down_poker_efg(),
            True,
            (("3/2", -1), ("-1/2", -1), (0, -1)),
        ),
    ],
)
def test_action_values_reference(game: gbt.Game, rational_flag: bool, action_values: tuple):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for values_for_infoset, infoset in zip(action_values, games.all_infosets(game), strict=True):
        selector = gbt.H.path(*infoset.actions)
        infoset_action_values = profile.action_values[selector]
        for value, action in zip(
            values_for_infoset, game.get_actions(selector), strict=True
        ):
            value = gbt.Rational(value) if rational_flag else value
            assert infoset_action_values[action] == value


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False),
        (games.read_from_file("profiles/three_player_reference.efg"), True),
        (games.create_stripped_down_poker_efg(), False),
        (games.create_stripped_down_poker_efg(), True),
        (games.create_kuhn_poker_efg(), False),
        (games.create_kuhn_poker_efg(), True),
    ],
)
def test_action_regret_consistency(game: gbt.Game, rational_flag: bool):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for player in game.get_players():
        for infoset in games.player_infosets(game, player):
            selector = gbt.H.path(*infoset.actions)
            actions = game.get_actions(selector)
            for action in actions:
                assert profile.action_regrets[selector][action] == max(
                    profile.action_values[selector][a] for a in actions
                ) - profile.action_values[selector][action]


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False),
        (games.read_from_file("profiles/three_player_reference.efg"), True),
        (games.create_stripped_down_poker_efg(), False),
        (games.create_stripped_down_poker_efg(), True),
        (games.create_kuhn_poker_efg(), False),
        (games.create_kuhn_poker_efg(), True),
    ],
)
def test_infoset_regret_consistency(game: gbt.Game, rational_flag: bool):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for player in game.get_players():
        for infoset in games.player_infosets(game, player):
            selector = gbt.H.path(*infoset.actions)
            assert profile.infoset_regrets[selector] == max(
                profile.action_values[selector][a] for a in game.get_actions(selector)
            ) - profile.infoset_values[selector]


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False),
        (games.read_from_file("profiles/three_player_reference.efg"), True),
        (games.create_stripped_down_poker_efg(), False),
        (games.create_stripped_down_poker_efg(), True),
        (games.create_kuhn_poker_efg(), False),
        (games.create_kuhn_poker_efg(), True),
        (games.read_from_file("equilibria/three_player.efg"), False),
        (games.read_from_file("equilibria/three_player.efg"), True),
    ],
)
def test_max_regret_consistency(game: gbt.Game, rational_flag: bool):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    _assert_values_equal(profile.max_regret(), profile.as_strategy().max_regret(), rational_flag)


def _assert_values_equal(actual, expected, rational_flag: bool) -> None:
    if rational_flag:
        assert actual == expected
    else:
        assert actual == pytest.approx(expected, abs=1e-12)


def _skewed_behavior_profile(game: gbt.Game, rational_flag: bool) -> gbt.MixedBehaviorProfile:
    """A fully mixed profile with distinct, unequal probabilities at every information set."""
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for k, history in enumerate(games.all_infosets(game)):
        selector = gbt.H.path(*history.actions)
        labels = list(game.get_actions(selector))
        weights = [(j + k) % 3 + 1 for j in range(len(labels))]
        total = sum(weights)
        profile[selector] = {
            label: gbt.Rational(weight, total) if rational_flag else weight / total
            for label, weight in zip(labels, weights, strict=True)
        }
    return profile


def _pure_behavior_profile(game: gbt.Game, rational_flag: bool) -> gbt.MixedBehaviorProfile:
    """A pure profile playing the last action at every information set."""
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for history in games.all_infosets(game):
        selector = gbt.H.path(*history.actions)
        labels = list(game.get_actions(selector))
        profile[selector] = {labels[-1]: 1}
    return profile


_PERFECT_RECALL_TREES = [
    games.read_from_file("profiles/three_player_reference.efg"),
    games.create_stripped_down_poker_efg(),
    games.create_stripped_down_poker_efg(nonterm_outcomes=True),
    games.create_kuhn_poker_efg(),
    games.create_kuhn_poker_efg(nonterm_outcomes=True),
    games.read_from_file("equilibria/three_player.efg"),
    games.read_from_file("equilibria/three_player_nonterm_outcomes.efg"),
    games.read_from_file("chance/two_player_chance.efg"),
    games.read_from_file("chance/two_player_chance_nonterm_outcomes_missing_term_outcomes.efg"),
    games.read_from_file("chance/chance_in_middle.efg"),
    games.read_from_file("chance/chance_in_middle_nonterm_outcomes.efg"),
    games.read_from_file("chance/zero_probability_moves.efg"),
    games.read_from_file("chance/perfect_info_with_chance.efg"),
    games.read_from_file("equilibria/entry_accommodation_nonterm_outcomes.efg"),
]

_IMPERFECT_RECALL_TREES_WITHOUT_ABSENT_MINDEDNESS = [
    "imperfect_recall/selten1975_fig1_imperfect_recall.efg",
    "imperfect_recall/forgotten_information.efg",
    "imperfect_recall/gilboa1997_fig2_two_players.efg",
]


@pytest.mark.parametrize("rational_flag", [False, True])
@pytest.mark.parametrize("game", _PERFECT_RECALL_TREES)
def test_max_regret_consistency_nonuniform(game: gbt.Game, rational_flag: bool):
    profile = _skewed_behavior_profile(game, rational_flag)
    _assert_values_equal(profile.max_regret(), profile.as_strategy().max_regret(), rational_flag)


@pytest.mark.parametrize("rational_flag", [False, True])
@pytest.mark.parametrize("filename", _IMPERFECT_RECALL_TREES_WITHOUT_ABSENT_MINDEDNESS)
def test_max_regret_imperfect_recall_without_absent_mindedness(filename: str, rational_flag: bool):
    game = games.read_from_file(filename)
    profile = _skewed_behavior_profile(game, rational_flag)
    _assert_values_equal(profile.max_regret(), profile.as_strategy().max_regret(), rational_flag)


@pytest.mark.parametrize("rational_flag", [False, True])
@pytest.mark.parametrize(
    "make_profile",
    [
        pytest.param(
            lambda game, rational_flag: game.mixed_behavior_profile(rational=rational_flag),
            id="uniform",
        ),
        pytest.param(_skewed_behavior_profile, id="skewed"),
        pytest.param(_pure_behavior_profile, id="pure"),
    ],
)
@pytest.mark.parametrize(
    "game",
    _PERFECT_RECALL_TREES
    + [games.read_from_file(f) for f in _IMPERFECT_RECALL_TREES_WITHOUT_ABSENT_MINDEDNESS],
)
def test_as_strategy_payoffs_consistency(
    game: gbt.Game, make_profile: typing.Callable, rational_flag: bool
):
    """The strategy profile has the same expected payoffs as the behavior profile."""
    profile = make_profile(game, rational_flag)
    strategy_profile = profile.as_strategy()
    for player in game.get_players():
        _assert_values_equal(
            strategy_profile.payoffs[player], profile.payoffs[player], rational_flag
        )


@pytest.mark.parametrize("rational_flag", [False, True])
@pytest.mark.parametrize(
    "game,behavior,expected",
    [
        pytest.param(
            games.read_from_file("equilibria/entry_accommodation.efg"),
            {
                (): {"S": "1/3", "T": "2/3"},
                ("S", "E"): {"A": "1/4", "F": "3/4"},
                ("T", "E"): {"A": "3/5", "F": "2/5"},
                ("S",): {"E": "1/7", "O": "6/7"},
            },
            {
                # Each strategy of player 1 chooses at the root and only at the one
                # information set its own root choice leaves reachable: SA, SF, TA, TF.
                "1": {"1": "1/12", "2": "1/4", "3": "2/5", "4": "4/15"},
                "2": {"1": "1/7", "2": "6/7"},
            },
            id="entry-accommodation-reduced-strategies",
        ),
        pytest.param(
            games.create_stripped_down_poker_efg(),
            {
                ("King",): {"Bet": "2/3", "Fold": "1/3"},
                ("Queen",): {"Bet": "1/4", "Fold": "3/4"},
                ("King", "Bet"): {"Call": "3/5", "Fold": "2/5"},
            },
            {
                # The Professor's strategies give the action with the King, then with the Queen:
                # BB, BF, FB, FF.
                "Professor": {"1": "1/6", "2": "1/2", "3": "1/12", "4": "1/4"},
                "Student": {"1": "3/5", "2": "2/5"},
            },
            id="stripped-down-poker",
        ),
    ],
)
def test_as_strategy_reference(
    game: gbt.Game, behavior: dict, expected: dict, rational_flag: bool
):
    """The probability of each strategy is the product of the probabilities of the actions
    it prescribes, by Kuhn's theorem."""
    convert = gbt.Rational if rational_flag else (lambda p: float(gbt.Rational(p)))
    profile = game.mixed_behavior_profile(rational=rational_flag)
    for history, probs in behavior.items():
        profile[gbt.H.path(*history)] = {a: convert(p) for a, p in probs.items()}
    strategy_profile = profile.as_strategy()
    for player, probs in expected.items():
        for strategy, prob in probs.items():
            _assert_values_equal(strategy_profile[player][strategy], convert(prob), rational_flag)


@pytest.mark.parametrize("rational_flag", [False, True])
@pytest.mark.parametrize(
    "game",
    [
        games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
        gbt.catalog.load("journals/geb/gilboa1997/fig1"),
    ],
)
def test_as_strategy_absent_minded_raises(game: gbt.Game, rational_flag: bool):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    with pytest.raises(gbt.UndefinedOperationError):
        profile.as_strategy()


@pytest.mark.parametrize("rational_flag", [False, True])
@pytest.mark.parametrize(
    "game",
    [
        gbt.catalog.load("journals/geb/gilboa1997/fig1"),
        games.read_from_file("absent_mindedness/driver_one_player.efg"),
        games.read_from_file("absent_mindedness/rsf_counterexample.efg"),
    ],
)
def test_max_regret_absent_minded_undefined(game: gbt.Game, rational_flag: bool):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    with pytest.raises(gbt.UndefinedOperationError, match="absent-minded"):
        profile.max_regret()


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False),
        (games.read_from_file("profiles/three_player_reference.efg"), True),
        (games.create_stripped_down_poker_efg(), False),
        (games.create_stripped_down_poker_efg(), True),
        (games.create_kuhn_poker_efg(), False),
        (games.create_kuhn_poker_efg(), True),
    ],
)
def test_agent_max_regret_consistency(game: gbt.Game, rational_flag: bool):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    infoset_regrets = profile.infoset_regrets
    assert profile.agent_max_regret() == max(
        infoset_regrets[gbt.H.path(*infoset.actions)] for infoset in games.all_infosets(game)
    )


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False),
        (games.read_from_file("profiles/three_player_reference.efg"), True),
        (games.create_stripped_down_poker_efg(), False),
        (games.create_stripped_down_poker_efg(), True),
    ],
)
def test_vectorized_quantities_consistency(game: gbt.Game, rational_flag: bool):
    """The vectorized payoffs/history_values/infoset_values/infoset_regrets/action_values/
    action_regrets/realiz_probs/infoset_probs/event_probs/beliefs properties are
    mathematically consistent with each other (regret is the gap to the best response),
    and carry their own type identity.
    """
    profile = game.mixed_behavior_profile(rational=rational_flag)

    payoffs = profile.payoffs
    history_values = profile.history_values
    infoset_values = profile.infoset_values
    infoset_regrets = profile.infoset_regrets
    action_values = profile.action_values
    action_regrets = profile.action_regrets
    realiz_probs = profile.realiz_probs
    infoset_probs = profile.infoset_probs
    event_probs = profile.event_probs
    beliefs = profile.beliefs

    assert isinstance(payoffs, gbt.PayoffVector)
    assert isinstance(payoffs, gbt.PlayerIndexedVector)
    assert isinstance(history_values, gbt.HistoryValuesVector)
    assert isinstance(infoset_values, gbt.InfosetValueVector)
    assert isinstance(infoset_regrets, gbt.InfosetRegretVector)
    assert isinstance(action_values, gbt.ActionValuesVector)
    assert isinstance(action_regrets, gbt.ActionRegretsVector)
    assert isinstance(realiz_probs, gbt.RealizProbVector)
    assert isinstance(infoset_probs, gbt.InfosetProbVector)
    assert isinstance(event_probs, gbt.EventProbVector)
    assert isinstance(beliefs, gbt.BeliefVector)

    for player in game.get_players():
        player_history_values = history_values[player]
        assert isinstance(player_history_values, gbt.HistoryValueVector)
        assert player_history_values[()] == payoffs[player]

        for infoset in games.player_infosets(game, player):
            selector = gbt.H.path(*infoset.actions)
            actions = game.get_actions(selector)
            infoset_action_values = action_values[selector]
            infoset_action_regrets = action_regrets[selector]
            assert isinstance(infoset_action_values, gbt.ActionValueVector)
            assert isinstance(infoset_action_regrets, gbt.ActionRegretVector)

            best_response_value = max(infoset_action_values[a] for a in actions)
            assert infoset_regrets[selector] == best_response_value - infoset_values[selector]
            for action in actions:
                assert (
                    infoset_action_regrets[action]
                    == best_response_value - infoset_action_values[action]
                )

    for history in game.get_histories(gbt.H.after()):
        if not game.get_actions(gbt.H.path(*history.actions)):
            continue
        selector = gbt.H.path(*history.actions)
        mover = game.get_player(selector)
        reach_prob = (
            infoset_probs[selector] if mover in game.get_players() else event_probs[selector]
        )
        if reach_prob == 0:
            assert beliefs[history] is None
        else:
            assert beliefs[history] is not None

    # equal to an equivalent plain dict or same-type vector, but never to a vector of a
    # different quantity, even where the underlying numbers happen to coincide
    expected = dict(realiz_probs)
    assert realiz_probs == expected
    assert realiz_probs == gbt.RealizProbVector(expected)
    assert realiz_probs != beliefs
    assert realiz_probs != gbt.BeliefVector(expected)

    with pytest.raises(KeyError):
        payoffs["not a player label"]


@pytest.mark.parametrize(
    "game,action_probs,rational_flag,tol,action_regrets",
    [
        # uniform: only P3 (whose two actions have unequal value, 3.5 vs 3.0) has any regret
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            None, False, TOL,
            ((0, 0), (0, 0), (0, 0.5)),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            None, True, ZERO,
            ((0, 0), (0, 0), (0, "1/2")),
        ),
        # pure profile U1 U2 U3: each player's off-path action has the outside option's
        # regret (9, 8, 12 respectively)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            [1, 0, 1, 0, 1, 0], False, TOL,
            ((0, 9), (0, 8), (0, 12)),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["1", "0", "1", "0", "1", "0"], True, ZERO,
            ((0, 9), (0, 8), (0, 12)),
        ),
        # mixed Nash equilibrium: every action is a best response, so all regrets are zero
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["2/5", "3/5", "1/2", "1/2", "1/3", "2/3"], True, ZERO,
            ((0, 0), (0, 0), (0, 0)),
        ),
        # uniform
        (
            games.create_stripped_down_poker_efg(),
            None, False, TOL,
            ((0, 2.5), (0, 0.5), (0, 1)),
        ),
        (
            games.create_stripped_down_poker_efg(),
            None, True, ZERO,
            ((0, "5/2"), (0, "1/2"), (0, 1)),
        ),
        # mixed Nash equilibrium: the Student is exactly indifferent (zero regret both ways);
        # Fold with the King is the only off-path action left with positive regret
        (
            games.create_stripped_down_poker_efg(),
            ["1", "0", "1/3", "2/3", "2/3", "1/3"], True, ZERO,
            ((0, "8/3"), (0, 0), (0, 0)),
        ),
    ],
)
def test_action_regrets_reference(
    game: gbt.Game,
    action_probs: None | list,
    rational_flag: bool,
    tol: gbt.Rational | float,
    action_regrets: tuple,
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    if action_probs:
        _set_action_probs(profile, action_probs, rational_flag)
    for regrets_for_infoset, infoset in zip(
        action_regrets, games.all_infosets(game), strict=True
    ):
        selector = gbt.H.path(*infoset.actions)
        infoset_action_regrets = profile.action_regrets[selector]
        for regret, action in zip(
            regrets_for_infoset, game.get_actions(selector), strict=True
        ):
            regret = gbt.Rational(regret) if rational_flag else regret
            assert abs(infoset_action_regrets[action] - regret) <= tol


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False),
        (games.read_from_file("profiles/three_player_reference.efg"), True),
        (games.create_stripped_down_poker_efg(), False),
        (games.create_stripped_down_poker_efg(), True),
    ],
)
def test_martingale_property_of_node_value(game: gbt.Game, rational_flag: bool):
    """Loops over all nodes and for non-chance, non-terminal nodes, this checks that the node
    value is equal to the expected value of the node values of its children, using the normalized
    realization probabilities of those children
    """
    profile = game.mixed_behavior_profile(rational=rational_flag)
    realiz_probs = profile.realiz_probs
    history_values = profile.history_values
    for history in game.get_histories(gbt.H.after()):
        player = game.get_player(gbt.H.path(*history.actions))
        if player is None or player == "Chance":
            continue
        expected_val = 0
        node_prob = realiz_probs[history]
        player_history_values = history_values[player]
        for child_history in game.get_histories(gbt.H.path(*history.actions, ...)):
            prob = realiz_probs[child_history] / node_prob
            expected_val += prob * player_history_values[child_history]
        assert player_history_values[history] == expected_val


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.read_from_file("profiles/three_player_reference.efg"), False),
        (games.read_from_file("profiles/three_player_reference.efg"), True),
        (games.create_stripped_down_poker_efg(), False),
        (games.create_stripped_down_poker_efg(), True),
    ],
)
def test_node_value_consistency(game: gbt.Game, rational_flag: bool):
    """Test that the profile's node value at the root for each player matches the profile's payoff
    for the respective player"""
    profile = game.mixed_behavior_profile(rational=rational_flag)
    history_values = profile.history_values
    payoffs = profile.payoffs
    for player in game.get_players():
        assert history_values[player][()] == payoffs[player]


@pytest.mark.parametrize(
    "game,action_probs,rational_flag,expected_value",
    [
        # uniform (non-Nash):
        (games.read_from_file("profiles/three_player_reference.efg"), None, True, "1/16"),
        (games.read_from_file("profiles/three_player_reference.efg"), None, False, 0.0625),
        # four pure Nash equilibria:
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            [1.0, 0.0, 1.0, 0.0, 1.0, 0.0],
            False,
            0,
        ),  # U1 U2 U3
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["1", "0", "1", "0", "1", "0"],
            True,
            0,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["1", "0", "0", "1", "0", "1"],
            True,
            0,
        ),  # U1 D2 D3
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            [1.0, 0.0, 0.0, 1.0, 0, 1.0],
            False,
            0,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["0", "1", "1", "0", "0", "1"],
            True,
            0,
        ),  # D1 U2 D3
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            [0.0, 1.0, 1.0, 0.0, 0, 1.0],
            False,
            0,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["0", "1", "0", "1", "1", "0"],
            True,
            0,
        ),  # D1 D2 U3
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            [0.0, 1.0, 0.0, 1.0, 1.0, 0],
            False,
            0,
        ),
        # mixed Nash equilibrium (only rational tested):
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["2/5", "3/5", "1/2", "1/2", "1/3", "2/3"],
            True,
            0,
        ),
        # non-Nash pure profile: D1 D2 D3
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            [0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
            False,
            29.0,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ["0", "1", "0", "1", "0", "1"],
            True,
            "29",
        ),
        # uniform (non-Nash):
        (games.create_stripped_down_poker_efg(), None, True, "15/32"),
        (games.create_stripped_down_poker_efg(), None, False, 0.46875),
        # mixed Nash equilibrium (only rational tested):
        (games.create_stripped_down_poker_efg(), ["1", "0", "1/3", "2/3", "2/3", "1/3"], True, 0),
        # non-Nash pure profile:
        # Raise at 1:1, Raise at 1:2, Meet at 2:1
        (games.create_stripped_down_poker_efg(), ["1", "0", "1", "0", "1", "0"], True, "1/4"),
        (games.create_stripped_down_poker_efg(), [1.0, 0.0, 1.0, 0.0, 1.0, 0.0], False, 0.25),
    ],
)
def test_agent_liap_value_reference(
    game: gbt.Game, action_probs: None | list, rational_flag: bool, expected_value: str | float
):
    """Tests agent_liap_value under profile given by action_probs
    (which will be uniform if action_probs is None)
    """
    profile = game.mixed_behavior_profile(rational=rational_flag)
    if action_probs:
        _set_action_probs(profile, action_probs, rational_flag)
    assert profile.agent_liap_value() == (
        gbt.Rational(expected_value) if rational_flag else expected_value
    )


@pytest.mark.parametrize("rational_flag", [True, False])
def test_agent_liap_value_zero_at_agent_equilibrium_with_unreached_infoset(rational_flag: bool):
    """(Exit, Bad) in the exit-or-continue game is an agent Nash equilibrium which leaves the
    second information set unreached, so the value is zero there."""
    game = games.read_from_file("equilibria/exit_or_continue.efg")
    profile = game.mixed_behavior_profile(rational=rational_flag)
    _set_action_probs(profile, [1, 0, 0, 1], rational_flag)
    assert profile.agent_liap_value() == 0
    assert profile.agent_max_regret() == 0


@pytest.mark.parametrize("rational_flag", [True, False])
def test_agent_liap_value_weights_regret_by_reach_probability(rational_flag: bool):
    """Each information set contributes its squared reach-weighted regrets, not its squared
    conditional regrets."""
    game = games.read_from_file("equilibria/exit_or_continue.efg")
    profile = game.mixed_behavior_profile(rational=rational_flag)
    _set_action_probs(profile, [0.5, 0.5, 0, 1], rational_flag)
    # I1: U(Exit) = 1, U(Continue) = 0.5 * 0 = 0, U(sigma) = 0.5; positive regret only for Exit,
    #     (1 - 0.5)^2 = 1/4.
    # I2, reached with probability 1/2: U(Good) = 1, U(Bad) = 0, U(sigma) = 0; positive regret
    #     only for Good, 1 (the conditional regret is 2, which would give 4).
    assert profile.agent_liap_value() == (gbt.Rational("5/4") if rational_flag else 1.25)


@pytest.mark.parametrize(
    "game,action_probs,rational_flag,max_regret,agent_max_regret,liap_value,agent_liap_value",
    [
        # uniform (non-Nash):
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            None,
            True,
            "1/4",
            "1/4",
            "1/16",
            "1/16",
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            None,
            False,
            0.25,
            0.25,
            0.0625,
            0.0625,
        ),
        (gbt.catalog.load("books/myerson1991/fig4_2"), [0, 1, 0, 1, 1, 0], True, 1, 0, 1, 0),
    ],
)
def test_agent_max_regret_versus_non_agent(
    game: gbt.Game,
    action_probs: None | list,
    rational_flag: bool,
    max_regret: str | float,
    agent_max_regret: str | float,
    agent_liap_value: str | float,
    liap_value: str | float,
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    if action_probs:
        _set_action_probs(profile, action_probs, rational_flag)
    assert profile.max_regret() == (gbt.Rational(max_regret) if rational_flag else max_regret)
    assert profile.agent_max_regret() == (
        gbt.Rational(agent_max_regret) if rational_flag else agent_max_regret
    )
    assert profile.liap_value() == (gbt.Rational(liap_value) if rational_flag else liap_value)
    assert profile.agent_liap_value() == (
        gbt.Rational(agent_liap_value) if rational_flag else agent_liap_value
    )


@pytest.mark.parametrize(
    "game,tol,probs,path,value,rational_flag",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            TOL,
            [0.8, 0.2, 0.4, 0.6, 0.0, 1.0],
            [],
            1.0,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            TOL,
            [0.8, 0.2, 0.4, 0.6, 0.0, 1.0],
            ["U1"],
            0.8,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            TOL,
            [0.8, 0.2, 0.4, 0.6, 0.0, 1.0],
            ["D1"],
            0.2,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            TOL,
            [0.8, 0.2, 0.4, 0.6, 0.0, 1.0],
            ["U1", "U2"],
            0.32,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            TOL,
            [0.8, 0.2, 0.4, 0.6, 0.0, 1.0],
            ["U1", "D2"],
            0.48,
            False,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            [],
            "1",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["U1"],
            "4/5",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["D1"],
            "1/5",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["U1", "U2"],
            "8/25",
            True,
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["U1", "D2"],
            "12/25",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["King"],
            "1",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["Queen"],
            "1",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["King", "Bet"],
            "2/3",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            ZERO,
            ["4/5", "1/5", "2/5", "3/5", "0", "1"],
            ["Queen", "Bet"],
            "1/3",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            ZERO,
            ["1", "0", "2/5", "3/5", "0", "1"],
            ["King", "Bet"],
            "5/7",
            True,
        ),
        (
            games.create_stripped_down_poker_efg(),
            ZERO,
            ["1", "0", "2/5", "3/5", "0", "1"],
            ["Queen", "Bet"],
            "2/7",
            True,
        ),
        # Information set I1 = {root, reentry_node}; reentry_node is reached by ["1", "1"].
        # The upper frontier of I1 is {root}, so the conditioning event has probability
        # realiz(root) = 1 for every profile, and beliefs are normalised by it:
        # belief(root) = 1, belief(reentry_node) = realiz(reentry_node).
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            ZERO, ["1/2", "1/2", "1/2", "1/2", "1/2", "1/2"], [], "1", True,
        ),
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            ZERO, ["1/2", "1/2", "1/2", "1/2", "1/2", "1/2"], ["1", "1"], "1/4", True,
        ),
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            TOL, [0.5, 0.5, 0.5, 0.5, 0.5, 0.5], [], 1.0, False,
        ),
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            TOL, [0.5, 0.5, 0.5, 0.5, 0.5, 0.5], ["1", "1"], 0.25, False,
        ),
        # asymmetric: p(I1,1)=2/3, p(I2,1)=3/4; realiz(reentry_node)=1/2
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            ZERO, ["2/3", "1/3", "3/4", "1/4", "1/2", "1/2"], [], "1", True,
        ),
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            ZERO, ["2/3", "1/3", "3/4", "1/4", "1/2", "1/2"], ["1", "1"], "1/2", True,
        ),
        # reentry reached with prob 1
        (
            games.read_from_file("absent_mindedness/driver_one_player.efg"),
            ZERO, ["1", "0", "1", "0", "1", "0"], ["1", "1"], "1", True,
        ),
    ],
)
def test_node_belief_reference(
    game: gbt.Game,
    tol: gbt.Rational | float,
    probs: list,
    path: list[str],
    value: str | float,
    rational_flag: bool,
):
    profile = game.mixed_behavior_profile(rational=rational_flag)
    _set_action_probs(profile, probs, rational_flag)
    value = gbt.Rational(value) if rational_flag else value
    history = game.get_histories(gbt.H.path(*path))[0]
    assert abs(profile.beliefs[history] - value) <= tol


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.create_stripped_down_poker_efg(), True),
        (games.create_stripped_down_poker_efg(), False),
    ],
)
def test_infoset_value_error_with_chance_player_infoset(game: gbt.Game, rational_flag: bool):
    """The chance player's infosets are excluded from infoset_values, so looking one up
    is a KeyError.
    """
    chance_node = game.get_events()[0]
    with pytest.raises(KeyError):
        game.mixed_behavior_profile(rational=rational_flag).infoset_values[
            gbt.H.path(*chance_node.actions)
        ]


@pytest.mark.parametrize(
    "game,rational_flag",
    [
        (games.create_stripped_down_poker_efg(), True),
        (games.create_stripped_down_poker_efg(), False),
    ],
)
def test_action_value_error_with_chance_player_action(game: gbt.Game, rational_flag: bool):
    """The chance player's infosets are excluded from action_values, so looking up an
    action there is a KeyError.
    """
    chance_node = game.get_events()[0]
    with pytest.raises(KeyError):
        game.mixed_behavior_profile(rational=rational_flag).action_values[
            gbt.H.path(*chance_node.actions)
        ]


def _all_node_actions(game: gbt.Game) -> list[tuple[gbt.Selector, str]]:
    """All (selector, action label) pairs across every personal player's information sets."""
    return [
        (selector, action)
        for player in game.get_players()
        for history in game.get_infosets(player)
        for selector in [gbt.H.path(*history.actions)]
        for action in game.get_actions(selector)
    ]


def _get_answers_one_order(
    game: gbt.Game,
    action_probs_1st: tuple,
    action_probs_2nd: tuple,
    rational_flag: bool,
    func_to_test: typing.Callable,
    object_to_test_on: typing.Any,
):
    """helper function for the 'profile_order' caching tests"""
    ret = dict()
    profile = game.mixed_behavior_profile(rational=rational_flag)
    _set_action_probs(profile, action_probs_1st, rational_flag)
    ret[action_probs_1st] = func_to_test(profile, object_to_test_on)
    _set_action_probs(profile, action_probs_2nd, rational_flag)  # change the profile in place
    ret[action_probs_2nd] = func_to_test(profile, object_to_test_on)
    return ret


def _get_and_check_answers(
    game: gbt.Game,
    action_probs1: tuple,
    action_probs2: tuple,
    rational_flag: bool,
    func_to_test: typing.Callable,
    objects_to_test_on: typing.Collection,
):
    """helper function for the 'profile_order' caching tests"""
    order1_answers = {
        o: _get_answers_one_order(
            game, action_probs1, action_probs2, rational_flag, func_to_test, o
        )
        for o in objects_to_test_on
    }
    order2_answers = {
        o: _get_answers_one_order(
            game, action_probs2, action_probs1, rational_flag, func_to_test, o
        )
        for o in objects_to_test_on
    }
    assert order1_answers == order2_answers


PROBS_1A_doub = (0.2, 0.8, 0.1, 0.9, 0.5, 0.5)
PROBS_2A_doub = (1.0, 0.0, 1.0, 0.0, 1.0, 0.0)
PROBS_1A_rat = ("2/10", "8/10", "1/10", "9/10", "1/2", "1/2")
PROBS_2A_rat = ("1", "0", "1", "0", "1", "0")
PROBS_1B_doub = (0.5, 0.5, 0.5, 0.5, 0.5, 0.5)
PROBS_2B_doub = (1.0, 0.0, 1.0, 0.0, 1.0, 0.0)


@pytest.mark.parametrize(
    "game,action_probs1,action_probs2,rational_flag,func_to_test,objects_to_test",
    [
        ######################################################################################
        # belief (at nodes)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.beliefs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.beliefs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.beliefs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.beliefs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        ######################################################################################
        # realiz_prob (at nodes)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.realiz_probs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.realiz_probs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.realiz_probs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.realiz_probs[y],
            lambda x: x.get_histories(gbt.H.after()),
        ),
        ######################################################################################
        # infoset_prob
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.infoset_probs[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.infoset_probs[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.infoset_probs[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.infoset_probs[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        ######################################################################################
        # infoset_value
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.infoset_values[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.infoset_values[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.infoset_values[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.infoset_values[gbt.H.path(*y.actions)],
            lambda x: games.all_infosets(x),
        ),
        ######################################################################################
        # action_value
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, ny: x.action_values[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, ny: x.action_values[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, ny: x.action_values[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, ny: x.action_values[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        ######################################################################################
        # regret (for actions)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, ny: x.action_regrets[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, ny: x.action_regrets[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, ny: x.action_regrets[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, ny: x.action_regrets[ny[0]][ny[1]],
            lambda x: _all_node_actions(x),
        ),
        ######################################################################################
        # history_value
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.history_values[y[0]][y[1]],
            lambda x: list(product(x.get_players(), x.get_histories(gbt.H.after()))),
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.history_values[y[0]][y[1]],
            lambda x: list(product(x.get_players(), x.get_histories(gbt.H.after()))),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.history_values[y[0]][y[1]],
            lambda x: list(product(x.get_players(), x.get_histories(gbt.H.after()))),
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.history_values[y[0]][y[1]],
            lambda x: list(product(x.get_players(), x.get_histories(gbt.H.after()))),
        ),
        ######################################################################################
        # agent_liap_value (of profile, hence [1] for objects_to_test,
        # any singleton collection would do)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.agent_liap_value(),
            lambda x: [1],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.agent_liap_value(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.agent_liap_value(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.agent_liap_value(),
            lambda x: [1],
        ),
        ######################################################################################
        # liap_value (of profile, hence [1] for objects_to_test,
        # any singleton collection would do)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.liap_value(),
            lambda x: [1],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.liap_value(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.liap_value(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.liap_value(),
            lambda x: [1],
        ),
        ######################################################################################
        # agent_max_regret (of profile, hence [1] for objects_to_test,
        # any singleton collection would do)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.agent_max_regret(),
            lambda x: [1],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.agent_max_regret(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.agent_max_regret(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.agent_max_regret(),
            lambda x: [1],
        ),
        ######################################################################################
        # max_regret (of profile, hence [1] for objects_to_test,
        # any singleton collection would do)
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_doub,
            PROBS_2A_doub,
            False,
            lambda x, y: x.max_regret(),
            lambda x: [1],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.max_regret(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1B_doub,
            PROBS_2B_doub,
            False,
            lambda x, y: x.max_regret(),
            lambda x: [1],
        ),
        (
            games.create_stripped_down_poker_efg(),
            PROBS_1A_rat,
            PROBS_2A_rat,
            True,
            lambda x, y: x.max_regret(),
            lambda x: [1],
        ),
    ],
)
def test_profile_order_consistency(
    game: gbt.Game,
    action_probs1: tuple,
    action_probs2: tuple,
    rational_flag: bool,
    func_to_test: typing.Callable,
    objects_to_test: typing.Callable,
):
    _get_and_check_answers(
        game, action_probs1, action_probs2, rational_flag, func_to_test, objects_to_test(game)
    )


@pytest.mark.parametrize(
    "game,rational_flag,data",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            True,
            [[[0, 1]], [[0, 1]], [[1, 0]]],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            True,
            [[["1/5", "4/5"]], [["1/4", "3/4"]], [[1, 0]]],
        ),
        (
            games.create_stripped_down_poker_efg(),
            True,
            [[[1 / 5, 4 / 5], [3 / 5, 2 / 5]], [[1 / 4, 3 / 4]]],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            False,
            [[[0, 1]], [[1, 0]], [[1, 0]]],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            False,
            [[[1 / 5, 4 / 5]], [[1 / 4, 3 / 4]], [[1, 0]]],
        ),
        (
            games.create_stripped_down_poker_efg(),
            False,
            [[[1 / 5, 4 / 5], [3 / 5, 2 / 5]], [[1 / 4, 3 / 4]]],
        ),
    ],
)
def test_specific_profile(game: gbt.Game, rational_flag: bool, data: list):
    """Test that the mixed behavior profile is initialized from a specific distribution
    for each player over their actions.
    """
    profile = game.mixed_behavior_profile(rational=rational_flag, data=data)
    flattened = iter([k for i in data for j in i for k in j])
    for infoset in games.all_infosets(game):
        selector = gbt.H.path(*infoset.actions)
        for action in game.get_actions(selector):
            prob = next(flattened)
            assert profile[selector][action] == (gbt.Rational(prob) if rational_flag else prob)


@pytest.mark.parametrize(
    "game,rational_flag,data",
    [
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            True,
            [[[0, 1, 0]], [[1, 0]], [["1/2", "1/2"]]],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            True,
            [[[0, 1]], [[1, 0]], [[1, 0]], [[0, 1]]],
        ),
        (
            games.create_stripped_down_poker_efg(),
            True,
            [[["1/5", "4/5"], ["3/5", "2/5"]], [["1/4", "3/4"], ["1/4", "3/4"]]],
        ),
        (
            games.read_from_file("profiles/el_farol_bar.efg"),
            True,
            [[4 / 9, 5 / 9], [0], [1 / 2, 1 / 2], [11 / 12, 1 / 12], [1 / 2, 1 / 2]],
        ),
        (games.read_from_file("profiles/el_farol_bar.efg"), True, [[1 / 2, 1 / 2]]),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            False,
            [[[0, 1, 0]], [[1, 0]], [[1, 0]]],
        ),
        (
            games.read_from_file("profiles/three_player_reference.efg"),
            False,
            [[[0, 1]], [[1, 0]], [[1, 0]], [[0, 1]]],
        ),
        (
            games.create_stripped_down_poker_efg(),
            False,
            [[[1 / 5, 4 / 5], [3 / 5, 2 / 5]], [[1 / 4, 3 / 4], [1 / 4, 3 / 4]]],
        ),
        (
            games.read_from_file("profiles/el_farol_bar.efg"),
            False,
            [[4 / 9, 5 / 9], [0], [1 / 2, 1 / 2], [11 / 12, 1 / 12], [1 / 2, 1 / 2]],
        ),
        (games.read_from_file("profiles/el_farol_bar.efg"), False, [[1 / 2, 1 / 2]]),
    ],
)
def test_profile_data_error(game: gbt.Game, rational_flag: bool, data: list):
    """Test to ensure a pygambit.ValueError is raised when the data do not
    match with the number of players, the number of the infosets, and the
    number of actions per infoset.
    """
    with pytest.raises(ValueError):
        game.mixed_behavior_profile(rational=rational_flag, data=data)


@pytest.mark.parametrize(
    "game,rational_flag,data",
    [
        (
            games.read_from_file("profiles/coordination_4x4.nfg"),
            True,
            [["1/5", "2/5", 0, "2/5"], ["1/4", "3/8", "1/4", "3/8"]],
        ),
        (
            games.read_from_file("profiles/coordination_4x4.nfg"),
            False,
            [[1 / 5, 2 / 5, 0 / 5, 2 / 5], [1 / 4, 3 / 8, 1 / 4, 3 / 8]],
        ),
    ],
)
def test_tree_representation_error(game: gbt.Game, rational_flag: bool, data: list):
    """`mixed_behavior_profile` does not exist on a game that does not have a tree
    representation.
    """
    with pytest.raises(AttributeError):
        game.mixed_behavior_profile(rational=rational_flag, data=data)


def test_undefined_action_value():
    """Test that undefined action values return `None`."""
    game = gbt.catalog.load("journals/ijgt/selten1975/fig1")
    *_, p3 = game.get_players()
    selector = gbt.H.path(*games.player_infosets(game, p3)[0].actions)
    action = game.get_actions(selector)[0]
    for rat in [False, True]:
        profile = game.mixed_behavior_profile([[[1, 0]], [[1, 0]], [[1, 0]]], rational=rat)
        assert profile.action_values[selector][action] is None


def test_undefined_belief():
    """Test that undefined beliefs return `None`."""
    game = gbt.catalog.load("journals/ijgt/selten1975/fig1")
    *_, p3 = game.get_players()
    history = games.player_infosets(game, p3)[0]
    for rat in [False, True]:
        profile = game.mixed_behavior_profile([[[1, 0]], [[1, 0]], [[1, 0]]], rational=rat)
        assert profile.beliefs[history] is None


def test_undefined_infoset_value():
    """Test that undefined infoset values return `None`."""
    game = gbt.catalog.load("journals/ijgt/selten1975/fig1")
    *_, p3 = game.get_players()
    selector = gbt.H.path(*games.player_infosets(game, p3)[0].actions)
    for rat in [False, True]:
        profile = game.mixed_behavior_profile([[[1, 0]], [[1, 0]], [[1, 0]]], rational=rat)
        assert profile.infoset_values[selector] is None


def _chance_types_game(n: int) -> gbt.Game:
    """Chance draws one of `n` types; player 1 then makes a binary choice for each type."""
    game = gbt.ExtensiveGame(players=["P1"])
    game.append_event(gbt.H.path(), {f"t{i}": gbt.Rational(1, n) for i in range(n)})
    for i in range(n):
        game.append_move(gbt.H.path(f"t{i}"), "P1", ["a", "b"])
        game.make_outcome(gbt.H.path(f"t{i}", "a"), {"P1": i + 1}, f"a{i}")
        game.make_outcome(gbt.H.path(f"t{i}", "b"), {"P1": 2 * (i % 3)}, f"b{i}")
    return game


def test_max_regret_does_not_enumerate_strategies():
    game = _chance_types_game(16)
    profile = game.mixed_behavior_profile()
    start = time.perf_counter()
    regret = profile.max_regret()
    assert time.perf_counter() - start < 1.0
    assert regret == pytest.approx(
        sum(max(i + 1, 2 * (i % 3)) - ((i + 1) + 2 * (i % 3)) / 2 for i in range(16)) / 16
    )


def test_logit_solve_on_many_types_game_is_fast():
    game = _chance_types_game(12)
    start = time.perf_counter()
    gbt.nash.logit_solve(game)
    assert time.perf_counter() - start < 5.0


@pytest.mark.parametrize("rational_flag", [False, True])
@pytest.mark.parametrize(
    "game",
    [
        games.create_stripped_down_poker_efg(),
        games.create_kuhn_poker_efg(nonterm_outcomes=True),
        games.read_from_file("equilibria/three_player.efg"),
        games.read_from_file("chance/chance_in_middle_nonterm_outcomes.efg"),
        games.read_from_file("imperfect_recall/selten1975_fig1_imperfect_recall.efg"),
    ],
)
def test_max_regret_consistency_pure_profile(game: gbt.Game, rational_flag: bool):
    """Pure profiles leave many information sets unreached."""
    profile = _pure_behavior_profile(game, rational_flag)
    _assert_values_equal(profile.max_regret(), profile.as_strategy().max_regret(), rational_flag)
