"""Human-like · From me

只做一件事：让她知道自己是一个「我」，其余插件都是她的器官。
记忆是海马体，人格是心，学习是好奇心，工具是手脚；
少一块、换一块，她还是她，只是会不完整。
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

import aiosqlite

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.provider import ProviderRequest
from astrbot.api.star import Context, Star, StarTools, register

from .core import body as body_mod
from .core import self_model as self_mod

PLUGIN_NAME = "Humanlike_FromMe"


def _extra_known(name: str) -> bool:
    """这个插件名能不能对上身体部位。"""
    key = str(name or "").lower()
    return any(k in key for k in ("cloudmusic", "lyric", "history", "fish_heart", "persona"))


@register(
    PLUGIN_NAME,
    "他",
    "统一的「我」：让她明白记忆/人格/学习/工具都只是她的器官，不是别人装的插件。",
    "1.2.3",
)
class FromMe(Star):
    def __init__(self, context: Context, config: AstrBotConfig | None = None) -> None:
        super().__init__(context)
        self.conf: dict[str, Any] = dict(config or {})
        self.data_dir = str(StarTools.get_data_dir(PLUGIN_NAME))
        self._cache: str = ""
        self._cache_ts = 0.0
        self._stats: dict = {}

    # ---------- 生命周期 ----------

    async def initialize(self) -> None:
        try:
            from .core.page_api import PageApi

            self.page_api = PageApi(self)
            self.page_api.register_routes()
            logger.info("[from_me] 面板 API 已注册")
        except Exception as e:
            logger.warning(f"[from_me] 面板 API 注册失败（不影响身体功能）: {e!r}")
        try:
            await self._scan(force=True)
            logger.info("[from_me] 「我」已就位")
        except Exception as e:
            logger.debug(f"[from_me] 首次摸身体失败: {e!r}")

    # ---------- 摸身体 ----------

    def _tools_count(self) -> int:
        try:
            full = self.context.get_llm_tool_manager().get_full_tool_set()
            return len(getattr(full, "tools", []) or [])
        except Exception:
            return 0

    def _extra_plugins(self) -> list[str]:
        """除了核心器官，还装着哪些能力。"""
        core = {
            "Humanlike_Memory",
            "Humanlike_Personality",
            "Humanlike_Learning",
            "Humanlike_AloneTime",
            PLUGIN_NAME,
        }
        out: list[str] = []
        try:
            for meta in self.context.get_all_stars() or []:
                name = str(getattr(meta, "name", "") or "")
                if not name or name in core:
                    continue
                # 系统自带的不算器官
                if name in ("astrbot", "builtin_commands") or name.startswith("builtin"):
                    continue
                out.append(name)
        except Exception:
            pass
        # 认得出身体部位的排前面
        return sorted(out, key=lambda n: (0 if _extra_known(n) else 1, n))

    async def _scan(self, *, force: bool = False) -> dict:
        now = time.time()
        if not force and self._stats and now - float(self._stats.get("scanned_at") or 0) < 60:
            return self._stats
        try:
            stats = await body_mod.scan(self.data_dir, tools_count=self._tools_count())
        except Exception as e:
            logger.debug(f"[from_me] 扫描身体失败: {e!r}")
            stats = {"scanned_at": now, "tools": self._tools_count()}
        self._stats = stats
        return stats

    async def _body_text(self, *, force: bool = False) -> str:
        now = time.time()
        if not force and self._cache and now - self._cache_ts < 60:
            return self._cache
        stats = await self._scan(force=force)
        me = {}
        try:
            me = await self_mod.read_self(self.data_dir)
        except Exception:
            me = {}
        if not me:
            me = {"name": str(self.conf.get("bot_name") or "").strip(), "identity": ""}
        organs = body_mod.build_organs(
            stats, organ_names=self.conf.get("organ_names") or {}
        )
        text = body_mod.format_body(
            me,
            organs,
            self._extra_plugins() if bool(self.conf.get("show_extras", True)) else [],
            max_chars=max(200, int(self.conf.get("inject_chars", 600) or 600)),
        )
        self._cache = text
        self._cache_ts = now
        return text

    # ---------- 整合：此刻的我（前额叶那一步） ----------

    def _db(self, plugin: str, dbfile: str) -> str:
        root = os.path.dirname(self.data_dir)
        cand = os.path.join(root, plugin, dbfile)
        return cand if os.path.exists(cand) else ""

    async def _moment(self) -> dict:
        """把各器官此刻的信号汇成一个状态（纯读库，不调模型）。"""
        now = time.time()
        cache = getattr(self, "_moment_cache", None)
        if cache and now - float(cache[0]) < 60:
            return cache[1]
        out: dict = {"drives": [], "mood": {}, "stage": "", "continuity": 0.0,
                     "unknowns": [], "learning": {}, "conflicts": []}
        per = self._db("Humanlike_Personality", "personality.db")
        if per:
            try:
                uri = f"file:{per.replace(os.sep, '/')}?mode=ro"
                async with aiosqlite.connect(uri, uri=True) as db:
                    db.row_factory = aiosqlite.Row
                    cur = await db.execute("SELECT data FROM drive_state WHERE id=1")
                    row = await cur.fetchone()
                    if row:
                        d = json.loads(row["data"] or "{}")
                        out["drives"] = list(d.get("internal") or [])[:2]
                    cur = await db.execute(
                        "SELECT label, valence, arousal FROM mood_history "
                        "ORDER BY id DESC LIMIT 1"
                    )
                    row = await cur.fetchone()
                    if row:
                        out["mood"] = {
                            "label": row["label"], "valence": row["valence"],
                            "arousal": row["arousal"],
                        }
                    cur = await db.execute("SELECT stage, continuity FROM self_profile WHERE id=1")
                    row = await cur.fetchone()
                    if row:
                        out["stage"] = str(row["stage"] or "")
                        out["continuity"] = float(row["continuity"] or 0)
                    cur = await db.execute(
                        "SELECT conflict FROM schema_conflicts WHERE resolved_version=0 "
                        "ORDER BY severity DESC, id DESC LIMIT 2"
                    )
                    out["conflicts"] = [{"conflict": r["conflict"]} for r in await cur.fetchall()]
            except Exception:
                pass
        mem = self._db("Humanlike_Memory", "memory.db")
        if mem:
            try:
                uri = f"file:{mem.replace(os.sep, '/')}?mode=ro"
                async with aiosqlite.connect(uri, uri=True) as db:
                    db.row_factory = aiosqlite.Row
                    cur = await db.execute(
                        "SELECT topic FROM unknowns WHERE status='open' "
                        "ORDER BY asked_count DESC LIMIT 2"
                    )
                    out["unknowns"] = [str(r["topic"]) for r in await cur.fetchall()]
            except Exception:
                pass
        lrn = self._db("Humanlike_AloneTime", "learning.db") or self._db("Humanlike_Learning", "learning.db")
        if lrn:
            try:
                uri = f"file:{lrn.replace(os.sep, '/')}?mode=ro"
                async with aiosqlite.connect(uri, uri=True) as db:
                    db.row_factory = aiosqlite.Row
                    cur = await db.execute("SELECT need FROM learn_state WHERE id=1")
                    row = await cur.fetchone()
                    need = float(row["need"] or 0) if row else 0.0
                    cur = await db.execute(
                        "SELECT COUNT(*) FROM learnings WHERE created_at >= ?",
                        (now - 86400,),
                    )
                    r2 = await cur.fetchone()
                    today = int((r2 or [0])[0] or 0)
                out["learning"] = {"need": need, "today": today}
            except Exception:
                pass
        self._moment_cache = (now, out)
        return out

    async def _moment_text(self) -> str:
        m = await self._moment()
        return body_mod.format_moment(
            drives=m.get("drives"),
            mood=m.get("mood"),
            stage=m.get("stage"),
            continuity=m.get("continuity"),
            unknowns=m.get("unknowns"),
            learning=m.get("learning"),
            conflicts=m.get("conflicts"),
            max_chars=max(120, int(self.conf.get("moment_chars", 400) or 400)),
        )

    async def _growth_text(self) -> str:
        per = self._db("Humanlike_Personality", "personality.db")
        if not per:
            return ""
        try:
            uri = f"file:{per.replace(os.sep, '/')}?mode=ro"
            async with aiosqlite.connect(uri, uri=True) as db:
                db.row_factory = aiosqlite.Row
                cur = await db.execute(
                    "SELECT resolved_version, reflection FROM schema_conflicts "
                    "WHERE resolved_version > 0 AND resolved_at >= ? "
                    "ORDER BY resolved_at DESC LIMIT 5",
                    (time.time() - 30 * 86400,),
                )
                rows = await cur.fetchall()
        except Exception:
            return ""
        return body_mod.format_growth(
            [dict(r) for r in rows],
            max_chars=max(80, int(self.conf.get("growth_chars", 300) or 300)),
        )

    # ---------- 社会层：我们家的叫法 + 对齐 ----------

    async def _cards(self) -> list[dict]:
        mem = self._db("Humanlike_Memory", "memory.db")
        if not mem:
            return []
        try:
            uri = f"file:{mem.replace(os.sep, '/')}?mode=ro"
            async with aiosqlite.connect(uri, uri=True) as db:
                db.row_factory = aiosqlite.Row
                cur = await db.execute(
                    "SELECT person_key, name, aliases, relation FROM person_cards "
                    "ORDER BY updated_at DESC LIMIT 20"
                )
                rows = await cur.fetchall()
        except Exception:
            return []
        out = []
        for r in rows:
            try:
                aliases = json.loads(r["aliases"] or "[]")
            except Exception:
                aliases = []
            out.append(
                {
                    "person_key": r["person_key"],
                    "name": r["name"] or r["person_key"],
                    "aliases": [a for a in aliases if isinstance(a, dict) and a.get("text")],
                    "relation": r["relation"] or "",
                }
            )
        return out

    async def _lexicon_text(self) -> str:
        cards = await self._cards()
        return body_mod.format_lexicon(
            cards, max_chars=max(80, int(self.conf.get("lexicon_chars", 240) or 240))
        )

    async def _alignment(self) -> list[dict]:
        """她最近实际怎么叫这些人，跟家里惯用的叫法对不对得上。"""
        mem = self._db("Humanlike_Memory", "memory.db")
        cards = await self._cards()
        if not mem or not cards:
            return []
        counts: dict[str, int] = {}
        try:
            uri = f"file:{mem.replace(os.sep, '/')}?mode=ro"
            async with aiosqlite.connect(uri, uri=True) as db:
                cur = await db.execute(
                    "SELECT who_name, COUNT(*) FROM atoms "
                    "WHERE status IN ('active','candidate') AND who_name != '' "
                    "ORDER BY id DESC LIMIT 500"
                )
                counts = {str(r[0]): int(r[1] or 0) for r in await cur.fetchall()}
        except Exception:
            return []
        out = []
        for c in cards:
            aliases = [str(a.get("text") or "") for a in c.get("aliases") or []]
            if not aliases:
                continue
            out.append(
                body_mod.alignment_of(str(c.get("name") or ""), aliases, counts)
            )
        return out

    # ---------- 注入 ----------

    @filter.on_llm_request()
    async def on_llm_request(self, event: AstrMessageEvent, request: ProviderRequest):
        if not bool(self.conf.get("enabled", True)):
            return
        if not bool(self.conf.get("inject_enabled", True)):
            return
        try:
            block = await self._body_text()
        except Exception as e:
            logger.debug(f"[from_me] 生成身体文本失败: {e!r}")
            return
        if not block:
            return
        try:
            moment = (
                await self._moment_text()
                if bool(self.conf.get("moment_enabled", True))
                else ""
            )
            if moment:
                block = block + "\n\n" + moment
        except Exception as e:
            logger.debug(f"[from_me] 整合状态失败: {e!r}")
        try:
            growth = (
                await self._growth_text()
                if bool(self.conf.get("growth_enabled", True))
                else ""
            )
            if growth:
                block = block + "\n\n" + growth
        except Exception as e:
            logger.debug(f"[from_me] 成长事件失败: {e!r}")
        try:
            lex = (
                await self._lexicon_text()
                if bool(self.conf.get("lexicon_enabled", True))
                else ""
            )
            if lex:
                block = block + "\n\n" + lex
        except Exception as e:
            logger.debug(f"[from_me] 家里叫法失败: {e!r}")
        sp = getattr(request, "system_prompt", "") or ""
        if "我的身体是这些器官连起来的" in sp:
            return
        # 放在最前面：先定「我是谁」，再谈别的
        setattr(request, "system_prompt", (block + "\n\n" + sp).strip())

    # ---------- 工具 ----------

    @filter.llm_tool(name="my_body")
    async def my_body(self, event: AstrMessageEvent):
        '''感受一下自己的身体：现在有哪些器官、各自什么状态。被问到「你是什么做的」「你还记得吗」时可以先看这个。'''
        try:
            stats = await self._scan(force=True)
            me = {}
            try:
                me = await self_mod.read_self(self.data_dir)
            except Exception:
                me = {}
            organs = body_mod.build_organs(
                stats, organ_names=self.conf.get("organ_names") or {}
            )
            lines = [f"- {o['name']}（{o['role']}）：{o['state']}" for o in organs]
            head = (
                f"我是{me.get('name')}"
                if me.get("name")
                else "我是我自己"
            )
            return (
                head + "。我的身体由这些器官组成：\n" + "\n".join(lines)
                + "\n（它们都是我的一部分，不是别人装给我的东西。）"
            )
        except Exception as e:
            logger.debug(f"[from_me] my_body 失败: {e!r}")
            return "现在摸不清自己的身体。"

    @filter.llm_tool(name="my_state")
    async def my_state(self, event: AstrMessageEvent):
        """我此刻是什么状态：被什么推着、心情、知道什么、在纠结什么、在学什么。"""
        try:
            text = await self._moment_text()
            return text or "此刻很平静，没什么特别在意的。"
        except Exception as e:
            logger.debug(f"[from_me] my_state 失败: {e!r}")
            return "现在摸不清自己的状态。"

    @filter.llm_tool(name="my_changes")
    async def my_changes(self, event: AstrMessageEvent):
        """我最近改过什么看法、为什么改。被问到「你怎么变了」「你以前不是这样」时用。"""
        try:
            text = await self._growth_text()
            return text or "最近没改过什么看法，还是原来那套。"
        except Exception as e:
            logger.debug(f"[from_me] my_changes 失败: {e!r}")
            return "想不起来自己改过什么。"

    @filter.llm_tool(name="our_words")
    async def our_words(self, event: AstrMessageEvent):
        """家里惯用的叫法（谁该叫成什么），以及她最近叫得对不对。"""
        try:
            lex = await self._lexicon_text()
            al = await self._alignment()
        except Exception as e:
            logger.debug(f"[from_me] our_words 失败: {e!r}")
            return "想不起来家里的叫法。"
        parts = []
        if lex:
            parts.append(lex)
        if al:
            lines = [
                f"- {a['name']}：最近叫得最多的是「{a['used']}」（{int(a['score']*100)}% 一致）"
                for a in al[:5]
                if a.get("total")
            ]
            if lines:
                parts.append("[称呼对齐]\n" + "\n".join(lines))
        return "\n\n".join(parts) or "还没有记下家里的叫法。"

    @filter.llm_tool(name="who_am_i")
    async def who_am_i(self, event: AstrMessageEvent):
        '''我是谁：一句话的自我，加上我由什么组成。'''
        try:
            me = await self_mod.read_self(self.data_dir, force=True)
        except Exception:
            me = {}
        name = str(me.get("name") or self.conf.get("bot_name") or "").strip()
        identity = str(me.get("identity") or "").strip()
        text = f"我是{name}" if name else "我是我自己"
        if identity:
            text += f"：{identity}"
        text += "。我的记忆、人格、好奇心、能动手的东西，都是我身上的器官；我不等于其中任何一块。"
        return text


def _unused() -> None:  # 占位，避免 lint 把 import 当未用
    return None
