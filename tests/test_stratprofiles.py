import pytest

import pygambit as gbt


def test_getitem_labels():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    support = profile["Player 1"]
    assert set(support) == {"1", "2", "3"}
    assert support.player == "Player 1"
    assert "1" in support
    assert "not-a-label" not in support


def test_getitem_unknown_player():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    with pytest.raises(KeyError):
        profile["not-a-player"]


def test_getitem_rejects_non_str():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    with pytest.raises(TypeError):
        profile[1]


def test_predicate_construction():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile(lambda player, label: label != "3")
    assert set(profile["Player 1"]) == {"1", "2"}
    assert set(profile["Player 2"]) == {"1", "2"}


def test_predicate_construction_error():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    with pytest.raises(ValueError):
        game.strategy_support_profile(lambda player, label: player != "Player 1")


def test_iter_yields_one_support_per_player():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    supports = list(profile)
    assert len(supports) == len(game.get_players())
    assert {s.player for s in supports} == set(game.get_players())


def test_setitem_replaces_support():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    profile["Player 1"] = ["1", "2"]
    assert set(profile["Player 1"]) == {"1", "2"}
    assert set(profile["Player 2"]) == {"1", "2"}


def test_setitem_unknown_label():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    with pytest.raises(ValueError):
        profile["Player 1"] = ["not-a-label"]


def test_setitem_empty():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    with pytest.raises(ValueError):
        profile["Player 1"] = []


def test_setitem_unknown_player():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    with pytest.raises(KeyError):
        profile["not-a-player"] = ["1"]


def test_copy_is_independent():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    original = game.strategy_support_profile()
    copy = original.copy()
    copy["Player 1"] = ["1"]
    assert set(copy["Player 1"]) == {"1"}
    assert set(original["Player 1"]) == {"1", "2", "3"}


def test_strategysupport_is_snapshot():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    snapshot = profile["Player 1"]
    profile["Player 1"] = ["1"]
    assert set(snapshot) == {"1", "2", "3"}


def test_is_dominated():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    assert profile.is_dominated("Player 1", "1", strict=False) is False


def test_is_dominated_unknown_player():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    with pytest.raises(KeyError):
        profile.is_dominated("not-a-player", "1", strict=False)


def test_is_dominated_unknown_strategy():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile()
    with pytest.raises(KeyError):
        profile.is_dominated("Player 1", "not-a-label", strict=False)


def test_restrict():
    game = gbt.catalog.load("journals/ijgt/selten1975/fig2")
    profile = game.strategy_support_profile(lambda player, label: label != "3")
    restricted = profile.restrict()
    assert len(restricted.get_strategies("Player 1")) == 2
    assert len(restricted.get_strategies("Player 2")) == 2


@pytest.mark.parametrize(
    "slug,strict,rounds",
    [
        (
            "journals/ijgt/selten1975/fig2",
            False,
            [
                {"Player 1": ["1", "3"], "Player 2": ["1", "2"]},
                {"Player 1": ["1", "3"], "Player 2": ["1"]},
                {"Player 1": ["1"], "Player 2": ["1"]},
            ],
        ),
        (
            "journals/ijgt/brandtsholt1993/game2",
            True,
            [{"Player 1": ["1", "2", "3", "4"], "Player 2": ["1", "4", "5", "6", "7"]}],
        ),
        (
            "journals/ijgt/brandtsholt1993/game2",
            False,
            [{"Player 1": ["1", "2", "3", "4"], "Player 2": ["4", "6", "7"]}],
        ),
    ],
)
def test_undominated(slug, strict, rounds):
    game = gbt.catalog.load(slug)
    profile = game
    for expected in [*rounds, rounds[-1]]:
        profile = gbt.supports.undominated_strategies_solve(profile, strict=strict)
        assert {player: list(profile[player]) for player in game.get_players()} == expected
