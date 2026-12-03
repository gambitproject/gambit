//
// This file is part of Gambit
// Copyright (c) 1994-2026, The Gambit Project (https://www.gambit-project.org)
//
// FILE: src/gui/efgdisplay.h
// Declaration of window class to display extensive form tree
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

#ifndef GAMBIT_GUI_EFGDISPLAY_H
#define GAMBIT_GUI_EFGDISPLAY_H

#include <utility>
#include <vector>

#include "gamedoc.h"
#include "efglayout.h"

namespace Gambit::GUI {

class OutcomeEditorPopup;
class AppendMovePopup;
class NodeInfoPopup;

// Number of IDs reserved (starting at each of GBT_MENU_EDIT_NEW_MOVE_BASE and
// GBT_MENU_EDIT_REASSIGN_PLAYER_BASE) for their respective node-context-menu submenus, one per
// player (plus chance, for the former).
constexpr int gbtPlayerMenuCount = 64;

class EfgDisplay final : public wxScrolledWindow, public GameView {
  TreeLayout m_layout;
  int m_zoom{100};
  wxMenu *m_nodeMenu{nullptr};
  // The node the last context menu (or double-click) targeted -- the target of whichever of
  // that menu's commands the user picks. Purely local to the tree display;
  // there is no persistent "selected node" elsewhere (see UpdateNodeMenu()).
  GameNode m_contextNode;
  // The player whose payoff cell the outcome menu was last shown for.
  GamePlayer m_contextPlayer;
  // "Append move for"/"Insert move for" -- creates a fresh move for the chosen player. Always
  // present regardless of node type; see UpdateNewMoveMenu.
  wxMenu *m_newMoveMenu{nullptr};
  wxMenuItem *m_newMoveItem{nullptr};
  std::vector<GamePlayer> m_newMoveList;
  // "Assign this move to" -- reassigns m_contextNode's *existing* move to a different player.
  // Only meaningful at a non-terminal, non-chance node; see UpdateReassignPlayerMenu.
  wxMenu *m_reassignPlayerMenu{nullptr};
  wxMenuItem *m_reassignPlayerItem{nullptr};
  std::vector<GamePlayer> m_reassignPlayerList;
  OutcomeEditorPopup *m_outcomeEditor{nullptr};
  AppendMovePopup *m_appendMoveEditor{nullptr};
  NodeInfoPopup *m_nodeInfoPopup{nullptr};
  wxTimer m_hoverTimer;
  // The element under the pointer, outside of drags; shared by the node-info popup, the cursor,
  // the hover highlight and the status-bar hint.
  HitResult m_hover;
  bool m_pendingInitialZoom{true};

  // Set while a left-drag that began on empty canvas is panning the view, with the pointer's
  // client position and the view's scroll position (in pixels) when it began.
  bool m_panning{false};
  wxPoint m_panStartPointer, m_panStartView;

  // The element under a left press, and the press's client position, until the button is
  // released or a drag begins; a release over the same element is a single click on it.
  HitResult m_pressHit;
  wxPoint m_pressPoint;

  // Set for the duration of a node move/copy drag (see OnMouseMotion) to the node being
  // dragged; used only for live drag-over feedback, not for the drop itself.
  GameNode m_draggedNode;
  // Likewise, set for the duration of an outcome drag to the node whose outcome is being
  // dragged. At most one of m_draggedNode/m_draggedOutcomeNode is set at a time.
  GameNode m_draggedOutcomeNode;
  // The node currently under the cursor during either kind of drag, and whether dropping
  // there is possible, for DrawDragOverHighlight()'s use; null/false when nothing is being
  // dragged.
  GameNode m_dragOverNode;
  bool m_dragOverValid{false};

  // Constructs m_nodeInfoPopup (efgtooltip.cc) and installs the tree drop target
  // (efgdragdrop.cc), respectively. Called from the constructor body -- rather than its
  // initializer list -- since NodeInfoPopup/TreeDropTarget are only forward-declared here;
  // InitPopups() must run before OnUpdate(), which dereferences m_nodeInfoPopup via
  // DismissNodeInfo(). m_outcomeEditor and m_appendMoveEditor are created lazily, on first use
  // (see InitPopups()).
  void InitPopups();
  void InitDropTarget();

  void MakeMenus();
  // Points m_nodeMenu at p_node (see m_contextNode) and refreshes which of its items are
  // enabled accordingly. Called right before the menu is popped up, since nothing else
  // keeps it live anymore.
  void UpdateNodeMenu(const GameNode &p_node);
  void UpdateNewMoveMenu();
  void UpdateReassignPlayerMenu();
  // Pop up the context menu for an outcome or payoff cell, or for the move a branch belongs to.
  void ShowOutcomeMenu(const HitResult &p_hit);
  void ShowMoveMenu(const GameNode &p_node);
  // Pop up the game-level context menu for empty canvas.
  void ShowCanvasMenu();
  void AdjustScrollbarSteps();
  // Stops the node-info timer and hides the node info popup, if shown.
  void DismissNodeInfo();
  // Records p_hit as the hovered element and updates the cursor to match.
  void SetHover(const HitResult &p_hit);
  // Shows p_text in the frame's status bar; an empty string clears it.
  void ShowStatusHint(const wxString &p_text);
  void ClearHover() { SetHover({}); }
  // Forwards to m_outcomeEditor->BeginEdit(); lets OnLeftDoubleClick (efgnodemenu.cc) start
  // an outcome edit without needing OutcomeEditorPopup's complete type.
  void BeginEditOutcome(const GameNode &p_node, int p_initialPlayer = 0);
  // Forwards to m_appendMoveEditor->BeginAppend()/BeginInsert(); let OnNewMoveMenu
  // (efgnodemenu.cc) start an append/insert-move edit without needing AppendMovePopup's
  // complete type.
  void BeginAppendMove(const GameNode &p_node, const GamePlayer &p_player);
  void BeginInsertMove(const GameNode &p_node, const GamePlayer &p_player);
  void DrawDragOverHighlight(wxDC &p_dc);
  // Draws the highlight behind the hovered element; screen only, never in printouts or images.
  void DrawHoverHighlight(wxDC &p_dc) const;

