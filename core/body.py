"""身体：把各个插件当成同一个「我」的器官。

这里不做任何业务，只做两件事：
1. 读一遍「我」是谁（人格插件里的 self_profile）；
2. 摸一遍各个器官还在不在、状态怎么样，压成一段第一人称的话。

缺一个器官不是换个别人，是「我」少了一块。
"""
from __future__ import annotations

import json
import os
import time

import aiosqlite

# 核心器官：这些是「我」的一部分
CORE_ORGANS: list[dict] = [
    {
        "key": "memory",
        "name": "海马体",
        "role": "记忆",
        "plugin": "Humanlike_Memory",
        "db": "memory.db",
    },
    {
        "key": "personality",
        "name": "心",
        "role": "人格与驱动力",
        "plugin": "Humanlike_Personality",
        "db": "personality.db",
    },
    {
        "key": "learning",
        "name": "好奇心",
        "role": "学习（独处时学点东西）",
        "plugin": "Humanlike_AloneTime",
        "db": "learning.db",
    },
]

# 附属器官：按插件名给个身体部位的说法（认不出来就统称「附属能力」）
EXTRA_NAMES: dict[str, str] = {
    "cloudmusic": "嗓子（放歌）",
    "lyric_pick": "耳朵（找歌）",
    "dafeiyu_history": "旧日记（翻聊天记录）",
    "astrbot_plugin_fish_heart": "心情（此刻的情绪）",
    "persona_plus": "人设（别人给我写的简介）",
    "astrbot_plugin_memos": "便签（临时记东西）",
}

_SELF_SUFFIX = (
    "这些器官是我，不是别人装给我的零件；"
    "换掉一块、少掉一块，我还是我，只是会不完整，身上会空一块。"
)


def _pct(v) -> str:
    try:
        return f"{float(v):.2f}"
    except (TypeError, ValueError):
        return "-"


def format_body(
    me: dict | None,
    organs: list[dict],
    extras: list[str] | None = None,
    *,
    max_chars: int = 600,
) -> str:
    """把自我模型 + 器官状态压成一段话。"""
    me = me or {}
    name = str(me.get("name") or "").strip()
    identity = str(me.get("identity") or "").strip()
    head = f"【我】我是{name}" if name else "【我】"
    if identity:
        head += f"：{identity}"

    lines: list[str] = []
    used = len(head)
    for o in organs or []:
        name_ = str(o.get("name") or "").strip()
        role = str(o.get("role") or "").strip()
        state = str(o.get("state") or "").strip()
        if not name_:
            continue
        if state:
            line = f"- {name_}（{role}）：{state}" if role else f"- {name_}：{state}"
        else:
            line = f"- {name_}（{role}）：暂时感觉不到"
        if used + len(line) > max_chars:
            break
        lines.append(line)
        used += len(line) + 1

    if extras:
        shown = []
        for x in extras:
            tag = next((v for k, v in EXTRA_NAMES.items() if k in str(x)), "")
            shown.append(f"{x}（{tag}）" if tag else x)
        extra_line = "- 附属：" + "、".join(shown[:8])
        if used + len(extra_line) <= max_chars:
            lines.append(extra_line)

    if not lines:
        return head
    return "\n".join([head, "我的身体是这些器官连起来的：", *lines, _SELF_SUFFIX])


def organ_state(key: str, stats: dict) -> str:
    """每个器官一句话状态。"""
    s = stats or {}
    if key == "memory":
        if not s.get("memory_ok"):
            return "感觉不到（记忆库不在）"
        bits = [f"记得 {int(s.get('atoms') or 0)} 段事"]
        if s.get("knowledge"):
            bits.append(f"知道 {int(s['knowledge'])} 条")
        if s.get("unknowns"):
            bits.append(f"有 {int(s['unknowns'])} 件还没弄明白")
        if s.get("people"):
            bits.append(f"认得 {int(s['people'])} 个人")
        return "、".join(bits)
    if key == "personality":
        if not s.get("personality_ok"):
            return "感觉不到（人格库不在）"
        bits = [f"第 {int(s.get('version') or 0)} 版"]
        drives = s.get("drives") or []
        if drives:
            top = "、".join(
                f"{d.get('name')} {_pct(d.get('weight'))}" for d in drives[:2]
            )
            bits.append(f"现在{top}")
        return "，".join(bits)
    if key == "learning":
        if not s.get("learning_ok"):
            return "感觉不到（学习库不在）"
        total = int(s.get("learnings") or 0)
        if not total:
            return "还没学过什么"
        deep = int((s.get("depths") or {}).get("deep") or 0)
        relearn = int((s.get("depths") or {}).get("relearn") or 0)
        bits = [f"学过 {total} 条"]
        if relearn or deep:
            bits.append(f"再学习 {relearn}、深挖 {deep}")
        return "，".join(bits)
    if key == "tools":
        n = int(s.get("tools") or 0)
        return f"{n} 个，随时能调" if n else "暂时没有"
    return ""


