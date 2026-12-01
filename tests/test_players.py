import pytest

import pygambit as gbt

from . import games


def test_player_count():
    game = gbt.StrategicGame([2, 2])
    assert len(game.get_players()) == 2


@pytest.mark.parametrize("label", games.VALID_LABELS)
def test_player_label(label):
    game = gbt.StrategicGame([2, 2])
    player, other = game.get_players()
    game.relabel_players({player: label})
    assert game.get_players() == [label, other]


@pytest.mark.parametrize("label", games.INVALID_LABELS)
def test_player_label_invalid_raises_valueerror(label):
    game = gbt.StrategicGame([2, 2])
    player = game.get_players()[0]
    with pytest.raises(ValueError):
        game.relabel_players({player: label})


@pytest.mark.parametrize("label", games.UNICODE_LABELS)
def test_player_label_unicode_accepted(label):
    """Non-ASCII UTF-8 labels are accepted as of #862 (17.0)."""
    game = gbt.StrategicGame([2, 2])
    player, other = game.get_players()
    game.relabel_players({player: label})
    assert game.get_players() == [label, other]


def test_set_players_requires_iterable_of_str():
    game = gbt.StrategicGame([2, 2])
    with pytest.raises(TypeError):
        game.set_players("12")
    with pytest.raises(TypeError):
        game.set_players([1, 2])


def test_set_players_duplicate_label_raises_and_leaves_game_unchanged():
    game = gbt.StrategicGame([2, 2])
    labels = game.get_players()
    with pytest.raises(ValueError):
        game.set_players(labels + [labels[0]])
    assert game.get_players() == labels


def test_set_players_empty_label_raises_and_leaves_game_unchanged():
    game = gbt.StrategicGame([2, 2])
    labels = game.get_players()
    with pytest.raises(ValueError):
        game.set_players(labels + [""])
    assert game.get_players() == labels


def test_set_players_reserved_chance_label_raises_and_leaves_game_unchanged():
    game = gbt.ExtensiveGame()
    with pytest.raises(ValueError):
        game.set_players(["Chance"])
    assert len(game.get_players()) == 0


def test_chance_player_label_cannot_be_changed():
    """The chance player's label is reserved ("Chance") and cannot be changed."""
    game = gbt.ExtensiveGame()
    with pytest.raises(ValueError):
        game.relabel_players({"Chance": "Nature"})


def test_regular_player_cannot_be_relabeled_to_chance():
    game = gbt.ExtensiveGame()
    game.set_players(["Alice"])
    player = game.get_players()[0]
    with pytest.raises(ValueError):
        game.relabel_players({player: "Chance"})


def test_player_relabel_visible_via_membership():
    game = gbt.StrategicGame([2, 2])
    pl1, pl2 = game.get_players()
    game.relabel_players({pl1: "Alphonse", pl2: "Gaston"})
    assert "Alphonse" in game.get_players()
    assert "Gaston" in game.get_players()


def test_set_empty_player_raises_valueerror():
    game = games.create_stripped_down_poker_efg()
    player = game.get_players()[0]
    with pytest.raises(ValueError):
        game.relabel_players({player: ""})


def test_set_duplicate_player_raises_valueerror():
    game = games.create_stripped_down_poker_efg()
    pl1, pl2, *_ = game.get_players()
    with pytest.raises(ValueError):
        game.relabel_players({pl1: pl2})


def test_relabel_players_swap():
    game = gbt.StrategicGame([2, 2])
    a, b = game.get_players()
    game.relabel_players({a: b, b: a})
    assert game.get_players() == [b, a]


def test_relabel_players_swap_tree():
    game = gbt.ExtensiveGame(["Alice", "Bob"])
    game.relabel_players({"Alice": "Bob", "Bob": "Alice"})
    assert game.get_players() == ["Bob", "Alice"]


def test_relabel_players_duplicate_raises_valueerror():
    game = gbt.StrategicGame([2, 2, 2])
    a, b, _ = game.get_players()
    with pytest.raises(ValueError):
        game.relabel_players({a: b})
    with pytest.raises(ValueError):
        game.relabel_players({a: "X", b: "X"})


@pytest.mark.parametrize("bad", ["", " x"])
def test_relabel_players_bad_label_raises_and_leaves_game_unchanged(bad: str):
    game = gbt.StrategicGame([2, 2])
    a, b = game.get_players()
    with pytest.raises(ValueError):
        game.relabel_players({a: "X", b: bad})
    assert game.get_players() == [a, b]


