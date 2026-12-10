from libcpp cimport bool
from libcpp.string cimport string
from libcpp.memory cimport shared_ptr, unique_ptr
from libcpp.list cimport list as stdlist
from libcpp.vector cimport vector as stdvector
from libcpp.map cimport map as stdmap
from libcpp.optional cimport optional
from libcpp.pair cimport pair


cdef extern from "games.h":
    # We don't wrap anything from the basic header, but it ensures
    # it gets included in the output
    pass


cdef extern from "core/rational.h":
    cdef cppclass c_Rational "Rational":
        c_Rational() except +
    string to_string "lexical_cast<std::string>"(c_Rational) except +
    c_Rational to_rational "lexical_cast<Rational>"(string) except +


cdef extern from "games/number.h":
    cdef cppclass c_Number "Number":
        c_Number() except +
        c_Number(string) except +
        string as_string "operator const string &"() except +


cdef extern from "core/array.h":
    cdef cppclass Array[T]:
        cppclass iterator:
            T operator*()
            iterator operator++()
            bint operator==(iterator)
            bint operator!=(iterator)
        T getitem "operator[]"(int) except +
        int size() except +
        Array() except +
        Array(int) except +
        void push_back(T) except +
        iterator begin() except +
        iterator end() except +


cdef extern from "games/game.h":
    cdef cppclass c_GameRep "GameRep"
    cdef cppclass c_GameStrategyRep "GameStrategyRep"
    cdef cppclass c_GameActionRep "GameActionRep"
    cdef cppclass c_GameInfosetRep "GameInfosetRep"
    cdef cppclass c_GamePlayerRep "GamePlayerRep"
    cdef cppclass c_GameOutcomeRep "GameOutcomeRep"
    cdef cppclass c_GameNodeRep "GameNodeRep"

    cdef cppclass c_Game "Game":
        c_GameRep *deref "operator->"() except +RuntimeError

    cdef cppclass c_GamePlayer "GameObjectPtr<GamePlayerRep>":
        bool operator !=(c_GamePlayer) except +
        c_GamePlayerRep *deref "get"() except +RuntimeError

    cdef cppclass c_GameOutcome "GameObjectPtr<GameOutcomeRep>":
        bool operator==(c_GameOutcome) except +
        bool operator !=(c_GameOutcome) except +
        c_GameOutcomeRep *deref "get"() except +RuntimeError

    cdef cppclass c_GameNode "GameObjectPtr<GameNodeRep>":
        bool operator !=(c_GameNode) except +
        c_GameNodeRep *deref "get"() except +RuntimeError

    cdef cppclass c_GameAction "GameObjectPtr<GameActionRep>":
        bool operator !() except +
        bool operator !=(c_GameAction) except +
        c_GameActionRep *deref "get"() except +RuntimeError

    cdef cppclass c_GameInfoset "GameObjectPtr<GameInfosetRep>":
        bool operator ==(c_GameInfoset) except +
        bool operator !=(c_GameInfoset) except +
        c_GameInfosetRep *deref "get"() except +RuntimeError

    cdef cppclass c_GameStrategy "GameObjectPtr<GameStrategyRep>":
        bool operator ==(c_GameStrategy) except +
        bool operator !=(c_GameStrategy) except +
        c_GameStrategyRep *deref "get"() except +RuntimeError

    cdef cppclass c_GameSubgame "GameObjectPtr<GameSubgameRep>":
        bool operator ==(c_GameSubgame) except +
        bool operator !=(c_GameSubgame) except +
        c_GameSubgameRep *deref "get"() except +RuntimeError

    cdef cppclass c_PureStrategyProfile "PureStrategyProfile":
        shared_ptr[c_PureStrategyProfileRep] deref "operator->"() except +
        c_PureStrategyProfile(c_PureStrategyProfile) except +

    cdef cppclass c_GameStrategyRep "GameStrategyRep":
        c_GamePlayer GetPlayer() except +
        string GetLabel() except +
        c_GameAction GetAction(c_GameInfoset) except +

    cdef cppclass c_GameActionRep "GameActionRep":
        int GetNumber() except +
        c_GameInfoset GetInfoset() except +
        bint Precedes(c_GameNode) except +

        string GetLabel() except +

    cdef cppclass c_GameInfosetRep "GameInfosetRep":
        cppclass Actions:
            cppclass iterator:
                c_GameAction operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        cppclass Members:
            cppclass iterator:
                c_GameNode operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        int GetNumber() except +
        c_Game GetGame() except +
        c_GamePlayer GetPlayer() except +

        string GetLabel() except +
        void SetLabel(string) except +ValueError

        Actions GetActions() except +
        c_Number GetActionProb(c_GameAction) except +IndexError

        c_GameNode GetMember(int) except +IndexError
        Members GetMembers() except +

        bint IsChanceInfoset() except +
        bint Precedes(c_GameNode) except +

    cdef cppclass c_GamePlayerRep "GamePlayerRep":
        cppclass Infosets:
            cppclass iterator:
                c_GameInfoset operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        cppclass Strategies:
            cppclass iterator:
                c_GameStrategy operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        c_Game GetGame() except +
        int GetNumber() except +
        int IsChance() except +

        string GetLabel() except +

        Strategies GetStrategies() except +

        Infosets GetInfosets() except +

    cdef cppclass c_GameOutcomeRep "GameOutcomeRep":
        c_Game GetGame() except +
        int GetNumber() except +
        bool IsNull() except +

        string GetLabel() except +
        void SetLabel(string) except +ValueError

        T GetPayoff[T](c_GamePlayer) except +IndexError
        void SetPayoff(c_GamePlayer, c_Number) except +IndexError

    cdef cppclass c_GameNodeRep "GameNodeRep":
        cppclass Children:
            cppclass iterator:
                c_GameNode operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        c_Game GetGame() except +
        int GetNumber() except +

        string GetLabel() except +
        void SetLabel(string) except +ValueError

        c_GameInfoset GetInfoset() except +
        c_GamePlayer GetPlayer() except +
        c_GameNode GetParent() except +
        Children GetChildren() except +
        c_GameNode GetChild(c_GameAction) except +IndexError
        c_GameOutcome GetOutcome() except +
        c_GameNode GetPriorSibling() except +
        c_GameNode GetNextSibling() except +
        bint IsTerminal() except +
        bint IsSuccessorOf(c_GameNode) except +
        bint IsSubgameRoot() except +
        bint IsStrategyReachable() except +
        c_GameAction GetPriorAction() except +
        c_GameAction GetOwnPriorAction() except +

    cdef cppclass c_GameSubgameRep "GameSubgameRep":
        cppclass SubgameCollection:
            cppclass iterator:
                c_GameSubgame operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        c_Game GetGame() except +
        c_GameNode GetRoot() except +
        c_GameSubgame GetParent() except +
        SubgameCollection GetChildren() except +

    cdef cppclass c_GameRep "GameRep":
        cppclass Players:
            cppclass iterator:
                c_GamePlayer operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        cppclass Outcomes:
            cppclass iterator:
                c_GameOutcome operator *()
                iterator operator++()
                bint operator ==(iterator)
                bint operator !=(iterator)
            int size() except +
            iterator begin() except +
            iterator end() except +

        cppclass Nodes:
            cppclass iterator:
                bint operator ==(iterator)
                bint operator !=(iterator)
                c_GameNode operator *()
                iterator operator++()
            iterator begin() except +
            iterator end() except +

        string GetTitle() except +
        void SetTitle(string) except +ValueError

        string GetDescription() except +
        void SetDescription(string) except +ValueError

        int NumPlayers() except +
        c_GamePlayer GetPlayer(int) except +IndexError
        Players GetPlayers() except +
        c_GamePlayer GetChance() except +
        void RelabelPlayers(stdmap[string, string]) except +ValueError
        void SetPlayers(stdvector[string]) except +ValueError

        int NumOutcomes() except +
        c_GameOutcome GetOutcome(int) except +IndexError
        Outcomes GetOutcomes() except +
        void RelabelOutcomes(stdmap[string, string]) except +ValueError

        int NumNodes() except +
        c_GameNode GetRoot() except +
        Nodes GetNodes() except +

        void RelabelStrategies(c_GamePlayer, stdmap[string, string]) except +ValueError
        void SetStrategies(c_GamePlayer, stdvector[string]) except +ValueError
        int MixedProfileLength() except +

        Array[int] NumInfosets() except +

        bool IsConstSum() except +
        c_Rational GetMinPayoff() except +
        c_Rational GetPlayerMinPayoff(c_GamePlayer) except +
        c_Rational GetMaxPayoff() except +
        c_Rational GetPlayerMaxPayoff(c_GamePlayer) except +
        stdvector[c_GameNode] GetPlays(c_GameNode) except +
        stdvector[c_GameNode] GetPlays(c_GameInfoset) except +
        stdvector[c_GameNode] GetPlays(c_GameAction) except +
        bool IsPerfectRecall() except +
        bool HasPerfectRecall(c_GamePlayer) except +
        bool IsAbsentMinded(c_GameInfoset) except +

        c_GameInfoset AppendMove(c_GameNode, c_GamePlayer, stdvector[string]) except +ValueError
        c_GameInfoset AppendMove(c_GameNode, c_GameInfoset) except +ValueError
        c_GameInfoset InsertMove(c_GameNode, c_GamePlayer, stdvector[string]) except +ValueError
        c_GameInfoset InsertMove(c_GameNode, c_GameInfoset) except +ValueError
        c_GameInfoset AppendEvent(c_GameNode, stdvector[string],
                                  stdvector[c_Number]) except +ValueError
        c_GameInfoset InsertEvent(c_GameNode, stdvector[string],
                                  stdvector[c_Number]) except +ValueError
        void CopyTree(c_GameNode dest, c_GameNode src) except +ValueError
        void MoveTree(c_GameNode dest, c_GameNode src) except +ValueError
        void DeleteParent(c_GameNode) except +
        void DeleteTree(c_GameNode) except +
        c_GameInfoset MakeInfoset(stdvector[c_GameNode], c_GamePlayer, string) except +ValueError
        c_GameOutcome MakeOutcome(stdvector[c_GameNode], stdvector[c_Number],
                                  string) except +ValueError
        c_GameOutcome MakeOutcome(stdvector[stdvector[c_GameStrategy]], stdvector[c_Number],
                                  string) except +ValueError
        void MakeOutcomeNull(stdvector[c_GameNode]) except +ValueError
        void MakeOutcomeNull(stdvector[stdvector[c_GameStrategy]]) except +ValueError
        void RelabelActions(c_GameInfoset, stdmap[string, string]) except +ValueError
        void SetMoveActions(c_GameInfoset, stdvector[string]) except +ValueError
        void SetEventActions(c_GameInfoset, stdvector[string],
                             stdvector[c_Number]) except +ValueError
        c_GameInfoset MakeEvent(stdvector[c_GameNode], stdvector[c_Number],
                                string) except +ValueError

        c_PureStrategyProfile NewPureStrategyProfile()  # except + doesn't compile
        c_MixedStrategyProfile[T] NewMixedStrategyProfile[T](T)  # except + doesn't compile

        c_GameSubgame GetMinimalSubgame(c_GameInfoset) except +
        stdvector[c_GameSubgame] GetSubgames() except +

    c_Game NewTree(stdvector[string]) except +ValueError
    c_Game NewTable(stdvector[int], bool) except +

    shared_ptr[T] As[T](const c_Game &)


