import numpy as np
import pytest

import pygambit as gbt

from . import games


@pytest.mark.parametrize(
    "players,title", [([], "New game"), (["Alice", "Bob"], "A poker game")]
)
def test_new_tree(players: list, title: str | None):
    game = gbt.ExtensiveGame(players=players, title=title)
    assert len(game.get_players()) == len(players)
    for player, label in zip(game.get_players(), players, strict=True):
        assert player == label
    assert game.title == title


@pytest.mark.parametrize("title", ["My game's new title"])
def test_game_title(title: str):
    game = gbt.ExtensiveGame()
    game.title = title
    assert game.title == title


@pytest.mark.parametrize(
    "description", ["This describes the game in more detail than the title"]
)
def test_game_description(description: str):
    game = gbt.ExtensiveGame()
    game.description = description
    assert game.description == description


@pytest.mark.parametrize(
    "text",
    [
        " leading and trailing spaces, and  double  spaces ",
        "a\ttab\nand\na newline",
        "日本語 title with a trailing space ",
    ],
)
def test_game_title_accepts_text_invalid_for_a_label(text: str):
    """Title/description have no printable-character or spacing restriction (#862):
    only well-formedness of the UTF-8 text is required, unlike object labels."""
    game = gbt.ExtensiveGame()
    game.title = text
    game.description = text
    assert game.title == text
    assert game.description == text


@pytest.mark.parametrize("players", [["Alice"], ["Oscar", "Felix"]])
def test_game_set_players_label(players: list):
    game = gbt.ExtensiveGame()
    game.set_players(players)
    for player, label in zip(game.get_players(), players, strict=True):
        assert player == label


@pytest.mark.parametrize("game_input,expected_result", [
    # Games with perfect recall from files (game_input is a string)
    (gbt.catalog.load("journals/ijgt/selten1975/fig2"), True),
    (games.create_stripped_down_poker_efg(), True),
    ("chance/bayesian_game_two_stages.efg", True),
    # Games with perfect recall from generated games (game_input is a gbt.Game object)
    # - Centipede games
    (games.Centipede.get_test_data(N=4, m0=2, m1=7)[0], True),
    # - Two-player binary tree games
    (games.BinEfgTwoPlayer.get_test_data(level=4)[0], True),
    # - Three-player binary tree games
    (games.BinEfgThreePlayer.get_test_data(level=3)[0], True),

    # Games with imperfect recall from files (game_input is a string)
    # - imperfect recall without absent-mindedness
    (gbt.catalog.load("journals/geb/wichardt2008"), False),  # forgetting past action
    # forgetting past information; variant of Gilboa (GEB, 1997)
    ("imperfect_recall/gilboa1997_fig2_two_players.efg", False),
    # - imperfect recall with absent-mindedness
    ("absent_mindedness/driver_one_player.efg", False),  # 1 player, one infoset unreached
    ("absent_mindedness/driver_two_players.efg", False),  # 2 players, one infoset unreached
    # 2 players + forgetting past action; P1 has one infoset
    ("absent_mindedness/rsf_counterexample.efg", False),
    ("absent_mindedness/two_hops.efg", False),  # 2 players, one AM-infoset each
])
def test_is_perfect_recall(game_input, expected_result: bool):
    """
    Verify the IsPerfectRecall implementation against a suite of games
    with and without the perfect recall, from both files and generation.
    """
    game = None
    if isinstance(game_input, str):
        game = games.read_from_file(game_input)
    elif isinstance(game_input, gbt.Game):
        game = game_input
    else:
        pytest.fail(f"Unknown type for game_input: {type(game_input)}")

    assert game.is_perfect_recall() == expected_result


@pytest.mark.parametrize("game_input,expected_result", [
    (gbt.catalog.load("journals/geb/wichardt2008"), {"Player 1": False, "Player 2": True}),
    ("imperfect_recall/forgotten_information.efg", {"Player 1": True, "Player 2": False}),
    ("absent_mindedness/rsf_counterexample.efg", {"Player 1": False, "Player 2": True}),
    (games.create_stripped_down_poker_efg(), {"Professor": True, "Student": True}),
    ("chance/bayesian_game_two_stages.efg", {"Player 1": True, "Player 2": True}),
    ("imperfect_recall/gilboa1997_fig2_two_players.efg", {"Player 1": False, "Player 2": True}),
    ("agg/2x2.agg", {"1": True, "2": True}),
])
def test_has_perfect_recall(game_input, expected_result: dict):
    """
    Verify the HasPerfectRecall implementation, for individual players, against games
    with and without perfect recall, and in each representation.
    """
    game = (games.read_from_file(game_input) if isinstance(game_input, str) else game_input)
    assert set(game.get_players()) == set(expected_result)
    for player, expected in expected_result.items():
        assert game.has_perfect_recall(player) == expected


