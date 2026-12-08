"""Arka plan mantığı (GUI'den bağımsız). Silme döngüsü önceki sürümle aynıdır."""
import json
import time
from datetime import datetime

import requests

API = "https://discord.com/api/v9"
DISCORD_EPOCH = 1420070400000


def date_to_snowflake(d: datetime) -> str:
    return str((int(d.timestamp() * 1000) - DISCORD_EPOCH) << 22)


class Cleaner:
    """log(str) ve progress(done, total) geri çağrıları thread'den çağrılır."""

    def __init__(self, token, stop_event, log=print, progress=lambda d, t: None):
        self.s = requests.Session()
        self.s.headers.update({"Authorization": token.strip().strip('"'), "Content-Type": "application/json"})
        self.stop, self.log, self.progress = stop_event, log, progress
        self.me = None

    def req(self, method, path, **kw):
        while True:
            if self.stop.is_set():
                return None
            r = self.s.request(method, API + path, timeout=30, **kw)
            if r.status_code == 429:
                wait = float(r.json().get("retry_after", 5))
                self.log(f"Hız sınırı: {wait:.1f} sn bekleniyor")
                time.sleep(wait + 0.5)
                continue
            return r

    # ---- bilgi ----
    def login(self):
        r = self.req("GET", "/users/@me")
        if r is None or r.status_code != 200:
            raise ValueError("Token geçersiz")
        self.me = r.json()
        return self.me

    def guilds(self):
        return self.req("GET", "/users/@me/guilds").json()

    def channels(self, guild_id):
        r = self.req("GET", f"/guilds/{guild_id}/channels")
        chans = r.json() if r.status_code == 200 else []
        return sorted([c for c in chans if c.get("type") in (0, 2, 5, 15)], key=lambda c: c.get("position", 0))

    def dms(self):
        """[{id, name, type}] — type 1 = birebir DM, 3 = grup."""
        out = []
        for c in self.req("GET", "/users/@me/channels").json():
            if c.get("name"):
                name = c["name"]
            else:
                name = ", ".join(u.get("global_name") or u["username"] for u in c.get("recipients", [])) or "Bilinmeyen"
            out.append({"id": c["id"], "name": name, "type": c["type"], "last": c.get("last_message_id") or "0"})
        return sorted(out, key=lambda c: int(c["last"]), reverse=True)

    def close_dm(self, channel_id):
        r = self.req("DELETE", f"/channels/{channel_id}")
        return r is not None and r.status_code == 200

    # ---- silme ----
    def clean(self, targets, delay=1.2, contains="", dry=False, after=None, before=None,
              has=None, backup_path=None):
        """targets: [{"kind": "guild", "guild_id", "channel_id"|None, "label"}
                     | {"kind": "dm", "channel_id", "label"}]
        after/before: datetime | None. has: 'link'|'file'|'image'|'embed'|None.
        Dönüş: (silinen, atlanan)."""
        delay = max(0.8, float(delay))
        params = {"author_id": self.me["id"], "include_nsfw": "true"}
        if contains:
            params["content"] = contains
        if after:
            params["min_id"] = date_to_snowflake(after)
        if before:
            params["max_id"] = date_to_snowflake(before)
        if has:
            params["has"] = has
        backup, total_del, total_skip = [], 0, 0

        for t in targets:
            if self.stop.is_set():
                break
            if t["kind"] == "guild":
                path = f"/guilds/{t['guild_id']}/messages/search"
                p = dict(params, **({"channel_id": t["channel_id"]} if t.get("channel_id") else {}))
            else:
                path, p = f"/channels/{t['channel_id']}/messages/search", dict(params)
            self.log(f"▶ {t['label']}" + (" [DENEME]" if dry else ""))
            deleted, skipped, total = 0, set(), None
            seen, cursor, empty_tries = set(), p.get("max_id"), 0
            while not self.stop.is_set():
                q = dict(p)
                if cursor:
                    q["max_id"] = cursor
                r = self.req("GET", path, params=q)
                if r is None:
                    break
                if r.status_code == 202:
                    self.log("Arama dizini hazırlanıyor, bekleniyor...")
                    time.sleep(float(r.json().get("retry_after", 3)))
                    continue
                if r.status_code != 200:
                    self.log(f"Arama hatası: {r.status_code}")
                    break
                data = r.json()
                if total is None:
                    total = data.get("total_results", 0)
                    self.log(f"Bulunan mesaj: {total}")
                    self.progress(0, total)
                page = [m for grp in data.get("messages", []) for m in grp]
                msgs = [m for m in page if m["author"]["id"] == self.me["id"] and m["id"] not in seen]
                if not msgs:
                    # Arama dizini silmelerden sonra gecikmeli güncellenir; erken bitirme.
                    if page and cursor != min(page, key=lambda m: int(m["id"]))["id"]:
                        cursor = min(page, key=lambda m: int(m["id"]))["id"]
                        continue
                    if (deleted + len(skipped)) < (total or 0) and empty_tries < 4:
                        empty_tries += 1
                        self.log(f"Sonuç gelmedi, tekrar deneniyor ({empty_tries}/4)...")
                        cursor = p.get("max_id")
                        time.sleep(5)
                        continue
                    break
                empty_tries = 0
                seen.update(m["id"] for m in msgs)
                cursor = min(page, key=lambda m: int(m["id"]))["id"]
                for m in msgs:
                    if self.stop.is_set():
                        break
                    preview = (m.get("content") or "[ek/embed]").replace("\n", " ")[:60]
                    if backup_path:
                        backup.append({k: m.get(k) for k in ("id", "channel_id", "timestamp", "content", "attachments")})
                    if dry:
                        skipped.add(m["id"])
                        deleted += 1
                        self.log(f"[deneme] {preview}")
                    else:
                        d = self.req("DELETE", f"/channels/{m['channel_id']}/messages/{m['id']}")
                        if d is None:
                            break
                        if d.status_code == 204:
                            deleted += 1
                            self.log(f"Silindi: {preview}")
                        else:
                            skipped.add(m["id"])
                            self.log(f"Atlandı ({d.status_code}): {preview}")
                        time.sleep(delay)
                    self.progress(deleted + (0 if dry else len(skipped)), total)
            total_del += deleted
            total_skip += 0 if dry else len(skipped)

        if backup_path and backup:
            with open(backup_path, "w", encoding="utf-8") as f:
                json.dump(backup, f, ensure_ascii=False, indent=2)
            self.log(f"Yedek kaydedildi: {backup_path} ({len(backup)} mesaj)")
        self.log(f"{'Durduruldu' if self.stop.is_set() else 'Bitti'}. "
                 f"{'Bulunan' if dry else 'Silinen'}: {total_del}" + ("" if dry else f", atlanan: {total_skip}"))
        return total_del, total_skip