cdef extern from "games/gametree.h":
    cdef cppclass c_GameTreeRep "GameTreeRep" (c_GameRep):
        pass


cdef extern from "games/gametable.h":
    cdef cppclass c_GameTableRep "GameTableRep" (c_GameRep):
        pass


cdef extern from "games/gameagg.h":
    cdef cppclass c_GameAGGRep "GameAGGRep" (c_GameRep):
        pass


cdef extern from "games/gamebagg.h":
    cdef cppclass c_GameBAGGRep "GameBAGGRep" (c_GameRep):
        int NumBaggPlayers() except +
        int NumTypes(int) except +
        c_Rational GetTypePrior(int, int) except +
        int GetAgentNumber(int, int) except +
        pair[int, int] GetPlayerType(int) except +


cdef extern from "games/stratpure.h":
    cdef cppclass c_PureStrategyProfileRep "PureStrategyProfileRep":
        c_GameStrategy GetStrategy(c_GamePlayer) except +
        void SetStrategy(c_GameStrategy) except +

        c_GameOutcome GetOutcome() except +

        c_Rational GetPayoff(c_GamePlayer) except +


cdef extern from "games/stratmixed.h" namespace "Gambit":
    cdef cppclass c_MixedStrategyProfile "MixedStrategyProfile"[T]:
        bool operator==(c_MixedStrategyProfile[T]) except +
        bool operator!=(c_MixedStrategyProfile[T]) except +
        c_Game GetGame() except +
        bool HasOutdatedGameVersion()
        int MixedProfileLength() except +
        c_StrategySupportProfile GetSupport() except +
        c_MixedStrategyProfile[T] Normalize()  # except + doesn't compile
        bool IsNormalized() except +
        T getitem_strategy "operator[]"(c_GameStrategy) except +IndexError
        T GetPayoff(c_GamePlayer) except +
        T GetPayoff(c_GameStrategy) except +
        T GetRegret(c_GameStrategy) except +
        T GetRegret(c_GamePlayer) except +
        T GetMaxRegret() except +
        T GetLiapValue() except +
        c_MixedStrategyProfile(c_MixedStrategyProfile[T]) except +

