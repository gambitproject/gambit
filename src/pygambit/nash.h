//
// This file is part of Gambit
// Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
//
// FILE: src/pygambit/nash.h
// Shims for Cython wrapper for computation of equilibrium
//
// This program is free software; you can redistribute it and/or modify
// it under the terms of the GNU General Public License as published by
// the Free Software Foundation; either version 2 of the License, or
// (at your option) any later version.
//
// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU General Public License for more details.
//
// You should have received a copy of the GNU General Public License
// along with this program; if not, write to the Free Software
// Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA 02111-1307, USA.
//

#include "solvers/enummixed/enummixed.h"
#include "solvers/logit/logit.h"
#include "solvers/path/path.h"

using namespace std;
using namespace Gambit;

// The components of the set of equilibria in types Cython can copy: Gambit's Vector refuses
// assignment between vectors of different sizes, which Cython's loops over containers rely on.

template <class T> struct MixedStrategyData {
  std::vector<T> probs;
};

template <class T> struct StrategyPolytopeData {
  std::string player;
  std::list<MixedStrategyData<T>> vertices;
};

template <class T> struct NashPolytopeData {
  std::list<StrategyPolytopeData<T>> factors;
  std::list<MixedStrategyProfile<T>> vertices;
};

template <class T> struct NashComponentData {
  std::list<NashPolytopeData<T>> polytopes;
};

template <class T> struct EnumMixedStrategyComponentsResult {
  Nash::EnumMixedStrategyResult<T> result;
  std::list<NashComponentData<T>> components;
};

template <class T> NashPolytopeData<T> ToNashPolytopeData(const Nash::NashPolytope<T> &p_polytope)
{
  NashPolytopeData<T> data{.factors = {}, .vertices = p_polytope.GetVertices()};
  for (const auto &factor : p_polytope.factors) {
    auto &factorData =
        data.factors.emplace_back(StrategyPolytopeData<T>{factor.player->GetLabel(), {}});
    for (const auto &vertex : factor.vertices) {
      factorData.vertices.push_back({.probs = {vertex.begin(), vertex.end()}});
    }
  }
  return data;
}

template <class T>
EnumMixedStrategyComponentsResult<T> EnumMixedStrategySolveComponentsWrapper(
    const Game &p_game,
    Nash::StrategyCallbackType<T> p_onEquilibrium = Nash::NullStrategyCallback<T>)
{
  auto solution = Nash::EnumMixedStrategySolveDetailed<T>(p_game, p_onEquilibrium);
  EnumMixedStrategyComponentsResult<T> data{
      .result = {solution->GetExtremeEquilibria(), solution->success}, .components = {}};
  for (const auto &component : solution->GetComponents()) {
    auto &componentData = data.components.emplace_back();
    for (const auto &polytope : component.polytopes) {
      componentData.polytopes.push_back(ToNashPolytopeData(polytope));
    }
  }
  return data;
}

inline std::pair<std::list<LogitQREMixedBehaviorProfile>, std::vector<TracePathStats>>
LogitBehaviorPrincipalBranchWrapper(const Game &p_game, double p_regret, double p_firstStep,
                                    double p_maxAccel)
{
  auto trace = LogitBehaviorSolve(LogitQREMixedBehaviorProfile(p_game), p_regret,
                                  TracePathDirection::Positive, p_firstStep, p_maxAccel);
  return {std::move(trace.profiles), std::move(trace.stats)};
}

std::shared_ptr<LogitQREMixedBehaviorProfile>
LogitBehaviorEstimateWrapper(std::shared_ptr<MixedBehaviorProfile<double>> p_frequencies,
                             bool p_stopAtLocal, double p_firstStep, double p_maxAccel,
                             LogitEventCallbackType<LogitQREMixedBehaviorProfile> p_onEvent =
                                 NullLogitEventCallback<LogitQREMixedBehaviorProfile>)
{
  return make_shared<LogitQREMixedBehaviorProfile>(
      LogitBehaviorEstimate(*p_frequencies, 1000000.0, TracePathDirection::Positive, p_stopAtLocal,
                            p_firstStep, p_maxAccel, p_onEvent));
}

std::pair<std::list<std::shared_ptr<LogitQREMixedBehaviorProfile>>, std::vector<TracePathStats>>
LogitBehaviorAtLambdaWrapper(const Game &p_game, const std::list<double> &p_targetLambda,
                             double p_firstStep, double p_maxAccel,
                             LogitEventCallbackType<LogitQREMixedBehaviorProfile> p_onEvent =
                                 NullLogitEventCallback<LogitQREMixedBehaviorProfile>)
{
  LogitQREMixedBehaviorProfile start(p_game);
  auto result = LogitBehaviorSolveLambda(start, p_targetLambda, TracePathDirection::Positive,
                                         p_firstStep, p_maxAccel, p_onEvent);
  std::list<std::shared_ptr<LogitQREMixedBehaviorProfile>> profiles;
  for (auto &qre : result.profiles) {
    profiles.push_back(std::make_shared<LogitQREMixedBehaviorProfile>(qre));
  }
  return {std::move(profiles), std::move(result.stats)};
}

inline std::pair<std::list<LogitQREMixedStrategyProfile>, std::vector<TracePathStats>>
LogitStrategyPrincipalBranchWrapper(const Game &p_game, double p_regret, double p_firstStep,
                                    double p_maxAccel)
{
  auto trace = LogitStrategySolve(LogitQREMixedStrategyProfile(p_game), p_regret,
                                  TracePathDirection::Positive, p_firstStep, p_maxAccel);
  return {std::move(trace.profiles), std::move(trace.stats)};
}

std::pair<std::list<std::shared_ptr<LogitQREMixedStrategyProfile>>, std::vector<TracePathStats>>
LogitStrategyAtLambdaWrapper(const Game &p_game, const std::list<double> &p_targetLambda,
                             double p_firstStep, double p_maxAccel,
                             LogitEventCallbackType<LogitQREMixedStrategyProfile> p_onEvent =
                                 NullLogitEventCallback<LogitQREMixedStrategyProfile>)
{
  LogitQREMixedStrategyProfile start(p_game);
  auto result = LogitStrategySolveLambda(start, p_targetLambda, TracePathDirection::Positive,
                                         p_firstStep, p_maxAccel, p_onEvent);
  std::list<std::shared_ptr<LogitQREMixedStrategyProfile>> profiles;
  for (auto &qre : result.profiles) {
    profiles.push_back(std::make_shared<LogitQREMixedStrategyProfile>(qre));
  }
  return {std::move(profiles), std::move(result.stats)};
}

std::shared_ptr<LogitQREMixedStrategyProfile>
LogitStrategyEstimateWrapper(std::shared_ptr<MixedStrategyProfile<double>> p_frequencies,
                             bool p_stopAtLocal, double p_firstStep, double p_maxAccel,
                             LogitEventCallbackType<LogitQREMixedStrategyProfile> p_onEvent =
                                 NullLogitEventCallback<LogitQREMixedStrategyProfile>)
{
  return make_shared<LogitQREMixedStrategyProfile>(
      LogitStrategyEstimate(*p_frequencies, 1000000.0, TracePathDirection::Positive, p_stopAtLocal,
                            p_firstStep, p_maxAccel, p_onEvent));
}