def build_organs(stats: dict, *, organ_names: dict | None = None) -> list[dict]:
    """核心器官 + 手脚（工具）。"""
    names = dict(organ_names or {})
    out = []
    for o in CORE_ORGANS:
        item = dict(o)
        custom = str(names.get(o["key"]) or "").strip()
        if custom:
            item["name"] = custom
        item["state"] = organ_state(o["key"], stats)
        out.append(item)
    out.append(
        {
            "key": "tools",
            "name": str(names.get("tools") or "手脚").strip() or "手脚",
            "role": "能做的事",
            "state": organ_state("tools", stats),
        }
    )
    return out


def _db_path(plugin_data_dir: str, plugin: str, dbfile: str) -> str:
    root = os.path.dirname(plugin_data_dir)
    cand = os.path.join(root, plugin, dbfile)
    return cand if os.path.exists(cand) else ""


async def _read_memory(path: str) -> dict:
    out = {"memory_ok": False, "atoms": 0, "knowledge": 0, "unknowns": 0, "people": 0}
    if not path:
        return out
    try:
        uri = f"file:{path.replace(os.sep, '/')}?mode=ro"
        async with aiosqlite.connect(uri, uri=True) as db:
            async def one(sql: str, args: tuple = ()) -> int:
                try:
                    cur = await db.execute(sql, args)
                    row = await cur.fetchone()
                    return int((row or [0])[0] or 0)
                except Exception:
                    return 0

            out["atoms"] = await one(
                "SELECT COUNT(*) FROM atoms WHERE status IN ('active','candidate')"
            )
            out["knowledge"] = await one("SELECT COUNT(*) FROM knowledge")
            out["unknowns"] = await one(
                "SELECT COUNT(*) FROM unknowns WHERE status = 'open'"
            )
            out["people"] = await one("SELECT COUNT(*) FROM person_cards")
            out["memory_ok"] = True
    except Exception:
        pass
    return out


async def _read_personality(path: str) -> dict:
    out = {"personality_ok": False, "version": 0, "drives": []}
    if not path:
        return out
    try:
        uri = f"file:{path.replace(os.sep, '/')}?mode=ro"
        async with aiosqlite.connect(uri, uri=True) as db:
            db.row_factory = aiosqlite.Row
            try:
                cur = await db.execute("SELECT version FROM self_profile WHERE id = 1")
                row = await cur.fetchone()
                if row:
                    out["version"] = int(row["version"] or 0)
            except Exception:
                try:
                    cur = await db.execute(
                        "SELECT version FROM personality_snapshots ORDER BY version DESC LIMIT 1"
                    )
                    row = await cur.fetchone()
                    if row:
                        out["version"] = int(row[0] or 0)
                except Exception:
                    pass
            try:
                cur = await db.execute("SELECT data FROM drive_state WHERE id = 1")
                row = await cur.fetchone()
                if row:
                    data = json.loads(row["data"] or "{}")
                    drives = list(data.get("internal") or [])[:2] + list(
                        data.get("external") or []
                    )[:1]
                    out["drives"] = [
                        {"name": d.get("name"), "weight": d.get("weight")}
                        for d in drives
                        if isinstance(d, dict)
                    ]
            except Exception:
                pass
            out["personality_ok"] = True
    except Exception:
        pass
    return out


async def _read_learning(path: str) -> dict:
    out = {"learning_ok": False, "learnings": 0, "depths": {}}
    if not path:
        return out
    try:
        uri = f"file:{path.replace(os.sep, '/')}?mode=ro"
        async with aiosqlite.connect(uri, uri=True) as db:
            try:
                cur = await db.execute("SELECT COUNT(*) FROM learnings")
                row = await cur.fetchone()
                out["learnings"] = int((row or [0])[0] or 0)
            except Exception:
                pass
            try:
                cur = await db.execute(
                    "SELECT depth, COUNT(*) FROM learnings GROUP BY depth"
                )
                out["depths"] = {
                    str(r[0] or "initial"): int(r[1] or 0) for r in await cur.fetchall()
                }
            except Exception:
                pass
            out["learning_ok"] = True
    except Exception:
        pass
    return out


async def scan(
    plugin_data_dir: str,
    *,
    tools_count: int = 0,
) -> dict:
    """摸一遍身体：谁是我、每个器官什么状态。"""
    stats: dict = {"tools": int(tools_count or 0)}
    for o in CORE_ORGANS:
        own = plugin_data_dir
        path = _db_path(own, o["plugin"], o["db"])
        if o["key"] == "memory":
            stats.update(await _read_memory(path))
        elif o["key"] == "personality":
            stats.update(await _read_personality(path))
        elif o["key"] == "learning":
            stats.update(await _read_learning(path))
    stats["scanned_at"] = time.time()
    return stats