cdef extern from "games/behavmixed.h" namespace "Gambit":
    cdef cppclass c_MixedBehaviorProfile "MixedBehaviorProfile"[T]:
        bool operator==(c_MixedBehaviorProfile[T]) except +
        bool operator!=(c_MixedBehaviorProfile[T]) except +
        c_Game GetGame() except +
        bool IsInvalidated()
        int BehaviorProfileLength() except +
        c_MixedBehaviorProfile[T] Normalize()  # except + doesn't compile
        T getitem "operator[]"(int) except +IndexError
        T getaction "operator[]"(c_GameAction) except +IndexError
        T GetPayoff(c_GamePlayer) except +
        optional[T] GetBeliefProb(c_GameNode) except +
        T GetRealizProb(c_GameNode) except +
        T GetInfosetProb(c_GameInfoset) except +
        optional[T] GetPayoff(c_GameInfoset) except +
        T GetPayoff(c_GamePlayer, c_GameNode) except +
        optional[T] GetPayoff(c_GameAction) except +
        T GetRegret(c_GameAction) except +
        T GetRegret(c_GameInfoset) except +
        T GetAgentMaxRegret() except +
        T GetAgentLiapValue() except +
        T GetMaxRegret() except +
        T GetLiapValue() except +
        c_MixedStrategyProfile[T] ToMixedProfile()  # except + doesn't compile
        c_MixedBehaviorProfile(c_MixedStrategyProfile[T]) except +NotImplementedError
        c_MixedBehaviorProfile(c_Game) except +
        c_MixedBehaviorProfile(c_MixedBehaviorProfile[T]) except +