def test_has_perfect_recall_trivial_game():
    game = gbt.ExtensiveGame(players=["Alice", "Bob"])
    assert game.has_perfect_recall("Alice")
    assert game.has_perfect_recall("Bob")


def test_getting_payoff_by_label_string():
    game = games.read_from_file("mutation/two_player_tree.efg")
    s1 = game.get_strategies("Player 1")
    s2 = game.get_strategies("Player 2")
    assert game.get_payoffs({"Player 1": s1[0], "Player 2": s2[0]})["Player 1"] == 2
    assert game.get_payoffs({"Player 1": s1[0], "Player 2": s2[1]})["Player 1"] == 2
    assert game.get_payoffs({"Player 1": s1[1], "Player 2": s2[0]})["Player 1"] == 4
    assert game.get_payoffs({"Player 1": s1[1], "Player 2": s2[1]})["Player 1"] == 6
    assert game.get_payoffs({"Player 1": s1[0], "Player 2": s2[0]})["Player 2"] == 3
    assert game.get_payoffs({"Player 1": s1[0], "Player 2": s2[1]})["Player 2"] == 3
    assert game.get_payoffs({"Player 1": s1[1], "Player 2": s2[0]})["Player 2"] == 5
    assert game.get_payoffs({"Player 1": s1[1], "Player 2": s2[1]})["Player 2"] == 7


def test_getting_payoff_non_str_key_raises():
    """`get_payoffs`'s contingency keys must be player labels (`str`)."""
    game = games.read_from_file("mutation/two_player_tree.efg")
    s1 = next(iter(game.get_strategies("Player 1")))
    s2 = next(iter(game.get_strategies("Player 2")))
    with pytest.raises(TypeError):
        _ = game.get_payoffs({1: s1, "Player 2": s2})


def test_outcome_index_exception_label():
    game = games.read_from_file("mutation/two_player_tree.efg")
    s1 = next(iter(game.get_strategies("Player 1")))
    s2 = next(iter(game.get_strategies("Player 2")))
    with pytest.raises(KeyError):
        _ = game.get_payoffs({"Player 1": s1, "Player 2": s2})["Not a player"]