def test_relabel_players_unknown_label_strictness():
    game = gbt.StrategicGame([2, 2])
    a = game.get_players()[0]
    with pytest.raises(KeyError):
        game.relabel_players({"no-such-player": "X"})
    game.relabel_players({"no-such-player": "X", a: "Y"}, strict=False)
    assert game.get_players()[0] == "Y"


def test_relabel_players_chance_key_raises_even_when_not_strict():
    """The chance player's label is reserved; a key equal to it is an error."""
    game = gbt.ExtensiveGame(["Alice"])
    with pytest.raises(ValueError):
        game.relabel_players({"Chance": "Nature"})
    with pytest.raises(ValueError):
        game.relabel_players({"Chance": "Nature"}, strict=False)


def test_strategic_game_set_players_add():
    game = gbt.StrategicGame([2, 2])
    labels = game.get_players()
    game.set_players(labels + ["Player 3"])
    new_player = "Player 3"
    assert len(game.get_players()) == 3
    assert len(game.get_strategies(new_player)) == 1
    assert next(iter(game.get_strategies(new_player))) == "1"


def test_extensive_game_set_players_add():
    game = gbt.ExtensiveGame()
    game.set_players(["Alice"])
    pl1 = game.get_players()[0]
    assert len(game.get_players()) == 1
    assert len(game.get_infosets(pl1)) == 0
    assert len(game.get_strategies(pl1)) == 1


def test_strategic_game_set_strategies_add():
    game = gbt.StrategicGame([2, 2])
    pl1, pl2 = game.get_players()
    game.set_strategies(pl1, list(game.get_strategies(pl1)) + ["new strategy"])
    assert len(game.get_strategies(pl1)) == 3
    # This second add also ensures that we are testing the case where there
    # are null outcomes in the table
    game.set_strategies(pl2, list(game.get_strategies(pl2)) + ["new strategy"])
    assert len(game.get_strategies(pl2)) == 3


def test_extensive_game_set_strategies():
    """`set_strategies` does not exist on a game with a tree representation."""
    game = gbt.ExtensiveGame(["Alice"])
    with pytest.raises(AttributeError):
        game.set_strategies("Alice", ["new strategy"])


def _tag_contingencies(game: gbt.Game) -> None:
    """Gives every contingency's outcome a payoff vector that encodes the
    strategy labels of the contingency, so a contingency's expected payoffs
    can be recomputed from its strategies' labels after the game is mutated.
    """
    players = game.get_players()
    for n, contingency in enumerate(game.get_contingencies(), start=1):
        payoffs = {
            player: int(f"{pl_index}{contingency[player]}")
            for pl_index, player in enumerate(players)
        }
        game.make_outcome(contingency, payoffs, f"c{n}")


def test_strategic_game_set_strategies_drop_preserves_other_payoffs():
    game = gbt.StrategicGame([4, 2, 2])
    pl1, pl2, pl3 = game.get_players()
    _tag_contingencies(game)

    # Record expected payoffs by label (a stable identity), for the
    # strategies of pl1 that survive dropping its second strategy.
    surviving = [s for s in game.get_strategies(pl1) if s != "2"]
    expected = {
        (s1, s2, s3):
            game.get_payoffs({pl1: s1, pl2: s2, pl3: s3})
        for s1 in game.get_strategies(pl1) if s1 in surviving
        for s2 in game.get_strategies(pl2) for s3 in game.get_strategies(pl3)
    }

    game.set_strategies(pl1, surviving, drop=True)

    assert list(game.get_strategies(pl1)) == surviving
    for s1 in game.get_strategies(pl1):
        for s2 in game.get_strategies(pl2):
            for s3 in game.get_strategies(pl3):
                key = (s1, s2, s3)
                actual = game.get_payoffs(
                    {pl1: s1, pl2: s2, pl3: s3}
                )
                assert actual == expected[key]


def test_strategic_game_set_strategies_drop_first_preserves_other_payoffs():
    game = gbt.StrategicGame([3, 2])
    pl1, pl2 = game.get_players()
    _tag_contingencies(game)

    surviving = [s for s in game.get_strategies(pl1) if s != "1"]
    expected = {
        (s1, s2): game.get_payoffs({pl1: s1, pl2: s2})
        for s1 in game.get_strategies(pl1) if s1 in surviving
        for s2 in game.get_strategies(pl2)
    }

    game.set_strategies(pl1, surviving, drop=True)

    assert list(game.get_strategies(pl1)) == surviving
    for s1 in game.get_strategies(pl1):
        for s2 in game.get_strategies(pl2):
            key = (s1, s2)
            actual = game.get_payoffs({pl1: s1, pl2: s2})
            assert actual == expected[key]


