"""
AnkiBiotic - Deck Tree Builder with collapse/expand,
action shortcuts, and colored count indicators.
"""

import html
from typing import Any, List
from aqt import mw

SVG_SPRITE = """
<svg style="display:none;" xmlns="http://www.w3.org/2000/svg">
    <symbol id="ab-icon-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
        <polyline points="9 18 15 12 9 6"></polyline>
    </symbol>
    <symbol id="ab-icon-folder" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path>
    </symbol>
    <symbol id="ab-icon-dots" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
        <circle cx="12" cy="5" r="1.5"></circle>
        <circle cx="12" cy="12" r="1.5"></circle>
        <circle cx="12" cy="19" r="1.5"></circle>
    </symbol>
</svg>
"""

def sync_deck_browser_render_data(deck_browser: Any, tree: Any = None) -> None:
    """Keep Anki's native DeckBrowser._render_data.tree synchronized so _delete/_rename work."""
    if not deck_browser or not mw or not getattr(mw, "col", None):
        return
    try:
        if tree is None:
            try:
                tree = mw.col.sched.deck_due_tree()
            except AttributeError:
                tree = mw.col.decks.deck_tree()

        if hasattr(deck_browser, "_render_data"):
            rd = getattr(deck_browser, "_render_data", None)
            if rd is not None:
                try:
                    rd.tree = tree
                except Exception:
                    try:
                        import dataclasses
                        if dataclasses.is_dataclass(rd):
                            deck_browser._render_data = dataclasses.replace(rd, tree=tree)
                    except Exception:
                        pass
            else:
                try:
                    from types import SimpleNamespace
                    deck_browser._render_data = SimpleNamespace(tree=tree)
                except Exception:
                    pass

        if hasattr(deck_browser, "_dueTree"):
            try:
                deck_browser._dueTree = tree
            except Exception:
                pass
    except Exception as e:
        print(f"[AnkiBiotic] Sync DeckBrowser tree error: {e}")


def build_ankibiotic_deck_tree(lang: str = "ar", deck_browser: Any = None) -> str:
    """
    Renders the collection's deck hierarchy with collapsible sub-decks and unified SVG sprites.
    """
    try:
        from .i18n import get_t
    except (ImportError, ValueError):
        import sys, os
        _d = os.path.dirname(__file__)
        if _d not in sys.path:
            sys.path.insert(0, _d)
        from i18n import get_t
    t = get_t(lang)

    if not mw or not mw.col:
        return f"<div class='no-decks'>{t.get('no_decks', 'لا توجد رزم متوفرة')}</div>"

    try:
        try:
            from .config import load_config
        except (ImportError, ValueError):
            from config import load_config
        cfg = load_config()
        default_collapsed = cfg.get("decks_default_collapsed", False)
        try:
            tree = mw.col.sched.deck_due_tree()
        except AttributeError:
            tree = mw.col.decks.deck_tree()

        target_browser = deck_browser or getattr(mw, "deckBrowser", None)
        if target_browser is not None:
            sync_deck_browser_render_data(target_browser, tree=tree)

        if not tree or not getattr(tree, 'children', None):
            empty_html = f'''
            <div class="deck-tree-empty-box">
                <span class="deck-empty-icon">🗂️</span>
                <h4 class="deck-empty-title">{t.get("no_decks", "لا توجد رزم حالياً")}</h4>
                <p class="deck-empty-sub">{t.get("no_decks_sub", "ابدأ بإنشاء أول رزمة لمراجعتها أو استورد رزمك الجاهزة")}</p>
                <div class="deck-empty-btns">
                    <button type="button" class="deck-empty-action-btn primary" onclick="pycmd('ankibiotic:create_deck')">
                        ➕ {t.get("deck_create", "إنشاء رزمة")}
                    </button>
                    <button type="button" class="deck-empty-action-btn secondary" onclick="pycmd('ankibiotic:get_shared')">
                        🌐 {t.get("deck_get_shared", "تحميل رزم")}
                    </button>
                </div>
            </div>
            '''
            return SVG_SPRITE + empty_html

        rendered_tree = _render_node_children(tree.children, depth=0, default_collapsed=default_collapsed, t=t)
        return SVG_SPRITE + rendered_tree
    except Exception as e:
        print(f"[AnkiBiotic] Error rendering deck tree: {e}")
        return f"<div class='error-msg'>Error: {html.escape(str(e))}</div>"


