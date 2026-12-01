//
// This file is part of Gambit
// Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
//
// FILE: src/solvers/path/path.cc
// Implementation of generic smooth path-following algorithm.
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

#include <cmath>
#include <algorithm> // for std::max
#include <chrono>
#include <optional>
#include <vector>

#include "games.h"
#include "path.h"

namespace Gambit {

//----------------------------------------------------------------------------
//                       Path tracing: Auxiliary functions
//----------------------------------------------------------------------------

namespace {

using Clock = std::chrono::steady_clock;

double SecondsSince(Clock::time_point p_start)
{
  return std::chrono::duration<double>(Clock::now() - p_start).count();
}

/// Adds the wall-clock duration of its own lifetime to an accumulator
class ScopedTimer {
public:
  explicit ScopedTimer(double &p_seconds) : m_seconds(p_seconds), m_start(Clock::now()) {}
  ~ScopedTimer() { m_seconds += SecondsSince(m_start); }
  ScopedTimer(const ScopedTimer &) = delete;
  ScopedTimer &operator=(const ScopedTimer &) = delete;

private:
  double &m_seconds;
  Clock::time_point m_start;
};

inline double sqr(double x) { return x * x; }

//
// QR decomposition of a (transposed) Jacobian by Givens rotations.  The rotations are recorded
// rather than accumulated into an explicit orthogonal matrix Q, which is only ever needed to
// extract the tangent to the path and to multiply vectors by its transpose; both are done by
// applying the recorded rotations.  Rotating row by row makes the sign of the tangent stable
// from one step to the next, which bifurcation detection relies on.
//
class GivensQR {
public:
  /// Reduce b to upper triangular form R in place, recording the rotations used, so that
  /// R = Q b where Q is the product of the rotations
  void Decompose(Matrix<double> &b);

  /// Replace p_v by Q^T p_v
  void ApplyTranspose(Vector<double> &p_v) const;