cdef extern from "games/stratspt.h":
    cdef cppclass c_StrategySupportProfile "StrategySupportProfile":
        cppclass Support:
            cppclass const_iterator:
                c_GameStrategy operator *()
                const_iterator operator++()
                bint operator ==(const_iterator)
                bint operator !=(const_iterator)
            Support()
            int size()
            const_iterator begin() except +
            const_iterator end() except +

        c_StrategySupportProfile(c_Game) except +
        c_StrategySupportProfile(c_StrategySupportProfile) except +
        bool operator ==(c_StrategySupportProfile) except +
        bool operator !=(c_StrategySupportProfile) except +
        c_Game GetGame() except +
        Array[int] NumStrategies() except +
        int MixedProfileLength() except +
        int GetIndex(c_GameStrategy) except +
        bool IsSubsetOf(c_StrategySupportProfile) except +
        void AddStrategy(c_GameStrategy) except +
        bool RemoveStrategy(c_GameStrategy) except +
        Support GetStrategies(c_GamePlayer) except +
        bool Contains(c_GameStrategy) except +
        bool IsDominated(c_GameStrategy, bool, bool) except +
        c_StrategySupportProfile Undominated(bool, bool)  # except + doesn't compile
        c_MixedStrategyProfile[double] NewMixedStrategyProfileDouble \
            "NewMixedStrategyProfile<double>"() except +
        c_MixedStrategyProfile[c_Rational] NewMixedStrategyProfileRational \
            "NewMixedStrategyProfile<Rational>"() except +


cdef extern from "games/behavspt.h":
    cdef cppclass c_BehaviorSupportProfile "BehaviorSupportProfile":
        cppclass Support:
            cppclass const_iterator:
                c_GameAction operator *()
                const_iterator operator++()
                bint operator ==(const_iterator)
                bint operator !=(const_iterator)
            Support()
            size_t size()
            const_iterator begin() except +
            const_iterator end() except +

        c_BehaviorSupportProfile(c_Game) except +
        c_BehaviorSupportProfile(c_BehaviorSupportProfile) except +
        bool operator ==(c_BehaviorSupportProfile) except +
        bool operator !=(c_BehaviorSupportProfile) except +
        c_Game GetGame() except +
        size_t BehaviorProfileLength() except +
        Support GetActions(c_GameInfoset) except +
        bool HasAction(c_GameInfoset) except +
        bool Contains(c_GameAction) except +
        void AddAction(c_GameAction) except +
        bool RemoveAction(c_GameAction) except +
        bool IsReachable(c_GameInfoset) except +


cdef extern from "games/layout.h":
    cdef cppclass c_Layout "Layout":
        int GetNodeLevel(c_GameNode) except +
        int GetNodeSublevel(c_GameNode) except +
        double GetNodeOffset(c_GameNode) except +
    shared_ptr[c_Layout] CreateLayout(c_Game) except +