def test_strategic_game_set_strategies_empty():
    game = gbt.StrategicGame([1, 2])
    pl1 = game.get_players()[0]
    with pytest.raises(gbt.UndefinedOperationError):
        game.set_strategies(pl1, [], drop=True)


@pytest.mark.parametrize("label", games.VALID_LABELS)
def test_set_strategies_label_valid(label):
    game = gbt.StrategicGame([2, 2])
    pl1 = game.get_players()[0]
    game.set_strategies(pl1, list(game.get_strategies(pl1)) + [label])
    assert list(game.get_strategies(pl1))[-1] == label


@pytest.mark.parametrize("label", games.INVALID_LABELS)
def test_set_strategies_label_invalid_raises_valueerror(label):
    game = gbt.StrategicGame([2, 2])
    pl1 = game.get_players()[0]
    with pytest.raises(ValueError):
        game.set_strategies(pl1, list(game.get_strategies(pl1)) + [label])


def test_set_strategies_requires_iterable_of_str():
    game = gbt.StrategicGame([2, 2])
    pl1 = game.get_players()[0]
    with pytest.raises(TypeError):
        game.set_strategies(pl1, "12")
    with pytest.raises(TypeError):
        game.set_strategies(pl1, [1, 2])


def test_strategy_label_empty_raises_valueerror():
    game = gbt.StrategicGame([2, 2])
    pl1 = game.get_players()[0]
    strategy = next(iter(game.get_strategies(pl1)))
    with pytest.raises(ValueError):
        game.relabel_strategies(pl1, {strategy: ""})


def test_strategy_label_duplicate_within_player_raises_valueerror():
    game = gbt.StrategicGame([2, 2])
    pl1 = game.get_players()[0]
    s1, s2 = game.get_strategies(pl1)
    with pytest.raises(ValueError):
        game.relabel_strategies(pl1, {s2: s1})


@pytest.mark.parametrize(
    "game,exp_min_payoffs,exp_max_payoffs",
    [
        # NFGs
        (
            games.read_from_file("profiles/local_max_cut_2x2x2.nfg"),
            [-1, 0, -1],
            [2, 4, 2]
        ),
        (gbt.catalog.load("journals/ijgt/selten1975/fig2"), [0, 0], [2, 3]),
        # EFGs only terminal outcomes
        (games.create_kuhn_poker_efg(), [-2, -2], [2, 2]),
        (games.create_stripped_down_poker_efg(), [-2, -2], [2, 2]),
        # with non-terminal outcomes
        (games.create_kuhn_poker_efg(nonterm_outcomes=True), [-2, -2], [2, 2]),
        (games.create_stripped_down_poker_efg(nonterm_outcomes=True), [-2, -2], [2, 2]),
        # AGGs (per-player payoff bounds raise on a BAGG; see test_agg.py)
        (games.read_from_file("agg/2x2.agg"), [-10, -10], [95, 95]),
    ],
)
def test_player_get_min_max_payoff(game: gbt.Game, exp_min_payoffs: list, exp_max_payoffs: list):
    for player, exp_min, exp_max in zip(
        game.get_players(), exp_min_payoffs, exp_max_payoffs, strict=True
    ):
        assert game.get_min_payoff(player) == exp_min
        assert game.get_max_payoff(player) == exp_max


def test_player_get_min_payoff_nonterminal_outcomes():
    """Test whether `get_min_payoff` correctly reports minimum payoffs
    when there are non-terminal outcomes.
    """
    game = games.create_stripped_down_poker_efg()
    assert game.get_min_payoff("Professor") == -2
    assert game.get_min_payoff("Student") == -2
    game.make_outcome(gbt.H.path(), {"Professor": -1, "Student": -1}, "outcome")
    assert game.get_min_payoff("Professor") == -3
    assert game.get_min_payoff("Student") == -3