  /// Set p_row to the last row of Q, the tangent to the path when b is a transposed Jacobian
  void LastRow(Vector<double> &p_row) const
  {
    std::ranges::fill(p_row, 0.0);
    p_row[m_rows] = 1.0;
    ApplyTranspose(p_row);
  }

private:
  size_t m_rows{0}, m_cols{0};
  // Cosine and sine of each rotation, in the order they were applied; rotation (m, k)
  // combines rows m and k, for m = 1..m_cols and k = m+1..m_rows
  std::vector<double> m_cos, m_sin;
};

void GivensQR::Decompose(Matrix<double> &b)
{
  m_rows = b.NumRows();
  m_cols = b.NumColumns();
  m_cos.clear();
  m_sin.clear();
  for (size_t m = 1; m <= m_cols; m++) {
    for (size_t k = m + 1; k <= m_rows; k++) {
      double &c1 = b(m, m);
      double &c2 = b(k, m);
      // With nothing to eliminate and a non-negative diagonal the rotation is the identity.
      // This is common where the Jacobian has structural zeros which survive fill-in.
      if (c2 == 0.0 && c1 >= 0.0) {
        m_cos.push_back(1.0);
        m_sin.push_back(0.0);
        continue;
      }
      double sn;
      if (std::abs(c2) >= std::abs(c1)) {
        sn = std::sqrt(1.0 + sqr(c1 / c2)) * std::abs(c2);
      }
      else {
        sn = std::sqrt(1.0 + sqr(c2 / c1)) * std::abs(c1);
      }
      const double s1 = c1 / sn;
      const double s2 = c2 / sn;
      m_cos.push_back(s1);
      m_sin.push_back(s2);
      if (m < m_cols) {
        // Rows are stored contiguously; rotating through raw pointers rather than checked
        // element access lets the compiler vectorise the loop
        double *row1 = &b(m, m + 1);
        double *row2 = &b(k, m + 1);
        for (size_t j = 0; j < m_cols - m; j++) {
          const double sv1 = row1[j];
          const double sv2 = row2[j];
          row1[j] = s1 * sv1 + s2 * sv2;
          row2[j] = -s2 * sv1 + s1 * sv2;
        }
      }
      c1 = sn;
      c2 = 0.0;
    }
  }
}

void GivensQR::ApplyTranspose(Vector<double> &p_v) const
{
  // Q^T is the product of the transposed rotations in reverse order of application
  size_t index = m_cos.size();
  for (size_t m = m_cols; m >= 1; m--) {
    for (size_t k = m_rows; k > m; k--) {
      index--;
      const double s1 = m_cos[index];
      const double s2 = m_sin[index];
      if (s2 == 0.0 && s1 == 1.0) {
        continue;
      }
      const double sv1 = p_v[m];
      const double sv2 = p_v[k];
      p_v[m] = s1 * sv1 - s2 * sv2;
      p_v[k] = s2 * sv1 + s1 * sv2;
    }
  }
}

// Newton step on the system whose (transposed) Jacobian has been decomposed as R = Q b:
// solve for the correction in the row space of the Jacobian, and apply it to u.  On return
// y holds the correction and d its length.
void NewtonStep(const GivensQR &p_qr, const Matrix<double> &b, Vector<double> &u,
                Vector<double> &y, Vector<double> &p_work, double &d)
{
  for (size_t k = 1; k <= b.NumColumns(); k++) {
    for (size_t l = 1; l <= k - 1; l++) {
      y[k] -= b(l, k) * y[l];
    }
    y[k] /= b(k, k);
  }

  for (size_t k = 1; k <= p_work.size(); k++) {
    p_work[k] = (k <= y.size()) ? y[k] : 0.0;
  }
  p_qr.ApplyTranspose(p_work);
  d = 0.0;
  for (size_t k = 1; k <= p_work.size(); k++) {
    u[k] -= p_work[k];
    d += p_work[k] * p_work[k];
  }
  d = std::sqrt(d);
}

} // end anonymous namespace

//----------------------------------------------------------------------------
//             Path tracing: Implementation of path-following engine
//----------------------------------------------------------------------------

namespace {

using FunctionType = std::function<void(const Vector<double> &, Vector<double> &)>;
using JacobianType = std::function<void(const Vector<double> &, Matrix<double> &)>;

// The state of a single call to TracePath, shared by the helper functions below.
// t is the current tangent at x; newT is the tangent at u, the candidate next point.
struct TraceState {
  TraceState(const FunctionType &p_function, const JacobianType &p_jacobian, Vector<double> &p_x,
             const TracePathConfig &p_config, const TracePathEventHandlers &p_handlers)
    : function(p_function), jacobian(p_jacobian), config(p_config), handlers(p_handlers), x(p_x),
      start(Clock::now()), h(p_config.firstStep), u(p_x.size()), t(p_x.size()), newT(p_x.size()),
      y(p_x.size() - 1), b(p_x.size(), p_x.size() - 1), work(p_x.size())
  {
  }

  const FunctionType &function;
  const JacobianType &jacobian;
  const TracePathConfig &config;
  const TracePathEventHandlers &handlers;
  Vector<double> &x;

  Clock::time_point start;
  TracePathStats stats;
  int steps{0};

  double h;                   // current stepsize
  double omega{1.0};          // orientation of travel relative to the tangent
  bool newton{false};         // using Newton steplength (for zero-finding)
  double pert{0.0};           // the perturbation currently being applied
  double pert_countdown{0.0}; // how much longer (in arclength) to apply the perturbation

