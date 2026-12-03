//
// This file is part of Gambit
// Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
//
// FILE: src/gui/efgdisplay.cc
// Implementation of window class to display extensive form tree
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

#include <algorithm> // for std::min
#include <cmath>
#include <cstdlib>
#include <utility>

#include <wx/wxprec.h>
#ifndef WX_PRECOMP
#include <wx/wx.h>
#endif // WX_PRECOMP

#include "games.h"

#include "efgdisplay.h"
#include "menuconst.h"

namespace Gambit::GUI {

//----------------------------------------------------------------------
//                      EfgDisplay: Member functions
//----------------------------------------------------------------------

BEGIN_EVENT_TABLE(EfgDisplay, wxScrolledWindow)
EVT_MOTION(EfgDisplay::OnMouseMotion)
EVT_LEAVE_WINDOW(EfgDisplay::OnLeaveWindow)
EVT_LEFT_DOWN(EfgDisplay::OnLeftClick)
EVT_LEFT_UP(EfgDisplay::OnLeftUp)
EVT_MOUSE_CAPTURE_LOST(EfgDisplay::OnCaptureLost)
EVT_LEFT_DCLICK(EfgDisplay::OnLeftDoubleClick)
EVT_MAGNIFY(EfgDisplay::OnMagnify)
EVT_MOUSEWHEEL(EfgDisplay::OnMouseWheel)
EVT_RIGHT_DOWN(EfgDisplay::OnRightClick)
EVT_SIZE(EfgDisplay::OnSize)
EVT_MENU_RANGE(GBT_MENU_EDIT_NEW_MOVE_BASE, GBT_MENU_EDIT_NEW_MOVE_BASE + gbtPlayerMenuCount - 1,
               EfgDisplay::OnNewMoveMenu)
EVT_MENU_RANGE(GBT_MENU_EDIT_REASSIGN_PLAYER_BASE,
               GBT_MENU_EDIT_REASSIGN_PLAYER_BASE + gbtPlayerMenuCount - 1,
               EfgDisplay::OnReassignPlayerMenu)
EVT_MENU(GBT_MENU_EDIT_DELETE_TREE, EfgDisplay::OnEditDeleteTree)
EVT_MENU(GBT_MENU_EDIT_DELETE_PARENT, EfgDisplay::OnEditDeleteParent)
EVT_MENU(GBT_MENU_EDIT_REMOVE_OUTCOME, EfgDisplay::OnEditRemoveOutcome)
EVT_MENU(GBT_MENU_EDIT_REFINE_INFOSETS, EfgDisplay::OnEditRefineInfosets)
EVT_MENU(GBT_MENU_EDIT_NODE, EfgDisplay::OnEditNode)
EVT_MENU(GBT_MENU_EDIT_MOVE, EfgDisplay::OnEditMove)
EVT_MENU(GBT_MENU_EDIT_OUTCOME, EfgDisplay::OnEditOutcome)
EVT_MENU(GBT_MENU_EDIT_PAYOFF, EfgDisplay::OnEditPayoff)
END_EVENT_TABLE()

//----------------------------------------------------------------------
//                EfgDisplay: Constructor and destructor
//----------------------------------------------------------------------

EfgDisplay::EfgDisplay(wxWindow *p_parent, const std::shared_ptr<GameDocument> &p_doc)
  : wxScrolledWindow(p_parent), GameView(p_doc), m_layout(p_doc)
{
  wxWindow::SetBackgroundColour(wxColour(250, 250, 250));

  InitDropTarget();
  InitPopups();

  m_hoverTimer.SetOwner(this);
  Bind(wxEVT_TIMER, &EfgDisplay::OnHoverTimer, this);
  MakeMenus();
  OnUpdate();
}

//---------------------------------------------------------------------
//                  EfgDisplay: Event-hook members
//---------------------------------------------------------------------

void EfgDisplay::OnSize(wxSizeEvent &p_event)
{
  if (m_pendingInitialZoom) {
    const wxSize size = p_event.GetSize();
    if (size.GetWidth() > 50 && size.GetHeight() > 50) {
      FitZoom();
      m_pendingInitialZoom = false;
      FocusNode(m_doc->GetGame()->GetRoot(), 0.18, 0.5);
    }
  }

  p_event.Skip();
}

namespace {
// Outside macOS, wx has no closed hand and this is the pointing hand.
constexpr wxStockCursor c_panningCursor = wxCURSOR_CLOSED_HAND;
} // namespace

void EfgDisplay::OnLeftClick(wxMouseEvent &p_event)
{
  SetFocus();

  m_pressHit = HitAt(p_event.GetPosition());
  m_pressPoint = p_event.GetPosition();
  if (m_pressHit) {
    return;
  }
  DismissNodeInfo();
  ClearHover();
  m_panning = true;
  m_panStartPointer = p_event.GetPosition();
  m_panStartView = GetViewPixel();
  SetCursor(wxCursor(c_panningCursor));
  CaptureMouse();
}

void EfgDisplay::OnLeftUp(wxMouseEvent &p_event)
{
  if (m_panning) {
    EndPan();
    return;
  }
  const HitResult press = std::exchange(m_pressHit, {});
  if (press && HitAt(p_event.GetPosition()) == press) {
    OnSingleClick(press);
  }
}

void EfgDisplay::OnSingleClick(const HitResult &p_hit)
{
  using enum HitRegion;
  switch (p_hit.region) {
  case Outcome:
  case Payoff:
    DismissNodeInfo();
    BeginEditOutcome(p_hit.node, p_hit.player ? p_hit.player->GetNumber() : 0);
    break;
  case AppendPlayer:
    DismissNodeInfo();
    ClearHover();
    BeginAppendMove(p_hit.node, p_hit.player);
    break;
  case BranchAbove:
  case BranchBelow:
    if (IsActionLabel(p_hit, m_doc->GetStyle())) {
      DismissNodeInfo();
      ClearHover();
      EditMoveAt(p_hit.node->GetParent(), p_hit.node->GetPriorAction());
    }
    break;
  case Node:
  case None:
    break;
  }
}

bool EfgDisplay::IsPastDragThreshold(const wxPoint &p_point) const
{
  const int dx = std::max(wxSystemSettings::GetMetric(wxSYS_DRAG_X, this), 1);
  const int dy = std::max(wxSystemSettings::GetMetric(wxSYS_DRAG_Y, this), 1);
  return std::abs(p_point.x - m_pressPoint.x) >= dx || std::abs(p_point.y - m_pressPoint.y) >= dy;
}

HitResult EfgDisplay::HitAt(const wxPoint &p_clientPoint) const
{
  int x, y;
  CalcUnscrolledPosition(p_clientPoint.x, p_clientPoint.y, &x, &y);
  x = DeviceToLayout(x);
  y = DeviceToLayout(y);
  if (const GameNode node = AppendPreviewNode()) {
    for (const auto &[player, rect] : AppendDots(node)) {
      if (rect.Contains(x, y)) {
        return {.region = HitRegion::AppendPlayer, .node = node, .player = player};
      }
    }
  }
  return m_layout.HitTest(x, y);
}

GameNode EfgDisplay::AppendPreviewNode() const
{
  using enum HitRegion;
  if ((m_hover.region == Node || m_hover.region == AppendPlayer) && m_hover.node->IsTerminal() &&
      !m_draggedNode && !m_draggedOutcomeNode) {
    return m_hover.node;
  }
  return nullptr;
}

namespace {
// The player dots: a column centred on the node, a little right of its token. Each dot's hit area
// is a full pitch tall and reaches back to the token's own hit area, so there are no gaps for the
// hover to fall through.
constexpr int c_dotPitch = 12;
constexpr int c_dotDiameter = 10;
constexpr int c_dotGap = 8;
// The ghost branches: from the token's right edge to this far right, and up and down.
constexpr int c_ghostLength = 45;
constexpr int c_ghostSpread = 28;
} // namespace

std::vector<std::pair<GamePlayer, wxRect>> EfgDisplay::AppendDots(const GameNode &p_node) const
{
  const wxRect &token = m_layout.GetNodeEntry(p_node)->GetTokenExtent();
  const auto players = m_doc->GetGame()->GetPlayersWithChance();
  const int count = static_cast<int>(m_doc->GetGame()->NumPlayers()) + 1; // with chance
  const int left = token.GetRight() + 4;
  const int width = token.GetRight() + c_dotGap + c_dotPitch - left;
  int top = token.GetTop() + token.GetHeight() / 2 - count * c_dotPitch / 2;

  std::vector<std::pair<GamePlayer, wxRect>> dots;
  for (const auto &player : players) {
    dots.emplace_back(player, wxRect(left, top, width, c_dotPitch));
    top += c_dotPitch;
  }
  return dots;
}

void EfgDisplay::DrawAppendPreview(wxDC &p_dc) const
{
  const GameNode node = AppendPreviewNode();
  if (!node) {
    return;
  }
  const wxRect &token = m_layout.GetNodeEntry(node)->GetTokenExtent();
  const wxPoint fork(token.GetRight(), token.GetTop() + token.GetHeight() / 2);
  const wxColour ghost(150, 150, 150);
  p_dc.SetPen(wxPen(ghost, 2, wxPENSTYLE_DOT));
  p_dc.SetBrush(*wxWHITE_BRUSH);
  for (const int direction : {-1, 1}) {
    const wxPoint end(fork.x + c_ghostLength, fork.y + direction * c_ghostSpread);
    p_dc.DrawLine(fork, end);
  }
  p_dc.SetPen(wxPen(ghost, 1, wxPENSTYLE_SOLID));
  for (const int direction : {-1, 1}) {
    p_dc.DrawCircle(fork.x + c_ghostLength + 3, fork.y + direction * c_ghostSpread, 4);
  }

  for (const auto &[player, rect] : AppendDots(node)) {
    const bool hovered = (m_hover.region == HitRegion::AppendPlayer && m_hover.player == player);
    const wxPoint centre(rect.GetRight() + 1 - c_dotPitch / 2,
                         rect.GetTop() + rect.GetHeight() / 2);
    p_dc.SetPen(wxPen(hovered ? wxColour(60, 60, 60) : *wxWHITE, 1, wxPENSTYLE_SOLID));
    p_dc.SetBrush(wxBrush(m_doc->GetPlayerColor(player)));
    p_dc.DrawCircle(centre, (hovered ? c_dotDiameter + 2 : c_dotDiameter) / 2);
  }
}

void EfgDisplay::OnCaptureLost(wxMouseCaptureLostEvent &) { EndPan(); }

void EfgDisplay::EndPan()
{
  if (!m_panning) {
    return;
  }
  m_panning = false;
  if (HasCapture()) {
    ReleaseMouse();
  }
  SetCursor(wxNullCursor);
}

void EfgDisplay::OnMagnify(wxMouseEvent &p_event)
{
  if (const double factor = 1.0 + static_cast<double>(p_event.GetMagnification()); factor > 0.0) {
    ZoomByFactor(factor, p_event.GetPosition());
  }
}

void EfgDisplay::OnMouseWheel(wxMouseEvent &p_event)
{
  if (!p_event.ControlDown() || p_event.GetWheelAxis() != wxMOUSE_WHEEL_VERTICAL ||
      p_event.GetWheelDelta() == 0) {
    p_event.Skip();
    return;
  }
  constexpr double c_zoomPerNotch = 1.1;
  const double notches = static_cast<double>(p_event.GetWheelRotation()) /
                         static_cast<double>(p_event.GetWheelDelta());
  ZoomByFactor(std::pow(c_zoomPerNotch, notches), p_event.GetPosition());
}

//---------------------------------------------------------------------
//           EfgDisplay: Implementing GameView members
//---------------------------------------------------------------------

void EfgDisplay::OnUpdate()
{
  // The popup may be showing stale data (or a node that no longer exists) after
  // whatever changed; the next hover will bring it back.
  DismissNodeInfo();
  ClearHover();

  // Force a rebuild on every change for now.
  RefreshTree();
}

//---------------------------------------------------------------------
//                   EfgDisplay: Drawing functions
//---------------------------------------------------------------------

void EfgDisplay::RefreshTree()
{
  m_layout.Layout(m_doc->GetGame());
  AdjustScrollbarSteps();
  Refresh();
}

constexpr int kScrollPixelsPerUnit = 1;

void EfgDisplay::AdjustScrollbarSteps()
{
  int oldPixelsPerUnitX, oldPixelsPerUnitY;
  GetScrollPixelsPerUnit(&oldPixelsPerUnitX, &oldPixelsPerUnitY);

  int scrollX, scrollY;
  GetViewStart(&scrollX, &scrollY);

  const int currentPixelX = scrollX * oldPixelsPerUnitX;
  const int currentPixelY = scrollY * oldPixelsPerUnitY;

  int clientWidth, clientHeight;
  GetClientSize(&clientWidth, &clientHeight);

  const int virtualWidth = LayoutToDevice(m_layout.MaxX());
  const int virtualHeight = LayoutToDevice(m_layout.MaxY());

  const int maxPixelX = std::max(0, virtualWidth - clientWidth);
  const int maxPixelY = std::max(0, virtualHeight - clientHeight);

  const int clampedPixelX = std::clamp(currentPixelX, 0, maxPixelX);
  const int clampedPixelY = std::clamp(currentPixelY, 0, maxPixelY);

  SetScrollbars(kScrollPixelsPerUnit, kScrollPixelsPerUnit,
                virtualWidth / kScrollPixelsPerUnit + 1, virtualHeight / kScrollPixelsPerUnit + 1,
                clampedPixelX / kScrollPixelsPerUnit, clampedPixelY / kScrollPixelsPerUnit);
}

void EfgDisplay::FitZoom()
{
  int width, height;
  GetClientSize(&width, &height);

  double zoomx = static_cast<double>(width) / static_cast<double>(m_layout.MaxX());
  double zoomy = static_cast<double>(height) / static_cast<double>(m_layout.MaxY());

  zoomx = std::min(zoomx, 1.0);
  zoomy = std::min(zoomy, 1.0); // never zoom in (only out)
  const int fittedZoom = static_cast<int>(100.0 * (std::min(zoomx, zoomy) * .9));
  m_zoom = std::max(50, fittedZoom);
  AdjustScrollbarSteps();
  Refresh();
}

namespace {

constexpr int kMinZoom = 10;
constexpr int kMaxZoom = 150;

int ClampZoom(int p_zoom) { return std::clamp(p_zoom, kMinZoom, kMaxZoom); }

} // namespace

void EfgDisplay::SetZoom(int p_zoom)
{
  const int zoom = ClampZoom(p_zoom);
  if (zoom == m_zoom) {
    return;
  }

  m_zoom = zoom;
  AdjustScrollbarSteps();
  Refresh();
}

void EfgDisplay::ZoomByFactor(double p_factor, const wxPoint &p_clientPoint)
{
  if (p_factor <= 0.0) {
    return;
  }

  const int oldZoom = GetZoom();
  const int newZoom = ClampZoom(static_cast<int>(std::lround(oldZoom * p_factor)));

  if (newZoom == oldZoom) {
    return;
  }

  int unscrolledX, unscrolledY;
  CalcUnscrolledPosition(p_clientPoint.x, p_clientPoint.y, &unscrolledX, &unscrolledY);

  const double oldScale = GetZoom() / 100.0;
  const double layoutX = unscrolledX / oldScale;
  const double layoutY = unscrolledY / oldScale;

  SetZoom(newZoom);

  const double newScale = GetZoom() / 100.0;
  const int targetUnscrolledX = static_cast<int>(std::lround(layoutX * newScale));
  const int targetUnscrolledY = static_cast<int>(std::lround(layoutY * newScale));

  ScrollToPixel({targetUnscrolledX - p_clientPoint.x, targetUnscrolledY - p_clientPoint.y});
}

void EfgDisplay::ScrollToPixel(const wxPoint &p_pixel)
{
  int pixelsPerUnitX, pixelsPerUnitY;
  GetScrollPixelsPerUnit(&pixelsPerUnitX, &pixelsPerUnitY);
  if (pixelsPerUnitX <= 0 || pixelsPerUnitY <= 0) {
    return;
  }

  int clientWidth, clientHeight;
  GetClientSize(&clientWidth, &clientHeight);
  int virtualWidth, virtualHeight;
  GetVirtualSize(&virtualWidth, &virtualHeight);

  const int clampedX = std::clamp(p_pixel.x, 0, std::max(0, virtualWidth - clientWidth));
  const int clampedY = std::clamp(p_pixel.y, 0, std::max(0, virtualHeight - clientHeight));
  Scroll(clampedX / pixelsPerUnitX, clampedY / pixelsPerUnitY);
}

wxPoint EfgDisplay::GetViewPixel() const
{
  int scrollX, scrollY;
  GetViewStart(&scrollX, &scrollY);
  int pixelsPerUnitX, pixelsPerUnitY;
  GetScrollPixelsPerUnit(&pixelsPerUnitX, &pixelsPerUnitY);
  return {scrollX * pixelsPerUnitX, scrollY * pixelsPerUnitY};
}

void EfgDisplay::OnDraw(wxDC &p_dc)
{
  p_dc.SetUserScale(GetScale(), GetScale());
  p_dc.Clear();
  DrawHoverHighlight(p_dc);
  m_layout.Render(p_dc, false);
  DrawAppendPreview(p_dc);
  // A decision node's missing outcome is shown only while hovered; a terminal node's always is.
  if ((m_hover.region == HitRegion::Outcome || m_hover.region == HitRegion::Payoff) &&
      !m_hover.node->IsTerminal() && m_hover.node->GetOutcome()->IsNull() && !m_draggedNode &&
      !m_draggedOutcomeNode) {
    m_layout.DrawOutcomePlaceholder(p_dc, m_hover.node);
  }
  DrawDragOverHighlight(p_dc);
}

void EfgDisplay::OnDraw(wxDC &p_dc, double p_zoom)
{
  // A bit of a hack: this allows us to set zoom separately in printout code
  const int saveZoom = m_zoom;
  m_zoom = static_cast<int>(100.0 * p_zoom);

  p_dc.SetUserScale(GetScale(), GetScale());
  p_dc.Clear();
  // This is usually only called by functions for hardcopy output (printouts
  // or graphics images).  We want to suppress the use of the "hints" for these.
  m_layout.Render(p_dc, true);

  m_zoom = saveZoom;
}

void EfgDisplay::FocusNode(const GameNode &p_node, double p_xFrac, double p_yFrac)
{
  if (!p_node) {
    return;
  }

  const auto entry = m_layout.GetNodeEntry(p_node);
  if (!entry) {
    return;
  }

  int clientWidth, clientHeight;
  GetClientSize(&clientWidth, &clientHeight);

  const int targetX = LayoutToDevice(entry->GetX()) - clientWidth * p_xFrac;
  const int targetY = LayoutToDevice(entry->GetY()) - clientHeight * p_yFrac;
  ScrollToPixel({targetX, targetY});
}
} // namespace Gambit::GUI