def test_player_get_min_payoff_null_outcome():
    """Test whether `get_min_payoff` correctly reports minimum payoffs
    in a strategic game with a null outcome."""
    game = gbt.StrategicGame.from_arrays([[1, 1], [1, 1]], [[2, 2], [2, 2]])
    pl1, pl2 = game.get_players()
    assert game.get_min_payoff(pl1) == 1
    assert game.get_min_payoff(pl2) == 2
    game.set_strategies(pl1, list(game.get_strategies(pl1)) + ["new strategy"])
    # Currently the outcomes associated with the new entries in the table
    # are null outcomes.  So now minimum payoff should be zero from those.
    for player in game.get_players():
        assert game.get_min_payoff(player) == 0


def test_player_get_max_payoff_nonterminal_outcomes():
    """Test whether `get_max_payoff` correctly reports maximum payoffs
    when there are non-terminal outcomes.
    """
    game = games.create_stripped_down_poker_efg()
    assert game.get_max_payoff("Professor") == 2
    assert game.get_max_payoff("Student") == 2
    game.make_outcome(gbt.H.path(), {"Professor": -1, "Student": -1}, "outcome")
    assert game.get_max_payoff("Professor") == 1
    assert game.get_max_payoff("Student") == 1


def test_player_get_max_payoff_null_outcome():
    """Test whether `get_max_payoff` correctly reports maximum payoffs
    in a strategic game with a null outcome."""
    game = gbt.StrategicGame.from_arrays([[-1, -1], [-1, -1]], [[-2, -2], [-2, -2]])
    pl1, pl2 = game.get_players()
    assert game.get_max_payoff(pl1) == -1
    assert game.get_max_payoff(pl2) == -2
    game.set_strategies(pl1, list(game.get_strategies(pl1)) + ["new strategy"])
    # Currently the outcomes associated with the new entries in the table
    # are null outcomes.  So now minimum payoff should be zero from those.
    for player in game.get_players():
        assert game.get_max_payoff(player) == 0


def test_set_strategies_duplicate_label_raises_and_leaves_game_unchanged():
    game = gbt.StrategicGame([2, 2])
    pl = game.get_players()[0]
    labels = list(game.get_strategies(pl))
    with pytest.raises(ValueError):
        game.set_strategies(pl, labels + [labels[0]])
    assert list(game.get_strategies(pl)) == labels


def test_set_strategies_empty_label_raises_and_leaves_game_unchanged():
    game = gbt.StrategicGame([2, 2])
    pl = game.get_players()[0]
    labels = list(game.get_strategies(pl))
    with pytest.raises(ValueError):
        game.set_strategies(pl, labels + [""])
    assert list(game.get_strategies(pl)) == labels


def test_set_players_empty_raises():
    game = gbt.StrategicGame([2, 2])
    with pytest.raises(gbt.UndefinedOperationError):
        game.set_players([], drop=True)


def test_set_players_reorder_transposes_table():
    """Reordering the players permutes the axes of the payoff table."""
    game = gbt.StrategicGame.from_arrays([[1, 2, 3], [4, 5, 6]], [[7, 8, 9], [10, 11, 12]])
    a, b = game.get_players()
    game.set_players([b, a])
    assert game.get_players() == [b, a]
    assert game.to_arrays()[0].tolist() == [[7, 10], [8, 11], [9, 12]]
    assert game.to_arrays()[1].tolist() == [[1, 4], [2, 5], [3, 6]]


def test_set_players_add_then_drop_round_trips():
    game = gbt.StrategicGame.from_arrays([[1, 2], [3, 4]], [[5, 6], [7, 8]])
    labels = game.get_players()
    game.set_players(labels + ["X"])
    assert all(game.get_payoffs(c)["X"] == 0 for c in game.get_contingencies())
    game.set_players(labels, drop=True)
    assert game.get_players() == labels
    assert game.to_arrays()[0].tolist() == [[1, 2], [3, 4]]


def test_set_players_drop_requires_deletable_player():
    game = gbt.StrategicGame([2, 2])
    a, _ = game.get_players()
    with pytest.raises(gbt.UndefinedOperationError):
        game.set_players([a], drop=True)
    tree = games.create_stripped_down_poker_efg()
    with pytest.raises(gbt.UndefinedOperationError):
        tree.set_players(["Student"], drop=True)


def test_set_players_unconfirmed_drop_and_disabled_add_raise():
    game = gbt.StrategicGame([2, 2])
    labels = game.get_players()
    with pytest.raises(ValueError):
        game.set_players(labels[:1])
    with pytest.raises(ValueError):
        game.set_players(labels + ["X"], add=False)
    assert game.get_players() == labels