def _render_node_children(children: List[Any], depth: int = 0, default_collapsed: bool = False, t: dict = None) -> str:
    if t is None:
        try:
            from .i18n import get_t
        except (ImportError, ValueError):
            from i18n import get_t
        t = get_t("ar")


    html_parts = []
    for node in children:
        deck_id = node.deck_id
        deck_name = html.escape(node.name)
        new_cnt = getattr(node, 'new_count', 0)
        learn_cnt = getattr(node, 'learn_count', 0)
        review_cnt = getattr(node, 'review_count', 0)
        total_due = new_cnt + learn_cnt + review_cnt

        has_children = bool(node.children)
        collapsed = getattr(node, 'collapsed', False) or default_collapsed

        indent_px = depth * 10
        depth_class = f"depth-{min(depth, 3)}"

        # Toggle arrow for parent decks
        toggle_html = ""
        if has_children:
            arrow_cls = "collapsed" if collapsed else "expanded"
            toggle_html = f'''<span class="deck-toggle {arrow_cls}"
                data-deck-id="{deck_id}"
                onclick="event.stopPropagation(); AnkiBiotic.toggleDeck(this, '{deck_id}')">
                <svg width="12" height="12"><use href="#ab-icon-arrow"/></svg>
            </span>'''
        else:
            toggle_html = '<span class="deck-toggle-spacer"></span>'

        # Counts badges
        badges = []
        if new_cnt > 0:
            badges.append(f'<span class="badge badge-new" title="{t.get("stat_new", "جديدة")}">{new_cnt}</span>')
        if learn_cnt > 0:
            badges.append(f'<span class="badge badge-learn" title="{t.get("stat_learn", "تعلم")}">{learn_cnt}</span>')
        if review_cnt > 0:
            badges.append(f'<span class="badge badge-due" title="{t.get("stat_due", "مستحقة")}">{review_cnt}</span>')
        if total_due == 0:
            badges.append('<span class="badge badge-zero">✓</span>')
        badges_html = "\n".join(badges)

        due_class = "has-due" if total_due > 0 else "no-due"
        pad_style = f"padding-inline-start: {indent_px + 10}px;"

        item_html = f'''
        <div class="deck-row {due_class} {depth_class}"
             data-deck-id="{deck_id}"
             data-deck-name="{deck_name.lower()}"
             onclick="pycmd('open:{deck_id}')"
             style="{pad_style}">
            {toggle_html}
            <div class="deck-info">
                <span class="deck-folder-icon">
                    <svg width="14" height="14"><use href="#ab-icon-folder"/></svg>
                </span>
                <span class="deck-title" dir="auto" title="{deck_name}">{deck_name}</span>
            </div>
            <div class="deck-counts">
                {badges_html}
            </div>
            <div class="deck-actions-btn"
                 onclick="event.stopPropagation(); pycmd('opts:{deck_id}')"
                 title="{t.get('deck_opts', 'خيارات الرزمة')}">
                <svg width="13" height="13"><use href="#ab-icon-dots"/></svg>
            </div>
        </div>
        '''
        html_parts.append(item_html)

        # Render nested children
        if has_children:
            display = "none" if collapsed else "block"
            html_parts.append(
                f'<div class="deck-sub-tree" data-parent="{deck_id}" style="display:{display};">' +
                _render_node_children(node.children, depth + 1, default_collapsed, t=t) +
                '</div>'
            )

    return "\n".join(html_parts)