  /// @name Event handlers
  //@{
  void OnSize(wxSizeEvent &);
  void OnMouseMotion(wxMouseEvent &);
  void OnLeaveWindow(wxMouseEvent &);
  void OnLeftClick(wxMouseEvent &);
  void OnLeftUp(wxMouseEvent &);
  // Acts on a press and release over the same element, with no drag between.
  void OnSingleClick(const HitResult &p_hit);
  // Whether the pointer at p_point has moved far enough from the press to begin a drag.
  bool IsPastDragThreshold(const wxPoint &p_point) const;
  /// The element at a point in client coordinates, including the canvas's own controls
  HitResult HitAt(const wxPoint &p_clientPoint) const;
  /// The terminal node showing its append preview (ghost branches and player dots), or null
  GameNode AppendPreviewNode() const;
  /// The player dots beside a terminal node, each with its hit area in layout coordinates
  std::vector<std::pair<GamePlayer, wxRect>> AppendDots(const GameNode &p_node) const;
  /// Draws the append preview, if one is showing; screen only
  void DrawAppendPreview(wxDC &p_dc) const;
  void OnCaptureLost(wxMouseCaptureLostEvent &);
  void EndPan();
  void OnRightClick(wxMouseEvent &);
  void OnLeftDoubleClick(wxMouseEvent &);
  void OnMagnify(wxMouseEvent &);
  void OnMouseWheel(wxMouseEvent &);
  void OnNewMoveMenu(wxCommandEvent &);
  void OnReassignPlayerMenu(wxCommandEvent &);
  void OnHoverTimer(wxTimerEvent &);

  void OnEditDeleteTree(wxCommandEvent &);
  void OnEditDeleteParent(wxCommandEvent &);
  void OnEditRemoveOutcome(wxCommandEvent &);
  void OnEditRefineInfosets(wxCommandEvent &);
  void OnEditNode(wxCommandEvent &);
  void OnEditMove(wxCommandEvent &);
  // Opens the move properties dialog for the move at p_node, with p_focusAction's label focused
  // if given.
  void EditMoveAt(const GameNode &p_node, const GameAction &p_focusAction);
  void OnEditOutcome(wxCommandEvent &);
  void OnEditPayoff(wxCommandEvent &);
  //@}

  /// @name Overriding GameView members
  //@{
  void OnUpdate() override;
  void PostPendingChanges() override;
  //@}

  void RefreshTree();

  /// @brief Scroll the viewport such that the node is at the specified fraction of the viewport
  void FocusNode(const GameNode &p_node, double p_xFrac = 0.5, double p_yFrac = 0.5);

  void ZoomByFactor(double p_factor, const wxPoint &p_clientPoint);
  /// Scroll so the view's top-left is at the given pixel of the virtual canvas, clamped to it
  void ScrollToPixel(const wxPoint &p_pixel);
  /// The pixel of the virtual canvas at the view's top-left
  wxPoint GetViewPixel() const;

public:
  EfgDisplay(wxWindow *p_parent, const std::shared_ptr<GameDocument> &p_doc);

  void OnDraw(wxDC &dc) override;
  void OnDraw(wxDC &, double);

  int GetZoom() const { return m_zoom; }
  void SetZoom(int p_zoom);
  void FitZoom();

  double GetScale() const { return 0.01 * m_zoom; }
  int LayoutToDevice(int p_value) const { return static_cast<int>(p_value * GetScale()); }
  int DeviceToLayout(int p_value) const
  {
    return static_cast<int>(static_cast<double>(p_value) / GetScale());
  }

  const TreeLayout &GetLayout() const { return m_layout; }

  bool ShowTreeDropMenu(const GameNode &p_targetNode, const GameNode &p_sourceNode,
                        const wxPoint &p_pos);
  bool ShowOutcomeDropMenu(const GameNode &p_targetNode, const GameNode &p_sourceNode,
                           const wxPoint &p_pos);

  // Whether dropping a moved/copied subtree rooted at p_source onto p_target is possible
  // (some action would be offered); used both to gate ShowTreeDropMenu's contents and to
  // give live drag-over feedback while the drag is still in progress.
  bool CanDropTreeOn(const GameNode &p_target, const GameNode &p_source) const;
  // Whether dropping p_source's outcome onto p_target is possible; used both to gate
  // ShowOutcomeDropMenu's contents and for live drag-over feedback.
  bool CanDropOutcomeOn(const GameNode &p_target, const GameNode &p_source) const;
  // The node being dragged, if a node (tree) move/copy drag is currently in progress;
  // null otherwise (including during an outcome drag).
  GameNode GetDraggedNode() const { return m_draggedNode; }
  // The node whose outcome is being dragged, if an outcome drag is currently in progress;
  // null otherwise (including during a node drag).
  GameNode GetDraggedOutcomeNode() const { return m_draggedOutcomeNode; }
  // Updates the live drag-over highlight (see m_dragOverNode) and repaints if it changed.
  void SetDragOverNode(const GameNode &p_node, bool p_valid);

  DECLARE_EVENT_TABLE()
};
} // namespace Gambit::GUI

#endif // GAMBIT_GUI_EFGDISPLAY_H
