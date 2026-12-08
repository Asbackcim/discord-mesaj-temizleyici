"""Mesaj Temizleyici - customtkinter masaüstü arayüzü (core.Cleaner üzerine)."""
import threading
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox

import customtkinter as ctk
import requests

from core import Cleaner

# ---- palet ----
BG = "#09090b"
SIDEBAR = "#111113"
CARD = "#18181b"
BORDER = "#27272a"
HOVER = "#232326"
TEXT = "#fafafa"
MUTED = "#a1a1aa"
ACCENT = "#5865F2"
ACCENT_HOVER = "#4752c4"
DANGER = "#ef4444"
DANGER_HOVER = "#dc2626"
FONT = "Segoe UI"

F_TITLE = (FONT, 22, "bold")
F_SUB = (FONT, 13)
F_H = (FONT, 14, "bold")
F_BODY = (FONT, 13)
F_SMALL = (FONT, 11)

HAS_MAP = {"Hepsi": None, "Link": "link", "Dosya": "file", "Görsel": "image", "Embed": "embed"}

ctk.set_appearance_mode("dark")


def card(parent, **kw):
    return ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDER, **kw)


def entry(parent, **kw):
    kw.setdefault("height", 36)
    return ctk.CTkEntry(parent, fg_color=BG, border_color=BORDER, border_width=1, text_color=TEXT,
                        placeholder_text_color="#71717a", font=F_BODY, corner_radius=8, **kw)


def button(parent, text, command, kind="secondary", **kw):
    colors = {
        "primary": (ACCENT, ACCENT_HOVER, TEXT),
        "danger": (DANGER, DANGER_HOVER, TEXT),
        "secondary": (BORDER, "#3f3f46", TEXT),
        "ghost": ("transparent", HOVER, MUTED),
    }[kind]
    kw.setdefault("height", 36)
    return ctk.CTkButton(parent, text=text, command=command, fg_color=colors[0], hover_color=colors[1],
                         text_color=colors[2], text_color_disabled="#52525b", font=(FONT, 13, "bold"),
                         corner_radius=8, **kw)


def checkbox(parent, text, variable, command=None):
    return ctk.CTkCheckBox(parent, text=text, variable=variable, command=command, font=F_BODY,
                           text_color=TEXT, text_color_disabled="#52525b", fg_color=ACCENT,
                           hover_color=ACCENT_HOVER, border_color="#3f3f46", border_width=2,
                           checkbox_width=18, checkbox_height=18, corner_radius=4)


def switch(parent, text, variable):
    return ctk.CTkSwitch(parent, text=text, variable=variable, font=F_BODY, text_color=TEXT,
                         progress_color=ACCENT, button_color=TEXT, button_hover_color="#e4e4e7",
                         fg_color="#3f3f46")