  Vector<double> u, t, newT, y;
  Matrix<double> b;
  GivensQR qr;
  Vector<double> work;
};

void EvaluateFunction(TraceState &s, const Vector<double> &p_point)
{
  const ScopedTimer timer(s.stats.function_seconds);
  s.stats.function_evals++;
  s.function(p_point, s.y);
}

void EvaluateJacobian(TraceState &s, const Vector<double> &p_point)
{
  const ScopedTimer timer(s.stats.jacobian_seconds);
  s.stats.jacobian_evals++;
  s.jacobian(p_point, s.b);
}

void Factorize(TraceState &s)
{
  const ScopedTimer timer(s.stats.factorization_seconds);
  s.stats.factorizations++;
  s.qr.Decompose(s.b);
}

void ComputeTangent(TraceState &s, Vector<double> &p_tangent)
{
  const ScopedTimer timer(s.stats.factorization_seconds);
  s.qr.LastRow(p_tangent);
}

double TakeNewtonStep(TraceState &s)
{
  const ScopedTimer timer(s.stats.newton_seconds);
  double dist;
  NewtonStep(s.qr, s.b, s.u, s.y, s.work, dist);
  return dist;
}

bool ShouldTerminate(TraceState &s)
{
  const ScopedTimer timer(s.stats.terminate_seconds);
  return s.handlers.terminate(s.x);
}

void NotifyCallback(TraceState &s)
{
  const ScopedTimer timer(s.stats.callback_seconds);
  s.handlers.callback(s.x);
}

TracePathResult Finish(TraceState &s, bool p_status, const std::string &p_message)
{
  s.stats.total_seconds = SecondsSince(s.start);
  return {.final_point = s.x,
          .status = p_status,
          .message = p_message,
          .steps = s.steps,
          .stats = s.stats};
}

TracePathResult StepsizeBelowMinimum(TraceState &s)
{
  if (s.newton && std::abs(s.handlers.criterion(s.x, s.t)) < s.config.criterionTol) {
    return Finish(
        s, true, "Path following terminated successfully at point satisfying criterion function.");
  }
  return Finish(s, false, "Stepsize fell below minimum threshold.");
}

// Orient the tangent in the direction of path-following.  Returns an error message if the
// tangent is orthogonal to the tracking direction.
std::optional<std::string> OrientInitialTangent(TraceState &s, size_t p_trackingIndex)
{
  const double component = s.t[p_trackingIndex];
  if (std::abs(component) <= s.config.orientationTol) {
    return "Initial tangent vector is orthogonal to path-following direction.";
  }
  if (component < -s.config.orientationTol) {
    s.omega *= -1.0;
  }
  return std::nullopt;
}

void PredictCandidate(TraceState &s)
{
  for (size_t k = 1; k <= s.x.size(); k++) {
    s.u[k] = s.x[k] + s.h * s.omega * s.t[k];
  }
}

// Perturb the diagonal of the decomposed Jacobian where it is singular or nearly singular
void PerturbNearSingular(TraceState &s)
{
  for (size_t i = 1; i < s.b.NumRows(); i++) {
    if (std::abs(s.b(i, i)) < s.config.singularityTol) {
      s.b(i, i) +=
          (s.b(i, i) < 0) ? -s.config.singularityPerturbation : s.config.singularityPerturbation;
    }
  }
}

// Symmetry breaking: perturb all equations with an alternating sign
void ApplyPerturbation(TraceState &s)
{
  for (size_t i = 1; i <= s.y.size(); i++) {
    s.y[i] += s.pert * (i % 2 == 0 ? 1.0 : -1.0);
  }
}

enum class CorrectorOutcome { Converged, Rejected, IterationsExceeded };

// Newton corrector iterations from the predicted point u.  On exit, p_decel holds the largest
// deceleration factor suggested by the convergence behaviour.
CorrectorOutcome RunCorrector(TraceState &s, double &p_decel)
{
  const auto &cfg = s.config;
  int iter = 1;
  double disto = 0.0;
  while (true) {
    s.stats.corrector_iterations++;
    EvaluateFunction(s, s.u);
    if (s.pert != 0.0) {
      ApplyPerturbation(s);
    }
    const double dist = TakeNewtonStep(s);

    if (dist >= cfg.maxDist) {
      s.stats.rejected_distance++;
      return CorrectorOutcome::Rejected;
    }

    p_decel = std::max(p_decel, std::sqrt(dist / cfg.maxDist) * cfg.maxDecel);
    if (iter >= 2) {
      const double contr = dist / (disto + cfg.correctorTol * cfg.contractionEta);
      if (contr > cfg.maxContraction) {
        s.stats.rejected_contraction++;
        return CorrectorOutcome::Rejected;
      }
      p_decel = std::max(p_decel, std::sqrt(contr / cfg.maxContraction) * cfg.maxDecel);
    }

    if (dist <= cfg.correctorTol) {
      return CorrectorOutcome::Converged;
    }
    disto = dist;
    iter++;
    if (iter > cfg.maxCorrectorIter) {
      return CorrectorOutcome::IterationsExceeded;
    }
  }
}

// The orientation of the curve has changed, indicating a bifurcation.  Switch on the
// perturbation (if not already active) to continue along the branch oriented in the same
// direction as we were originally following.
void HandleBifurcation(TraceState &s, bool p_alreadyRejected)
{
  if (s.pert_countdown == 0.0) {
    s.handlers.onBifurcation(s.x, s.u);
    s.pert = s.config.perturbation;
    s.pert_countdown = std::max(std::abs(10.0 * s.h), s.config.minPerturbationLength);
    s.handlers.onPerturbation(true, s.x);
  }
  if (!p_alreadyRejected) {
    // Count each rejected attempt under one reason only
    s.stats.rejected_orientation++;
  }
}

// Choose the next stepsize after an accepted predictor-corrector step.  p_flip is the
// orientation (+1 or -1) of the new tangent relative to the old.
void AdaptStepsize(TraceState &s, double p_decel, double p_flip)
{
  const auto &criterion = s.handlers.criterion;
  const double decel = std::min(p_decel, s.config.maxDecel);

  // If we are at a bifurcation point, the orientation of the tangent will flip.  This will
  // confuse many criterion functions, especially those which are using derivatives to maximize
  // or minimize an objective.  This ensures the criterion function is called with both the old
  // and new tangent oriented in the same sense.
  if (!s.newton && criterion(s.x, s.t) * criterion(s.u, s.newT * p_flip) < 0.0) {
    s.newton = true;
    s.handlers.criterionBracket(s.x, s.u);
  }

  const double diff = criterion(s.u, s.newT) - criterion(s.x, s.t);
  if (s.newton && std::abs(diff) > s.config.criterionTol) {
    // Newton-type steplength adaptation, secant method
    s.h *= -criterion(s.u, s.newT) / diff;
  }
  else {
    s.h = std::abs(s.h / decel);
  }
}

// While perturbing in the neighborhood of a bifurcation, switch the perturbation off once we
// are likely to be past it.
void UpdatePerturbationCountdown(TraceState &s)
{
  if (s.pert_countdown <= 0.0) {
    return;
  }
  s.pert_countdown -= std::abs(s.h);
  if (s.pert_countdown < 0.0) {
    s.pert = 0.0;
    s.pert_countdown = 0.0;
    s.handlers.onPerturbation(false, s.x);
  }
}

} // end anonymous namespace

// To handle possible (simple) bifurcations in the graph, TracePath detects a
// change in orientation of the curve, and, if one is found, implements a
// perturbation on the first equation.  This perturbation is maintained only
// long enough to traverse past the apparent bifurcation.
// Preliminary experience suggests this works fairly well (when applied to QRE).
// It is possible for the path-following to land sufficiently close to the
// bifurcation point that the tracing gets stuck there as it is not possible
// to find a small enough step size to avoid stepping over the bifurcation
// point.
TracePathResult
TracePath(const std::function<void(const Vector<double> &, Vector<double> &)> &p_function,
          const std::function<void(const Vector<double> &, Matrix<double> &)> &p_jacobian,
          Vector<double> &x, TracePathDirection p_direction, size_t p_trackingIndex,
          const TracePathConfig &p_config, const TracePathEventHandlers &p_handlers)
{
  TraceState s(p_function, p_jacobian, x, p_config, p_handlers);
  s.omega = (p_direction == TracePathDirection::Positive) ? 1.0 : -1.0;

  EvaluateJacobian(s, x);
  Factorize(s);
  ComputeTangent(s, s.t);
  NotifyCallback(s);

  if (p_trackingIndex > x.size() || p_trackingIndex < 1) {
    return Finish(s, false, "Tracking index exceeds dimension of point vector.");
  }

  bool first_step = true;
  while (!ShouldTerminate(s)) {
    p_handlers.cancel.Check();

    if (std::abs(s.h) <= p_config.minStepsize) {
      return StepsizeBelowMinimum(s);
    }

    if (first_step) {
      if (const auto error = OrientInitialTangent(s, p_trackingIndex)) {
        return Finish(s, false, *error);
      }
      first_step = false;
    }

    s.stats.predictor_attempts++;
    PredictCandidate(s);
    double decel = 1.0 / p_config.maxDecel;
    EvaluateJacobian(s, s.u);
    Factorize(s);
    PerturbNearSingular(s);

    const auto outcome = RunCorrector(s, decel);
    if (outcome == CorrectorOutcome::IterationsExceeded) {
      return Finish(s, false, "Maximum iterations exceeded.");
    }
    bool accept = (outcome == CorrectorOutcome::Converged);

    ComputeTangent(s, s.newT);
    const double flip = (s.t * s.newT < 0.0) ? -1.0 : 1.0;
    if (flip < 0.0) {
      HandleBifurcation(s, !accept);
      accept = false;
    }

    if (!accept) {
      s.h /= p_config.maxDecel; // predictor-corrector step not accepted; reduce stepsize and retry
      if (std::abs(s.h) <= p_config.minStepsize) {
        return StepsizeBelowMinimum(s);
      }
      continue;
    }

    AdaptStepsize(s, decel, flip);

    x = s.u;
    s.t = s.newT;
    NotifyCallback(s);
    s.steps++;
    s.stats.accepted_steps++;
    UpdatePerturbationCountdown(s);
  }
  return Finish(s, true, "Path tracing terminated successfully.");
}

TracePathResult
PolishPoint(const std::function<void(const Vector<double> &, Vector<double> &)> &p_function,
            const std::function<void(const Vector<double> &, Matrix<double> &)> &p_jacobian,
            Vector<double> &x, double fixed_value, size_t fixed_index,
            TerminationFunctionType p_terminate, int max_iter,
            const CallbackFunctionType &p_callback)
{
  x[fixed_index] = fixed_value;

  const size_t N = x.size() - 1;
  Vector<double> y(N);               // Equations results
  Matrix<double> jac_full(N + 1, N); // Full Jacobian matrix (N+1 unknowns, N equations)
  Matrix<double> jac_square(N, N);   // Jacobian matrix with fixed_index row removed
  GivensQR qr;                       // QR decomposition of jac_square
  Vector<double> work(N);            // Scratch for the Newton step
  Vector<double> x_reduced(N);       // Reduced x vector with fixed_index removed

  const auto start = Clock::now();
  TracePathStats stats;
  int steps = 0;
  double dist = 0.0;

  const auto finish = [&](bool p_status, const std::string &p_message) -> TracePathResult {
    stats.total_seconds = SecondsSince(start);
    return {.final_point = x,
            .status = p_status,
            .message = p_message,
            .steps = steps,
            .stats = stats};
  };
  const auto shouldTerminate = [&]() -> bool {
    const ScopedTimer timer(stats.terminate_seconds);
    return p_terminate(x);
  };

  while (!shouldTerminate()) {
    if (steps >= max_iter) {
      return finish(false, "Polishing exceeded maximum iterations.");
    }

    stats.corrector_iterations++;
    {
      const ScopedTimer timer(stats.function_seconds);
      stats.function_evals++;
      p_function(x, y);
    }
    {
      const ScopedTimer timer(stats.jacobian_seconds);
      stats.jacobian_evals++;
      p_jacobian(x, jac_full);
    }

    size_t row_index = 1;
    for (size_t i = 1; i <= N + 1; ++i) { // Newton step expects the transposed Jacobian
      if (i != fixed_index) {
        for (size_t j = 1; j <= N; ++j) {
          jac_square(row_index, j) = jac_full(i, j);
        }
        row_index++;
      }
    }

    // Reduced x vector removing fixed_index
    size_t temp_idx = 1;
    for (size_t i = 1; i <= N + 1; ++i) {
      if (i != fixed_index) {
        x_reduced[temp_idx++] = x[i];
      }
    }

    {
      const ScopedTimer timer(stats.factorization_seconds);
      stats.factorizations++;
      qr.Decompose(jac_square);
    }

    // Solve jac_square * x_reduced = -y
    {
      const ScopedTimer timer(stats.newton_seconds);
      NewtonStep(qr, jac_square, x_reduced, y, work, dist);
    }

    // Update x, keeping fixed_index constant
    temp_idx = 1;
    for (size_t i = 1; i <= N + 1; ++i) {
      if (i != fixed_index) {
        x[i] = x_reduced[temp_idx++];
      }
    }

    steps++;

    if (p_callback) {
      const ScopedTimer timer(stats.callback_seconds);
      p_callback(x);
    }
  }

  // The loop only exits here once p_terminate(x) holds for the actual, current x;
  // there is nothing further to validate against a separate tolerance.
  return finish(true, "Polishing terminated successfully.");
}

} // end namespace Gambit