cdef extern from "util.h":
    c_Game ParseGbtGame(string) except +IOError
    c_Game ParseEfgGame(string) except +IOError
    c_Game ParseNfgGame(string) except +IOError
    c_Game ParseGtdrawGame(string) except +IOError
    c_Game ParseAggGame(string) except +IOError
    c_Game ParseBaggGame(string) except +IOError
    string WriteEfgFile(c_Game)
    string WriteNfgFile(c_Game)
    string WriteNfgFileSupport(c_StrategySupportProfile) except +IOError
    string WriteLaTeXFile(c_Game)
    string WriteGtdrawFile(c_Game, double, double, double, bint) except +
    string WriteHTMLFile(c_Game)

    stdlist[shared_ptr[T]] make_list_of_pointer[T](stdlist[T]) except +
    stdvector[stdvector[double]] ProfileDiffActionValues(
            c_MixedBehaviorProfile[double]
    ) except +

    void setitem_array_int "setitem"(Array[int] *, int, int) except +
    void setitem_array_number "setitem"(Array[c_Number], int, c_Number) except +
    void setitem_array_int "setitem"(Array[int] *, int, int) except +
    void setitem_array_number "setitem"(Array[c_Number], int, c_Number) except +

    void setitem_mspd_int "setitem"(c_MixedStrategyProfile[double], int, double) except +
    void setitem_mspd_strategy "setitem"(c_MixedStrategyProfile[double],
                                         c_GameStrategy, double) except +
    void setitem_mspr_int "setitem"(c_MixedStrategyProfile[c_Rational], int, c_Rational) except +
    void setitem_mspr_strategy "setitem"(c_MixedStrategyProfile[c_Rational],
                                         c_GameStrategy, c_Rational) except +

    void setitem_mbpd_int "setitem"(c_MixedBehaviorProfile[double], int, double) except +
    void setitem_mbpd_action "setitem"(c_MixedBehaviorProfile[double],
                                       c_GameAction, double) except +
    void setitem_mbpr_int "setitem"(c_MixedBehaviorProfile[c_Rational], int, c_Rational) except +
    void setitem_mbpr_action "setitem"(c_MixedBehaviorProfile[c_Rational],
                                       c_GameAction, c_Rational) except +

    shared_ptr[c_MixedStrategyProfile[double]] copyitem_list_mspd "sharedcopyitem"(
            stdlist[c_MixedStrategyProfile[double]], int
    ) except +
    shared_ptr[c_MixedStrategyProfile[c_Rational]] copyitem_list_mspr "sharedcopyitem"(
            stdlist[c_MixedStrategyProfile[c_Rational]], int
    ) except +
    shared_ptr[c_MixedBehaviorProfile[double]] copyitem_list_mbpd "sharedcopyitem"(
            stdlist[c_MixedBehaviorProfile[double]], int
    ) except +
    shared_ptr[c_MixedBehaviorProfile[c_Rational]] copyitem_list_mbpr "sharedcopyitem"(
            stdlist[c_MixedBehaviorProfile[c_Rational]], int
    ) except +
    shared_ptr[c_LogitQREMixedStrategyProfile] copyitem_list_qrem "sharedcopyitem"(
            stdlist[c_LogitQREMixedStrategyProfile], int
    ) except +
    shared_ptr[c_LogitQREMixedBehaviorProfile] copyitem_list_qreb "sharedcopyitem"(
            stdlist[c_LogitQREMixedBehaviorProfile], int
    ) except +


cdef extern from "callback.h":
    cppclass StrategyCallbackType "Gambit::Nash::StrategyCallbackType"[T]:
        pass
    cppclass BehaviorCallbackType "Gambit::Nash::BehaviorCallbackType"[T]:
        pass
    cppclass LogitEventCallbackType "Gambit::LogitEventCallbackType"[T]:
        pass
    cppclass HPEventCallbackType "Gambit::Nash::HPEventCallbackType":
        pass
    cppclass GNMEventCallbackType "Gambit::Nash::GNMEventCallbackType":
        pass
    cppclass LiapEventCallbackType "Gambit::Nash::LiapEventCallbackType"[T]:
        pass
    cppclass SimpdivEventCallbackType "Gambit::Nash::SimpdivEventCallbackType":
        pass
    cppclass IPAEventCallbackType "Gambit::Nash::IPAEventCallbackType":
        pass
    cppclass EnumPolyEventCallbackType "Gambit::Nash::EnumPolyEventCallbackType"[T]:
        pass

    StrategyCallbackType[T] MakeStrategyCallback[T](object)
    BehaviorCallbackType[T] MakeBehaviorCallback[T](object)
    LogitEventCallbackType[T] MakeLogitEventCallback[T](object)
    HPEventCallbackType MakeHPEventCallback(object)
    GNMEventCallbackType MakeGNMEventCallback(object)
    LiapEventCallbackType[T] MakeLiapEventCallback[T](object)
    SimpdivEventCallbackType MakeSimpdivEventCallback(object)
    IPAEventCallbackType MakeIPAEventCallback(object)
    EnumPolyEventCallbackType[T] MakeEnumPolyEventCallback[T](object)