def scroll(parent):
    return ctk.CTkScrollableFrame(parent, fg_color="transparent", corner_radius=0,
                                  scrollbar_button_color=BORDER, scrollbar_button_hover_color="#3f3f46")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Mesaj Temizleyici")
        self.geometry("1100x720")
        self.minsize(980, 640)
        self.configure(fg_color=BG)

        self.stop = threading.Event()
        self.cleaner = None
        self.running = False
        self.mode = "guild"
        self.guilds = []
        self.sel_guild = None
        self.guild_btns = {}
        self.chan_vars = {}
        self.chan_boxes = []
        self._chan_req = 0
        self.dms = []
        self.dm_vars = {}
        self.dm_boxes = []
        self.stat_del = 0
        self.stat_skip = 0

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_login()
        self._build_main()
        self.show_login()

    # ================================================================ giriş
    def _build_login(self):
        self.login_frame = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.login_frame.grid_rowconfigure(0, weight=1)
        self.login_frame.grid_columnconfigure(0, weight=1)

        c = card(self.login_frame, width=460)
        c.grid(row=0, column=0)
        inner = ctk.CTkFrame(c, fg_color="transparent")
        inner.pack(padx=36, pady=36, fill="both")

        ctk.CTkLabel(inner, text="Mesaj Temizleyici", font=(FONT, 24, "bold"), text_color=TEXT,
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(inner, text="Sunuculardaki ve direkt mesajlardaki kendi mesajlarınızı toplu olarak\n"
                                 "silin. Devam etmek için hesabınızın tokenini girin.",
                     font=F_SUB, text_color=MUTED, justify="left", anchor="w").pack(fill="x", pady=(6, 22))

        ctk.CTkLabel(inner, text="Kullanıcı tokeni", font=(FONT, 12, "bold"), text_color=MUTED,
                     anchor="w").pack(fill="x", pady=(0, 6))
        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x")
        self.token_entry = entry(row, show="•", width=300, placeholder_text="Tokeni buraya yapıştırın")
        self.token_entry.pack(side="left", fill="x", expand=True)
        self.token_entry.bind("<Return>", lambda e: self.do_login())
        self.toggle_btn = button(row, "Göster", self._toggle_token, kind="secondary", width=80)
        self.toggle_btn.pack(side="left", padx=(8, 0))

        self.login_err = ctk.CTkLabel(inner, text="", font=F_SMALL, text_color=DANGER, anchor="w",
                                      justify="left", wraplength=380)
        self.login_err.pack(fill="x", pady=(8, 0))

        self.login_btn = button(inner, "Giriş yap", self.do_login, kind="primary", height=40)
        self.login_btn.pack(fill="x", pady=(10, 18))

        warn = ctk.CTkFrame(inner, fg_color=BG, corner_radius=8, border_width=1, border_color=BORDER)
        warn.pack(fill="x")
        ctk.CTkLabel(warn, text="Kullanıcı tokeniyle otomasyon Discord kurallarına aykırıdır; risk size "
                                "aittir. Token hiçbir yere kaydedilmez.",
                     font=F_SMALL, text_color=MUTED, wraplength=360, justify="left",
                     anchor="w").pack(padx=14, pady=12, fill="x")

    def _toggle_token(self):
        hidden = self.token_entry.cget("show") == "•"
        self.token_entry.configure(show="" if hidden else "•")
        self.toggle_btn.configure(text="Gizle" if hidden else "Göster")

    def show_login(self):
        self.main_frame.grid_forget()
        self.login_frame.grid(row=0, column=0, sticky="nsew")
        self.token_entry.focus_set()

    def do_login(self):
        token = self.token_entry.get().strip()
        if not token:
            self.login_err.configure(text="Lütfen bir token girin.")
            return
        self.login_err.configure(text="")
        self.login_btn.configure(state="disabled", text="Giriş yapılıyor...")
        self.stop.clear()
        cleaner = Cleaner(token, self.stop, log=self._log_threadsafe, progress=self._progress_threadsafe)

        def work():
            try:
                me = cleaner.login()
                self.after(0, lambda: self._login_ok(cleaner, me))
            except (requests.RequestException, ValueError) as e:
                msg = str(e)
                self.after(0, lambda: self._login_fail(msg))

        threading.Thread(target=work, daemon=True).start()

    def _login_fail(self, msg):
        self.login_btn.configure(state="normal", text="Giriş yap")
        self.login_err.configure(text=f"Giriş başarısız: {msg}")

    def _login_ok(self, cleaner, me):
        self.cleaner = cleaner
        self.login_btn.configure(state="normal", text="Giriş yap")
        self.token_entry.delete(0, "end")
        name = me.get("global_name") or me.get("username", "?")
        self.user_name.configure(text=name)
        self.user_tag.configure(text="@" + me.get("username", ""))
        self.login_frame.grid_forget()
        self.main_frame.grid(row=0, column=0, sticky="nsew")
        self._reset_state()
        self.show_page("guild")
        self.load_guilds()
        self.load_dms()

    def logout(self):
        if self.running:
            return
        self.cleaner = None
        self.token_entry.delete(0, "end")
        self.token_entry.configure(show="•")
        self.toggle_btn.configure(text="Göster")
        self.login_err.configure(text="")
        self._reset_state()
        self.show_login()

    def _reset_state(self):
        self.guilds, self.dms, self.sel_guild = [], [], None
        self.dm_vars = {}
        self.guild_search.delete(0, "end")
        self.dm_search.delete(0, "end")
        self._render_guilds()
        self._clear_channels("Soldan bir sunucu seçin.")
        self.chan_title.configure(text="Kanallar")
        self._render_dms()
        self.clear_log()
        self.progress.set(0)
        self.status_lbl.configure(text="0 / 0")
        self.target_lbl.configure(text="Hazır")

    # ================================================================ ana yerleşim
    def _build_main(self):
        self.main_frame = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(1, weight=1)

        # ---- kenar çubuğu
        sb = ctk.CTkFrame(self.main_frame, fg_color=SIDEBAR, corner_radius=0, width=220)
        sb.grid(row=0, column=0, rowspan=2, sticky="nsw")
        sb.grid_propagate(False)
        sb.pack_propagate(False)
        ctk.CTkFrame(self.main_frame, fg_color=BORDER, width=1, corner_radius=0).grid(
            row=0, column=0, rowspan=2, sticky="nse")

        ctk.CTkLabel(sb, text="Mesaj Temizleyici", font=(FONT, 16, "bold"), text_color=TEXT,
                     anchor="w").pack(fill="x", padx=20, pady=(24, 2))
        ctk.CTkLabel(sb, text="Discord araç seti", font=F_SMALL, text_color=MUTED,
                     anchor="w").pack(fill="x", padx=20, pady=(0, 20))

        self.nav = {}
        for key, label in (("guild", "◈   Sunucular"), ("dm", "✉   Direkt Mesajlar"),
                           ("settings", "⚙   Ayarlar & Filtreler"), ("log", "≡   Kayıt")):
            row = ctk.CTkFrame(sb, fg_color="transparent", height=40)
            row.pack(fill="x", padx=10, pady=2)
            ind = ctk.CTkFrame(row, fg_color="transparent", width=3, height=22, corner_radius=2)
            ind.pack(side="left", padx=(0, 4))
            b = ctk.CTkButton(row, text=label, anchor="w", height=38, corner_radius=8, font=(FONT, 13),
                              fg_color="transparent", hover_color=HOVER, text_color=MUTED,
                              command=lambda k=key: self.show_page(k))
            b.pack(side="left", fill="x", expand=True)
            self.nav[key] = (b, ind)

        # kullanıcı kartı
        uc = ctk.CTkFrame(sb, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDER)
        uc.pack(side="bottom", fill="x", padx=12, pady=14)
        info = ctk.CTkFrame(uc, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, padx=(12, 4), pady=10)
        self.user_name = ctk.CTkLabel(info, text="-", font=(FONT, 13, "bold"), text_color=TEXT, anchor="w")
        self.user_name.pack(fill="x")
        self.user_tag = ctk.CTkLabel(info, text="", font=F_SMALL, text_color=MUTED, anchor="w")
        self.user_tag.pack(fill="x")
        self.logout_btn = button(uc, "Çıkış", self.logout, kind="ghost", width=56, height=30)
        self.logout_btn.pack(side="right", padx=8)

        # ---- içerik
        self.content = ctk.CTkFrame(self.main_frame, fg_color=BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew", padx=28, pady=(24, 12))
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.pages = {
            "guild": self._build_guild_page(),
            "dm": self._build_dm_page(),
            "settings": self._build_settings_page(),
            "log": self._build_log_page(),
        }
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew")

        self._build_bottom_bar()

    def _page(self, title, subtitle):
        p = ctk.CTkFrame(self.content, fg_color=BG, corner_radius=0)
        ctk.CTkLabel(p, text=title, font=F_TITLE, text_color=TEXT, anchor="w").pack(fill="x")
        ctk.CTkLabel(p, text=subtitle, font=F_SUB, text_color=MUTED, anchor="w").pack(fill="x", pady=(2, 18))
        return p

    def show_page(self, key):
        if key in ("guild", "dm") and not self.running:
            self.mode = key
        for k, (b, ind) in self.nav.items():
            active = k == key
            b.configure(fg_color=BORDER if active else "transparent", text_color=TEXT if active else MUTED)
            ind.configure(fg_color=ACCENT if active else "transparent")
        self.pages[key].tkraise()
        self._update_mode_hint()

    def _update_mode_hint(self):
        self.mode_lbl.configure(text="Kapsam: Sunucu" if self.mode == "guild" else "Kapsam: Direkt Mesajlar")

    # ================================================================ alt çubuk
    def _build_bottom_bar(self):
        bar = ctk.CTkFrame(self.main_frame, fg_color=SIDEBAR, corner_radius=0, height=76,
                           border_width=0)
        bar.grid(row=1, column=1, sticky="ew")
        ctk.CTkFrame(bar, fg_color=BORDER, height=1, corner_radius=0).pack(side="top", fill="x")
        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=28, pady=14)
        inner.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=(0, 20))
        top.grid_columnconfigure(0, weight=1)
        self.target_lbl = ctk.CTkLabel(top, text="Hazır", font=(FONT, 12, "bold"), text_color=TEXT, anchor="w")
        self.target_lbl.grid(row=0, column=0, sticky="w")
        self.mode_lbl = ctk.CTkLabel(top, text="", font=F_SMALL, text_color=MUTED, anchor="e")
        self.mode_lbl.grid(row=0, column=1, sticky="e", padx=(0, 14))
        self.status_lbl = ctk.CTkLabel(top, text="0 / 0", font=(FONT, 12), text_color=MUTED, anchor="e")
        self.status_lbl.grid(row=0, column=2, sticky="e")
        self.progress = ctk.CTkProgressBar(top, height=6, corner_radius=3, fg_color=BORDER,
                                           progress_color=ACCENT)
        self.progress.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        self.progress.set(0)

        self.start_btn = button(inner, "Başlat", self.start, kind="danger", width=110, height=38)
        self.start_btn.grid(row=0, column=1, padx=(0, 8))
        self.stop_btn = button(inner, "Durdur", self.do_stop, kind="secondary", width=100, height=38,
                               state="disabled")
        self.stop_btn.grid(row=0, column=2)

    # ================================================================ sunucular
    def _build_guild_page(self):
        p = self._page("Sunucular", "Bir sunucu seçin; tüm sunucuyu veya belirli kanalları temizleyin.")
        body = ctk.CTkFrame(p, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=2, uniform="g")
        body.grid_columnconfigure(1, weight=3, uniform="g")

        left = card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        hdr = ctk.CTkFrame(left, fg_color="transparent")
        hdr.pack(fill="x", padx=18, pady=(16, 10))
        ctk.CTkLabel(hdr, text="Sunucu listesi", font=F_H, text_color=TEXT, anchor="w").pack(side="left")
        self.guild_count = ctk.CTkLabel(hdr, text="", font=F_SMALL, text_color=MUTED)
        self.guild_count.pack(side="right")
        self.guild_search = entry(left, placeholder_text="Sunucu ara...")
        self.guild_search.pack(fill="x", padx=18)
        self.guild_search.bind("<KeyRelease>", lambda e: self._render_guilds())
        self.guild_list = scroll(left)
        self.guild_list.pack(fill="both", expand=True, padx=8, pady=(10, 12))

        right = card(body)
        right.grid(row=0, column=1, sticky="nsew")
        self.chan_title = ctk.CTkLabel(right, text="Kanallar", font=F_H, text_color=TEXT, anchor="w")
        self.chan_title.pack(fill="x", padx=18, pady=(16, 10))
        self.all_guild_var = ctk.BooleanVar(value=True)
        self.all_guild_box = checkbox(right, "Tüm sunucu", self.all_guild_var, command=self._sync_chan_state)
        self.all_guild_box.pack(fill="x", padx=18, pady=(0, 10))
        ctk.CTkFrame(right, fg_color=BORDER, height=1, corner_radius=0).pack(fill="x", padx=18)
        self.chan_list = scroll(right)
        self.chan_list.pack(fill="both", expand=True, padx=8, pady=(8, 12))
        return p

    def load_guilds(self):
        self._placeholder(self.guild_list, "Sunucular yükleniyor...")
        cleaner = self.cleaner

        def work():
            try:
                gs = sorted(cleaner.guilds(), key=lambda g: g.get("name", "").lower())
                self.after(0, lambda: self._guilds_loaded(cleaner, gs))
            except (requests.RequestException, ValueError, AttributeError, TypeError) as e:
                msg = str(e)
                self.after(0, lambda: self._placeholder(self.guild_list, f"Sunucular alınamadı: {msg}", DANGER))

        threading.Thread(target=work, daemon=True).start()

    def _guilds_loaded(self, cleaner, gs):
        if cleaner is not self.cleaner:
            return
        self.guilds = gs
        self._render_guilds()

    def _placeholder(self, parent, text, color=MUTED):
        for w in parent.winfo_children():
            w.destroy()
        ctk.CTkLabel(parent, text=text, font=F_BODY, text_color=color, wraplength=300,
                     justify="left", anchor="w").pack(fill="x", padx=10, pady=10)

    def _render_guilds(self):
        for w in self.guild_list.winfo_children():
            w.destroy()
        self.guild_btns = {}
        q = self.guild_search.get().strip().lower()
        shown = [g for g in self.guilds if q in g.get("name", "").lower()]
        self.guild_count.configure(text=f"{len(shown)} / {len(self.guilds)}" if self.guilds else "")
        if not shown:
            if self.guilds:
                self._placeholder(self.guild_list, "Eşleşen sunucu yok.")
            return
        state = "disabled" if self.running else "normal"
        for g in shown:
            sel = self.sel_guild is not None and self.sel_guild["id"] == g["id"]
            b = ctk.CTkButton(self.guild_list, text=g.get("name", "?"), anchor="w", height=34, corner_radius=8,
                              font=F_BODY, fg_color=BORDER if sel else "transparent", hover_color=HOVER,
                              text_color=TEXT if sel else "#d4d4d8", text_color_disabled="#71717a",
                              state=state, command=lambda gg=g: self.select_guild(gg))
            b.pack(fill="x", padx=4, pady=1)
            self.guild_btns[g["id"]] = b

    def select_guild(self, g):
        if self.running:
            return
        self.sel_guild = g
        for gid, b in self.guild_btns.items():
            sel = gid == g["id"]
            b.configure(fg_color=BORDER if sel else "transparent", text_color=TEXT if sel else "#d4d4d8")
        self.chan_title.configure(text=g.get("name", "Kanallar"))
        self.all_guild_var.set(True)
        self._clear_channels("Kanallar yükleniyor...")
        self._chan_req += 1
        req, cleaner = self._chan_req, self.cleaner

        def work():
            try:
                chans = cleaner.channels(g["id"])
                self.after(0, lambda: self._channels_loaded(req, chans))
            except (requests.RequestException, ValueError, AttributeError, TypeError) as e:
                msg = str(e)
                self.after(0, lambda: req == self._chan_req and
                           self._clear_channels(f"Kanallar alınamadı: {msg}", DANGER))

        threading.Thread(target=work, daemon=True).start()

    def _clear_channels(self, text=None, color=MUTED):
        self.chan_vars, self.chan_boxes = {}, []
        if text:
            self._placeholder(self.chan_list, text, color)
        else:
            for w in self.chan_list.winfo_children():
                w.destroy()

    def _channels_loaded(self, req, chans):
        if req != self._chan_req:
            return
        self._clear_channels()
        if not chans:
            self._placeholder(self.chan_list, "Erişilebilir kanal bulunamadı.")
            return
        for c in chans:
            var = ctk.BooleanVar(value=False)
            prefix = {2: "◦ ", 15: "▤ "}.get(c.get("type"), "# ")
            box = checkbox(self.chan_list, prefix + c.get("name", "?"), var)
            box.pack(fill="x", padx=10, pady=4)
            self.chan_vars[c["id"]] = (var, c)
            self.chan_boxes.append(box)
        self._sync_chan_state()

    def _sync_chan_state(self):
        st = "disabled" if (self.all_guild_var.get() or self.running) else "normal"
        for b in self.chan_boxes:
            b.configure(state=st)

    # ================================================================ DM
    def _build_dm_page(self):
        p = self._page("Direkt Mesajlar", "Temizlenecek birebir ve grup sohbetlerini seçin.")
        c = card(p)
        c.pack(fill="both", expand=True)

        tools = ctk.CTkFrame(c, fg_color="transparent")
        tools.pack(fill="x", padx=18, pady=(16, 10))
        self.dm_search = entry(tools, placeholder_text="Sohbet ara...", width=260)
        self.dm_search.pack(side="left")
        self.dm_search.bind("<KeyRelease>", lambda e: self._render_dms())
        self.dm_count = ctk.CTkLabel(tools, text="", font=F_SMALL, text_color=MUTED)
        self.dm_count.pack(side="left", padx=14)
        self.dm_none_btn = button(tools, "Seçimi kaldır", lambda: self._dm_select(False), width=120)
        self.dm_none_btn.pack(side="right")
        self.dm_all_btn = button(tools, "Tümünü seç", lambda: self._dm_select(True), width=110)
        self.dm_all_btn.pack(side="right", padx=(0, 8))

        ctk.CTkFrame(c, fg_color=BORDER, height=1, corner_radius=0).pack(fill="x", padx=18)
        self.dm_list = scroll(c)
        self.dm_list.pack(fill="both", expand=True, padx=8, pady=8)
        ctk.CTkFrame(c, fg_color=BORDER, height=1, corner_radius=0).pack(fill="x", padx=18)

        self.close_dm_var = ctk.BooleanVar(value=False)
        switch(c, "Temizledikten sonra DM'yi kapat", self.close_dm_var).pack(anchor="w", padx=18, pady=14)
        return p

    def load_dms(self):
        self._placeholder(self.dm_list, "Sohbetler yükleniyor...")
        cleaner = self.cleaner

        def work():
            try:
                ds = cleaner.dms()
                self.after(0, lambda: self._dms_loaded(cleaner, ds))
            except (requests.RequestException, ValueError, AttributeError, TypeError, KeyError) as e:
                msg = str(e)
                self.after(0, lambda: self._placeholder(self.dm_list, f"Sohbetler alınamadı: {msg}", DANGER))

        threading.Thread(target=work, daemon=True).start()

    def _dms_loaded(self, cleaner, ds):
        if cleaner is not self.cleaner:
            return
        self.dms = ds
        old = self.dm_vars
        self.dm_vars = {d["id"]: old.get(d["id"]) or ctk.BooleanVar(value=False) for d in ds}
        self._render_dms()

    def _visible_dms(self):
        q = self.dm_search.get().strip().lower()
        return [d for d in self.dms if q in d["name"].lower()]

    def _render_dms(self):
        for w in self.dm_list.winfo_children():
            w.destroy()
        self.dm_boxes = []
        shown = self._visible_dms()
        self.dm_count.configure(text=f"{len(shown)} sohbet" if self.dms else "")
        if not shown:
            if self.dms:
                self._placeholder(self.dm_list, "Eşleşen sohbet yok.")
            return
        state = "disabled" if self.running else "normal"
        for d in shown:
            row = ctk.CTkFrame(self.dm_list, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=3)
            box = checkbox(row, d["name"], self.dm_vars[d["id"]])
            box.configure(state=state)
            box.pack(side="left")
            self.dm_boxes.append(box)
            if d.get("type") == 3:
                ctk.CTkLabel(row, text="Grup", font=(FONT, 10, "bold"), text_color=MUTED, fg_color=BORDER,
                             corner_radius=6, height=18, width=40).pack(side="left", padx=8)

    def _dm_select(self, value):
        if self.running:
            return
        for d in self._visible_dms():
            self.dm_vars[d["id"]].set(value)

    # ================================================================ ayarlar
    def _build_settings_page(self):
        p = self._page("Ayarlar & Filtreler", "Silme hızı, mesaj filtreleri ve güvenlik seçenekleri.")
        body = ctk.CTkFrame(p, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure((0, 1), weight=1, uniform="s")

        def section(r, col, title, desc):
            c = card(body)
            c.grid(row=r, column=col, sticky="nsew", padx=(0, 14) if col == 0 else 0, pady=(0, 14))
            ctk.CTkLabel(c, text=title, font=F_H, text_color=TEXT, anchor="w").pack(fill="x", padx=20, pady=(16, 0))
            ctk.CTkLabel(c, text=desc, font=F_SMALL, text_color=MUTED, anchor="w").pack(fill="x", padx=20,
                                                                                       pady=(2, 12))
            return c

        # hız
        c = section(0, 0, "Gecikme", "Her silme arasında beklenecek süre.")
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 18))
        self.delay_var = ctk.DoubleVar(value=1.2)
        self.delay_lbl = ctk.CTkLabel(row, text="1.2 sn", font=(FONT, 13, "bold"), text_color=TEXT, width=56)
        self.delay_lbl.pack(side="right")
        ctk.CTkSlider(row, from_=0.8, to=5.0, number_of_steps=42, variable=self.delay_var,
                      command=lambda v: self.delay_lbl.configure(text=f"{float(v):.1f} sn"),
                      progress_color=ACCENT, button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                      fg_color=BORDER).pack(side="left", fill="x", expand=True, padx=(0, 12))

        # içerik
        c = section(0, 1, "İçerik filtresi", "Yalnızca bu ifadeyi içeren mesajlar.")
        self.contains_entry = entry(c, placeholder_text="İçerir (boş: tümü)")
        self.contains_entry.pack(fill="x", padx=20, pady=(0, 18))

        # tarih
        c = section(1, 0, "Tarih aralığı", "Boş bırakılırsa sınır uygulanmaz. Bitiş günü dahildir.")
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 18))
        self.after_entry = entry(row, placeholder_text="Başlangıç (GG.AA.YYYY)")
        self.after_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.before_entry = entry(row, placeholder_text="Bitiş (GG.AA.YYYY)")
        self.before_entry.pack(side="left", fill="x", expand=True)

        # tür
        c = section(1, 1, "Tür", "Mesajın içerdiği öğeye göre filtrele.")
        self.has_seg = ctk.CTkSegmentedButton(c, values=list(HAS_MAP), font=F_BODY, height=34,
                                              fg_color=BG, selected_color=ACCENT,
                                              selected_hover_color=ACCENT_HOVER, unselected_color=BG,
                                              unselected_hover_color=HOVER, text_color=TEXT, corner_radius=8)
        self.has_seg.set("Hepsi")
        self.has_seg.pack(fill="x", padx=20, pady=(0, 18))

        # güvenlik
        c = card(body)
        c.grid(row=2, column=0, columnspan=2, sticky="nsew")
        ctk.CTkLabel(c, text="Güvenlik", font=F_H, text_color=TEXT, anchor="w").pack(fill="x", padx=20, pady=(16, 0))
        ctk.CTkLabel(c, text="Gerçek silmeden önce sonuçları kontrol edin veya yedek alın.", font=F_SMALL,
                     text_color=MUTED, anchor="w").pack(fill="x", padx=20, pady=(2, 12))
        self.dry_var = ctk.BooleanVar(value=False)
        switch(c, "Deneme modu (silmeden listele)", self.dry_var).pack(anchor="w", padx=20, pady=(0, 10))
        self.backup_var = ctk.BooleanVar(value=False)
        switch(c, "Silmeden önce JSON yedeği al", self.backup_var).pack(anchor="w", padx=20, pady=(0, 18))
        return p

    # ================================================================ kayıt
    def _build_log_page(self):
        p = self._page("Kayıt", "İşlem geçmişi ve anlık istatistikler.")
        stats = ctk.CTkFrame(p, fg_color="transparent")
        stats.pack(fill="x", pady=(0, 14))
        stats.grid_columnconfigure((0, 1, 2), weight=1, uniform="st")
        self.stat_lbls = {}
        for i, (key, title) in enumerate((("del", "Silinen"), ("skip", "Atlanan"), ("tgt", "Hedef"))):
            c = card(stats)
            c.grid(row=0, column=i, sticky="ew", padx=(0, 14) if i < 2 else 0)
            ctk.CTkLabel(c, text=title, font=(FONT, 12), text_color=MUTED, anchor="w").pack(fill="x", padx=20,
                                                                                           pady=(14, 0))
            lbl = ctk.CTkLabel(c, text="0", font=(FONT, 26, "bold"), text_color=TEXT, anchor="w")
            lbl.pack(fill="x", padx=20, pady=(0, 14))
            self.stat_lbls[key] = lbl

        c = card(p)
        c.pack(fill="both", expand=True)
        hdr = ctk.CTkFrame(c, fg_color="transparent")
        hdr.pack(fill="x", padx=18, pady=(14, 8))
        ctk.CTkLabel(hdr, text="Çıktı", font=F_H, text_color=TEXT).pack(side="left")
        button(hdr, "Temizle", self.clear_log, kind="secondary", width=90, height=30).pack(side="right")
        self.log_box = ctk.CTkTextbox(c, font=("Consolas", 12), fg_color=BG, text_color="#d4d4d8",
                                      border_width=1, border_color=BORDER, corner_radius=8, wrap="word",
                                      scrollbar_button_color=BORDER)
        self.log_box.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        self.log_box.configure(state="disabled")
        return p

    def clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        self.stat_del = self.stat_skip = 0
        self.stat_lbls["del"].configure(text="0")
        self.stat_lbls["skip"].configure(text="0")
        self.stat_lbls["tgt"].configure(text="0")

    # ================================================================ geri çağrılar
    def _log_threadsafe(self, msg):
        self.after(0, lambda: self.log(msg))

    def _progress_threadsafe(self, done, total):
        self.after(0, lambda: self.set_progress(done, total))

    def log(self, msg):
        msg = str(msg)
        if msg.startswith("Silindi"):
            self.stat_del += 1
            self.stat_lbls["del"].configure(text=str(self.stat_del))
        elif msg.startswith("Atlandı"):
            self.stat_skip += 1
            self.stat_lbls["skip"].configure(text=str(self.stat_skip))
        elif msg.startswith("▶ "):
            self.target_lbl.configure(text=msg[2:])
        self.log_box.configure(state="normal")
        self.log_box.insert("end", datetime.now().strftime("%H:%M:%S ") + msg + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def set_progress(self, done, total):
        total = total or 0
        self.status_lbl.configure(text=f"{done} / {total}")
        self.progress.set(min(1.0, done / total) if total else 0)

    # ================================================================ çalıştırma
    def _parse_date(self, widget, label):
        s = widget.get().strip()
        if not s:
            return None
        try:
            return datetime.strptime(s, "%d.%m.%Y")
        except ValueError:
            raise ValueError(f"{label} tarihi geçersiz: \"{s}\". Biçim GG.AA.YYYY olmalı.")

    def _build_targets(self):
        if self.mode == "guild":
            g = self.sel_guild
            if g is None:
                return []
            gname = g.get("name", "?")
            if self.all_guild_var.get():
                return [{"kind": "guild", "guild_id": g["id"], "channel_id": None, "label": gname}]
            return [{"kind": "guild", "guild_id": g["id"], "channel_id": cid,
                     "label": f"{gname} / #{c.get('name', '?')}"}
                    for cid, (var, c) in self.chan_vars.items() if var.get()]
        return [{"kind": "dm", "channel_id": d["id"], "label": f"DM: {d['name']}"}
                for d in self.dms if self.dm_vars.get(d["id"]) and self.dm_vars[d["id"]].get()]

    def start(self):
        if self.running or self.cleaner is None:
            return
        targets = self._build_targets()
        if not targets:
            messagebox.showwarning("Seçim yok", "Sunucular veya Direkt Mesajlar sayfasından en az bir hedef seçin.",
                                   parent=self)
            return
        try:
            after = self._parse_date(self.after_entry, "Başlangıç")
            before = self._parse_date(self.before_entry, "Bitiş")
        except ValueError as e:
            messagebox.showerror("Geçersiz tarih", str(e), parent=self)
            return
        if before:
            before += timedelta(days=1)
        if after and before and after >= before:
            messagebox.showerror("Geçersiz tarih", "Başlangıç tarihi bitiş tarihinden sonra olamaz.", parent=self)
            return

        dry = self.dry_var.get()
        backup_path = None
        if self.backup_var.get():
            backup_path = filedialog.asksaveasfilename(
                parent=self, title="Yedek dosyası", defaultextension=".json",
                filetypes=[("JSON", "*.json")],
                initialfile=f"yedek_{datetime.now():%Y%m%d_%H%M%S}.json")
            if not backup_path:
                return
        if not dry and not messagebox.askyesno(
                "Onay", f"{len(targets)} hedefteki mesajlarınız kalıcı olarak silinecek.\nDevam edilsin mi?",
                parent=self):
            return

        opts = dict(delay=round(self.delay_var.get(), 1), contains=self.contains_entry.get().strip(), dry=dry,
                    after=after, before=before, has=HAS_MAP[self.has_seg.get()], backup_path=backup_path)
        mode = self.mode
        close_ids = [t["channel_id"] for t in targets] if mode == "dm" and self.close_dm_var.get() else []

        self.stop.clear()
        self.stat_del = self.stat_skip = 0
        self.stat_lbls["del"].configure(text="0")
        self.stat_lbls["skip"].configure(text="0")
        self.stat_lbls["tgt"].configure(text=str(len(targets)))
        self.set_progress(0, 0)
        self._set_running(True)
        self.show_page("log")
        self.log(f"Başlatıldı: {len(targets)} hedef" + (" (deneme modu)" if dry else ""))
        cleaner = self.cleaner

        def work():
            try:
                cleaner.clean(targets, **opts)
                if close_ids and not dry and not self.stop.is_set():
                    for cid in close_ids:
                        if self.stop.is_set():
                            break
                        ok = cleaner.close_dm(cid)
                        self._log_threadsafe(f"DM kapatıldı: {cid}" if ok else f"DM kapatılamadı: {cid}")
                    self.after(0, self.load_dms)
            except (requests.RequestException, ValueError, OSError) as e:
                self._log_threadsafe(f"Hata: {e}")
            finally:
                self.after(0, self._finish)

        threading.Thread(target=work, daemon=True).start()

    def do_stop(self):
        if self.running:
            self.stop.set()
            self.stop_btn.configure(state="disabled", text="Durduruluyor")
            self.log("Durdurma istendi...")

    def _finish(self):
        self._set_running(False)
        self.target_lbl.configure(text="Durduruldu" if self.stop.is_set() else "Tamamlandı")

    def _set_running(self, running):
        self.running = running
        st = "disabled" if running else "normal"
        self.start_btn.configure(state=st)
        self.stop_btn.configure(state="normal" if running else "disabled", text="Durdur")
        self.logout_btn.configure(state=st)
        for w in (self.guild_search, self.dm_search, self.dm_all_btn, self.dm_none_btn, self.all_guild_box):
            w.configure(state=st)
        for b in self.guild_btns.values():
            b.configure(state=st)
        for b in self.dm_boxes:
            b.configure(state=st)
        self._sync_chan_state()


if __name__ == "__main__":
    App().mainloop()
