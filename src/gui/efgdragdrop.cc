//
// This file is part of Gambit
// Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
//
// FILE: src/gui/efgdragdrop.cc
// Drag-and-drop of nodes and outcomes within the tree display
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

#include <utility>

#include <wx/wxprec.h>
#ifndef WX_PRECOMP
#include <wx/wx.h>
#endif // WX_PRECOMP
#include <wx/dnd.h>

#include "games.h"
#include "games/gametree.h"

#include "efgdisplay.h"
#include "dialogstyle.h"

namespace Gambit::GUI {

#include "bitmaps/move.xpm"

//--------------------------------------------------------------------------
//                      class TreeDropTarget
//--------------------------------------------------------------------------

class TreeDropTarget : public wxTextDropTarget {
  EfgDisplay *m_owner;
  std::shared_ptr<GameDocument> m_model;

  bool OnDropOutcome(const GameNode &p_node, const wxString &p_text, const wxPoint &p_pos);
  bool OnDropTreeNode(const GameNode &p_node, const wxString &p_text, const wxPoint &p_pos);

public:
  explicit TreeDropTarget(EfgDisplay *p_owner) : m_owner(p_owner), m_model(p_owner->GetDocument())
  {
  }

  bool OnDropText(wxCoord x, wxCoord y, const wxString &p_text) override;
  // Live feedback while dragging: highlights the node under the cursor as a valid or
  // invalid drop target. Only does this for node (tree) drags for now -- outcome drags
  // fall through to the default behavior unchanged.
  wxDragResult OnDragOver(wxCoord x, wxCoord y, wxDragResult def) override;
  void OnLeave() override;
};

//
// This recurses the subtree starting at 'p_node' looking for a node
// with the ID 'p_id'.
//
static GameNode GetNode(const GameNode &p_node, int p_id)
{
  if (p_node->GetNumber() == p_id) {
    return p_node;
  }
  if (p_node->IsTerminal()) {
    return nullptr;
  }
  for (const auto &child : p_node->GetChildren()) {
    if (const auto node = GetNode(child, p_id)) {
      return node;
    }
  }
  return nullptr;
}

bool TreeDropTarget::OnDropOutcome(const GameNode &p_node, const wxString &p_text,
                                   const wxPoint &p_pos)
{
  long n;
  p_text.Right(p_text.Length() - 1).ToLong(&n);

  const GameNode srcNode = GetNode(m_model->GetGame()->GetRoot(), n);
  if (!srcNode || srcNode == p_node || srcNode->GetOutcome()->IsNull()) {
    return false;
  }

  return m_owner->ShowOutcomeDropMenu(p_node, srcNode, p_pos);
}

bool TreeDropTarget::OnDropTreeNode(const GameNode &p_node, const wxString &p_text,
                                    const wxPoint &p_pos)
{
  long n;
  p_text.Right(p_text.Length() - 1).ToLong(&n);

  const GameNode srcNode = GetNode(m_model->GetGame()->GetRoot(), n);
  if (!srcNode || srcNode == p_node || srcNode->IsTerminal()) {
    return false;
  }

  return m_owner->ShowTreeDropMenu(p_node, srcNode, p_pos);
}

bool TreeDropTarget::OnDropText(wxCoord p_x, wxCoord p_y, const wxString &p_text)
{
  const Game efg = m_owner->GetDocument()->GetGame();

  int x, y;
  m_owner->CalcUnscrolledPosition(p_x, p_y, &x, &y);

  x = m_owner->DeviceToLayout(x);
  y = m_owner->DeviceToLayout(y);

  const GameNode node = m_owner->GetLayout().NodeHitTest(x, y);
  if (!node) {
    return false;
  }

  try {
    switch (static_cast<char>(p_text[0])) {
    case 'N':
      return OnDropTreeNode(node, p_text, wxPoint(p_x, p_y));
    case 'O':
      return OnDropOutcome(node, p_text, wxPoint(p_x, p_y));
    default:
      return false;
    }
  }
  catch (std::exception &ex) {
    ShowInternalError(m_owner, ex.what());
    return false;
  }
}

wxDragResult TreeDropTarget::OnDragOver(wxCoord p_x, wxCoord p_y, wxDragResult p_def)
{
  const GameNode treeSource = m_owner->GetDraggedNode();
  const GameNode outcomeSource = m_owner->GetDraggedOutcomeNode();
  if (!treeSource && !outcomeSource) {
    // Neither drag is in progress -- shouldn't normally happen, since dragging is the only
    // way to get here, but fall back to the default behavior just in case.
    return p_def;
  }

  int x, y;
  m_owner->CalcUnscrolledPosition(p_x, p_y, &x, &y);
  x = m_owner->DeviceToLayout(x);
  y = m_owner->DeviceToLayout(y);

  const GameNode node = m_owner->GetLayout().NodeHitTest(x, y);
  const bool valid = treeSource ? m_owner->CanDropTreeOn(node, treeSource)
                                : m_owner->CanDropOutcomeOn(node, outcomeSource);
  m_owner->SetDragOverNode(node, valid);
  return valid ? wxDragMove : wxDragNone;
}

void TreeDropTarget::OnLeave() { m_owner->SetDragOverNode(nullptr, false); }

//----------------------------------------------------------------------
//              EfgDisplay: drag-and-drop members
//----------------------------------------------------------------------

void EfgDisplay::InitDropTarget() { wxWindow::SetDropTarget(new TreeDropTarget(this)); }

// True if p_node is p_ancestor itself or lies anywhere below it in the tree.
static bool IsDescendantOf(const GameNode &p_node, const GameNode &p_ancestor)
{
  for (GameNode node = p_node; node; node = node->GetParent()) {
    if (node == p_ancestor) {
      return true;
    }
  }
  return false;
}

static wxString TreeDropRefusal(const GameNode &p_target, const GameNode &p_source)
{
  if (p_target == p_source) {
    return _("Cannot drop a subtree onto itself");
  }
  if (!p_target->IsTerminal() &&
      p_target->GetChildren().size() != p_source->GetChildren().size()) {
    return wxString::Format(_("Can only join a node with the same number of actions (%d)"),
                            static_cast<int>(p_source->GetChildren().size()));
  }
  return {};
}

static wxString OutcomeDropRefusal(const GameNode &p_target, const GameNode &p_source)
{
  if (p_target == p_source) {
    return _("Cannot drop an outcome onto its own node");
  }
  return {};
}

bool EfgDisplay::CanDropTreeOn(const GameNode &p_target, const GameNode &p_source) const
{
  return p_target && p_source && !p_source->IsTerminal() &&
         TreeDropRefusal(p_target, p_source).empty();
}

void EfgDisplay::SetDragOverNode(const GameNode &p_node, bool p_valid)
{
  if (p_node == m_dragOverNode && p_valid == m_dragOverValid) {
    return;
  }
  m_dragOverNode = p_node;
  m_dragOverValid = p_valid;

  wxString refusal;
  if (p_node && !p_valid) {
    if (m_draggedNode) {
      refusal = TreeDropRefusal(p_node, m_draggedNode);
    }
    else if (m_draggedOutcomeNode) {
      refusal = OutcomeDropRefusal(p_node, m_draggedOutcomeNode);
    }
  }
  ShowStatusHint(refusal);
  Refresh();
}

void EfgDisplay::DrawDragOverHighlight(wxDC &p_dc)
{
  if (!m_dragOverNode) {
    return;
  }
  const auto entry = m_layout.GetNodeEntry(m_dragOverNode);
  if (!entry) {
    return;
  }

  constexpr int padding = 10;
  const wxColour color = m_dragOverValid ? wxColour(0, 170, 0) : wxColour(210, 0, 0);
  p_dc.SetPen(wxPen(color, 3, wxPENSTYLE_SOLID));
  p_dc.SetBrush(*wxTRANSPARENT_BRUSH);
  p_dc.DrawEllipse(entry->GetTokenExtent().Inflate(padding, padding));
}

bool EfgDisplay::ShowTreeDropMenu(const GameNode &p_targetNode, const GameNode &p_sourceNode,
                                  const wxPoint &p_pos)
{
  if (!CanDropTreeOn(p_targetNode, p_sourceNode)) {
    return false;
  }

  const bool canCopyTree = p_targetNode->IsTerminal();
  // Moving, unlike copying, is only well-defined when the target isn't part of the
  // source's own subtree: CopyTree acts on a snapshot of the tree as it stood at the
  // start of the operation, so copying onto a descendant doesn't recurse, but moving
  // the subtree there would be asking to attach it to a node that only continues to
  // exist as part of the very subtree being relocated.
  const bool canMoveTree = canCopyTree && !IsDescendantOf(p_targetNode, p_sourceNode);
  const bool canUseSameInfoset =
      (!p_targetNode->IsTerminal() &&
       p_targetNode->GetChildren().size() == p_sourceNode->GetChildren().size()) ||
      p_targetNode->IsTerminal();

  const int copyTreeId = wxWindow::NewControlId();
  const int moveTreeId = wxWindow::NewControlId();
  const int infosetId = wxWindow::NewControlId();

  wxMenu menu;

  if (canCopyTree) {
    menu.Append(copyTreeId, _("Copy subtree here"));
    menu.Append(moveTreeId, _("Move subtree here"));
    menu.Enable(moveTreeId, canMoveTree);
  }

  if (canUseSameInfoset) {
    if (!menu.GetMenuItems().empty()) {
      menu.AppendSeparator();
    }

    const bool isChance = p_sourceNode->GetPlayer()->IsChance();
    if (p_targetNode->IsTerminal()) {
      menu.Append(infosetId, isChance ? _("Insert move using same event")
                                      : _("Insert move using same information set"));
    }
    else {
      menu.Append(infosetId,
                  isChance ? _("Put node in same event") : _("Put node in same information set"));
    }
  }

  const int selection = GetPopupMenuSelectionFromUser(menu, p_pos);

  try {
    if (selection == copyTreeId) {
      m_doc->Apply(CopyTree{.target = p_targetNode, .source = p_sourceNode});
      return true;
    }
    if (selection == moveTreeId) {
      m_doc->Apply(MoveTree{.target = p_targetNode, .source = p_sourceNode});
      return true;
    }
    if (selection == infosetId) {
      if (!p_targetNode->IsTerminal()) {
        m_doc->Apply(JoinInfoset{.node = p_targetNode, .infoset = p_sourceNode->GetInfoset()});
      }
      else {
        m_doc->Apply(
            AppendMoveInInfoset{.node = p_targetNode, .infoset = p_sourceNode->GetInfoset()});
      }
      return true;
    }
  }
  catch (std::exception &ex) {
    ShowInternalError(this, ex.what());
  }

  return false;
}

bool EfgDisplay::CanDropOutcomeOn(const GameNode &p_target, const GameNode &p_source) const
{
  return p_target && p_source && !p_source->GetOutcome()->IsNull() &&
         OutcomeDropRefusal(p_target, p_source).empty();
}

bool EfgDisplay::ShowOutcomeDropMenu(const GameNode &p_targetNode, const GameNode &p_sourceNode,
                                     const wxPoint &p_pos)
{
  if (!CanDropOutcomeOn(p_targetNode, p_sourceNode)) {
    return false;
  }

  const int useSameOutcomeId = wxWindow::NewControlId();
  const int moveOutcomeId = wxWindow::NewControlId();

  wxMenu menu;
  menu.Append(useSameOutcomeId, _("Use same outcome here"));
  menu.Append(moveOutcomeId, _("Move outcome here"));

  const int selection = GetPopupMenuSelectionFromUser(menu, p_pos);

  try {
    if (selection == useSameOutcomeId) {
      m_doc->Apply(SetNodeOutcome{.node = p_targetNode, .outcome = p_sourceNode->GetOutcome()});
      return true;
    }
    if (selection == moveOutcomeId) {
      m_doc->Apply(MoveOutcome{.target = p_targetNode, .source = p_sourceNode});
      return true;
    }
  }
  catch (std::exception &ex) {
    ShowInternalError(this, ex.what());
  }

  return false;
}

namespace {

// Outside macOS, wx has no open hand and this is the pointing hand.
constexpr wxStockCursor c_draggableCursor = wxCURSOR_OPEN_HAND;

// An open hand over what can be dragged; a pointing hand over what a double-click edits but
// cannot be dragged; the default cursor elsewhere.
wxCursor HoverCursor(const HitResult &p_hit, const TreeStyle &p_style)
{
  using enum HitRegion;
  switch (p_hit.region) {
  case Node:
    return {p_hit.node->IsTerminal() ? wxCURSOR_HAND : c_draggableCursor};
  case Outcome:
  case Payoff:
    return {p_hit.node->GetOutcome()->IsNull() ? wxCURSOR_HAND : c_draggableCursor};
  case BranchAbove:
  case BranchBelow:
    return IsActionLabel(p_hit, p_style) ? wxCursor(wxCURSOR_HAND) : wxNullCursor;
  case AppendPlayer:
    return {wxCURSOR_HAND};
  case None:
    break;
  }
  return wxNullCursor;
}

// The interactions open to the hovered element, as one line for the status bar.
wxString HoverHint(const HitResult &p_hit, const TreeStyle &p_style)
{
  using enum HitRegion;
  std::vector<wxString> parts;
  switch (p_hit.region) {
  case Node:
    parts.push_back(p_hit.node->IsTerminal() ? _("Click a player's dot to append a move")
                                             : _("Drag to move or copy the subtree"));
    parts.push_back(_("Double-click for node properties"));
    break;
  case Outcome:
  case Payoff:
    if (p_hit.node->GetOutcome()->IsNull()) {
      parts.push_back(_("Click to add payoffs"));
      break;
    }
    parts.push_back((p_hit.region == Payoff) ? _("Click to edit this payoff")
                                             : _("Click to edit the outcome"));
    parts.push_back(_("Drag to move or copy the outcome"));
    break;
  case BranchAbove:
  case BranchBelow:
    if (IsActionLabel(p_hit, p_style)) {
      parts.push_back(_("Click to edit this action's label"));
    }
    break;
  case AppendPlayer:
    parts.push_back(
        wxString::Format(_("Click to append a move for %s"), PlayerLabel(p_hit.player)));
    break;
  case None:
    return {};
  }
  parts.push_back(_("Right-click for more"));

  const wxString separator = wxString(" ") + wxUniChar(0x00B7) + " ";
  wxString hint;
  for (const auto &part : parts) {
    hint += hint.empty() ? part : separator + part;
  }
  return hint;
}

} // namespace

void EfgDisplay::OnMouseMotion(wxMouseEvent &p_event)
{
  using enum HitRegion;
  if (m_panning) {
    ScrollToPixel(m_panStartView - (p_event.GetPosition() - m_panStartPointer));
    return;
  }
  if (p_event.LeftIsDown() && p_event.Dragging()) {
    // A drag begins once the pointer leaves the press's threshold, from the element pressed;
    // until then the press may still be a click.
    if (!m_pressHit || !IsPastDragThreshold(p_event.GetPosition())) {
      return;
    }
    const HitResult hit = std::exchange(m_pressHit, {});
    DismissNodeInfo();
    ClearHover();

    if (hit.region == Node && !hit.node->IsTerminal()) {
      wxString label;
      label << "N" << hit.node->GetNumber();
      wxTextDataObject textData(label);

      // Tracked only for live drag-over feedback (CanDropTreeOn/DrawDragOverHighlight);
      // the actual drop still resolves its source node independently, by decoding the
      // dragged text -- see TreeDropTarget::OnDropTreeNode.
      m_draggedNode = hit.node;
      // wxDropSource's cursor-bundle parameters are wxIcon on GTK/MSW but wxCursor on
      // macOS/Cocoa -- wxDROP_ICON(move) (needing move_xpm in scope, from the #include
      // above) is wx's own portable macro for this, expanding to the right type per
      // port. On macOS specifically, this ends up with no visible effect regardless: as
      // of wxWidgets 3.3, its DoDragDrop ignores the cursor argument entirely and always
      // shows a fixed placeholder drag image instead (see src/osx/cocoa/dnd.mm's
      // wxDropSource::DoDragDrop, which draws a hardcoded white square with a "TODO:
      // proper drag image for data" comment) -- the drag-over highlight
      // (DrawDragOverHighlight) compensates there by giving feedback drawn on the canvas
      // itself, independent of the native drag image.
      wxDropSource source(textData, this, wxDROP_ICON(move), wxDROP_ICON(move));
      source.DoDragDrop(wxDrag_DefaultMove);
      m_draggedNode = nullptr;
      SetDragOverNode(nullptr, false);
      return;
    }

    if ((hit.region == Outcome || hit.region == Payoff) && !hit.node->GetOutcome()->IsNull()) {
      wxString label;
      label << "O" << hit.node->GetNumber();
      wxTextDataObject textData(label);

      // Tracked only for live drag-over feedback -- see the node-drag case above.
      m_draggedOutcomeNode = hit.node;
      wxDropSource source(textData, this);
      source.DoDragDrop(wxDrag_DefaultMove);
      m_draggedOutcomeNode = nullptr;
      SetDragOverNode(nullptr, false);
    }
    return;
  }

  const auto hit = HitAt(p_event.GetPosition());
  if (hit == m_hover) {
    return;
  }

  DismissNodeInfo();
  SetHover(hit);
  if (m_hover.region == Node) {
    m_hoverTimer.StartOnce(400);
  }
}

void EfgDisplay::SetHover(const HitResult &p_hit)
{
  if (p_hit == m_hover) {
    return;
  }
  m_hover = p_hit;
  SetCursor(HoverCursor(m_hover, m_doc->GetStyle()));
  ShowStatusHint(HoverHint(m_hover, m_doc->GetStyle()));
  Refresh();
}

void EfgDisplay::ShowStatusHint(const wxString &p_text)
{
  if (auto *frame = dynamic_cast<wxFrame *>(wxGetTopLevelParent(this));
      frame && frame->GetStatusBar()) {
    frame->SetStatusText(p_text);
  }
}

void EfgDisplay::DrawHoverHighlight(wxDC &p_dc) const
{
  using enum HitRegion;
  if (!m_hover || m_draggedNode || m_draggedOutcomeNode) {
    return;
  }
  const auto entry = m_layout.GetNodeEntry(m_hover.node);

  p_dc.SetPen(wxPen(wxColour(150, 180, 230), 1, wxPENSTYLE_SOLID));
  p_dc.SetBrush(wxBrush(wxColour(214, 228, 250)));
  constexpr int padding = 3;
  constexpr double radius = 3.0;
  switch (m_hover.region) {
  case Node:
    p_dc.DrawEllipse(wxRect(entry->GetTokenExtent()).Inflate(2 * padding, 2 * padding));
    break;
  case Outcome:
    p_dc.DrawRoundedRectangle(wxRect(entry->GetOutcomeExtent()).Inflate(padding, padding), radius);
    break;
  case Payoff:
    p_dc.DrawRoundedRectangle(
        wxRect(entry->GetPayoffExtent(m_hover.player->GetNumber())).Inflate(padding, padding),
        radius);
    break;
  case BranchAbove:
    p_dc.DrawRoundedRectangle(wxRect(entry->GetBranchAboveExtent()).Inflate(padding, padding),
                              radius);
    break;
  case BranchBelow:
    p_dc.DrawRoundedRectangle(wxRect(entry->GetBranchBelowExtent()).Inflate(padding, padding),
                              radius);
    break;
  case AppendPlayer:
  case None:
    break;
  }
}
} // namespace Gambit::GUI
