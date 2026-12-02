#
# This file is part of Gambit
# Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
#
# FILE: src/pygambit/gametree.pxi
# Cython wrapper for the extensive (game tree) representation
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
import numpy as np


@cython.cclass
class ExtensiveGame(_StrategicFormBase):
    """A `Game` with an extensive (game tree) representation.

    Constructing ``ExtensiveGame(players, title)`` creates a trivial game tree,
    with one node, which is both root and terminal.

    .. versionchanged:: 16.1.0
        Added the `players` and `title` parameters
    .. versionchanged:: 17.0.0
        Replaces `Game.new_tree`.

    Parameters
    ----------
    players : list of str, optional
        A list of labels for the (strategic) players of the game.  If `players`
        is not specified, the game initially has no players defined other than
        the chance player.
    title : str, optional
        The title of the game.  If no title is specified, "Untitled extensive game"
        is used.
    """

    def __init__(self,
                 players: list[str] | None = None,
                 title: str = "Untitled extensive game") -> None:
        c_labels = stdvector[string]()
        for player in (players or []):
            c_labels.push_back(str(player).encode("utf-8"))
        self.game = NewTree(c_labels)
        self.title = title

    def to_efg(
        self,
        filepath_or_buffer: str | pathlib.Path | io.IOBase | None = None
    ) -> str | None:
        """Save the game to an .efg file or return its serialized representation

        Parameters
        ----------
        filepath_or_buffer : str or Path or io.IOBase or None, default None
            String, path object, or file-like object implementing a write() function.
            If None, the result is returned as a string.

        Return
        ------
        String representation of the game or None if the game is saved to a file

        See Also
        --------
        to_nfg, to_html, to_latex
        """
        return self._to_format(WriteEfgFile, filepath_or_buffer)

    def to_gtdraw(
        self,
        filepath_or_buffer: str | pathlib.Path | io.IOBase | None = None,
        *,
        level_scaling: float = 1.0,
        sublevel_scaling: float = 1.0,
        width_scaling: float = 1.0,
        shared_terminal_depth: bool = False,
    ) -> str | None:
        """Write the game as a drawing in gtdraw's format, or return it as text.

        The nodes are positioned by the layout that Gambit computes for a game tree.
        The format draws at most four players.

        Labels are written as plain text: a character that TeX treats as markup, such as
        ``$``, ``%``, ``&`` or ``#``, is escaped.  Subscripts and superscripts
        such as ``r_Y`` or ``x^2`` are not escaped.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        filepath_or_buffer : str or Path or io.IOBase or None, default None
            String, path object, or file-like object implementing a write() function.
            If None, the result is returned as a string.
        level_scaling : float, default 1.0
            Multiplies the distance between levels of the tree.
        sublevel_scaling : float, default 1.0
            Multiplies the distance between the sublevels of a level.
        width_scaling : float, default 1.0
            Multiplies the distance between leaves.
        shared_terminal_depth : bool, default False
            If True, every terminal node is drawn at the depth of the deepest node.

        Return
        ------
        String representation of the drawing or None if it is written to a file

        Raises
        ------
        ValueError
            If the game has more than four players, or a scaling is negative.

        See Also
        --------
        to_efg, to_latex
        """
        return self._save(
            WriteGtdrawFile(
                self.game, level_scaling, sublevel_scaling, width_scaling,
                shared_terminal_depth
            ),
            filepath_or_buffer
        )

    @cython.cfunc
    def _get_infosets(self, player: str) -> list[Node]:
        """Internal: like `get_infosets`, but keeps `Node` objects rather than
        materializing each into a History -- used internally where the actual node
        (not just its identifying History) is needed.
        """
        resolved_player = self._resolve_player(player, "get_infosets")
        return [
            Node.wrap(infoset.deref().GetMember(1))
            for infoset in resolved_player.deref().GetInfosets()
        ]

    def _has_absent_minded_infoset(self) -> bool:
        """Returns whether any information set of a personal player is absent-minded."""
        for player in self.game.deref().GetPlayers():
            for infoset in player.deref().GetInfosets():
                if self.game.deref().IsAbsentMinded(infoset):
                    return True
        return False

    def get_infosets(self, player: str) -> list[History]:
        """Returns a snapshot of the information sets belonging to the personal
        player `player`: the decisions at which that player chooses an action.

        One representative member's History is returned per information set, in the
        order the information sets are encountered in the pre-order depth first
        traversal of the game tree. This is a materialized snapshot, not a live view:
        it reflects the game's state at the moment of the call, and does not change if
        the game is subsequently mutated.

        Parameters
        ----------
        player : str
            The label of the personal player whose information sets to return.

        Returns
        -------
        list of History
            The History of one representative member per information set belonging to
            `player`.

        .. versionadded:: 17.0.0

        Raises
        ------
        UndefinedOperationError
            If the game does not have a tree representation.
        KeyError
            If no player in the game has label `player`; the chance player has no
            label reachable this way -- use `get_events` for its events.
        ValueError
            If `player` is an empty string or all whitespace.
        """
        return [_history_of(node) for node in self._get_infosets(player)]

    def _get_events(self) -> list[Node]:
        """Internal: like `get_events`, but keeps `Node` objects rather than
        materializing each into a History -- used internally where the actual node
        (not just its identifying History) is needed.
        """
        return [
            Node.wrap(event.deref().GetMember(1))
            for event in self.game.deref().GetChance().deref().GetInfosets()
        ]

    def get_events(self) -> list[History]:
        """Returns a snapshot of the chance player's events: the points of exogenous
        randomness, each with a probability distribution over its actions.

        One representative member's History is returned per event, in the order the
        events are encountered in the pre-order depth first traversal of the game
        tree. This is a materialized snapshot, not a live view: it reflects the
        game's state at the moment of the call, and does not change if the game is
        subsequently mutated.

        Returns
        -------
        list of History
            The History of one representative member per event.

        .. versionadded:: 17.0.0

        Raises
        ------
        UndefinedOperationError
            If the game does not have a tree representation.
        """
        return [_history_of(node) for node in self._get_events()]

    @cython.cfunc
    def _root(self) -> Node:
        """The root node of the game. Not part of the public API; the public
        equivalent is the trivial empty History, `()`, or `H.path()` as a Selector.
        """
        return Node.wrap(self.game.deref().GetRoot())

    @cython.cfunc
    def _all_nodes(self) -> list:
        """All nodes in the game, in depth-first traversal order. Not part of
        the public API; the public equivalent is `Game.get_histories(H.after())`.
        """
        return [Node.wrap(node) for node in self.game.deref().GetNodes()]

    @cython.cfunc
    def _all_histories(self) -> dict:
        """The History of every node in the game, computed in one linear sweep.
        Not part of the public API; used where most or all of a possibly-large
        game's nodes are wanted at once, in place of one `_history_of`/
        `_canonical_history` call per node.

        `_all_nodes()` yields nodes in the same pre-order the C++ core uses to
        number nodes -- and hence to pick each information set's/event's
        canonical member (`GetMember(1)`) -- so a node's canonical member is
        always already a key in the result by the time the node itself is
        reached. Building each node's History as its parent's (already-known)
        History plus one more transition, in that order, computes every node's
        History exactly once, with none of the repeated backward walking or
        redundant canonical-history recomputation that a `_history_of`/
        `_canonical_history` call per node would do.
        """
        histories: dict = {}
        for node in self._all_nodes():
            parent = cython.cast(Node, node)._parent()
            if parent is None:
                histories[node] = History(())
                continue
            branch = cython.cast(Node, node)._prior_action()
            canonical_infoset: c_GameInfoset = cython.cast(Node, branch.node)._infoset_handle()
            canonical: Node = Node.wrap(canonical_infoset.deref().GetMember(1))
            histories[node] = History(histories[parent] + (
                HistoryTransition(
                    player=branch.node.player,
                    state=histories[canonical],
                    action=branch.label,
                ),
            ))
        return histories

    @cython.cfunc
    def _get_nodes(self, selector: Selector) -> list[Node]:
        """Evaluate `selector` (an `H`-built expression) against this game.

        Internal: the `H` selector algebra's evaluator, interpreting the
        selector's ops in order, starting from the root, reusing `Node`'s
        existing (private) navigation (`_children()`, `_plays()`) rather than
        walking the C++ tree directly. Not part of the public API yet -- used to resolve
        a `Selector`/`GroupedSelector` argument to `append_move`,
        `append_event`, `append_infoset`, and `make_outcome`.
        """
        current: list = None
        for op in selector._ops:
            if isinstance(op, _AfterStep):
                candidates = self._all_nodes() if current is None else current
                current = [n for n in candidates if _matches_suffix(n, op.labels)]
                continue
            if current is None:
                current = [self._root()]
            if isinstance(op, _PathStep):
                for step in op.steps:
                    current = (
                        [
                            child
                            for node in current
                            for child in cython.cast(Node, node)._children()
                        ]
                        if step is Ellipsis
                        else [cython.cast(Node, node)._children()[step] for node in current]
                    )
            elif isinstance(op, _PlaysStep):
                current = [
                    play for node in current for play in cython.cast(Node, node)._plays()
                ]
            elif isinstance(op, _FilterStep):
                current = [
                    node for node in current
                    if op.predicate(HistoryView._wrap(node, _history_of(node)))
                ]
            else:
                raise TypeError(f"_get_nodes(): unknown selector op {op!r}")
        if current is None:
            current = [self._root()]
        return list(dict.fromkeys(current))

    def _get_histories(self, selector: Selector) -> list[History]:
        """Evaluate `selector` (an `H`-built expression) against this game,
        materializing each result as a `History` -- carrying no reference to
        this game.

        Internal: the History-materializing counterpart to `_get_nodes`, kept
        for use by `_get_groups` and tests. Not part of the public API yet.
        """
        return [_history_of(node) for node in self._get_nodes(selector)]

    def get_histories(self, selector: Selector) -> list[History]:
        """Returns the Histories of the nodes that `selector` resolves to.

        Parameters
        ----------
        selector : Selector
            An `H`-built expression, evaluated against this game.

        Returns
        -------
        list of History
            The Histories of the matching nodes, in the order `selector`
            produces them.

        .. versionadded:: 17.0.0

        Raises
        ------
        TypeError
            If `selector` is not a `Selector`.
        """
        if not isinstance(selector, Selector):
            raise TypeError(
                f"get_histories(): selector must be a Selector, not "
                f"{selector.__class__.__name__}"
            )
        return self._get_histories(selector)

    def get_player(self, history: Selector) -> str | None:
        """Returns the label of the player associated with the node that
        `history` resolves to: the one who makes the decision, if this is a
        personal node, or the chance player, if this is an event.

        Parameters
        ----------
        history : Selector
            An `H`-built expression, evaluated against this game, that must
            resolve to exactly one node.

        Returns
        -------
        str or None
            The label of the player who owns the node, or `None` if the node
            is terminal, which has no player.

        .. versionadded:: 17.0.0

        Raises
        ------
        TypeError
            If `history` is not a `Selector`.
        ValueError
            If `history` does not resolve to exactly one node.
        """
        if not isinstance(history, Selector):
            raise TypeError(
                f"get_player(): history must be a Selector, not "
                f"{history.__class__.__name__}"
            )
        resolved_node = self._resolve_node(history, "get_player")
        return resolved_node.player

    def get_actions(self, history: Selector) -> list[str]:
        """Returns the labels of the actions available at the node that
        `history` resolves to, in the order they are defined.

        Parameters
        ----------
        history : Selector
            An `H`-built expression, evaluated against this game, that must
            resolve to exactly one node.

        Returns
        -------
        list of str
            The labels of the actions at the node's current information set
            or event, or an empty list if the node is terminal -- a node is
            terminal exactly when this is empty.

        .. versionadded:: 17.0.0

        Raises
        ------
        TypeError
            If `history` is not a `Selector`.
        ValueError
            If `history` does not resolve to exactly one node.
        """
        if not isinstance(history, Selector):
            raise TypeError(
                f"get_actions(): history must be a Selector, not "
                f"{history.__class__.__name__}"
            )
        resolved_node = self._resolve_node(history, "get_actions")
        infoset_handle: c_GameInfoset = cython.cast(Node, resolved_node)._infoset_handle()
        if infoset_handle == cython.cast(c_GameInfoset, NULL):
            return []
        return [
            a.deref().GetLabel().decode("utf-8") for a in infoset_handle.deref().GetActions()
        ]

    def get_action_probs(self, history: Selector) -> dict[str, Rational]:
        """Returns the probability of each action at the node that `history`
        resolves to, keyed by label, if it currently belongs to a chance event.

        Parameters
        ----------
        history : Selector
            An `H`-built expression, evaluated against this game, that must
            resolve to exactly one node.

        Returns
        -------
        dict of str to Rational
            The probability of each action, keyed by label, or an empty dict
            if the node does not currently belong to a chance event --
            including a terminal node, or a personal player's node.

        .. versionadded:: 17.0.0

        Raises
        ------
        TypeError
            If `history` is not a `Selector`.
        ValueError
            If `history` does not resolve to exactly one node.
        """
        if not isinstance(history, Selector):
            raise TypeError(
                f"get_action_probs(): history must be a Selector, not "
                f"{history.__class__.__name__}"
            )
        resolved_node = self._resolve_node(history, "get_action_probs")
        infoset_handle: c_GameInfoset = cython.cast(Node, resolved_node)._infoset_handle()
        if (
            infoset_handle == cython.cast(c_GameInfoset, NULL)
            or not infoset_handle.deref().IsChanceInfoset()
        ):
            return {}
        result: dict = {}
        for a in infoset_handle.deref().GetActions():
            result[a.deref().GetLabel().decode("utf-8")] = _number_to_py(
                cython.cast(string, infoset_handle.deref().GetActionProb(a))
            )
        return result

    def get_members(self, history: Selector) -> list[History]:
        """Returns the Histories of the nodes which are members of the
        information set or event that the node identified by `history`
        currently belongs to.

        Parameters
        ----------
        history : Selector
            An `H`-built expression, evaluated against this game, that must
            resolve to exactly one node.

        Returns
        -------
        list of History
            The Histories of the member nodes, or an empty list if the node
            is currently terminal (belongs to no information set or event).

        .. versionadded:: 17.0.0

        Raises
        ------
        TypeError
            If `history` is not a `Selector`.
        ValueError
            If `history` does not resolve to exactly one node.
        """
        if not isinstance(history, Selector):
            raise TypeError(
                f"get_members(): history must be a Selector, not "
                f"{history.__class__.__name__}"
            )
        return [_history_of(member) for member in self._get_members(history)]

    @cython.cfunc
    def _get_members(self, history: Selector) -> list[Node]:
        """Internal: like `get_members`, but keeps `Node` objects rather than
        materializing each into a History -- used internally where the actual node
        (not just its identifying History) is needed. `history` is assumed already
        validated as a `Selector` by the caller.
        """
        resolved_node = self._resolve_node(history, "get_members")
        infoset_handle: c_GameInfoset = cython.cast(Node, resolved_node)._infoset_handle()
        if infoset_handle == cython.cast(c_GameInfoset, NULL):
            return []
        return [Node.wrap(member) for member in infoset_handle.deref().GetMembers()]

    @cython.cfunc
    def _group_nodes(self, grouped: GroupedSelector) -> dict[typing.Any, list[Node]]:
        """Internal: like `_get_groups`, but keeps `Node` objects rather than
        materializing each into a `History` -- used by mutation methods that
        need to resolve straight back to concrete nodes, avoiding a
        Node -> History -> Node round trip.

        Applies `grouped`'s initial partition (`base`/`key`), then its
        `post_ops` in order, each one per-group -- expanding/filtering each
        group's own members independently, leaving the key untouched, except
        that a `.plays` step refines the key by `last_action_player`'s last
        action at that point, if `.by_last_action` set one (see
        `GroupedSelector`'s docstring for why).
        """
        result: dict = {}
        for node in self._get_nodes(grouped.base):
            view: HistoryView = HistoryView._wrap(node, _history_of(node))
            key = grouped.key(view)
            result.setdefault(key, []).append(node)
        for op in grouped.post_ops:
            next_result: dict = {}
            for key, nodes in result.items():
                if isinstance(op, _PlaysStep):
                    expanded = [
                        play for node in nodes for play in cython.cast(Node, node)._plays()
                    ]
                    if grouped.last_action_player is None:
                        next_result[key] = expanded
                    else:
                        for play in expanded:
                            refined_key = (
                                key, _last_action_key(play, grouped.last_action_player)
                            )
                            next_result.setdefault(refined_key, []).append(play)
                    continue
                if isinstance(op, _AfterStep):
                    next_result[key] = [n for n in nodes if _matches_suffix(n, op.labels)]
                    continue
                raise TypeError(f"_group_nodes(): unknown post-op {op!r}")
            result = next_result
        return result

    def _get_groups(self, grouped: GroupedSelector) -> dict[typing.Any, list[History]]:
        """Evaluate a `.by(callable)`-built `GroupedSelector` against this
        game, returning a dict from each distinct key to the list of
        Histories that produced it.

        Internal: the History-materializing counterpart to `_group_nodes`,
        kept for use by tests. Not part of the public API yet.
        """
        return {
            key: [_history_of(node) for node in nodes]
            for key, nodes in self._group_nodes(grouped).items()
        }

    def get_subgame_roots(self) -> list[History]:
        """Returns the Histories of the roots of the subgames of the game, in
        postorder (children before parents).

        .. versionadded:: 17.0.0

        Raises
        ------
        UndefinedOperationError
            If the game does not have a tree representation.
        """
        return [
            _history_of(Node.wrap(subgame.deref().GetRoot()))
            for subgame in self.game.deref().GetSubgames()
        ]

    def get_minimal_subgame(self, history: Selector) -> History:
        """Returns the History of the root of the smallest subgame containing the
        information set or event that the node identified by `history` belongs to.

        `history` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionadded:: 16.7.0
        .. versionchanged:: 17.0.0
            Renamed from `minimal_subgame`.  `history` (formerly `infoset`) is now
            a `Selector`; a `Node` or `str` is no longer accepted directly -- build
            one with `H`.  Returns the History of the subgame's root, instead of a
            `Subgame` object.

        Parameters
        ----------
        history : Selector
            A `Selector` resolving to a single node belonging to the information
            set or event to query.

        Returns
        -------
        History
            The History of the root of the smallest subgame containing the
            information set or event that `history` belongs to.

        Raises
        ------
        TypeError
            If `history` is not a `Selector`.
        UndefinedOperationError
            If the game does not have a tree representation.
        ValueError
            If `history` does not resolve to exactly one node, or belongs to no
            information set or event (it is terminal).
        """
        if not isinstance(history, Selector):
            raise TypeError(
                "get_minimal_subgame(): history must be a Selector, "
                f"not {history.__class__.__name__}"
            )
        resolved_node = self._resolve_infoset_or_event(history, "get_minimal_subgame")
        subgame: c_GameSubgame = self.game.deref().GetMinimalSubgame(
            cython.cast(Node, resolved_node)._infoset_handle()
        )
        return _history_of(Node.wrap(subgame.deref().GetRoot()))

    def get_strategy_unreachable(self) -> list[History]:
        """Returns the Histories of the nodes that are not reachable by any pure
        strategy profile.

        A node is considered reachable if there exists at least one pure
        strategy profile where the resulting path of play passes through it.
        In games with absent-mindedness, some nodes may be unreachable because
        any path to them requires conflicting choices at the same information
        set.

        .. versionadded:: 17.0.0

        Raises
        ------
        UndefinedOperationError
            If the game does not have a tree representation.
        """
        return [
            history for node, history in self._all_histories().items()
            if not cython.cast(Node, node)._is_strategy_reachable()
        ]

    def get_behavior(self,
                     player: str,
                     strategy: str) -> StrategyBehavior:
        """Return the mapping from information sets to actions prescribed by a strategy.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        player : str
            The label of the player whose strategy to view.
        strategy : str
            The label of the strategy to view.

        Returns
        -------
        StrategyBehavior

        Raises
        ------
        UndefinedOperationError
            If the game does not have a tree representation.
        KeyError
            If no player has the label `player`, or `player` has no strategy with
            the label `strategy`.
        """
        self._resolve_strategy(player, strategy, "get_behavior")  # validate eagerly
        return StrategyBehavior.wrap(self, player, strategy)

    def _fill_behavior_profile(self,
                               profile: MixedBehaviorProfile,
                               data: list[list[typing.Any]] | None,
                               typefunc: typing.Callable[[typing.Any], ProfileDType]
                               ) -> MixedBehaviorProfile:
        """Utility function to fill a `MixedBehaviorProfile` with the data from a nested list."""
        if data is None:
            return profile
        if len(data) != len(self.get_players()):
            raise ValueError("Number of elements does not match number of players")
        for (p, d) in zip(self.get_players(), data):
            p_infosets = self._get_infosets(p)
            if len(p_infosets) != len(d):
                raise ValueError(f"Number of elements does not match number of infosets for {p}")
            for (node, v) in zip(p_infosets, d, strict=True):
                if len(node.actions) != len(v):
                    raise ValueError(
                        f"Number of elements does not match number of "
                        f"actions for infoset {node} for {p}"
                    )
                profile._setprob_infoset(
                    node,
                    {a: typefunc(u) for a, u in zip(node.actions, v, strict=True)},
                    sparse=True,
                )
        return profile

    @typing.overload
    def mixed_behavior_profile(
        self, data: typing.Any = None, rational: typing.Literal[False] = False
    ) -> MixedBehaviorProfileDouble: ...

    @typing.overload
    def mixed_behavior_profile(
        self, data: typing.Any = None, *, rational: typing.Literal[True]
    ) -> MixedBehaviorProfileRational: ...

    @typing.overload
    def mixed_behavior_profile(
        self, data: typing.Any, rational: typing.Literal[True]
    ) -> MixedBehaviorProfileRational: ...

    @typing.overload
    def mixed_behavior_profile(
        self, data: typing.Any = None, rational: bool = False
    ) -> MixedBehaviorProfile: ...

    def mixed_behavior_profile(self, data=None, rational=False):
        """Create a mixed behavior profile over the game.

        If `data` is not specified, the profile is initialized to uniform randomization
        at each information set.

        Parameters
        ----------
        data : array_like of array_like of array_like, optional
            A nested list (or compatible type) with the same dimension as the action set of the
            game, specifying the probabilities of the actions.

        rational : bool, optional
            If True, probabilities are represented using rational numbers;
            otherwise floating point numbers are used.

        Raises
        ------
        UndefinedOperationError
            If the game does not have a tree representation.

        See Also
        --------
        random_behavior_profile :
           Create a `MixedBehaviorProfile` with randomly-drawn probabilities.
        """
        if rational:
            mbpr = MixedBehaviorProfileRational.wrap(
                make_shared[c_MixedBehaviorProfile[c_Rational]](self.game)
            )
            return self._fill_behavior_profile(mbpr, data, Rational)
        else:
            mbpd = MixedBehaviorProfileDouble.wrap(
                make_shared[c_MixedBehaviorProfile[double]](self.game)
            )
            return self._fill_behavior_profile(mbpd, data, float)

    @typing.overload
    def random_behavior_profile(
        self, denom: None = None, gen: np.random.Generator | None = None
    ) -> MixedBehaviorProfileDouble: ...

    @typing.overload
    def random_behavior_profile(
        self, denom: int, gen: np.random.Generator | None = None
    ) -> MixedBehaviorProfileRational: ...

    def random_behavior_profile(
            self,
            denom: int | None = None,
            gen: np.random.Generator | None = None
    ):
        """Create a `MixedBehaviorProfile` on the game, with probabilities drawn
        from the uniform distribution over the set of mixed behavior profiles.

        Parameters
        ----------
        denom : int, optional
            If specified, the probabilities are generated on a grid with denominator
            `denom`, and the resulting profile will be a `MixedBehaviorProfileRational`.
            If not specified, the probabilities will be floating point numbers, and
            the resulting profile will be a `MixedBehaviorProfileRational`.

        gen : np.random.Generator, optional
            If specified, uses the `numpy` random number generator `gen` to generate
            uniform random samples.  Otherwise, uses the default generation method
            in `numpy`.

        .. versionadded:: 16.2.0
           Replaces the functionality of `MixedBehaviorProfile.randomize()`.

        See Also
        --------
        mixed_behavior_profile : Create a `MixedBehaviorProfile` with specified probabilities.
        """
        if denom is None:
            profile = self.mixed_behavior_profile()
            for player in self.get_players():
                for node in self._get_infosets(player):
                    profile._setprob_infoset(
                        node, _dirichlet_distribution(node.actions, gen), sparse=True
                    )
            return profile
        elif denom < 1:
            raise ValueError("random_behavior_profile(): denom must be positive")
        else:
            profile = self.mixed_behavior_profile(rational=True)
            for player in self.get_players():
                for node in self._get_infosets(player):
                    profile._setprob_infoset(
                        node, _grid_distribution(node.actions, denom, gen), sparse=True
                    )
            return profile

    def behavior_support_profile(
            self, actions: typing.Callable[[HistoryView, str], bool] | None = None
    ) -> BehaviorSupportProfile:
        """Create a new `BehaviorSupportProfile` on the game.

        Parameters
        ----------
        actions : function, optional
            By default the support profile contains all actions at all information
            sets. If specified, called as ``actions(history, action)`` for each action
            at each information set, where ``history`` is a read-only `HistoryView` (see
            `Selector.filter`) of a representative member of the information set; only
            actions for which it returns `True` are included.

        .. versionadded:: 17.0.0

        Returns
        -------
        BehaviorSupportProfile
        """
        profile = BehaviorSupportProfile.wrap(make_shared[c_BehaviorSupportProfile](self.game))
        if actions is not None:
            for player in self.get_players():
                for node in self._get_infosets(player):
                    history_view = HistoryView._wrap(node, _history_of(node))
                    infoset_handle: c_GameInfoset = cython.cast(Node, node)._infoset_handle()
                    for action in infoset_handle.deref().GetActions():
                        label = action.deref().GetLabel().decode("utf-8")
                        if not actions(history_view, label):
                            if not deref(profile.profile).RemoveAction(action):
                                raise ValueError(
                                    "attempted to remove the last action at an information set"
                                )
        return profile

    @cython.cfunc
    def _resolve_node(self, node: Selector, funcname: str, argname: str = "node") -> Node:
        """Resolve an attempt to reference a node of the game. Every public method
        that reaches this already requires a `Selector` (or, for internal callers,
        an already-resolved `Node`, never routed back through here).

        Parameters
        ----------
        node : Selector
            An `H`-built expression, evaluated against this game, that must resolve
            to exactly one node.
        funcname : str
            The name of the function to raise any exception on behalf of.
        argname : str, default 'node'
            The name of the argument being checked

        Raises
        ------
        ValueError
            If `node` does not resolve to exactly one node.
        """
        resolved = self._get_nodes(node)
        if len(resolved) != 1:
            raise ValueError(
                f"{funcname}(): {argname} selector must resolve to exactly one "
                f"node, resolved to {len(resolved)}"
            )
        return resolved[0]

    @cython.cfunc
    def _resolve_nodes(self,
                       nodes: typing.Any,
                       funcname: str,
                       argname: str = "nodes") -> list[Node]:
        """Resolve an attempt to reference a subset of the nodes of the game.

        `nodes` is a `Selector` (an `H`-built expression), evaluated against this
        game via `_get_nodes`; or an already-resolved list of `Node`, dispatched
        internally one group at a time from a `GroupedSelector` -- never a bare
        `Node`/History/label from the caller directly, so no further per-element
        resolution is needed.
        """
        if isinstance(nodes, Selector):
            resolved_nodes = self._get_nodes(nodes)
        else:
            resolved_nodes = list(nodes)
        if not resolved_nodes:
            raise ValueError(f"{funcname}(): `{argname}` must not be empty")
        if len(resolved_nodes) != len(set(resolved_nodes)):
            raise ValueError(f"{funcname}(): Each node must be referenced only once")
        return resolved_nodes

    @cython.cfunc
    def _resolve_move_nodes(self, nodes: typing.Any, funcname: str) -> list[Node]:
        """Internal: resolve `nodes` to a nonempty set of distinct terminal nodes,
        without mutating the game -- shared by `append_move` and `append_event` to
        validate every group of a `GroupedSelector` before any of them is mutated,
        so a later group's failure can never leave an earlier group's mutation
        applied.  An empty group therefore raises, the same as an empty selector.
        """
        resolved_nodes = self._resolve_nodes(nodes, funcname, "nodes")
        if any(not cython.cast(Node, n)._is_terminal() for n in resolved_nodes):
            raise UndefinedOperationError(f"{funcname}(): `nodes` must be terminal nodes")
        return resolved_nodes

    @cython.cfunc
    def _resolve_infoset(self,
                         infoset: Selector, funcname: str, argname: str = "infoset") -> Node:
        """Resolve an attempt to reference a personal player's information set of the
        game, via a `Selector` resolving to a member node.

        Parameters
        ----------
        infoset : Selector
            An `H`-built expression, evaluated against this game, that must resolve
            to a node belonging to the information set.
        funcname : str
            The name of the function to raise any exception on behalf of.
        argname : str, default 'infoset'
            The name of the argument being checked

        Returns
        -------
        Node
            The resolved node itself, validated as currently belonging to a personal
            player's information set.

        Raises
        ------
        ValueError
            If `infoset` does not resolve to exactly one node, or the node resolves
            to a chance event rather than a personal player's information set, or to
            no information set at all (the node is terminal).
        """
        resolved_node = self._resolve_node(infoset, funcname, argname)
        is_personal, is_chance = _node_infoset_kind(resolved_node)
        return _resolve_infoset_or_event_kind(
            resolved_node, is_personal, is_chance,
            "information set", "a personal player's information set", "a chance event",
            funcname, argname
        )

    @cython.cfunc
    def _resolve_event(self,
                       event: Selector, funcname: str, argname: str = "event") -> Node:
        """Resolve an attempt to reference a chance event of the game, via a
        `Selector` resolving to a member node.

        Parameters
        ----------
        event : Selector
            An `H`-built expression, evaluated against this game, that must resolve
            to a node belonging to the event.
        funcname : str
            The name of the function to raise any exception on behalf of.
        argname : str, default 'event'
            The name of the argument being checked

        Returns
        -------
        Node
            The resolved node itself, validated as currently belonging to a chance
            event.

        Raises
        ------
        ValueError
            If `event` does not resolve to exactly one node, or the node resolves to
            a personal player's information set rather than a chance event, or to no
            event at all (the node is terminal).
        """
        resolved_node = self._resolve_node(event, funcname, argname)
        is_personal, is_chance = _node_infoset_kind(resolved_node)
        return _resolve_infoset_or_event_kind(
            resolved_node, is_chance, is_personal,
            "event", "a chance event", "a personal player's information set",
            funcname, argname
        )

    @cython.cfunc
    def _resolve_infoset_or_event(self,
                                  infoset: Selector,
                                  funcname: str,
                                  argname: str = "infoset") -> Node:
        """Resolve an attempt to reference an information set or event of the game
        (whichever applies), via a `Selector` resolving to a member node. For
        operations that apply uniformly to either, such as attaching to an existing
        one.

        Parameters
        ----------
        infoset : Selector
            An `H`-built expression, evaluated against this game, that must resolve
            to a node belonging to the information set or event.
        funcname : str
            The name of the function to raise any exception on behalf of.
        argname : str, default 'infoset'
            The name of the argument being checked

        Returns
        -------
        Node
            The resolved node itself, validated as currently belonging to some
            information set or event.

        Raises
        ------
        ValueError
            If `infoset` does not resolve to exactly one node, or resolves to no
            information set or event (the node is terminal).
        """
        resolved_node = self._resolve_node(infoset, funcname, argname)
        is_personal, is_chance = _node_infoset_kind(resolved_node)
        if is_personal or is_chance:
            return resolved_node
        raise ValueError(
            f"{funcname}(): {argname} resolves to no information set "
            f"(the node is terminal)"
        )

    def _resolve_probs(self,
                       probs: typing.Sequence[typing.Any] | typing.Mapping[str, typing.Any],
                       action_labels: list[str],
                       funcname: str) -> list[typing.Any]:
        """Resolve a probability specification against an ordered list of action labels.

        `probs` may be a sequence (positional; must have exactly one entry per action)
        or a mapping from action labels to values (may be sparse; omitted labels are
        assigned zero).  Returns a dense list of values in action order.
        """
        if isinstance(probs, typing.Mapping):
            unknown = [k for k in probs if k not in action_labels]
            if unknown:
                raise KeyError(f"{funcname}(): no action with label '{unknown[0]}'")
            return [probs.get(label, 0) for label in action_labels]
        probs = list(probs)
        if len(probs) != len(action_labels):
            raise IndexError(f"{funcname}(): must specify exactly one probability per action")
        return probs

    def append_move(self, nodes: Selector | GroupedSelector,
                    player: str,
                    actions: list[str]) -> None:
        """Add a move for `player` at terminal `nodes`.  All elements of `nodes` become part of
        a new information set, with actions labeled according to `actions`.

        `player` must be a personal player; use `append_event` to add a chance move.

        `nodes` is a `Selector` (an `H`-built expression, evaluated against this game
        and treated as a flat set of nodes) or a `GroupedSelector` (an `H`-built
        `.by(...)` expression) -- in the latter case, one new information set is
        created per distinct group, rather than one spanning every match.

        .. versionchanged:: 17.0.0
            `nodes` is now a `Selector` or `GroupedSelector`; a `Node` or
            `NodeReferenceSet` is no longer accepted directly -- build one with `H`.

        Raises
        ------
        TypeError
            If `nodes` is not a `Selector` or `GroupedSelector`.
        UndefinedOperationError
            If `nodes` are not all terminal, or `actions` is empty.
        KeyError
            If no player in the game has label `player`.
        ValueError
            If `nodes` has duplicated elements, or is empty; or if `actions` contains
            an empty or a duplicated label.
        """
        if isinstance(nodes, GroupedSelector):
            resolved_groups = [
                self._resolve_move_nodes(group, "append_move")
                for group in self._group_nodes(nodes).values()
            ]
            for resolved_nodes in resolved_groups:
                self._append_move_at(resolved_nodes, player, actions)
            return
        if not isinstance(nodes, Selector):
            raise TypeError(
                f"append_move(): nodes must be a Selector or GroupedSelector, "
                f"not {nodes.__class__.__name__}"
            )
        self._append_move_at(nodes, player, actions)

    def _append_move_at(self, nodes: Selector | list[Node], player: str,
                        actions: list[str]) -> None:
        """Internal: shared body of `append_move`, taking either a `Selector` or an
        already-resolved list of `Node` (the latter used for one group at a time,
        dispatched from a `GroupedSelector`)."""
        resolved_player = self._resolve_player(player, "append_move")
        if not actions:
            raise UndefinedOperationError("append_move(): `actions` must be a nonempty list")
        if any(not label for label in actions):
            raise ValueError("append_move(): action labels must not be empty")
        if len(set(actions)) != len(actions):
            raise ValueError("append_move(): action labels must be unique")
        resolved_nodes = self._resolve_nodes(nodes, "append_move", "nodes")
        if any(not cython.cast(Node, n)._is_terminal() for n in resolved_nodes):
            raise UndefinedOperationError("append_move(): `nodes` must be terminal nodes")

        resolved_node = cython.cast(Node, resolved_nodes[0])
        c_actions = stdvector[string]()
        for label in actions:
            c_actions.push_back(label.encode("utf-8"))
        self.game.deref().AppendMove(resolved_node.node, resolved_player, c_actions)
        infoset_handle: c_GameInfoset = resolved_node._infoset_handle()
        for n in resolved_nodes[1:]:
            self.game.deref().AppendMove(cython.cast(Node, n).node, infoset_handle)

    def append_infoset(self, nodes: Selector | GroupedSelector,
                       infoset: Selector) -> None:
        """Add a move at terminal `nodes`, joining the information set that the node
        identified by `infoset` belongs to.

        `nodes` is a `Selector` (an `H`-built expression, evaluated against this game
        and treated as a flat set of nodes) or a `GroupedSelector` (an `H`-built
        `.by(...)` expression, whose groups are pooled together -- every resolved
        node joins the same `infoset` regardless of grouping).

        `infoset` is a `Selector` that must resolve to exactly one node; that node
        must belong to a personal player and must not be terminal -- the information
        set it currently belongs to is the one joined.

        .. versionchanged:: 17.0.0
            `nodes` is now a `Selector` or `GroupedSelector`, and `infoset` is now a
            `Selector` identifying a node by the information set it belongs to,
            rather than a `Node` or `str` reference to an `Infoset`/`Event` directly.
            Joining an existing chance event is no longer supported here.

        Parameters
        ----------
        nodes : Selector or GroupedSelector
            The nonempty set of terminal nodes at which to add the move.
        infoset : Selector
            A `Selector` resolving to a single node of the personal player's
            information set to join.

        Raises
        ------
        TypeError
            If `nodes` is not a `Selector` or `GroupedSelector`, or `infoset` is not
            a `Selector`.
        UndefinedOperationError
            If any element in `nodes` is not a terminal node, or `infoset` resolves
            to a terminal node or to a chance node.
        ValueError
            If `nodes` has duplicated elements, or is empty; or if `infoset` does not
            resolve to exactly one node.
        """
        if isinstance(nodes, GroupedSelector):
            nodes = [n for group in self._group_nodes(nodes).values() for n in group]
        elif not isinstance(nodes, Selector):
            raise TypeError(
                f"append_infoset(): nodes must be a Selector or GroupedSelector, "
                f"not {nodes.__class__.__name__}"
            )
        if not isinstance(infoset, Selector):
            raise TypeError(
                f"append_infoset(): infoset must be a Selector, not {infoset.__class__.__name__}"
            )
        infoset_node = cython.cast(Node, self._resolve_node(infoset, "append_infoset", "infoset"))
        is_personal, _ = _node_infoset_kind(infoset_node)
        if not is_personal:
            raise UndefinedOperationError(
                "append_infoset(): infoset must resolve to a personal player's node"
            )
        infoset_handle: c_GameInfoset = infoset_node._infoset_handle()
        resolved_nodes = self._resolve_nodes(nodes, "append_infoset", "nodes")
        if any(not cython.cast(Node, n)._is_terminal() for n in resolved_nodes):
            raise UndefinedOperationError("append_infoset(): `nodes` must be terminal nodes")
        for n in resolved_nodes:
            self.game.deref().AppendMove(cython.cast(Node, n).node, infoset_handle)

    def append_event(self, nodes: Selector | GroupedSelector,
                     actions: typing.Mapping[str, typing.Any]) -> None:
        """Add a chance move at terminal `nodes`, with actions and their probabilities
        given by `actions`.  All elements of `nodes` become part of a new event.

        `nodes` is a `Selector` (an `H`-built expression, evaluated against this game
        and treated as a flat set of nodes) or a `GroupedSelector` (an `H`-built
        `.by(...)` expression) -- in the latter case, one new event is created per
        distinct group, rather than one spanning every match.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        nodes : Selector or GroupedSelector
            The nonempty set of terminal nodes at which to add the move.
        actions : Mapping
            A mapping from each new action's label to its probability.  Nonempty,
            with no empty label.  Probabilities are non-negative and sum to exactly
            one.

        Raises
        ------
        TypeError
            If `nodes` is not a `Selector` or `GroupedSelector`.
        UndefinedOperationError
            If `nodes` are not all terminal, or `actions` is empty.
        ValueError
            If `nodes` has duplicated elements, or is empty; if `actions` contains
            an empty label; or if the probabilities are not non-negative numbers
            summing to exactly one.
        """
        if isinstance(nodes, GroupedSelector):
            resolved_groups = [
                self._resolve_move_nodes(group, "append_event")
                for group in self._group_nodes(nodes).values()
            ]
            for resolved_nodes in resolved_groups:
                self._append_event_at(resolved_nodes, actions)
            return
        if not isinstance(nodes, Selector):
            raise TypeError(
                f"append_event(): nodes must be a Selector or GroupedSelector, "
                f"not {nodes.__class__.__name__}"
            )
        self._append_event_at(nodes, actions)

    def _append_event_at(
        self, nodes: Selector | list[Node], actions: typing.Mapping[str, typing.Any]
    ) -> None:
        """Internal: shared body of `append_event`, taking either a `Selector` or an
        already-resolved list of `Node` (the latter used for one group at a time,
        dispatched from a `GroupedSelector`)."""
        action_labels = list(actions)
        if not action_labels:
            raise UndefinedOperationError("append_event(): `actions` must be a nonempty mapping")
        if any(not label for label in action_labels):
            raise ValueError("append_event(): action labels must not be empty")
        resolved_nodes = self._resolve_nodes(nodes, "append_event", "nodes")
        if any(not cython.cast(Node, n)._is_terminal() for n in resolved_nodes):
            raise UndefinedOperationError("append_event(): `nodes` must be terminal nodes")

        resolved_node = cython.cast(Node, resolved_nodes[0])
        c_actions = stdvector[string]()
        for label in action_labels:
            c_actions.push_back(label.encode("utf-8"))
        c_probs = stdvector[c_Number]()
        for label in action_labels:
            c_probs.push_back(_to_number(actions[label]))
        self.game.deref().AppendEvent(resolved_node.node, c_actions, c_probs)
        event_handle: c_GameInfoset = resolved_node._infoset_handle()
        for n in resolved_nodes[1:]:
            self.game.deref().AppendMove(cython.cast(Node, n).node, event_handle)

    def insert_move(self, node: Selector,
                    player: str, actions: list[str]) -> None:
        """Insert a move for `player` prior to the node identified by `node`, with
        actions labeled according to `actions`.  The node becomes the first child of
        the newly-inserted node.

        `player` must be a personal player; use `insert_event` to insert a chance move.

        `node` is a `Selector` (an `H`-built expression, evaluated against this game)
        that must resolve to exactly one node.

        .. versionchanged:: 17.0.0
            `node` is now a `Selector`; a `Node` or `str` is no longer accepted
            directly -- build one with `H`.

        Raises
        ------
        TypeError
            If `node` is not a `Selector`.
        UndefinedOperationError
            If `actions` is empty.
        KeyError
            If no player in the game has label `player`.
        ValueError
            If `node` does not resolve to exactly one node, or `actions` contains an
            empty or a duplicated label.
        """
        if not isinstance(node, Selector):
            raise TypeError(
                f"insert_move(): node must be a Selector, not {node.__class__.__name__}"
            )
        resolved_node = cython.cast(Node, self._resolve_node(node, "insert_move"))
        resolved_player = self._resolve_player(player, "insert_move")
        if not actions:
            raise UndefinedOperationError("insert_move(): `actions` must be a nonempty list")
        if any(not label for label in actions):
            raise ValueError("insert_move(): action labels must not be empty")
        if len(set(actions)) != len(actions):
            raise ValueError("insert_move(): action labels must be unique")
        c_actions = stdvector[string]()
        for label in actions:
            c_actions.push_back(label.encode("utf-8"))
        self.game.deref().InsertMove(resolved_node.node, resolved_player, c_actions)

    def insert_infoset(self, node: Selector,
                       infoset: Selector) -> None:
        """Insert a move in the information set or event that the node identified by
        `infoset` belongs to, prior to the node identified by `node`.  The node
        becomes the first child of the newly-inserted node.

        `node` and `infoset` are each a `Selector` (an `H`-built expression,
        evaluated against this game) that must resolve to exactly one node.

        .. versionchanged:: 17.0.0
            `node` is now a `Selector`; a `Node` or `str` is no longer accepted
            directly -- build one with `H`.
        .. versionchanged:: 17.0.0
            `infoset` is now a `Selector` identifying a node by the information set
            or event it belongs to, rather than a `Node` or `str` reference to an
            `Infoset`/`Event` directly.

        Raises
        ------
        TypeError
            If `node` or `infoset` is not a `Selector`.
        ValueError
            If `node` or `infoset` does not resolve to exactly one node, or if the
            node identified by `infoset` belongs to no information set or event (it
            is terminal).
        """
        if not isinstance(node, Selector):
            raise TypeError(
                f"insert_infoset(): node must be a Selector, not {node.__class__.__name__}"
            )
        if not isinstance(infoset, Selector):
            raise TypeError(
                f"insert_infoset(): infoset must be a Selector, not {infoset.__class__.__name__}"
            )
        resolved_node = cython.cast(Node, self._resolve_node(node, "insert_infoset"))
        resolved_infoset_node = cython.cast(
            Node, self._resolve_infoset_or_event(infoset, "insert_infoset")
        )
        self.game.deref().InsertMove(resolved_node.node, resolved_infoset_node._infoset_handle())

    def insert_event(self, node: Selector, actions: typing.Mapping[str, typing.Any]) -> None:
        """Insert a chance move prior to the node identified by `node`, with actions
        and their probabilities given by `actions`.  The node becomes the first
        child of the newly-inserted node.

        `node` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        node : Selector
            A `Selector` resolving to the single node before which to insert the
            move.
        actions : Mapping
            A mapping from each new action's label to its probability.  Nonempty,
            with no empty label.  Probabilities are non-negative and sum to exactly
            one.

        Raises
        ------
        TypeError
            If `node` is not a `Selector`.
        UndefinedOperationError
            If `actions` is empty.
        ValueError
            If `node` does not resolve to exactly one node; if `actions` contains
            an empty label; or if the probabilities are not non-negative numbers
            summing to exactly one.
        """
        if not isinstance(node, Selector):
            raise TypeError(
                f"insert_event(): node must be a Selector, not {node.__class__.__name__}"
            )
        resolved_node = cython.cast(Node, self._resolve_node(node, "insert_event"))
        action_labels = list(actions)
        if not action_labels:
            raise UndefinedOperationError("insert_event(): `actions` must be a nonempty mapping")
        if any(not label for label in action_labels):
            raise ValueError("insert_event(): action labels must not be empty")
        c_actions = stdvector[string]()
        for label in action_labels:
            c_actions.push_back(label.encode("utf-8"))
        c_probs = stdvector[c_Number]()
        for label in action_labels:
            c_probs.push_back(_to_number(actions[label]))
        self.game.deref().InsertEvent(resolved_node.node, c_actions, c_probs)

    def copy_tree(self, src: Selector, dest: Selector) -> None:
        """Copy the subtree rooted at the node identified by `src` to the node
        identified by `dest`.

        Each node in the subtree copied to follow `dest` is placed in the same information set
        as the corresponding node in the original subtree under `src`.

        It is permitted for `dest` to be a descendant of `src`.
        The operation uses the subtree rooted at `src` as it is at the time the function is called,
        so no infinite recursion is triggered.

        The outcome associated with `dest` is not changed by this operation.
        Node labels are not copied: all new nodes are unlabelled.

        `src` and `dest` are each a `Selector` (an `H`-built expression, evaluated
        against this game) that must resolve to exactly one node.

        .. versionchanged:: 17.0.0
            `src` and `dest` are now `Selector`s; a `Node` or `str` is no longer
            accepted directly -- build one with `H`.

        Parameters
        ----------
        src : Selector
            A `Selector` resolving to the root of the source subtree to copy.
        dest : Selector
            A `Selector` resolving to the destination subtree to copy to.  Must
            resolve to a terminal node.

        Raises
        ------
        TypeError
            If `src` or `dest` is not a `Selector`.
        UndefinedOperationError
            If `dest` is not a terminal node.
        ValueError
            If `src` or `dest` does not resolve to exactly one node.
        """
        if not isinstance(src, Selector):
            raise TypeError(f"copy_tree(): src must be a Selector, not {src.__class__.__name__}")
        if not isinstance(dest, Selector):
            raise TypeError(
                f"copy_tree(): dest must be a Selector, not {dest.__class__.__name__}"
            )
        resolved_src = cython.cast(Node, self._resolve_node(src, "copy_tree", "src"))
        resolved_dest = cython.cast(Node, self._resolve_node(dest, "copy_tree", "dest"))
        if not cython.cast(Node, resolved_dest)._is_terminal():
            raise UndefinedOperationError("copy_tree(): `dest` must be a terminal node.")
        self.game.deref().CopyTree(resolved_dest.node, resolved_src.node)

    def move_tree(self, src: Selector, dest: Selector) -> None:
        """Move the subtree rooted at the node identified by `src` to the node
        identified by `dest`.

        `src` and `dest` are each a `Selector` (an `H`-built expression, evaluated
        against this game) that must resolve to exactly one node.

        .. versionchanged:: 17.0.0
            `src` and `dest` are now `Selector`s; a `Node` or `str` is no longer
            accepted directly -- build one with `H`.

        Parameters
        ----------
        src : Selector
            A `Selector` resolving to the root of the source subtree to move.
        dest : Selector
            A `Selector` resolving to the destination subtree to move to.  Must
            resolve to a terminal node.

        Raises
        ------
        TypeError
            If `src` or `dest` is not a `Selector`.
        UndefinedOperationError
            If `dest` is not a terminal node, or `dest` is a successor of `src`.
        ValueError
            If `src` or `dest` does not resolve to exactly one node.
        """
        if not isinstance(src, Selector):
            raise TypeError(f"move_tree(): src must be a Selector, not {src.__class__.__name__}")
        if not isinstance(dest, Selector):
            raise TypeError(
                f"move_tree(): dest must be a Selector, not {dest.__class__.__name__}"
            )
        resolved_src = cython.cast(Node, self._resolve_node(src, "move_tree", "src"))
        resolved_dest = cython.cast(Node, self._resolve_node(dest, "move_tree", "dest"))
        if not cython.cast(Node, resolved_dest)._is_terminal():
            raise UndefinedOperationError("move_tree(): `dest` must be a terminal node.")
        if resolved_dest._is_successor_of(resolved_src):
            raise UndefinedOperationError("move_tree(): `dest` cannot be a successor of `src`.")
        self.game.deref().MoveTree(resolved_dest.node, resolved_src.node)

    def delete_parent(self, node: Selector) -> None:
        """Delete the parent of the node identified by `node`.  That node replaces
        its parent in the tree.  All other subtrees rooted at the parent are deleted.

        `node` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionchanged:: 17.0.0
            `node` is now a `Selector`; a `Node` or `str` is no longer accepted
            directly -- build one with `H`.

        Parameters
        ----------
        node : Selector
            A `Selector` resolving to the single node to retain after deleting its
            parent.

        Raises
        ------
        TypeError
            If `node` is not a `Selector`.
        ValueError
            If `node` does not resolve to exactly one node.
        """
        if not isinstance(node, Selector):
            raise TypeError(
                f"delete_parent(): node must be a Selector, not {node.__class__.__name__}"
            )
        resolved_node = cython.cast(Node, self._resolve_node(node, "delete_parent"))
        self.game.deref().DeleteParent(resolved_node.node)

    def delete_tree(self, node: Selector) -> None:
        """Truncate the game tree at the node identified by `node`, deleting the
        subtree beneath it.

        `node` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionchanged:: 17.0.0
            `node` is now a `Selector`; a `Node` or `str` is no longer accepted
            directly -- build one with `H`.

        Parameters
        ----------
        node : Selector
            A `Selector` resolving to the single node to truncate the game at.

        Raises
        ------
        TypeError
            If `node` is not a `Selector`.
        ValueError
            If `node` does not resolve to exactly one node.
        """
        if not isinstance(node, Selector):
            raise TypeError(
                f"delete_tree(): node must be a Selector, not {node.__class__.__name__}"
            )
        resolved_node = cython.cast(Node, self._resolve_node(node, "delete_tree"))
        self.game.deref().DeleteTree(resolved_node.node)

    def set_move_actions(self,
                         infoset: Selector,
                         actions: list[str],
                         drop: bool = False,
                         add: bool = True) -> None:
        """Set the actions at the move that the node identified by `infoset`
        belongs to, to be `actions`, matching by label.

        An entry of `actions` matching the label of a current action refers to that action,
        which keeps its subtrees; an entry matching no current action creates a new action there,
        leading to a new terminal node at every member; a current action whose label is not
        in `actions` is deleted, along with the subtrees its branches lead to.
        Listing the current labels in a new order reorders the actions as well as the children.

        `infoset` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        infoset : Selector
            A `Selector` resolving to a single node belonging to the (personal
            player's) move at which to set the actions.
        actions : list of str
            The labels of the actions the move is to have, in order.
            Must be nonempty and without duplicates; each label must be a valid, nonempty label.
        drop : bool, default False
            Deleting actions is destructive, so it must be explicitly confirmed:
            if any current action is missing from `actions` and `drop` is `False`,
            the operation raises without modifying the game.
        add : bool, default True
            If `False`, entries of `actions` matching no current action raise.

        Raises
        ------
        TypeError
            If `infoset` is not a `Selector`; or if `actions` is a string, or not
            an iterable of strings.
        UndefinedOperationError
            If `actions` is empty.
        ValueError
            If `infoset` does not resolve to exactly one node, or resolves to an
            event rather than a personal player's move (use `set_event_actions`
            for an event); or if a label in `actions` is repeated, empty, or
            invalid; or if adding or deleting actions is not confirmed by
            `add`/`drop`.

        See Also
        --------
        set_event_actions : The corresponding operation for the actions of an event.
        relabel_actions : Change the labels of actions, leaving the tree unchanged.
        """
        if not isinstance(infoset, Selector):
            raise TypeError(
                f"set_move_actions(): infoset must be a Selector, not {infoset.__class__.__name__}"
            )
        resolved_infoset = cython.cast(Node, self._resolve_infoset(infoset, "set_move_actions"))
        if isinstance(actions, str) or not hasattr(actions, "__iter__"):
            raise TypeError("set_move_actions(): actions must be an iterable of str")
        labels = list(actions)
        if any(not isinstance(label, str) for label in labels):
            raise TypeError("set_move_actions(): actions must be an iterable of str")
        if not labels:
            raise UndefinedOperationError("set_move_actions(): `actions` must be a nonempty list")
        current = list(resolved_infoset.actions)
        _reconcile_labels(
            current, labels, add, drop, "set_move_actions",
            "information set", "action", "actions", "the subtrees they lead to"
        )
        c_labels = stdvector[string]()
        for label in labels:
            c_labels.push_back(label.encode("utf-8"))
        self.game.deref().SetMoveActions(resolved_infoset._infoset_handle(), c_labels)

    def set_event_actions(self,
                          event: Selector,
                          probs: typing.Mapping[str, typing.Any],
                          drop: bool = False,
                          add: bool = True) -> None:
        """Set the actions at the event that the node identified by `event`
        belongs to, to be the keys of `probs`, in order, with the given
        probability distribution.

        A key of `probs` matching the label of a current action refers to that action,
        which keeps its subtrees; a key matching no current action creates a new action
        there, leading to a new terminal node at every member; a current action whose label
        is not a key of `probs` is deleted, along with the subtrees its branches lead to.
        Listing the current labels as keys in a new order reorders the actions as well as
        the children.

        Unlike `set_move_actions`, the probability distribution is always declared as part
        of the operation, rather than inferred from the actions which remain: there is no
        way to reorder an event's actions without also restating their probabilities.

        `event` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        event : Selector
            A `Selector` resolving to a single node belonging to the event at
            which to set the actions.
        probs : dict-like
            A mapping from the label of each action the event is to have, in order, to its
            probability.  Must be nonempty, with valid, nonempty keys.  Values must be
            non-negative numbers summing to exactly one.
        drop : bool, default False
            Deleting actions is destructive, so it must be explicitly confirmed:
            if any current action is missing as a key of `probs` and `drop` is `False`,
            the operation raises without modifying the game.
        add : bool, default True
            If `False`, keys of `probs` matching no current action raise.

        Raises
        ------
        TypeError
            If `event` is not a `Selector`; or if `probs` is not a mapping, or a
            key of `probs` is not a string.
        UndefinedOperationError
            If `probs` is empty, or if `event` resolves to a personal player's
            information set rather than an event; use `set_move_actions` for a
            personal player's move.
        ValueError
            If `event` does not resolve to exactly one node; if a key of `probs`
            is empty or invalid; if adding or deleting actions is not confirmed by
            `add`/`drop`; or if the values of `probs` are not non-negative numbers
            summing to exactly one.

        See Also
        --------
        set_move_actions : The corresponding operation for the actions of a personal
            player's move.
        relabel_actions : Change the labels of actions, leaving the tree unchanged.
        """
        if not isinstance(event, Selector):
            raise TypeError(
                f"set_event_actions(): event must be a Selector, not {event.__class__.__name__}"
            )
        resolved_event = cython.cast(Node, self._resolve_event(event, "set_event_actions"))
        if not isinstance(probs, typing.Mapping):
            raise TypeError(
                "set_event_actions(): probs must be a mapping from label to probability"
            )
        labels = list(probs.keys())
        if any(not isinstance(label, str) for label in labels):
            raise TypeError("set_event_actions(): keys of probs must be str")
        if not labels:
            raise UndefinedOperationError(
                "set_event_actions(): `probs` must be a nonempty mapping"
            )
        current = list(resolved_event.actions)
        _reconcile_labels(
            current, labels, add, drop, "set_event_actions",
            "event", "action", "actions", "the subtrees they lead to"
        )
        c_labels = stdvector[string]()
        c_probs = stdvector[c_Number]()
        for label in labels:
            c_labels.push_back(label.encode("utf-8"))
            c_probs.push_back(_to_number(probs[label]))
        self.game.deref().SetEventActions(resolved_event._infoset_handle(), c_labels, c_probs)

    def make_event(self,
                   nodes: Selector | GroupedSelector,
                   probs: typing.Mapping[str, typing.Any],
                   label: str | None = None) -> None:
        """Form `nodes` into a single event with distribution `probs`.

        `nodes` must all be nonterminal nodes of this game with the same actions, with the same
        labels in the same order.  They need not be chance nodes; personal nodes are
        converted, and the move is thereafter resolved by chance.  Nodes are removed from
        whatever information sets or events they currently belong to; any of those which
        retain members survive, keeping their labels, and those left with no members are deleted.
        The resulting event's members, actions, and player are accessible via
        ``Node.members``/``Node.actions``/``Node.player`` for any node in `nodes`.

        `nodes` is a `Selector` (an `H`-built expression, evaluated against this game
        and treated as a flat set of nodes) or a `GroupedSelector` (an `H`-built
        `.by(...)` expression, whose groups are pooled together into the one event).

        Which resolved node is treated as "first", determining the action order of
        the event and the frame against which keys of `probs` are resolved, follows
        `nodes`' own resolution order.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        nodes : Selector or GroupedSelector
            The nonempty set of nonterminal nodes to place in the event.
        probs : Mapping
            The probability distribution over the actions of the event, as a mapping
            from action label to probability.  May be sparse; omitted actions are
            assigned probability zero.  Probabilities are non-negative and sum to
            exactly one.
        label : str, optional
            The label of the new event.  If specified, must be unique among the events
            of the game after the operation.  A label currently held by another event
            may be reused only if all members of that event are among `nodes`.

        Raises
        ------
        TypeError
            If `nodes` is not a `Selector` or `GroupedSelector`, or `probs` is not a
            mapping.
        KeyError
            If a key of `probs` matches no action label of the event.
        UndefinedOperationError
            If any of `nodes` is a terminal node, or the game is not a tree.
        ValueError
            If `nodes` is empty or contains a repeated node; if the nodes do not
            all have the same actions in the same order; if `probs` are not
            non-negative numbers summing to exactly one; or if `label` is not
            unique among the game's events after the operation.
        """
        if isinstance(nodes, GroupedSelector):
            nodes = [n for group in self._group_nodes(nodes).values() for n in group]
        elif not isinstance(nodes, Selector):
            raise TypeError(
                f"make_event(): nodes must be a Selector or GroupedSelector, "
                f"not {nodes.__class__.__name__}"
            )
        if not isinstance(probs, typing.Mapping):
            raise TypeError(
                f"make_event(): probs must be a mapping, not {probs.__class__.__name__}"
            )
        resolved_nodes = self._resolve_nodes(nodes, "make_event")
        if any(cython.cast(Node, n)._is_terminal() for n in resolved_nodes):
            raise UndefinedOperationError(
                "make_event(): all nodes must be nonterminal"
            )
        resolved_node = cython.cast(Node, resolved_nodes[0])
        action_labels = list(resolved_node.actions)
        if any(list(n.actions) != action_labels
               for n in resolved_nodes[1:]):
            raise ValueError(
                "make_event(): all nodes must have the same actions, "
                "with the same labels in the same order"
            )
        resolved_probs = self._resolve_probs(probs, action_labels, "make_event")
        c_nodes = stdvector[c_GameNode]()
        for n in resolved_nodes:
            c_nodes.push_back(cython.cast(Node, n).node)
        c_probs = stdvector[c_Number]()
        for p in resolved_probs:
            c_probs.push_back(_to_number(p))
        self.game.deref().MakeEvent(c_nodes, c_probs, (label or "").encode("utf-8"))

    def relabel_actions(self,
                        infoset: Selector,
                        labels: typing.Mapping[str, str],
                        strict: bool = True) -> None:
        """Simultaneously reassign the labels of actions at the information set or
        event that the node identified by `infoset` belongs to.

        `labels` maps current action labels to their replacements.  The reassignment
        is simultaneous, so labels can be swapped directly, e.g. ``{"a": "b", "b": "a"}``.
        Actions are not re-ordered: each relabelled action keeps its position and, at an event,
        its probability.  After the operation, the labels must be nonempty and unique.

        `infoset` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        infoset : Selector
            A `Selector` resolving to a single node belonging to the information
            set or event at which to relabel actions.
        labels : Mapping[str, str]
            A mapping from current action labels to replacement labels.  Entries
            whose key equals their value are ignored.
        strict : bool, default True
            If `True`, every key of `labels` must be the label of an action at
            `infoset`, and unknown keys raise ``KeyError``.  If `False`, unknown
            keys are ignored.

        Raises
        ------
        TypeError
            If `infoset` is not a `Selector`; or if `labels` is not a mapping, or
            any key or value is not a string.
        KeyError
            If, when `strict` is `True`, a key of `labels` matches no action at
            `infoset`.
        ValueError
            If `infoset` does not resolve to exactly one node; if a key of
            `labels` matches more than one action at `infoset` (possible in games
            read from files predating unique-label enforcement); or if any
            replacement label is empty, is not a valid label, or would result in a
            duplicate label at the information set.
        """
        if not isinstance(infoset, Selector):
            raise TypeError(
                f"relabel_actions(): infoset must be a Selector, not {infoset.__class__.__name__}"
            )
        resolved_infoset = cython.cast(
            Node, self._resolve_infoset_or_event(infoset, "relabel_actions")
        )
        if not hasattr(labels, "items"):
            raise TypeError(
                f"relabel_actions(): labels must be a mapping, "
                f"not {labels.__class__.__name__}"
            )
        current = list(resolved_infoset.actions)
        remap = _compute_relabeling(
            current, labels, "relabel_actions", "action", strict,
            "at this information set"
        )
        if not remap:
            return
        c_labels = stdmap[string, string]()
        for old, new in remap.items():
            c_labels[old.encode("utf-8")] = new.encode("utf-8")
        self.game.deref().RelabelActions(resolved_infoset._infoset_handle(), c_labels)

    def make_infoset(self,
                     nodes: Selector | GroupedSelector,
                     player: str,
                     label: str | None = None) -> None:
        """Form `nodes` into a single information set belonging to `player`.

        The nodes must all: (i) be nonterminal nodes of this game, (ii) have the same
        actions, with the same labels in the same order.  They need not currently be
        personal decision nodes; nodes belonging to a chance event are converted, discarding
        their probabilities.  Nodes are removed from whatever information sets or events
        they currently belong to; any of those which retain members after removal survive,
        keeping their labels.  Infosets left with no members are deleted.

        The structure of the tree is unchanged: no nodes are created or removed.
        This operation may introduce imperfect recall or absent-mindedness.

        `nodes` is a `Selector` (an `H`-built expression, evaluated against this game
        and treated as a flat set of nodes) or a `GroupedSelector` (an `H`-built
        `.by(...)` expression, whose groups are pooled together into the one
        information set).

        .. versionadded:: 17.0.0

        Parameters
        ----------
        nodes : Selector or GroupedSelector
            The nodes to place in the information set.  Nonempty; each
            node may be referenced only once.
        player : str
            The label of the player to whom the information set belongs.
        label : str, optional
            The label of the new information set.  If specified, must be unique
            among the information sets of `player` after the operation.  A label
            currently held by another of `player`'s information sets may be reused
            only if all members of that set are among `nodes`.

        Raises
        ------
        TypeError
            If `nodes` is not a `Selector` or `GroupedSelector`, or `player` is not
            of an accepted type.
        KeyError
            If `player` is a label matching no such object in the game.
        UndefinedOperationError
            If any of `nodes` is a terminal node, or if the game is not a tree.
        ValueError
            If `nodes` is empty or contains a repeated node; if the nodes do not all
            have the same actions in the same order; or if `label` is not unique among
            `player`'s information sets after the operation.
        """
        if isinstance(nodes, GroupedSelector):
            nodes = [n for group in self._group_nodes(nodes).values() for n in group]
        elif not isinstance(nodes, Selector):
            raise TypeError(
                f"make_infoset(): nodes must be a Selector or GroupedSelector, "
                f"not {nodes.__class__.__name__}"
            )
        resolved_nodes = self._resolve_nodes(nodes, "make_infoset")
        resolved_player = self._resolve_player(player, "make_infoset")
        for n in resolved_nodes:
            if cython.cast(Node, n)._is_terminal():
                raise UndefinedOperationError(
                    "make_infoset(): all nodes must be decision nodes"
                )
        c_nodes = stdvector[c_GameNode]()
        for n in resolved_nodes:
            c_nodes.push_back(cython.cast(Node, n).node)
        self.game.deref().MakeInfoset(c_nodes, resolved_player, (label or "").encode())

    def get_outcome(self, location: Selector) -> str | None:
        """Returns the label of the outcome attached at `location`.

        `location` is a `Selector` (an `H`-built expression, evaluated against this
        game) that must resolve to exactly one node.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        location : Selector
            A `Selector` resolving to a single node.

        Returns
        -------
        str or None
            The label of the outcome attached at `location`, or `None` if it
            is the null outcome.

        Raises
        ------
        TypeError
            If `location` is not a `Selector`.
        ValueError
            If `location` does not resolve to exactly one node.
        """
        if not isinstance(location, Selector):
            raise TypeError(
                f"get_outcome(): location must be a Selector, not "
                f"{location.__class__.__name__}"
            )
        resolved_node = self._resolve_node(location, "get_outcome")
        resolved_outcome: c_GameOutcome = (
            cython.cast(Node, resolved_node).node.deref().GetOutcome()
        )
        if resolved_outcome.deref().IsNull():
            return None
        return resolved_outcome.deref().GetLabel().decode("utf-8")

    @cython.cfunc
    def _resolve_outcome_nodes(self, location, funcname: str) -> list:
        """Resolve `location` for `make_outcome`/`make_outcome_null` into a list of
        `Node`. Not part of the public API.

        Raises
        ------
        TypeError
            If `location` is not a `Selector` or `GroupedSelector`.
        ValueError
            If `location` is empty or contains a repeat.
        """
        if isinstance(location, GroupedSelector):
            location = [n for group in self._group_nodes(location).values() for n in group]
        elif not isinstance(location, Selector):
            raise TypeError(
                f"{funcname}(): location must be a Selector or GroupedSelector, "
                f"not {location.__class__.__name__}"
            )
        return self._resolve_nodes(location, funcname)

    def make_outcome(self,
                     location: Selector | GroupedSelector,
                     payoffs: typing.Mapping[str, typing.Any],
                     label: str) -> None:
        """Create an outcome with `payoffs` and `label` and attach it at `location`.

        `location` is a `Selector` (an `H`-built expression, evaluated against this
        game and treated as a flat set of nodes) or a `GroupedSelector` (an `H`-built
        `.by(...)` expression, whose groups are pooled together, all receiving the
        same outcome).

        Any outcome all of whose references are among `location` is absorbed by the
        operation: it is removed from the game, and `label` may reuse its label.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        location : Selector or GroupedSelector
            Where to attach the new outcome.  Nonempty; each node may be referenced
            only once.
        payoffs : Mapping
            A complete mapping from the game's players (or their labels) to payoffs.
            Every player must be present; zeroes must be given explicitly.
        label : str
            The label of the new outcome; must be nonempty and, after the operation,
            unique within the game.

        Raises
        ------
        TypeError
            If `location` is not a `Selector` or `GroupedSelector`.
        ValueError
            If `location` is empty or contains a repeat; if `payoffs` is not a complete
            mapping over exactly the game's players; or if `label` is empty or is held
            by an outcome that is not absorbed by the operation.

        See Also
        --------
        get_outcome_payoffs : Get the payoffs at an outcome.
        set_outcome_payoffs : Set the payoffs at an outcome.
        relabel_outcomes : Change the labels of the game's outcomes.
        """
        resolved_payoffs = _resolve_payoff_mapping(self, payoffs, "make_outcome")
        c_payoffs = stdvector[c_Number]()
        for player in self.get_players():
            c_payoffs.push_back(_to_number(resolved_payoffs[player]))
        resolved_nodes = self._resolve_outcome_nodes(location, "make_outcome")
        c_nodes = stdvector[c_GameNode]()
        for n in resolved_nodes:
            c_nodes.push_back(cython.cast(Node, n).node)
        self.game.deref().MakeOutcome(c_nodes, c_payoffs, label.encode("utf-8"))

    def make_outcome_null(self, location: Selector | GroupedSelector) -> None:
        """Reset the outcome at `location` to the null outcome.

        `location` is a `Selector` (an `H`-built expression, evaluated against this
        game and treated as a flat set of nodes) or a `GroupedSelector` (an `H`-built
        `.by(...)` expression, whose groups are pooled together).

        Any outcome all of whose references are among `location` is removed from the game.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        location : Selector or GroupedSelector
            The nodes to reset to the null outcome.  Nonempty; each node may be
            referenced only once.

        Raises
        ------
        TypeError
            If `location` is not a `Selector` or `GroupedSelector`.
        ValueError
            If `location` is empty or contains a repeat.
        """
        resolved_nodes = self._resolve_outcome_nodes(location, "make_outcome_null")
        c_nodes = stdvector[c_GameNode]()
        for n in resolved_nodes:
            c_nodes.push_back(cython.cast(Node, n).node)
        self.game.deref().MakeOutcomeNull(c_nodes)

    def relabel_outcomes(self, labels: typing.Mapping[str, str], strict: bool = True) -> None:
        """Simultaneously reassign the labels of the game's outcomes.

        `labels` maps current outcome labels to their replacements.  The reassignment
        is simultaneous, so labels can be swapped directly, e.g. ``{"a": "b", "b": "a"}``.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        labels : Mapping[str, str]
            A mapping from current outcome labels to replacement labels.
            Entries whose key equals their value are ignored.
        strict : bool, default True
            If `True`, every key of `labels` must be the label of an outcome of the
            game, and unknown keys raise ``KeyError``.  If `False`, unknown keys are
            ignored.

        Raises
        ------
        KeyError
            When `strict` is `True`, if a key of `labels` matches no outcome of the game.
        TypeError
            If `labels` is not a mapping, or any key or value is not a string.
        ValueError
            If a key of `labels` matches more than one outcome; or if any replacement
            label is empty, is not a valid label, or would result in a duplicate label.

        See Also
        --------
        relabel_players : Simultaneously reassign the labels of the game's players.
        relabel_strategies : Change the labels of a player's strategies.
        """
        _do_relabel_outcomes(self, labels, strict)

    def get_outcomes(self) -> list[str]:
        """Returns the labels of the outcomes in the game.

        .. versionadded:: 17.0.0
        """
        return _get_outcomes(self)

    def get_outcome_payoffs(self, label: str) -> PayoffVector:
        """Returns the payoff to each player at the outcome labeled `label`.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        label : str
            The label of the outcome.

        Returns
        -------
        PayoffVector

        Raises
        ------
        KeyError
            If no outcome has label `label`.
        TypeError
            If `label` is not a `str`.
        ValueError
            If `label` is an empty string or all whitespace.

        See Also
        --------
        set_outcome_payoffs : Set the payoffs at an outcome.
        get_payoffs : Get the payoffs at a pure-strategy contingency.
        """
        return _get_outcome_payoffs(self, label)

    def set_outcome_payoffs(self, label: str, payoffs: typing.Mapping[str, typing.Any]) -> None:
        """Sets the payoff to each player at the outcome labeled `label`.

        .. versionadded:: 17.0.0

        Parameters
        ----------
        label : str
            The label of the outcome to modify.
        payoffs : Mapping
            A complete mapping from the game's players (or their labels) to payoffs.
            Every player must be present; zeroes must be given explicitly.

        Raises
        ------
        KeyError
            If no outcome has label `label`; or if a key of `payoffs` matches no player.
        TypeError
            If `payoffs` is not a mapping, or `label` is not a `str`.
        ValueError
            If `label` is an empty string or all whitespace; or if `payoffs` is not a
            complete mapping over exactly the game's players.

        See Also
        --------
        get_outcome_payoffs : Get the payoffs at an outcome.
        make_outcome : Create a new outcome with payoffs.
        """
        _set_outcome_payoffs(self, label, payoffs)

    def set_players(self,
                    players: list[str],
                    drop: bool = False,
                    add: bool = True) -> None:
        """Set the players of the game to be `players`, matching by label.

        An entry of `players` matching the label of a current player refers to that
        player, which keeps its moves and its payoffs at every outcome; an entry
        matching no current player creates a new player there, with no decisions.
        A current player whose label is not in `players` is deleted.  Listing the
        current labels in a new order reorders the players.

        A player can only be deleted if it has no decisions in the game; otherwise
        the operation raises.

        The defaults permit creation and forbid deletion: adding a player -- inserting
        its label into the current list -- is the common, non-destructive edit, while
        deletion discards the player's payoffs at every outcome, so it must be
        confirmed.

        .. versionadded:: 17.0.0
            Subsumes and replaces `Game.add_player`.

        Parameters
        ----------
        players : list of str
            The labels of the players the game is to have, in order.  Must be nonempty
            and without duplicates; each label must be a valid, nonempty label, and
            must not be the reserved chance player label.
        drop : bool, default False
            Deleting players is destructive, so it must be explicitly confirmed: if any
            current player is missing from `players` and `drop` is `False`, the
            operation raises without modifying the game.
        add : bool, default True
            If `False`, entries of `players` matching no current player raise.

        Raises
        ------
        TypeError
            If `players` is a string, or not an iterable of strings.
        UndefinedOperationError
            If `players` is empty; or if a player to be deleted has decisions in
            the game.
        ValueError
            If a label in `players` is repeated, empty, is not a valid label, or is
            the reserved label of the chance player.
        """
        labels = self._validate_player_labels(players, "set_players")
        current = self.get_players()
        _, missing = _reconcile_labels(
            current, labels, add, drop, "set_players",
            "game", "player", "players", "their payoffs at every outcome"
        )
        for label in missing:
            if len(self.get_infosets(label)) > 0:
                raise UndefinedOperationError(
                    f"set_players(): player '{label}' has decisions in the game "
                    f"and cannot be deleted"
                )
        self._apply_set_players(labels)