@pytest.mark.parametrize(
    "game,strategy_labels,np_arrays_of_rsf",
    [
        ###############################################################################
        # 1 player; reduction; generic payoffs
        (
            games.read_from_file("reduced_strategic_form/one_player_generic_payoffs.efg"),
            [["1", "2", "3", "4", "5"]],
            [np.array(range(1, 6))],
        ),
        # 2 players; reduction possible for player 1; payoff ties
        (
            gbt.catalog.load("journals/ijgt/selten1975/fig2"),
            [["1", "2", "3"], ["1", "2"]],
            [
                np.array([[1, 1], [0, 0], [0, 2]]),
                np.array([[1, 1], [2, 3], [2, 0]]),
            ],
        ),
        # 2 players; 1 move each so no reduction possible
        (
            games.read_from_file("mutation/two_player_tree.efg"),
            [["1", "2"], ["1", "2", "3", "4"]],
            [
                np.array([[2, 2, 2, 2], [4, 6, 4, 6]]),
                np.array([[3, 3, 3, 3], [5, 7, 5, 7]]),
            ],
        ),
        # Selten's Horse: game with three players
        (
            gbt.catalog.load("journals/ijgt/selten1975/fig1"),
            [["1", "2"], ["1", "2"], ["1", "2"]],
            [
                np.array([[[1, 1], [4, 0]], [[3, 0], [3, 0]]]),
                np.array([[[1, 1], [4, 0]], [[2, 0], [2, 0]]]),
                np.array([[[1, 1], [0, 1]], [[2, 0], [2, 0]]]),
            ],
        ),
        # EFG for 2x2 zero-sum game (I,-I) where the second version is missing a terminal outcome
        (
            games.create_2x2_zero_sum_efg(),
            [["1", "2"], ["1", "2"]],
            [np.array([[1, 0], [0, 1]]), np.array([[-1, 0], [0, -1]])]
        ),
        (
            games.create_2x2_zero_sum_efg(variant="missing term outcome"),
            [["1", "2"], ["1", "2"]],
            [np.array([[1, 0], [0, 1]]), np.array([[-1, 0], [0, -1]])]
        ),
        # 2-player (zero-sum) game; reduction for both players; generic payoffs
        (
            games.read_from_file("reduced_strategic_form/two_player_generic_payoffs.efg"),
            [
                ["1", "2", "3", "4", "5", "6"],
                ["1", "2", "3", "4", "5", "6"],
            ],
            [
                np.array(
                    [
                        [1, 1, 6, 8, 9, 12],
                        [1, 1, 7, 10, 11, 12],
                        [2, 4, 6, 8, 9, 12],
                        [2, 4, 7, 10, 11, 12],
                        [3, 5, 6, 8, 9, 12],
                        [3, 5, 7, 10, 11, 12],
                    ]
                ),
                np.array(
                    [
                        [-1, -1, -6, -8, -9, -12],
                        [-1, -1, -7, -10, -11, -12],
                        [-2, -4, -6, -8, -9, -12],
                        [-2, -4, -7, -10, -11, -12],
                        [-3, -5, -6, -8, -9, -12],
                        [-3, -5, -7, -10, -11, -12],
                    ]
                ),
            ],
        ),
        # 2-player (zero-sum) game; binary tree; reduction for player 1; generic payoffs
        (
            games.read_from_file("reduced_strategic_form/binary_tree_3_levels.efg"),
            [
                ["1", "2", "3", "4"],
                ["1", "2"],
            ],
            [
                np.array([[1, 3], [2, 4], [5, 7], [6, 8]]),
                np.array([[-1, -3], [-2, -4], [-5, -7], [-6, -8]]),
            ],
        ),
        # # 2-player game from GTE survey; reduction for both players; payoff ties
        (
            games.load_catalog("journals/cms/savanivonstengel2015/fig20"),
            [
                ["1", "2", "3", "4", "5"],
                ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
            ],
            [
                np.array(
                    [
                        [2, 2, 2, 2, 0, 0, 0, 0, 5, 5, 5, 5],
                        [7, 7, 4, 4, 7, 7, 4, 4, 7, 7, 4, 4],
                        [3, 7, 3, 7, 3, 7, 3, 7, 3, 7, 3, 7],
                        [8, 2, 8, 2, 8, 2, 8, 2, 8, 2, 8, 2],
                        [6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6],
                    ]
                ),
                np.array(
                    [
                        [8, 8, 8, 8, 1, 1, 1, 1, 2, 2, 2, 2],
                        [6, 6, 2, 2, 6, 6, 2, 2, 6, 6, 2, 2],
                        [7, 8, 7, 8, 7, 8, 7, 8, 7, 8, 7, 8],
                        [3, 2, 3, 2, 3, 2, 3, 2, 3, 2, 3, 2],
                        [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4],
                    ]
                ),
            ],
        ),
        ###########################################################################
        # Games with chance nodes
        ###########################################################################
        # 2-player long centipede game with chance playing at the root twice
        (
            gbt.catalog.load("journals/econometrica/mckelveypalfrey1992/fig8_6move"),
            [
                ["1", "2", "3", "4"],
                ["1", "2", "3", "4"],
            ],
            [
                np.array(
                    [
                        ["20027/50000", "5081/12500", "2689/6250", "163/250"],
                        ["541/2500", "19931/12500", "5057/3125", "46/25"],
                        ["3299/12500", "2681/3125", "19907/3125", "824/125"],
                        ["227/500", "131/125", "428/125", "128/5"],
                    ]
                ),
                np.array(
                    [
                        ["2689/25000", "3283/25000", "5659/25000", "163/1000"],
                        ["3983/5000", "2677/6250", "3271/6250", "23/50"],
                        ["5053/6250", "19903/6250", "5348/3125", "206/125"],
                        ["107/125", "404/125", "1592/125", "32/5"],
                    ]
                ),
            ],
        ),
        # Stripped-down poker; 2 player zero-sum game with chance at the root
        (
            games.create_stripped_down_poker_efg(),
            [["1", "2", "3", "4"], ["1", "2"]],
            [
                np.array([[0, 1], ["1/2", 0], ["-3/2", 0], [-1, -1]]),
                np.array([[0, -1], ["-1/2", 0], ["3/2", 0], [1, 1]]),
            ],
        ),
        (
            games.create_stripped_down_poker_efg(nonterm_outcomes=True),
            [["1", "2", "3", "4"], ["1", "2"]],
            [
                np.array([[0, 1], ["1/2", 0], ["-3/2", 0], [-1, -1]]),
                np.array([[0, -1], ["-1/2", 0], ["3/2", 0], [1, 1]]),
            ],
        ),
        # Nature playing at the root, 2 players, no reduction, non-generic payoffs
        (
            games.read_from_file("chance/chance_first_nongeneric.efg"),
            [["1", "2"], ["1", "2", "3", "4"]],
            [
                np.array([[-1, -1, 2, 2], [0, 0, 0, 0]]),
                np.array([[-1, -1, 2, 2], [3, 4, 3, 4]]),
            ],
        ),
        # Nature playing at the root, 2 players, no reduction, generic payoffs
        (
            games.read_from_file("chance/chance_first_generic.efg"),
            [["1", "2"], ["1", "2", "3", "4"]],
            [
                np.array([[3, 3, 4, 4], [5, 6, 5, 6]]),
                np.array([[-3, -3, -4, -4], [-5, -6, -5, -6]]),
            ],
        ),
        # Nature playing last determining the payoffs, 2 players, no reduction, non-generic payoffs
        (
            games.read_from_file("chance/chance_last_nongeneric.efg"),
            [["1", "2"], ["1", "2", "3", "4"]],
            [
                np.array([[-1, -1, 2, 2], [0, 0, 0, 0]]),
                np.array([[-1, -1, 2, 2], [3, 4, 3, 4]]),
            ],
        ),
        # Nature playing last determining the payoffs, 2 players, no reduction, generic payoffs
        (
            games.read_from_file("chance/chance_last_generic.efg"),
            [["1", "2"], ["1", "2", "3", "4"]],
            [
                np.array(
                    [["3/2", "3/2", "7/2", "7/2"], ["11/2", "15/2", "11/2", "15/2"]]
                ),
                np.array(
                    [
                        ["-3/2", "-3/2", "-7/2", "-7/2"],
                        ["-11/2", "-15/2", "-11/2", "-15/2"],
                    ]
                ),
            ],
        ),
        # Centipede
        (games.Centipede.get_test_data(N=3, m0=2, m1=7)),
        (games.Centipede.get_test_data(N=4, m0=2, m1=7)),
        (games.Centipede.get_test_data(N=5, m0=2, m1=7)),
        (games.Centipede.get_test_data(N=3, m0=1, m1=3)),
        (games.Centipede.get_test_data(N=4, m0=1, m1=3)),
        (games.Centipede.get_test_data(N=5, m0=1, m1=3)),
        (games.Centipede.get_test_data(N=9, m0=3, m1=11)),
        # Two player binary tree
        (games.BinEfgTwoPlayer.get_test_data(level=1)),
        (games.BinEfgTwoPlayer.get_test_data(level=2)),
        (games.BinEfgTwoPlayer.get_test_data(level=3)),
        (games.BinEfgTwoPlayer.get_test_data(level=4)),
        (games.BinEfgTwoPlayer.get_test_data(level=5)),
        (games.BinEfgTwoPlayer.get_test_data(level=6)),
        # Three player binary tree
        (games.BinEfgThreePlayer.get_test_data(level=1)),
        (games.BinEfgThreePlayer.get_test_data(level=2)),
        (games.BinEfgThreePlayer.get_test_data(level=3)),
        (games.BinEfgThreePlayer.get_test_data(level=4)),
        (games.BinEfgThreePlayer.get_test_data(level=5)),
        # One player IR binary tree
        (games.BinEfgOnePlayerIR.get_test_data(level=1)),
        (games.BinEfgOnePlayerIR.get_test_data(level=2)),
        (games.BinEfgOnePlayerIR.get_test_data(level=3)),
        (games.BinEfgOnePlayerIR.get_test_data(level=4)),
        (games.BinEfgOnePlayerIR.get_test_data(level=5)),
        (games.BinEfgOnePlayerIR.get_test_data(level=6)),
        #
        # I M P E R F E C T   R E C A L L --- commented out in the test suite
        # Wichardt (2008): binary tree of height 3; 2 players; the root player forgets the action
        # (
        #    gbt.catalog.load("journals/geb/wichardt2008"),
        #    [["1", "2", "3", "4"], ["1", "2"]],
        #    [
        #        np.array([[1, -1], [-5, -5], [-5, -5], [-1, 1]]),
        #        np.array([[-1, 1], [5, 5], [5, 5], [1, -1]]),
        #    ],
        # ),
    ],
)
def test_reduced_strategic_form(
    game: gbt.Game, strategy_labels: list, np_arrays_of_rsf: list | None
):
    """
    We test two things:
        - that the strategy labels are as expected
          (labelled by sequential per-player integers, not by the numbers of prescribed actions)
        - that the payoff tables are correct, which is done via game.to_arrays()
    """
    arrays = game.to_arrays()

    for player, labels, exp_raw, arr in zip(
        game.get_players(), strategy_labels, np_arrays_of_rsf, arrays, strict=True
    ):
        assert labels == game.get_strategies(player)
        assert (arr == games.vectorized_make_rational(exp_raw)).all()


