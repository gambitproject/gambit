//
// This file is part of Gambit
// Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
//
// FILE: src/solvers/enummixed/enummixed.cc
// Compute Nash equilibria via Mangasarian's algorithm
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

#include "games.h"
#include "solvers/bimatrix/bimatrix.h"
#include "solvers/linalg/vertenum.h"
#include "solvers/enummixed/enummixed.h"

#include <algorithm>
#include "clique.h"

namespace Gambit::Nash {

using namespace Gambit::linalg;

bool EqZero(const double &x)
{
  const double eps = ::pow(10.0, -15.0);
  return (x <= eps && x >= -eps);
}

bool EqZero(const Rational &x) { return x == Rational(0); }

template <class T>
const StrategyPolytope<T> &NashPolytope<T>::GetFactor(const GamePlayer &p_player) const
{
  const auto factor = std::ranges::find(factors, p_player, &StrategyPolytope<T>::player);
  if (factor == factors.end()) {
    throw MismatchException();
  }
  return *factor;
}

template <class T> std::list<MixedStrategyProfile<T>> NashPolytope<T>::GetVertices() const
{
  std::list<MixedStrategyProfile<T>> profiles;
  profiles.push_back(game->NewMixedStrategyProfile(T{0}));
  for (const auto &factor : factors) {
    std::list<MixedStrategyProfile<T>> extended;
    for (const auto &profile : profiles) {
      for (const auto &vertex : factor.vertices) {
        auto &combined = extended.emplace_back(profile);
        auto probability = vertex.begin();
        for (const auto &strategy : factor.player->GetStrategies()) {
          combined[strategy] = *probability++;
        }
      }
    }
    profiles = std::move(extended);
  }
  return profiles;
}

template <class T>
NashPolytope<T> EnumMixedStrategySolution<T>::BuildPolytope(const Biclique &p_biclique) const
{
  StrategyPolytope<T> factor1{.player = m_game->GetPlayer(1), .vertices = {}};
  for (const int node : p_biclique.left) {
    factor1.vertices.push_back(m_key1[node]);
  }
  StrategyPolytope<T> factor2{.player = m_game->GetPlayer(2), .vertices = {}};
  for (const int node : p_biclique.right) {
    factor2.vertices.push_back(m_key2[node]);
  }
  return {.game = m_game, .factors = {std::move(factor1), std::move(factor2)}};
}

template <class T> std::list<NashComponent<T>> EnumMixedStrategySolution<T>::GetComponents() const
{
  std::list<NashComponent<T>> components;
  for (const auto &bicliques : EnumerateBicliqueComponents(m_edges)) {
    auto &component = components.emplace_back();
    for (const auto &biclique : bicliques) {
      component.polytopes.push_back(BuildPolytope(biclique));
    }
  }
  return components;
}

template <class T>
std::shared_ptr<EnumMixedStrategySolution<T>>
// NOLINTNEXTLINE(readability-function-cognitive-complexity)
EnumMixedStrategySolveDetailed(const Game &p_game, const StrategyCallbackType<T> &p_onEquilibrium,
                               const CancelToken &p_cancel)
{
  const NormalisedBimatrix<T> bimatrix = BuildNormalisedBimatrix<T>(p_game);
  std::shared_ptr<EnumMixedStrategySolution<T>> solution(new EnumMixedStrategySolution<T>(p_game));

  const Matrix<T> &A1 = bimatrix.A1;
  const Matrix<T> &A2 = bimatrix.A2;

  // Construct vectors b1, b2
  Vector<T> b1(1, p_game->GetPlayer(1)->GetStrategies().size());
  Vector<T> b2(1, p_game->GetPlayer(2)->GetStrategies().size());
  b1 = T{-1};
  b2 = T{-1};

  // enumerate vertices of A1 x + b1 <= 0 and A2 x + b2 <= 0
  const auto poly1 = EnumerateVertices(A1, b1, p_cancel);
  const auto poly2 = EnumerateVertices(A2, b2, p_cancel);

  const auto &verts1(poly1.vertices);
  const auto &verts2(poly2.vertices);
  const int numVerts1 = verts1.size();
  const int numVerts2 = verts2.size();

  Array<int> vert1id(numVerts1);
  Array<int> vert2id(numVerts2);
  std::ranges::fill(vert1id, 0);
  std::ranges::fill(vert2id, 0);

  int id1 = 0, id2 = 0;

  for (int i2 = 2; i2 <= numVerts2; i2++) {
    const BFS<T> &bfs1 = verts2[i2];
    for (int i1 = 2; i1 <= numVerts1; i1++) {
      p_cancel.Check();
      const BFS<T> &bfs2 = verts1[i1];

      // need only check complementarity, since it is feasible
      bool nash = true;
      for (size_t k = 1; nash && k <= p_game->GetPlayer(1)->GetStrategies().size(); k++) {
        if (bfs1.count(k) && bfs2.count(-k)) {
          nash = EqZero(bfs1[k] * bfs2[-k]);
        }
      }
      for (size_t k = 1; nash && k <= p_game->GetPlayer(2)->GetStrategies().size(); k++) {
        if (bfs2.count(k) && bfs1.count(-k)) {
          nash = EqZero(bfs2[k] * bfs1[-k]);
        }
      }

      if (nash) {
        MixedStrategyProfile<T> eqm(p_game->NewMixedStrategyProfile(T{0}));
        eqm = T{0};
        for (size_t k = 1; k <= p_game->GetPlayer(1)->GetStrategies().size(); k++) {
          if (bfs1.count(k)) {
            eqm[p_game->GetPlayer(1)->GetStrategy(k)] = -bfs1[k];
          }
        }
        for (size_t k = 1; k <= p_game->GetPlayer(2)->GetStrategies().size(); k++) {
          if (bfs2.count(k)) {
            eqm[p_game->GetPlayer(2)->GetStrategy(k)] = -bfs2[k];
          }
        }
        eqm = eqm.Normalize();
        solution->m_extremeEquilibria.push_back(eqm);
        p_onEquilibrium(eqm);

        // The keys give the mixed strategy associated with each node.
        if (vert1id[i1] == 0) {
          id1++;
          vert1id[i1] = id1;
          solution->m_key2.push_back(eqm.GetStrategy(p_game->GetPlayer(2)));
        }
        if (vert2id[i2] == 0) {
          id2++;
          vert2id[i2] = id2;
          solution->m_key1.push_back(eqm.GetStrategy(p_game->GetPlayer(1)));
        }
        solution->m_edges.emplace_back(vert2id[i2], vert1id[i1]);
      }
    }
  }
  return solution;
}

template class EnumMixedStrategySolution<double>;
template class EnumMixedStrategySolution<Rational>;

template struct NashPolytope<double>;
template struct NashPolytope<Rational>;

template std::shared_ptr<EnumMixedStrategySolution<double>>
EnumMixedStrategySolveDetailed(const Game &p_game,
                               const StrategyCallbackType<double> &p_onEquilibrium,
                               const CancelToken &p_cancel);
template std::shared_ptr<EnumMixedStrategySolution<Rational>>
EnumMixedStrategySolveDetailed(const Game &p_game,
                               const StrategyCallbackType<Rational> &p_onEquilibrium,
                               const CancelToken &p_cancel);

} // end namespace Gambit::Nash
