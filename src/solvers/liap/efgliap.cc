//
// This file is part of Gambit
// Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
//
// FILE: src/solvers/liap/efgliap.cc
// Compute Nash equilibria via Lyapunov function minimization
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

#include <numeric>

#include "games.h"
#include "games/gametree.h"
#include "core/function.h"
#include "liap.h"

namespace Gambit::Nash {

//------------------------------------------------------------------------
//                      class AgentLyapunovFunction
//------------------------------------------------------------------------

class AgentLyapunovFunction : public FunctionOnSimplices {
public:
  explicit AgentLyapunovFunction(const MixedBehaviorProfile<double> &p_start)
    : m_game(p_start.GetGame()), m_profile(p_start)
  {
    m_scale = static_cast<double>(m_game->GetMaxPayoff() - m_game->GetMinPayoff());
    m_scale = (m_scale == 0.0) ? 1.0 : 1.0 / m_scale;
    std::transform(
        m_game->GetInfosets().begin(), m_game->GetInfosets().end(), std::back_inserter(m_shape),
        [](const auto &infoset) -> std::size_t { return infoset->GetActions().size(); });
  }

  ~AgentLyapunovFunction() override = default;

  double GetScale() const { return m_scale; }

private:
  Game m_game;
  mutable MixedBehaviorProfile<double> m_profile;
  Array<size_t> m_shape;
  double m_scale, m_penalty{100.0};

  double Value(const Vector<double> &x) const override;

  bool Gradient(const Vector<double> &, Vector<double> &) const override;

  double PenalizedLiapValue(const Vector<double> &x, Vector<double> &p_gradient) const;
};

double AgentLyapunovFunction::PenalizedLiapValue(const Vector<double> &x,
                                                 Vector<double> &p_gradient) const
{
  m_profile = x;
  // Lyapunov function of the agent normal form, with payoffs scaled by m_scale
  const double scale2 = m_scale * m_scale;
  double value = scale2 * m_profile.GetAgentNormalFormLiapValue(p_gradient);
  p_gradient *= scale2;
  // Penalty function for non-negativity constraint for each action
  for (size_t i = 1; i <= x.size(); i++) {
    value += m_penalty * sqr(std::min(x[i], 0.0));
    p_gradient[i] += 2.0 * m_penalty * std::min(x[i], 0.0);
  }
  // Penalty function for sum-to-one constraint for each information set
  size_t first = 1;
  for (const auto numActions : m_shape) {
    double total = -1.0;
    for (size_t i = first; i < first + numActions; i++) {
      total += x[i];
    }
    value += m_penalty * sqr(total);
    for (size_t i = first; i < first + numActions; i++) {
      p_gradient[i] += 2.0 * m_penalty * total;
    }
    first += numActions;
  }
  return value;
}

double AgentLyapunovFunction::Value(const Vector<double> &x) const
{
  Vector<double> gradient;
  return PenalizedLiapValue(x, gradient);
}

bool AgentLyapunovFunction::Gradient(const Vector<double> &x, Vector<double> &grad) const
{
  PenalizedLiapValue(x, grad);
  Project(grad, m_shape);
  return true;
}

namespace {

MixedBehaviorProfile<double> EnforceNonnegativity(const MixedBehaviorProfile<double> &p_profile)
{
  auto profile = p_profile;
  for (const auto &infoset : p_profile.GetGame()->GetInfosets()) {
    for (const auto &action : infoset->GetActions()) {
      profile[action] = std::max(profile[action], 0.0);
    }
  }
  return profile.Normalize();
}

double AgentNormalFormMaxRegret(const MixedBehaviorProfile<double> &p_profile)
{
  double maxRegret = 0.0;
  for (const auto &infoset : p_profile.GetGame()->GetInfosets()) {
    maxRegret =
        std::max(maxRegret, p_profile.GetInfosetProb(infoset) * p_profile.GetRegret(infoset));
  }
  return maxRegret;
}

} // namespace

LiapAgentResult
LiapAgentSolve(const MixedBehaviorProfile<double> &p_start, double p_maxregret, int p_maxitsN,
               const BehaviorCallbackType<double> &p_onEquilibrium,
               const LiapEventCallbackType<MixedBehaviorProfile<double>> &p_onEvent,
               const CancelToken &p_cancel)
{
  RequirePerfectRecall(p_start.GetGame());

  MixedBehaviorProfile<double> p(p_start);
  p_onEvent(LiapStartEvent<MixedBehaviorProfile<double>>{p});

  const AgentLyapunovFunction F(p);
  const Matrix<double> xi(p.BehaviorProfileLength(), p.BehaviorProfileLength());
  ConjugatePRMinimizer minimizer(p.BehaviorProfileLength());
  Vector<double> gradient(p.BehaviorProfileLength()), dx(p.BehaviorProfileLength());
  double fval;
  minimizer.Set(F, static_cast<const Vector<double> &>(p), fval, gradient, .001, .00001);

  bool minimizerFailed = false;
  for (int iter = 1; iter <= p_maxitsN; iter++) {
    p_cancel.Check();
    Vector<double> point(p);
    try {
      if (!minimizer.Iterate(F, point, fval, gradient, dx)) {
        break;
      }
    }
    catch (const FunctionMinimizerError &) {
      minimizerFailed = true;
      break;
    }
    p = point;
    if (std::sqrt(gradient.NormSquared()) < 1.0e-8) {
      break;
    }
  }

  auto p2 = EnforceNonnegativity(p);
  const double regret = AgentNormalFormMaxRegret(p2) * F.GetScale();
  if (regret < p_maxregret) {
    p_onEquilibrium(p2);
    return {.equilibrium = p2, .success = true, .reason = LiapTerminationReason::Converged};
  }
  p_onEvent(LiapEndEvent<MixedBehaviorProfile<double>>{.profile = p2, .regret = regret});
  return {.equilibrium = std::nullopt,
          .success = false,
          .reason = minimizerFailed ? LiapTerminationReason::MinimizerFailed
                                    : LiapTerminationReason::RegretTargetNotReached};
}

} // namespace Gambit::Nash
