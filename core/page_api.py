"""身体面板 API。"""
from __future__ import annotations

import time
from typing import Any

from astrbot.api import logger
from astrbot.api.web import json_response

from . import body as body_mod

PLUGIN_NAME = "Humanlike_FromMe"
PAGE_API_PREFIX = f"/{PLUGIN_NAME}/page"


def _fmt_ts(ts: Any) -> str:
    try:
        t = float(ts or 0)
    except (TypeError, ValueError):
        return "-"
    if t <= 0:
        return "-"
    return time.strftime("%m-%d %H:%M", time.localtime(t))


class PageApi:
    def __init__(self, plugin) -> None:
        self.plugin = plugin

    def register_routes(self) -> None:
        register = self.plugin.context.register_web_api
        register(f"{PAGE_API_PREFIX}/body", self.body, ["GET"], "FromMe body")

    async def body(self):
        try:
            stats = await self.plugin._scan(force=True)
            me = {}
            try:
                from . import self_model as self_mod

                me = await self_mod.read_self(self.plugin.data_dir, force=True)
            except Exception:
                me = {}
            organs = body_mod.build_organs(
                stats, organ_names=self.plugin.conf.get("organ_names") or {}
            )
            extras = self.plugin._extra_plugins()
            try:
                moment = await self.plugin._moment_text()
            except Exception:
                moment = ""
            try:
                lexicon = await self.plugin._lexicon_text()
            except Exception:
                lexicon = ""
            try:
                alignment = await self.plugin._alignment()
            except Exception:
                alignment = []
            try:
                growth = await self.plugin._growth_text()
            except Exception:
                growth = ""
            return json_response(
                {
                    "status": "ok",
                    "data": {
                        "me": me,
                        "organs": organs,
                        "extras": extras,
                        "stats": {
                            "atoms": stats.get("atoms") or 0,
                            "knowledge": stats.get("knowledge") or 0,
                            "unknowns": stats.get("unknowns") or 0,
                            "people": stats.get("people") or 0,
                            "version": stats.get("version") or 0,
                            "learnings": stats.get("learnings") or 0,
                            "depths": stats.get("depths") or {},
                            "tools": stats.get("tools") or 0,
                            "scanned_text": _fmt_ts(stats.get("scanned_at")),
                        },
                        "text": body_mod.format_body(me, organs, extras),
                        "moment": moment,
                        "growth": growth,
                        "lexicon": lexicon,
                        "alignment": alignment,
                    },
                }
            )
        except Exception as e:
            logger.warning(f"[from_me] 面板失败: {e!r}")
            return json_response({"status": "error", "message": str(e)[:200]}, status_code=500)


__all__ = ["PageApi", "PAGE_API_PREFIX"]