def format_moment(
    *,
    drives: list[dict] | None = None,
    mood: dict | None = None,
    stage: str = "",
    continuity: float = 0.0,
    unknowns: list[str] | None = None,
    learning: dict | None = None,
    conflicts: list[dict] | None = None,
    max_chars: int = 400,
) -> str:
    """此刻的我：把各器官的当前信号汇成一段，不是体检报告。"""
    lines: list[str] = []

    if drives:
        top = "、".join(
            f"{str(d.get('name') or '')} {_pct(d.get('weight'))}" for d in drives[:2]
        )
        if top:
            lines.append(f"- 现在被这些推着：{top}")

    if mood:
        label = str(mood.get("label") or "").strip()
        if label:
            lines.append(
                f"- 心情：{label}（起伏 {_pct(mood.get('valence'))} / {_pct(mood.get('arousal'))}）"
            )

    bits: list[str] = []
    if stage:
        bits.append(f"处在{stage}")
    if continuity:
        bits.append(f"跟上一版的我还有 {int(round(float(continuity) * 100))}% 像")
    if bits:
        lines.append("- " + "，".join(bits))

    if unknowns:
        lines.append("- 还没弄明白：" + "、".join(unknowns[:2]))
    if learning:
        need = float(learning.get("need") or 0)
        today = int(learning.get("today") or 0)
        bits2 = []
        if today:
            bits2.append(f"今天学了 {today} 条")
        if need >= 0.4:
            bits2.append(f"求知欲 {int(need * 100)}%")
        if bits2:
            lines.append("- " + "，".join(bits2))

    for c in (conflicts or [])[:2]:
        conflict = str(c.get("conflict") or "").strip()
        if conflict:
            lines.append(f"- 我在纠结：{conflict}")

    if not lines:
        return ""
    text = "[此刻]\n" + "\n".join(lines)
    return text[:max_chars]


def format_lexicon(cards: list[dict], *, max_chars: int = 240) -> str:
    """我们家的叫法：公共称呼规范（社会层面的统一框架）。"""
    lines: list[str] = []
    used = 0
    for c in cards or []:
        name = str(c.get("person_key") or c.get("name") or "").strip()
        if not name:
            continue
        aliases = [
            str(a.get("text") or "")
            for a in (c.get("aliases") or [])
            if isinstance(a, dict) and a.get("text")
        ]
        if not aliases:
            continue
        relation = str(c.get("relation") or "").strip()
        line = f"- {name}：平时叫 {'、'.join(aliases[:3])}"
        if relation:
            line += f"（{relation}）"
        if used + len(line) > max_chars:
            break
        lines.append(line)
        used += len(line) + 1
    if not lines:
        return ""
    return (
        "[我们家的叫法]\n" + "\n".join(lines)
        + "\n（称呼按这个来，叫错了会显得生分）"
    )


def format_growth(events: list[dict], *, max_chars: int = 300) -> str:
    """我改过的地方：因为什么、改了什么（她自己想通的，不是别人写进去的）。"""
    lines: list[str] = []
    used = 0
    for e in events or []:
        refl = str(e.get("reflection") or "").strip()
        if not refl:
            continue
        ver = int(e.get("resolved_version") or 0)
        line = f"- 第 {ver} 版：{refl}" if ver else f"- {refl}"
        if used + len(line) > max_chars:
            break
        lines.append(line)
        used += len(line) + 1
    if not lines:
        return ""
    return (
        "[我改过的地方]\n" + "\n".join(lines)
        + "\n（这些是我自己想通的，不是别人写进去的）"
    )


def alignment_of(name: str, aliases: list[str], counts: dict[str, int]) -> dict:
    """她的称呼和家里惯用叫法对齐得怎么样。"""
    total = sum(int(counts.get(x) or 0) for x in [name] + list(aliases))
    if total <= 0:
        return {"name": name, "total": 0, "score": 0.0, "used": ""}
    best, best_n = name, int(counts.get(name) or 0)
    for a in aliases:
        n = int(counts.get(a) or 0)
        if n > best_n:
            best, best_n = a, n
    return {
        "name": name,
        "total": total,
        "score": round(best_n / total, 2),
        "used": best,
    }


__all__ = [
    "CORE_ORGANS",
    "EXTRA_NAMES",
    "build_organs",
    "format_body",
    "format_moment",
    "format_lexicon",
    "format_growth",
    "alignment_of",
    "organ_state",
    "scan",
]