@pytest.mark.parametrize(
    "game,strategy_maps",
    [
        ###############################################################################
        # 1 player; reduction after the first move
        (
            games.read_from_file("reduced_strategic_form/one_player_generic_payoffs.efg"),
            [[("1", "1"), ("1", "2"), ("2", "*"), ("3", "*"), ("4", "*")]],
        ),
        # 2 players; reduction for player 1
        (
            gbt.catalog.load("journals/ijgt/selten1975/fig2"),
            [[("1", "*"), ("2", "1"), ("2", "2")], [("1",), ("2",)]],
        ),
        # 2 players; reduction for both players
        (
            games.read_from_file("reduced_strategic_form/two_player_generic_payoffs.efg"),
            [
                [
                    ("1", "*", "1"), ("1", "*", "2"), ("2", "1", "1"),
                    ("2", "1", "2"), ("2", "2", "1"), ("2", "2", "2"),
                ],
                [
                    ("1", "1", "*"), ("1", "2", "*"), ("2", "*", "*"),
                    ("3", "*", "1"), ("3", "*", "2"), ("4", "*", "*"),
                ],
            ],
        ),
        # binary tree; reduction for player 1
        (
            games.read_from_file("reduced_strategic_form/binary_tree_3_levels.efg"),
            [
                [("1", "1", "*"), ("1", "2", "*"), ("2", "*", "1"), ("2", "*", "2")],
                [("1",), ("2",)],
            ],
        ),
        # game from GTE survey; reduction for both players
        (
            games.load_catalog("journals/cms/savanivonstengel2015/fig20"),
            [
                [("1", "*"), ("2", "*"), ("3", "1"), ("3", "2"), ("4", "*")],
                [
                    ("1", "*", "1", "1"), ("1", "*", "1", "2"),
                    ("1", "*", "2", "1"), ("1", "*", "2", "2"),
                    ("2", "1", "1", "1"), ("2", "1", "1", "2"),
                    ("2", "1", "2", "1"), ("2", "1", "2", "2"),
                    ("2", "2", "1", "1"), ("2", "2", "1", "2"),
                    ("2", "2", "2", "1"), ("2", "2", "2", "2"),
                ],
            ],
        ),
        ###########################################################################
        # Games with chance nodes
        ###########################################################################
        # chance-rooted long centipede game
        (
            gbt.catalog.load("journals/econometrica/mckelveypalfrey1992/fig8_6move"),
            [
                [
                    ("1", "*", "*", "1", "1", "1"), ("2", "1", "*", "1", "1", "1"),
                    ("2", "2", "1", "1", "1", "1"), ("2", "2", "2", "1", "1", "1"),
                ],
            ] * 2,
        ),
        # stripped-down poker; chance-rooted, no reduction for either player
        (
            games.create_stripped_down_poker_efg(),
            [
                [("1", "1"), ("1", "2"), ("2", "1"), ("2", "2")],
                [("1",), ("2",)],
            ],
        ),
        # Centipede
        (games.Centipede.get_map_test_data(N=3, m0=2, m1=7)),
        (games.Centipede.get_map_test_data(N=4, m0=2, m1=7)),
        (games.Centipede.get_map_test_data(N=5, m0=2, m1=7)),
        (games.Centipede.get_map_test_data(N=9, m0=3, m1=11)),
        # Two player binary tree
        (games.BinEfgTwoPlayer.get_map_test_data(level=1)),
        (games.BinEfgTwoPlayer.get_map_test_data(level=2)),
        (games.BinEfgTwoPlayer.get_map_test_data(level=3)),
        (games.BinEfgTwoPlayer.get_map_test_data(level=4)),
        (games.BinEfgTwoPlayer.get_map_test_data(level=5)),
        (games.BinEfgTwoPlayer.get_map_test_data(level=6)),
        # Three player binary tree
        (games.BinEfgThreePlayer.get_map_test_data(level=1)),
        (games.BinEfgThreePlayer.get_map_test_data(level=2)),
        (games.BinEfgThreePlayer.get_map_test_data(level=3)),
        (games.BinEfgThreePlayer.get_map_test_data(level=4)),
        (games.BinEfgThreePlayer.get_map_test_data(level=5)),
        # One player IR binary tree
        (games.BinEfgOnePlayerIR.get_map_test_data(level=1)),
        (games.BinEfgOnePlayerIR.get_map_test_data(level=2)),
        (games.BinEfgOnePlayerIR.get_map_test_data(level=3)),
        (games.BinEfgOnePlayerIR.get_map_test_data(level=4)),
        (games.BinEfgOnePlayerIR.get_map_test_data(level=5)),
        (games.BinEfgOnePlayerIR.get_map_test_data(level=6)),
    ],
)
def test_reduced_strategy_maps(game: gbt.Game, strategy_maps: list):
    """
    Verify the action assignments of reduced strategies.

    Strategy labels are sequential integers and so no longer describe which action
    a strategy prescribes at each information set; the mapping is reconstructed via
    `Game.get_behavior`.  A "*" marks an information set at which the strategy
    prescribes no action, being unreachable given the strategy's own earlier actions.
    """
    for player, expected_maps in zip(game.get_players(), strategy_maps, strict=True):
        for strategy, expected in zip(game.get_strategies(player), expected_maps, strict=True):
            behavior = game.get_behavior(player, strategy)
            assert tuple(
                "*" if (
                    action := behavior.get(gbt.H.path(*history.actions))
                ) is None
                else str(game.get_actions(gbt.H.path(*history.actions)).index(action) + 1)
                for history in games.player_infosets(game, player)
            ) == expected