cdef extern from "solvers/enumpure/enumpure.h":
    cdef cppclass c_EnumPureStrategyResult "Gambit::Nash::EnumPureStrategyResult":
        stdlist[c_MixedStrategyProfile[c_Rational]] equilibria
        bool success
    cdef cppclass c_EnumPureAgentResult "Gambit::Nash::EnumPureAgentResult":
        stdlist[c_MixedBehaviorProfile[c_Rational]] equilibria
        bool success
    c_EnumPureStrategyResult EnumPureStrategySolve(
            c_Game, StrategyCallbackType[c_Rational]
    ) except +RuntimeError
    c_EnumPureAgentResult EnumPureAgentSolve(
            c_Game, BehaviorCallbackType[c_Rational]
    ) except +RuntimeError

cdef extern from "solvers/enummixed/enummixed.h":
    cdef cppclass c_EnumMixedStrategyResult "Gambit::Nash::EnumMixedStrategyResult"[T]:
        stdlist[c_MixedStrategyProfile[T]] equilibria
        bool success
    c_EnumMixedStrategyResult[T] EnumMixedStrategySolve[T](
            c_Game, StrategyCallbackType[T]
    ) except +RuntimeError

cdef extern from "solvers/lcp/lcp.h":
    cdef cppclass c_LcpStrategyResult "Gambit::Nash::LcpStrategyResult"[T]:
        stdlist[c_MixedStrategyProfile[T]] equilibria
        bool success
    cdef cppclass c_LcpBehaviorResult "Gambit::Nash::LcpBehaviorResult"[T]:
        optional[c_MixedBehaviorProfile[T]] equilibrium
        bool success
    c_LcpStrategyResult[T] LcpStrategySolve[T](
            c_Game, optional[size_t] p_stopAfter, int p_maxDepth, StrategyCallbackType[T]
    ) except +RuntimeError
    c_LcpBehaviorResult[T] LcpBehaviorSolve[T](
            c_Game, BehaviorCallbackType[T]
    ) except +RuntimeError

cdef extern from "solvers/lp/lp.h":
    cdef cppclass c_LpStrategyResult "Gambit::Nash::LpStrategyResult"[T]:
        optional[c_MixedStrategyProfile[T]] equilibrium
        bool success
    cdef cppclass c_LpBehaviorResult "Gambit::Nash::LpBehaviorResult"[T]:
        optional[c_MixedBehaviorProfile[T]] equilibrium
        bool success
    c_LpStrategyResult[T] LpStrategySolve[T](
            c_Game, StrategyCallbackType[T]
    ) except +RuntimeError
    c_LpBehaviorResult[T] LpBehaviorSolve[T](
            c_Game, BehaviorCallbackType[T]
    ) except +RuntimeError

cdef extern from "solvers/liap/liap.h" namespace "Gambit::Nash":
    cdef enum class c_LiapTerminationReason "Gambit::Nash::LiapTerminationReason":
        Converged
        MinimizerFailed
        RegretTargetNotReached

cdef extern from "solvers/liap/liap.h":
    cdef cppclass c_LiapStrategyResult "Gambit::Nash::LiapStrategyResult":
        optional[c_MixedStrategyProfile[double]] equilibrium
        bool success
        c_LiapTerminationReason reason
    cdef cppclass c_LiapAgentResult "Gambit::Nash::LiapAgentResult":
        optional[c_MixedBehaviorProfile[double]] equilibrium
        bool success
        c_LiapTerminationReason reason
    c_LiapStrategyResult LiapStrategySolve(
            c_MixedStrategyProfile[double], double p_maxregret, int p_maxitsN,
            StrategyCallbackType[double], LiapEventCallbackType[c_MixedStrategyProfile[double]]
    ) except +RuntimeError
    c_LiapAgentResult LiapAgentSolve(
            c_MixedBehaviorProfile[double], double p_maxregret, int p_maxitsN,
            BehaviorCallbackType[double], LiapEventCallbackType[c_MixedBehaviorProfile[double]]
    ) except +RuntimeError

cdef extern from "solvers/simpdiv/simpdiv.h":
    cdef cppclass c_SimpdivStrategyResult "Gambit::Nash::SimpdivStrategyResult":
        optional[c_MixedStrategyProfile[c_Rational]] equilibrium
        bool success
    c_SimpdivStrategyResult SimpdivStrategySolve(
            c_MixedStrategyProfile[c_Rational] start, c_Rational p_maxregret, int p_gridResize,
            int p_leashLength, StrategyCallbackType[c_Rational], SimpdivEventCallbackType
    ) except +RuntimeError

cdef extern from "solvers/gtracer/gtracer.h" namespace "Gambit::gametracer":
    cdef enum class c_IPATerminationReason "Gambit::gametracer::IPATerminationReason":
        Converged
        MaxIterationsReached
        NonfiniteStrategy

cdef extern from "solvers/ipa/ipa.h":
    cdef cppclass c_IPAStrategyResult "Gambit::Nash::IPAStrategyResult":
        optional[c_MixedStrategyProfile[double]] equilibrium
        bool success
        c_IPATerminationReason reason
    c_IPAStrategyResult IPAStrategySolve(
            c_MixedStrategyProfile[double], StrategyCallbackType[double], IPAEventCallbackType
    ) except +RuntimeError

cdef extern from "solvers/gtracer/gtracer.h" namespace "Gambit::gametracer":
    cdef enum class c_GNMTerminationReason "Gambit::gametracer::GNMTerminationReason":
        NoMoreBoundaries
        NoNextBoundary
        NonfiniteStrategy
        LambdaOutOfRange
        ExcessiveError

cdef extern from "solvers/gnm/gnm.h":
    cdef cppclass c_GNMStrategyResult "Gambit::Nash::GNMStrategyResult":
        stdlist[c_MixedStrategyProfile[double]] equilibria
        bool success
        c_GNMTerminationReason reason
    c_GNMStrategyResult GNMStrategySolve(
            c_MixedStrategyProfile[double], double p_endLambda, int p_steps,
            int p_localNewtonInterval, int p_localNewtonMaxits,
            StrategyCallbackType[double], GNMEventCallbackType
    ) except +RuntimeError

cdef extern from "solvers/hp/hp.h" namespace "Gambit::Nash":
    cdef enum class c_HPTerminationReason "Gambit::Nash::HPTerminationReason":
        Converged
        TraceFailed
        PolishFailed
        RegretTargetNotReached

cdef extern from "solvers/path/path.h":
    cdef cppclass c_TracePathStats "Gambit::TracePathStats":
        size_t predictor_attempts
        size_t accepted_steps
        size_t rejected_distance
        size_t rejected_contraction
        size_t rejected_orientation
        size_t corrector_iterations
        size_t function_evals
        size_t jacobian_evals
        size_t factorizations
        double function_seconds
        double jacobian_seconds
        double factorization_seconds
        double newton_seconds
        double terminate_seconds
        double callback_seconds
        double total_seconds

cdef extern from "solvers/hp/hp.h":
    cdef cppclass c_HPStrategyResult "Gambit::Nash::HPStrategyResult":
        optional[c_MixedStrategyProfile[double]] equilibrium
        bool success
        c_HPTerminationReason reason
        stdvector[c_TracePathStats] stats
    c_HPStrategyResult HPStrategySolve(
            c_MixedStrategyProfile[double], double, StrategyCallbackType[double],
            HPEventCallbackType
    ) except +RuntimeError

cdef extern from "solvers/nashsupport/nashsupport.h":
    cdef cppclass c_PossibleNashStrategySupports "PossibleNashStrategySupports":
        c_PossibleNashStrategySupports(c_Game) except +
        optional[c_StrategySupportProfile] Next() except +RuntimeError

cdef extern from "solvers/enumpoly/enumpoly.h":
    cdef cppclass c_EnumPolyStrategyResult "Gambit::Nash::EnumPolyStrategyResult":
        stdlist[c_MixedStrategyProfile[double]] equilibria
        bool success
    cdef cppclass c_EnumPolyBehaviorResult "Gambit::Nash::EnumPolyBehaviorResult":
        stdlist[c_MixedBehaviorProfile[double]] equilibria
        bool success
    c_EnumPolyStrategyResult EnumPolyStrategySolve(
            c_Game, optional[size_t], float, size_t,
            StrategyCallbackType[double], EnumPolyEventCallbackType[c_StrategySupportProfile]
    ) except +RuntimeError
    c_EnumPolyBehaviorResult EnumPolyBehaviorSolve(
            c_Game, optional[size_t], float, size_t,
            BehaviorCallbackType[double], EnumPolyEventCallbackType[c_BehaviorSupportProfile]
    ) except +RuntimeError