@pytest.mark.parametrize(
    "standard,modified",
    [
        (
            games.read_from_file("equilibria/win_lose_perfect_info.efg"),
            games.read_from_file("equilibria/win_lose_perfect_info_nonterm_outcomes.efg")
        ),
        (
            games.read_from_file("equilibria/three_player.efg"),
            games.read_from_file("equilibria/three_player_nonterm_outcomes.efg")
        ),
        (
            games.read_from_file("chance/chance_in_middle.efg"),
            games.read_from_file("chance/chance_in_middle_nonterm_outcomes.efg")
        ),
        (
            games.read_from_file("equilibria/non_const_sum.efg"),
            games.read_from_file("equilibria/non_const_sum_missing_term_outcomes.efg"),
        ),
        (
            games.read_from_file("equilibria/entry_accommodation.efg"),
            games.read_from_file("equilibria/entry_accommodation_nonterm_outcomes.efg")
        ),
        (
            games.read_from_file("chance/two_player_chance.efg"),
            games.read_from_file("chance/two_player_chance_nonterm_outcomes_missing_term_outcomes.efg"),
        ),
        (
            games.create_kuhn_poker_efg(),
            games.create_kuhn_poker_efg(nonterm_outcomes=True)
        ),
        (
            games.create_stripped_down_poker_efg(),
            games.create_stripped_down_poker_efg(nonterm_outcomes=True)
        ),
        (
            games.create_2x2_zero_sum_efg(),
            games.create_2x2_zero_sum_efg(variant="missing term outcome"),
        ),
        (
            games.create_2x2_zero_sum_efg(),
            games.create_2x2_zero_sum_efg(variant="with nonterm outcome"),
        ),
    ],
)
def test_reduced_strategy_form_nonterminal_outcomes_consistency(standard: gbt.Game,
                                                                modified: gbt.Game):
    """
    standard: game uses only non-terminal outcomes, with all non-terminal nodes having outcomes
    modified: is payoff equivalent, but with non-terminal outcomes or missing terminal outcomes

    The test checks that the corresponding reduced strategic forms match.
    """
    arrays_s = standard.to_arrays()
    arrays_m = modified.to_arrays()
    assert (len(arrays_s) == len(arrays_m))
    for array_s, array_m in zip(arrays_s, arrays_m, strict=True):
        assert (array_s == array_m).all()