cdef extern from "solvers/logit/logit.h":
    cdef cppclass c_LogitQREMixedBehaviorProfile "LogitQREMixedBehaviorProfile":
        c_LogitQREMixedBehaviorProfile(c_Game) except +
        c_LogitQREMixedBehaviorProfile(c_LogitQREMixedBehaviorProfile) except +
        c_Game GetGame() except +
        c_MixedBehaviorProfile[double] GetProfile()  # except + doesn't compile
        double GetLambda() except +
        double GetLogLike() except +
        int size() except +
        double getitem "operator[]"(int) except +IndexError

    cdef cppclass c_LogitQREMixedStrategyProfile "LogitQREMixedStrategyProfile":
        c_LogitQREMixedStrategyProfile(c_Game) except +
        c_LogitQREMixedStrategyProfile(c_LogitQREMixedStrategyProfile) except +
        c_Game GetGame() except +
        c_MixedStrategyProfile[double] GetProfile()  # except + doesn't compile
        double GetLambda() except +
        double GetLogLike() except +
        int size() except +
        double getitem "operator[]"(int) except +IndexError

    cdef enum class c_LogitTerminationReason "Gambit::LogitTerminationReason":
        Converged
        RegretTargetNotReached

    cdef cppclass c_LogitBifurcationStrategy "LogitBifurcation<LogitQREMixedStrategyProfile>":
        c_LogitQREMixedStrategyProfile before
        c_LogitQREMixedStrategyProfile after
    cdef cppclass c_LogitBifurcationBehavior "LogitBifurcation<LogitQREMixedBehaviorProfile>":
        c_LogitQREMixedBehaviorProfile before
        c_LogitQREMixedBehaviorProfile after

    cdef cppclass c_LogitStrategyResult "Gambit::LogitStrategyResult":
        optional[c_MixedStrategyProfile[double]] equilibrium
        bool success
        c_LogitTerminationReason reason
        stdvector[c_LogitBifurcationStrategy] bifurcations
        stdvector[c_TracePathStats] stats
    cdef cppclass c_LogitBehaviorResult "Gambit::LogitBehaviorResult":
        optional[c_MixedBehaviorProfile[double]] equilibrium
        bool success
        c_LogitTerminationReason reason
        stdvector[c_LogitBifurcationBehavior] bifurcations
        stdvector[c_TracePathStats] stats

    c_LogitStrategyResult LogitStrategySolveEquilibrium(
            c_LogitQREMixedStrategyProfile, double, double, double,
            LogitEventCallbackType[c_LogitQREMixedStrategyProfile]
    ) except +RuntimeError
    c_LogitBehaviorResult LogitBehaviorSolveEquilibrium(
            c_LogitQREMixedBehaviorProfile, double, double, double,
            LogitEventCallbackType[c_LogitQREMixedBehaviorProfile]
    ) except +RuntimeError


cdef extern from "nash.h":
    cdef cppclass c_MixedStrategyData "MixedStrategyData"[T]:
        stdvector[T] probs
    cdef cppclass c_StrategyPolytopeData "StrategyPolytopeData"[T]:
        string player
        stdlist[c_MixedStrategyData[T]] vertices
    cdef cppclass c_NashPolytopeData "NashPolytopeData"[T]:
        stdlist[c_StrategyPolytopeData[T]] factors
        stdlist[c_MixedStrategyProfile[T]] vertices
    cdef cppclass c_NashComponentData "NashComponentData"[T]:
        stdlist[c_NashPolytopeData[T]] polytopes
    cdef cppclass c_EnumMixedStrategyComponentsResult "EnumMixedStrategyComponentsResult"[T]:
        c_EnumMixedStrategyResult[T] result
        stdlist[c_NashComponentData[T]] components

    c_EnumMixedStrategyComponentsResult[T] EnumMixedStrategySolveComponentsWrapper[T](
            c_Game, StrategyCallbackType[T]
    ) except +RuntimeError
    pair[
        stdlist[c_LogitQREMixedBehaviorProfile], stdvector[c_TracePathStats]
    ] LogitBehaviorPrincipalBranchWrapper(
            c_Game, double, double, double
    ) except +
    pair[
        stdlist[shared_ptr[c_LogitQREMixedBehaviorProfile]], stdvector[c_TracePathStats]
    ] LogitBehaviorAtLambdaWrapper(
            c_Game, stdlist[double], double, double,
            LogitEventCallbackType[c_LogitQREMixedBehaviorProfile]
    ) except +
    shared_ptr[c_LogitQREMixedBehaviorProfile] LogitBehaviorEstimateWrapper(
            shared_ptr[c_MixedBehaviorProfile[double]], bool, double, double,
            LogitEventCallbackType[c_LogitQREMixedBehaviorProfile]
    ) except +
    pair[
        stdlist[c_LogitQREMixedStrategyProfile], stdvector[c_TracePathStats]
    ] LogitStrategyPrincipalBranchWrapper(
            c_Game, double, double, double
    ) except +
    pair[
        stdlist[shared_ptr[c_LogitQREMixedStrategyProfile]], stdvector[c_TracePathStats]
    ] LogitStrategyAtLambdaWrapper(
            c_Game, stdlist[double], double, double,
            LogitEventCallbackType[c_LogitQREMixedStrategyProfile]
    ) except +
    shared_ptr[c_LogitQREMixedStrategyProfile] LogitStrategyEstimateWrapper(
            shared_ptr[c_MixedStrategyProfile[double]], bool, double, double,
            LogitEventCallbackType[c_LogitQREMixedStrategyProfile]
    ) except +
