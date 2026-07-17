import tkinter as tk
from tkinter import messagebox, filedialog
import random
import threading
import json
import os
from PIL import Image, ImageTk

from solveur import resoudre_taquin

# ══════════════════════════════════════════════════════════════════════════════
# PALETTE
# ══════════════════════════════════════════════════════════════════════════════
BG        = "#0d0d0f"
SURFACE   = "#161618"
SURFACE2  = "#1e1e22"
BORDER    = "#2a2a2e"
ACCENT    = "#c8ff00"
ACCENT2   = "#00e5ff"
TEXT      = "#f0f0ef"
MUTED     = "#888884"
DANGER    = "#ff4d4d"
JOKER     = "#ff9900"
SUCCESS   = "#c8ff00"

TILE_BG       = SURFACE2
TILE_HOVER_BG = "#2c2c32"
EMPTY_BG      = SURFACE

FONT_BTN    = ("Helvetica", 11, "bold")
FONT_TILE   = ("Helvetica", 20, "bold")
FONT_TILE_S = ("Helvetica", 14, "bold")
FONT_TILE_XS= ("Helvetica", 10, "bold")
FONT_STAT   = ("Helvetica", 11, "bold")
FONT_LABEL  = ("Helvetica", 9)
FONT_INPUT  = ("Helvetica", 11)

DB_FILE = "taquin_users.json"

# ══════════════════════════════════════════════════════════════════════════════
# BASE DE DONNÉES LOCALE (JSON)
# ══════════════════════════════════════════════════════════════════════════════
def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)

# ══════════════════════════════════════════════════════════════════════════════
# HELPERS PLATEAU
# ══════════════════════════════════════════════════════════════════════════════
def generer_plateau_resolvable(taille):
    while True:
        perm = list(range(taille * taille))
        random.shuffle(perm)
        if est_resolvable(perm, taille):
            return perm

def est_resolvable(etat, taille):
    inversions = 0
    flat = [x for x in etat if x != 0]
    for i in range(len(flat)):
        for j in range(i + 1, len(flat)):
            if flat[i] > flat[j]:
                inversions += 1
    if taille % 2 == 1:
        return inversions % 2 == 0
    else:
        ligne_vide = etat.index(0) // taille
        ligne_bas  = taille - ligne_vide
        if ligne_bas % 2 == 0:
            return inversions % 2 == 1
        else:
            return inversions % 2 == 0

def score_calcul(moves, secs, taille):
    base = {3: 1000, 4: 3000, 5: 8000}.get(taille, 1000)
    return max(0, base - moves * 5 - secs * 2)

# ══════════════════════════════════════════════════════════════════════════════
# APPLICATION
# ══════════════════════════════════════════════════════════════════════════════
class TaquinApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TAQUIN")
        self.configure(bg=BG)
        self.minsize(780, 600)
        self.resizable(True, True)

        # Utilisateur
        self.db           = load_db()
        self.current_user = None

        # Paramètres de partie
        self.taille       = 3
        self.heuristique  = "manhattan"
        self.image_path   = None

        # État de partie
        self.board        = []
        self.solution     = []
        self.sol_index    = 0
        self.moves        = 0
        self.jokers       = 3
        self.timer_secs   = 0
        self.timer_job    = None
        self.hint_idx     = None
        self.solving         = False
        self.solved          = False
        self.used_auto_solve = False
        self.auto_job        = None
        self._tile_imgs      = {}

        self._build_splash()

    # ══════════════════════════════════════════════════════════════════════════
    # UI HELPERS
    # ══════════════════════════════════════════════════════════════════════════
    def _clear(self):
        for w in self.winfo_children():
            w.destroy()
        self._tile_imgs = {}

    def _btn(self, parent, text, cmd, style="primary", width=None, pady=8, padx=20):
        colors = {
            "primary": (ACCENT,   "#0d0d0f"),
            "ghost":   (SURFACE2, TEXT),
            "danger":  (DANGER,   "white"),
            "joker":   (JOKER,    "#0d0d0f"),
            "success": (SUCCESS,  "#0d0d0f"),
        }
        bg, fg = colors.get(style, (ACCENT, "#0d0d0f"))
        kw = dict(text=text, command=cmd, bg=bg, fg=fg,
                  font=FONT_BTN, relief="flat", cursor="hand2",
                  padx=padx, pady=pady, bd=0,
                  activebackground=bg, activeforeground=fg)
        if width:
            kw["width"] = width
        return tk.Button(parent, **kw)

    def _frame(self, parent, bg=BG, padx=0, pady=0):
        return tk.Frame(parent, bg=bg, padx=padx, pady=pady)

    def _entry(self, parent, show=None, width=28):
        e = tk.Entry(parent, font=FONT_INPUT, bg=SURFACE2, fg=TEXT,
                     insertbackground=TEXT, relief="flat",
                     highlightbackground=BORDER, highlightthickness=1,
                     width=width)
        if show:
            e.configure(show=show)
        return e

    def _section_label(self, parent, text, bg=SURFACE):
        tk.Label(parent, text=text, font=("Helvetica", 8),
                 fg=MUTED, bg=bg).pack(anchor="w", pady=(10, 3))

    # ══════════════════════════════════════════════════════════════════════════
    # ÉCRAN SPLASH
    # ══════════════════════════════════════════════════════════════════════════
    def _build_splash(self):
        self._stop_timer()
        self._clear()
        self.current_user = None

        c = self._frame(self, bg=BG)
        c.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(c, text="TAQUIN", font=("Helvetica", 72, "bold"),
                 fg=ACCENT, bg=BG).pack()
        tk.Label(c, text="P U Z Z L E   ·   S T R A T É G I E   ·   T E M P S",
                 font=FONT_LABEL, fg=MUTED, bg=BG).pack(pady=(4, 44))

        self._btn(c, "Se connecter / S'inscrire",
                  self._build_auth, "primary", width=26).pack(pady=6)
        self._btn(c, "Jouer en invité",
                  self._play_guest, "ghost", width=26).pack(pady=6)
        self._btn(c, "Quitter", self.destroy, "ghost", width=26).pack(pady=6)

    def _play_guest(self):
        self.current_user = None
        self._build_setup()

    # ══════════════════════════════════════════════════════════════════════════
    # ÉCRAN AUTH
    # ══════════════════════════════════════════════════════════════════════════
    def _build_auth(self, tab="login"):
        self._clear()

        hdr = self._frame(self, bg=BG, padx=30, pady=18)
        hdr.pack(fill="x")
        tk.Label(hdr, text="TAQUIN", font=("Helvetica", 16, "bold"),
                 fg=ACCENT, bg=BG).pack(side="left")
        self._btn(hdr, "← Accueil", self._build_splash, "ghost", pady=5
                  ).pack(side="right")

        # Card
        outer = tk.Frame(self, bg=SURFACE,
                         highlightbackground=BORDER, highlightthickness=1)
        outer.place(relx=0.5, rely=0.5, anchor="center", width=430)
        inner = self._frame(outer, bg=SURFACE, padx=32, pady=30)
        inner.pack(fill="both", expand=True)

        tk.Label(inner, text="Bienvenue ",
                 font=("Helvetica", 20, "bold"), fg=TEXT, bg=SURFACE
                 ).pack(anchor="w", pady=(0, 16))

        # Onglets
        tab_bg = tk.Frame(inner, bg=BORDER, highlightthickness=0)
        tab_bg.pack(fill="x", pady=(0, 16))

        self._cur_tab = tab
        self._tab_login_btn = tk.Button(
            tab_bg, text="Connexion", font=FONT_LABEL, relief="flat",
            cursor="hand2", bd=0, pady=8,
            command=lambda: self._switch_tab("login", form_frame, submit_btn, err_lbl))
        self._tab_login_btn.pack(side="left", expand=True, fill="x")
        self._tab_reg_btn = tk.Button(
            tab_bg, text="Inscription", font=FONT_LABEL, relief="flat",
            cursor="hand2", bd=0, pady=8,
            command=lambda: self._switch_tab("register", form_frame, submit_btn, err_lbl))
        self._tab_reg_btn.pack(side="left", expand=True, fill="x")
        self._refresh_tabs()

        # Formulaire
        form_frame = self._frame(inner, bg=SURFACE)
        form_frame.pack(fill="x")

        tk.Label(form_frame, text="Nom d'utilisateur",
                 font=FONT_LABEL, fg=MUTED, bg=SURFACE).pack(anchor="w", pady=(6, 2))
        self._e_user = self._entry(form_frame)
        self._e_user.pack(fill="x", ipady=6)

        tk.Label(form_frame, text="Mot de passe",
                 font=FONT_LABEL, fg=MUTED, bg=SURFACE).pack(anchor="w", pady=(8, 2))
        self._e_pass = self._entry(form_frame, show="•")
        self._e_pass.pack(fill="x", ipady=6)

        self._lbl_pass2 = tk.Label(form_frame, text="Confirmer le mot de passe",
                                   font=FONT_LABEL, fg=MUTED, bg=SURFACE)
        self._e_pass2   = self._entry(form_frame, show="•")

        err_lbl = tk.Label(inner, text="", font=FONT_LABEL, fg=DANGER, bg=SURFACE)
        err_lbl.pack(anchor="w", pady=(6, 0))
        self._auth_err = err_lbl

        submit_btn = self._btn(inner, "", None, "primary")
        submit_btn.pack(fill="x", pady=(8, 4))
        self._auth_submit = submit_btn

        self._btn(inner, "Jouer en invité", self._play_guest, "ghost"
                  ).pack(fill="x")

        # Appliquer le tab initial
        self._switch_tab(tab, form_frame, submit_btn, err_lbl)
        self._e_user.focus()

    def _refresh_tabs(self):
        t = self._cur_tab
        self._tab_login_btn.configure(
            bg=SURFACE2 if t == "login" else SURFACE,
            fg=TEXT if t == "login" else MUTED)
        self._tab_reg_btn.configure(
            bg=SURFACE2 if t == "register" else SURFACE,
            fg=TEXT if t == "register" else MUTED)

    def _switch_tab(self, tab, form_frame, submit_btn, err_lbl):
        self._cur_tab = tab
        self._refresh_tabs()
        err_lbl.configure(text="")
        if tab == "login":
            self._lbl_pass2.pack_forget()
            self._e_pass2.pack_forget()
            submit_btn.configure(text="Se connecter",
                                 command=self._do_login)
        else:
            self._lbl_pass2.pack(anchor="w", pady=(8, 2), in_=form_frame)
            self._e_pass2.pack(fill="x", in_=form_frame, ipady=6)
            submit_btn.configure(text="Créer le compte",
                                 command=self._do_register)

    def _do_login(self):
        u = self._e_user.get().strip()
        p = self._e_pass.get()
        if not u or not p:
            self._auth_err.configure(text="Remplis tous les champs.")
            return
        if u not in self.db or self.db[u]["password"] != p:
            self._auth_err.configure(text="Identifiants incorrects.")
            return
        self.current_user = u
        self._build_setup()

    def _do_register(self):
        u  = self._e_user.get().strip()
        p  = self._e_pass.get()
        p2 = self._e_pass2.get()
        if not u or not p:
            self._auth_err.configure(text="Remplis tous les champs.")
            return
        if p != p2:
            self._auth_err.configure(text="Les mots de passe ne correspondent pas.")
            return
        if u in self.db:
            self._auth_err.configure(text="Ce nom est déjà pris.")
            return
        self.db[u] = {"password": p, "best_scores": {}, "saved_game": None}
        save_db(self.db)
        self.current_user = u
        self._build_setup()

    # ══════════════════════════════════════════════════════════════════════════
    # ÉCRAN SETUP
    # ══════════════════════════════════════════════════════════════════════════
    def _build_setup(self):
        self._clear()

        # Header
        hdr = self._frame(self, bg=BG, padx=30, pady=16)
        hdr.pack(fill="x")
        tk.Label(hdr, text="TAQUIN", font=("Helvetica", 16, "bold"),
                 fg=ACCENT, bg=BG).pack(side="left")
        if self.current_user:
            tk.Label(hdr, text=f" {self.current_user}",
                     font=FONT_LABEL, fg=MUTED, bg=BG).pack(side="left", padx=14)
            self._btn(hdr, "Déconnexion", self._build_splash, "ghost", pady=5
                      ).pack(side="right")
        else:
            self._btn(hdr, "← Accueil", self._build_splash, "ghost", pady=5
                      ).pack(side="right")

        # Scrollable container
        container = self._frame(self, bg=BG)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)

        outer = tk.Frame(canvas, bg=SURFACE,
                         highlightbackground=BORDER, highlightthickness=1)
        inner = self._frame(outer, bg=SURFACE, padx=30, pady=26)
        inner.pack(fill="both", expand=True)

        win_id = canvas.create_window(0, 0, anchor="n", window=outer)

        def _on_conf(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_resize(e):
            w = min(e.width - 60, 500)
            canvas.itemconfig(win_id, width=w)
            canvas.coords(win_id, e.width // 2, 16)

        outer.bind("<Configure>", _on_conf)
        canvas.bind("<Configure>", _on_resize)

        tk.Label(inner, text="Nouvelle partie",
                 font=("Helvetica", 18, "bold"), fg=TEXT, bg=SURFACE
                 ).pack(anchor="w", pady=(0, 6))

        # ── Bannière partie sauvegardée ──────────────────────────────────────
        if self.current_user:
            saved = self.db.get(self.current_user, {}).get("saved_game")
            if saved:
                banner = tk.Frame(inner, bg="#1a2a00",
                                  highlightbackground="#4a7000",
                                  highlightthickness=1)
                banner.pack(fill="x", pady=(0, 12))
                bi = self._frame(banner, bg="#1a2a00", padx=14, pady=10)
                bi.pack(fill="x")
                m2, s2 = divmod(saved["timer_secs"], 60)
                tk.Label(bi, text="Partie en cours détectée",
                         font=("Helvetica", 10, "bold"), fg=ACCENT,
                         bg="#1a2a00").pack(anchor="w")
                tk.Label(bi,
                         text=f"{saved['taille']}×{saved['taille']}  ·  "
                              f"{saved['heuristique'].capitalize()}  ·  "
                              f"Temps : {m2:02d}:{s2:02d}  ·  {saved['moves']} coups",
                         font=FONT_LABEL, fg=MUTED, bg="#1a2a00").pack(anchor="w", pady=(2, 6))
                self._btn(bi, "Reprendre →", self._resume_game, "success", pady=5
                          ).pack(anchor="e")

        # ── Taille ───────────────────────────────────────────────────────────
        self._section_label(inner, "TAILLE DE LA GRILLE")
        size_row = self._frame(inner, bg=SURFACE)
        size_row.pack(fill="x", pady=(0, 4))
        self._size_cards = {}
        for s, sub in [(3, "3 × 3"), (4, "4 × 4"), (5, "5 × 5")]:
            f = tk.Frame(size_row, bg=SURFACE2,
                         highlightbackground=ACCENT if s == self.taille else BORDER,
                         highlightthickness=2, cursor="hand2")
            f.pack(side="left", expand=True, fill="x", padx=4)
            tk.Label(f, text=str(s), font=("Helvetica", 26, "bold"),
                     fg=ACCENT, bg=SURFACE2).pack(pady=(10, 0))
            tk.Label(f, text=sub, font=("Helvetica", 8),
                     fg=MUTED, bg=SURFACE2).pack(pady=(0, 10))
            for w in [f] + list(f.winfo_children()):
                w.bind("<Button-1>", lambda e, sz=s: self._select_size(sz))
            self._size_cards[s] = f

        # ── Heuristique ──────────────────────────────────────────────────────
        self._section_label(inner, "HEURISTIQUE DE RÉSOLUTION")
        heur_row = self._frame(inner, bg=SURFACE)
        heur_row.pack(fill="x", pady=(0, 4))
        self._heur_cards = {}
        for hname, hdesc in [
            ("manhattan", "Distance absolue de chaque pièce à sa position finale."),
            ("hamming",   "Compte les pièces mal placées.")
        ]:
            f = tk.Frame(heur_row, bg=SURFACE2,
                         highlightbackground=ACCENT2 if hname == self.heuristique else BORDER,
                         highlightthickness=2, cursor="hand2")
            f.pack(side="left", expand=True, fill="x", padx=4)
            tk.Label(f, text=hname.capitalize(),
                     font=("Helvetica", 11, "bold"), fg=TEXT,
                     bg=SURFACE2, anchor="w").pack(anchor="w", padx=10, pady=(10, 2))
            tk.Label(f, text=hdesc, font=("Helvetica", 8), fg=MUTED,
                     bg=SURFACE2, wraplength=160, justify="left"
                     ).pack(anchor="w", padx=10, pady=(0, 10))
            for w in [f] + list(f.winfo_children()):
                w.bind("<Button-1>", lambda e, h=hname: self._select_heur(h))
            self._heur_cards[hname] = f

        # ── Image ────────────────────────────────────────────────────────────
        self._section_label(inner, "IMAGE PERSONNALISÉE (optionnel)")
        img_zone = tk.Frame(inner, bg=SURFACE2,
                            highlightbackground=BORDER, highlightthickness=2,
                            cursor="hand2")
        img_zone.pack(fill="x", pady=(0, 4), ipady=10)
        img_zone.bind("<Button-1>", lambda e: self._pick_image())

        self._img_icon = tk.Label(img_zone, text="",
                                  font=("Helvetica", 22), bg=SURFACE2, cursor="hand2")
        self._img_icon.pack()
        self._img_icon.bind("<Button-1>", lambda e: self._pick_image())

        fname = os.path.basename(self.image_path) if self.image_path else "Clique pour choisir une photo"
        self._img_name_lbl = tk.Label(img_zone, text=fname,
                                      font=FONT_LABEL, fg=MUTED, bg=SURFACE2, cursor="hand2")
        self._img_name_lbl.pack()
        self._img_name_lbl.bind("<Button-1>", lambda e: self._pick_image())

        self._img_prev_lbl = tk.Label(img_zone, bg=SURFACE2)
        if self.image_path:
            self._show_img_preview()
            self._img_icon.configure(text="")

        img_btn_row = self._frame(inner, bg=SURFACE)
        img_btn_row.pack(fill="x", pady=(0, 4))
        self._btn(img_btn_row, "Choisir une image",
                  self._pick_image, "ghost", pady=5).pack(side="left")
        if self.image_path:
            self._btn(img_btn_row, "✕  Retirer",
                      self._clear_image, "ghost", pady=5).pack(side="right")

        # ── Meilleur score (si connecté) ──────────────────────────────────────
        if self.current_user:
            key  = str(self.taille)
            best = self.db[self.current_user].get("best_scores", {})
            bs_frame = tk.Frame(inner, bg=SURFACE2,
                                highlightbackground=BORDER, highlightthickness=1)
            bs_frame.pack(fill="x", pady=(10, 0))
            bf = self._frame(bs_frame, bg=SURFACE2, padx=14, pady=10)
            bf.pack(fill="x")
            tk.Label(bf, text="Meilleur score (grille actuelle)",
                     font=FONT_LABEL, fg=MUTED, bg=SURFACE2).pack(anchor="w")
            if key in best:
                bd = best[key]
                tk.Label(bf, text=f"{bd['score']} pts  —  {bd['moves']} coups  —  {bd['time']}",
                         font=("Helvetica", 10, "bold"), fg=ACCENT, bg=SURFACE2
                         ).pack(anchor="w", pady=(2, 0))
            else:
                tk.Label(bf, text="Aucun score enregistré pour cette taille.",
                         font=FONT_LABEL, fg=MUTED, bg=SURFACE2).pack(anchor="w")

        # ── Boutons ──────────────────────────────────────────────────────────
        btn_row = self._frame(inner, bg=SURFACE)
        btn_row.pack(fill="x", pady=(16, 4))
        self._btn(btn_row, "← Accueil", self._build_splash, "ghost"
                  ).pack(side="left")
        self._btn(btn_row, "Jouer  →", self._start_game, "primary"
                  ).pack(side="right")

    def _select_size(self, s):
        self.taille = s
        for sz, f in self._size_cards.items():
            f.configure(highlightbackground=ACCENT if sz == s else BORDER)
        # Rafraîchir le meilleur score (rebuild léger)
        self._build_setup()

    def _select_heur(self, h):
        self.heuristique = h
        for hname, f in self._heur_cards.items():
            f.configure(highlightbackground=ACCENT2 if hname == h else BORDER)

    def _pick_image(self):
        path = filedialog.askopenfilename(
            title="Choisir une image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                       ("Tous les fichiers", "*.*")])
        if not path:
            return
        self.image_path = path
        self._build_setup()

    def _show_img_preview(self):
        try:
            img = Image.open(self.image_path).convert("RGB")
            img.thumbnail((80, 80))
            ph = ImageTk.PhotoImage(img)
            self._img_prev_lbl.configure(image=ph)
            self._img_prev_lbl._ph = ph
            self._img_prev_lbl.pack(pady=4)
        except Exception:
            pass

    def _clear_image(self):
        self.image_path = None
        self._build_setup()

    # ══════════════════════════════════════════════════════════════════════════
    # CHARGEMENT DES TUILES IMAGE
    # ══════════════════════════════════════════════════════════════════════════
    def _load_tile_images(self, cell):
        self._tile_imgs = {}
        if not self.image_path:
            return
        try:
            n   = self.taille
            img = Image.open(self.image_path).convert("RGB")
            w, h = img.size
            side = min(w, h)
            img  = img.crop(((w - side) // 2, (h - side) // 2,
                             (w + side) // 2, (h + side) // 2))
            img  = img.resize((n * cell, n * cell), Image.LANCZOS)
            for val in range(1, n * n):
                r = (val - 1) // n
                c = (val - 1) % n
                tile = img.crop((c * cell, r * cell,
                                 (c + 1) * cell, (r + 1) * cell))
                ph = ImageTk.PhotoImage(tile)
                self._tile_imgs[val] = ph
        except Exception as e:
            print(f"Erreur chargement image : {e}")
            self._tile_imgs = {}

    # ══════════════════════════════════════════════════════════════════════════
    # DÉMARRAGE / REPRISE
    # ══════════════════════════════════════════════════════════════════════════
    def _start_game(self):
        self.board           = generer_plateau_resolvable(self.taille)
        self.moves           = 0
        self.jokers          = 3
        self.timer_secs      = 0
        self.solution        = []
        self.sol_index       = 0
        self.hint_idx        = None
        self.solving         = False
        self.solved          = False
        self.used_auto_solve = False
        self._build_game()

    def _resume_game(self):
        saved = self.db[self.current_user]["saved_game"]
        self.taille      = saved["taille"]
        self.heuristique = saved["heuristique"]
        self.image_path  = saved.get("image_path")
        self.board       = saved["board"]
        self.moves       = saved["moves"]
        self.jokers      = saved["jokers"]
        self.timer_secs  = saved["timer_secs"]
        self.solution    = []
        self.sol_index   = 0
        self.hint_idx    = None
        self.solving         = False
        self.solved          = False
        self.used_auto_solve = False
        self._build_game()

    def _save_game(self):
        if not self.current_user:
            return
        self.db[self.current_user]["saved_game"] = {
            "taille":      self.taille,
            "heuristique": self.heuristique,
            "image_path":  self.image_path,
            "board":       self.board[:],
            "moves":       self.moves,
            "jokers":      self.jokers,
            "timer_secs":  self.timer_secs,
        }
        save_db(self.db)

    def _clear_saved_game(self):
        if self.current_user:
            self.db[self.current_user]["saved_game"] = None
            save_db(self.db)

    # ══════════════════════════════════════════════════════════════════════════
    # ÉCRAN JEU
    # ══════════════════════════════════════════════════════════════════════════
    def _build_game(self):
        self._clear()
        self.configure(bg=BG)

        # Header
        hdr = self._frame(self, bg=BG, padx=20, pady=10)
        hdr.pack(fill="x")
        tk.Label(hdr, text="TAQUIN", font=("Helvetica", 16, "bold"),
                 fg=ACCENT, bg=BG).pack(side="left", padx=(0, 12))
        self._timer_lbl = tk.Label(hdr, text="⏱  00:00",
                                   font=FONT_STAT, fg=ACCENT, bg=SURFACE,
                                   padx=12, pady=4)
        self._timer_lbl.pack(side="left", padx=4)
        self._moves_lbl = tk.Label(hdr, text=" 0 coups",
                                   font=FONT_STAT, fg=ACCENT, bg=SURFACE,
                                   padx=12, pady=4)
        self._moves_lbl.pack(side="left", padx=4)

        if self.current_user:
            best = (self.db[self.current_user]
                    .get("best_scores", {})
                    .get(str(self.taille), {})
                    .get("score"))
            self._best_lbl = tk.Label(
                hdr,
                text=f"Record : {best} pts" if best else " Aucun record",
                font=FONT_LABEL, fg=MUTED, bg=BG)
            self._best_lbl.pack(side="left", padx=10)

        right = self._frame(hdr, bg=BG)
        right.pack(side="right")
        if self.current_user:
            self._btn(right, "Sauvegarder & quitter",
                      self._save_and_quit, "ghost", pady=5
                      ).pack(side="left", padx=4)
        self._btn(right, "Abandonner", self._confirm_quit, "ghost", pady=5
                  ).pack(side="left", padx=4)

        # Corps
        body = self._frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=6)

        side = tk.Frame(body, bg=SURFACE,
                        highlightbackground=BORDER, highlightthickness=1,
                        width=234)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)
        self._build_side_panel(side)

        board_wrap = self._frame(body, bg=BG)
        board_wrap.pack(side="left", fill="both", expand=True)
        self._board_frame = tk.Frame(board_wrap, bg=SURFACE,
                                     highlightbackground=BORDER,
                                     highlightthickness=1)
        self._board_frame.pack(anchor="center", pady=10)

        self._cell_size = max(64, min(110, 420 // self.taille))
        self._load_tile_images(self._cell_size)
        self._render_board()
        self._tick()

    # ── Panneau latéral ──────────────────────────────────────────────────────
    def _build_side_panel(self, parent):
        sp = self._frame(parent, bg=SURFACE, padx=14, pady=14)
        sp.pack(fill="both", expand=True)

        tk.Label(sp, text="JOKERS", font=("Helvetica", 8),
                 fg=MUTED, bg=SURFACE).pack(anchor="w")
        self._joker_row = self._frame(sp, bg=SURFACE)
        self._joker_row.pack(pady=(4, 2))
        self._update_joker_dots()
        tk.Label(sp, text="Révèle la prochaine tuile à déplacer.",
                 font=("Helvetica", 8), fg=MUTED, bg=SURFACE,
                 wraplength=195, justify="left").pack(anchor="w", pady=(0, 4))
        self._joker_btn = self._btn(sp, "  Utiliser un joker",
                                    self._use_joker, "joker")
        self._joker_btn.pack(fill="x", pady=(0, 12))

        tk.Frame(sp, bg=BORDER, height=1).pack(fill="x", pady=6)
        tk.Label(sp, text="ACTIONS", font=("Helvetica", 8),
                 fg=MUTED, bg=SURFACE).pack(anchor="w")
        self._btn(sp, "  Mélanger", self._shuffle, "ghost"
                  ).pack(fill="x", pady=(4, 3))
        self._btn(sp, "⚡  Résoudre (IA)", self._auto_solve, "danger"
                  ).pack(fill="x", pady=3)
        self._btn(sp, "← Nouvelle partie", self._build_setup, "ghost"
                  ).pack(fill="x", pady=(8, 0))

        tk.Frame(sp, bg=BORDER, height=1).pack(fill="x", pady=10)

        self._sol_panel = self._frame(sp, bg=SURFACE)
        # caché au départ

        tk.Label(self._sol_panel, text="SOLUTION PAS À PAS",
                 font=("Helvetica", 8), fg=MUTED, bg=SURFACE).pack(anchor="w")
        nav = self._frame(self._sol_panel, bg=SURFACE)
        nav.pack(fill="x", pady=4)
        self._btn(nav, "", lambda: self._step_solution(-1), "ghost", pady=4
                  ).pack(side="left")
        self._sol_lbl = tk.Label(nav, text="0 / 0",
                                 font=FONT_LABEL, fg=MUTED, bg=SURFACE)
        self._sol_lbl.pack(side="left", expand=True)
        self._btn(nav, "", lambda: self._step_solution(1), "ghost", pady=4
                  ).pack(side="right")
        self._mini_board = tk.Frame(self._sol_panel, bg=SURFACE2,
                                    padx=3, pady=3)
        self._mini_board.pack(fill="x")

    # ── Rendu du plateau ─────────────────────────────────────────────────────
    def _render_board(self):
        for w in self._board_frame.winfo_children():
            w.destroy()

        n    = self.taille
        cell = self._cell_size
        font = (FONT_TILE if n <= 3 else
                FONT_TILE_S if n == 4 else FONT_TILE_XS)

        for i, val in enumerate(self.board):
            row, col = divmod(i, n)
            is_hint  = (self.hint_idx is not None and i == self.hint_idx)

            if val == 0:
                f = tk.Frame(self._board_frame, width=cell, height=cell,
                             bg=EMPTY_BG)
                f.grid(row=row, column=col, padx=3, pady=3)
                f.pack_propagate(False)
                continue

            f = tk.Frame(self._board_frame, width=cell, height=cell,
                         bg=TILE_BG,
                         highlightbackground=JOKER if is_hint else BORDER,
                         highlightthickness=3 if is_hint else 1,
                         cursor="hand2")
            f.grid(row=row, column=col, padx=3, pady=3)
            f.pack_propagate(False)

            if val in self._tile_imgs:
                img_lbl = tk.Label(f, image=self._tile_imgs[val], bg=TILE_BG)
                img_lbl.place(x=0, y=0, width=cell, height=cell)
                num = tk.Label(f, text=str(val), font=("Helvetica", 7, "bold"),
                               fg="white", bg="#000000")
                num.place(x=3, y=3)
                widgets = [f, img_lbl, num]
            else:
                lbl = tk.Label(f, text=str(val), font=font,
                               fg=JOKER if is_hint else TEXT, bg=TILE_BG)
                lbl.place(relx=0.5, rely=0.5, anchor="center")
                widgets = [f, lbl]

            for w in widgets:
                w.bind("<Button-1>", lambda e, idx=i: self._on_tile_click(idx))
                w.bind("<Enter>",    lambda e, fr=f: fr.configure(bg=TILE_HOVER_BG))
                w.bind("<Leave>",    lambda e, fr=f: fr.configure(bg=TILE_BG))

    def _on_tile_click(self, idx):
        if self.solved or self.solving:
            return
        n    = self.taille
        zero = self.board.index(0)
        r1, c1 = divmod(idx, n)
        r0, c0 = divmod(zero, n)
        if abs(r1 - r0) + abs(c1 - c0) != 1:
            return
        self.board[zero], self.board[idx] = self.board[idx], self.board[zero]
        self.moves += 1
        self._moves_lbl.configure(text=f"  {self.moves} coups")
        self.hint_idx = None
        self._render_board()
        self._check_win()

    def _check_win(self):
        if self.board == list(range(1, self.taille ** 2)) + [0]:
            self._stop_timer()
            self.solved = True
            self._clear_saved_game()
            self.after(50, self._show_win)

    def _update_best_score(self):
        if not self.current_user:
            return False
        key   = str(self.taille)
        score = score_calcul(self.moves, self.timer_secs, self.taille)
        m, s  = divmod(self.timer_secs, 60)
        entry = {"score": score, "moves": self.moves, "time": f"{m:02d}:{s:02d}"}
        best  = self.db[self.current_user].setdefault("best_scores", {})
        is_record = key not in best or score > best[key]["score"]
        if is_record:
            best[key] = entry
        save_db(self.db)
        return is_record

    # ── Timer ────────────────────────────────────────────────────────────────
    def _tick(self):
        if not self.solved:
            m, s = divmod(self.timer_secs, 60)
            self._timer_lbl.configure(text=f"⏱  {m:02d}:{s:02d}")
            self.timer_secs += 1
            self.timer_job  = self.after(1000, self._tick)

    def _stop_timer(self):
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None

    # ── Joker ────────────────────────────────────────────────────────────────
    def _update_joker_dots(self):
        for w in self._joker_row.winfo_children():
            w.destroy()
        for i in range(3):
            clr = JOKER if i < self.jokers else SURFACE2
            tk.Label(self._joker_row, text="●", font=("Helvetica", 20),
                     fg=clr, bg=SURFACE).pack(side="left", padx=4)

    def _use_joker(self):
        if self.jokers <= 0 or self.solved:
            return
        sol = resoudre_taquin(self.board[:], self.taille, self.heuristique)
        if not sol or len(sol) < 2:
            self._toast("Déjà résolu !")
            return
        next_board = sol[1]
        for i in range(len(self.board)):
            if self.board[i] != next_board[i] and self.board[i] != 0:
                self.hint_idx = i
                break
        self.jokers -= 1
        self._update_joker_dots()
        if self.jokers == 0:
            self._joker_btn.configure(bg=SURFACE2, fg=MUTED,
                                      cursor="arrow", state="disabled")
        self._render_board()
        self._toast(" Joker utilisé !")

    # ── Mélanger ─────────────────────────────────────────────────────────────
    def _shuffle(self):
        if self.solving:
            return
        self.board      = generer_plateau_resolvable(self.taille)
        self.moves      = 0
        self.hint_idx   = None
        self.solution   = []
        self.sol_index  = 0
        self.solved     = False
        self._moves_lbl.configure(text="  0 coups")
        self._sol_panel.pack_forget()
        self._render_board()
        self._stop_timer()
        self.timer_secs = 0
        self._tick()
        self._toast("Grille mélangée !")

    # ── Résolution IA ────────────────────────────────────────────────────────
    def _auto_solve(self):
        if self.solving or self.solved:
            return
        self.solving         = True
        self.used_auto_solve = True
        self._toast("⚡ Calcul de la solution…")
        def worker():
            sol = resoudre_taquin(self.board[:], self.taille, self.heuristique)
            self.after(0, lambda: self._on_solution_ready(sol))
        threading.Thread(target=worker, daemon=True).start()

    def _on_solution_ready(self, sol):
        self.solving = False
        if not sol:
            self._toast(" Pas de solution trouvée.")
            return
        self.solution  = sol
        self.sol_index = 0
        self._sol_panel.pack(fill="x")
        self._sol_lbl.configure(text=f"0 / {len(sol)-1}")
        self._render_mini_board(sol[0])
        self._toast(f" Solution en {len(sol)-1} coups !")
        self._stop_timer()
        self._play_solution()

    def _play_solution(self):
        if self.sol_index >= len(self.solution) - 1:
            self._stop_timer()
            self.solved = True
            self._clear_saved_game()
            self._show_win()
            return
        self.sol_index += 1
        self.board = self.solution[self.sol_index][:]
        self.moves += 1
        self._moves_lbl.configure(text=f" {self.moves} coups")
        self._sol_lbl.configure(text=f"{self.sol_index} / {len(self.solution)-1}")
        self._render_board()
        self._render_mini_board(self.board)
        delay = max(80, 400 - self.taille * 40)
        self.auto_job = self.after(delay, self._play_solution)

    def _step_solution(self, direction):
        if not self.solution:
            return
        new_idx = self.sol_index + direction
        if 0 <= new_idx < len(self.solution):
            self.sol_index = new_idx
            self.board     = self.solution[new_idx][:]
            self._sol_lbl.configure(text=f"{new_idx} / {len(self.solution)-1}")
            self._render_board()
            self._render_mini_board(self.board)

    def _render_mini_board(self, board):
        for w in self._mini_board.winfo_children():
            w.destroy()
        n    = self.taille
        cell = max(16, 80 // n)
        for i, val in enumerate(board):
            r, c = divmod(i, n)
            bg   = EMPTY_BG if val == 0 else TILE_BG
            f    = tk.Frame(self._mini_board, width=cell, height=cell, bg=bg,
                            highlightbackground=BORDER, highlightthickness=1)
            f.grid(row=r, column=c, padx=1, pady=1)
            f.pack_propagate(False)
            if val != 0:
                tk.Label(f, text=str(val), font=("Helvetica", 6, "bold"),
                         fg=TEXT, bg=TILE_BG
                         ).place(relx=0.5, rely=0.5, anchor="center")

    # ── Sauvegarder & quitter ────────────────────────────────────────────────
    def _save_and_quit(self):
        self._save_game()
        self._stop_timer()
        self._toast(" Partie sauvegardée !")
        self.after(900, self._build_setup)

    def _confirm_quit(self):
        if messagebox.askyesno("Abandonner",
                               "Abandonner la partie ?\n"
                               "(La progression ne sera pas sauvegardée)"):
            self._stop_timer()
            self._clear_saved_game()
            self._build_setup()

    # ── Victoire ─────────────────────────────────────────────────────────────
    def _show_win(self):
        # timer déjà stoppé avant l'appel, solved déjà True
        m, s      = divmod(self.timer_secs, 60)
        ia_solved = self.used_auto_solve
        score     = score_calcul(self.moves, self.timer_secs, self.taille)
        is_record = self._update_best_score() if not ia_solved else False

        ov = tk.Toplevel(self)
        ov.configure(bg=BG)
        ov.title("Fin de partie")
        ov.resizable(False, False)
        ov.grab_set()
        # Empêcher de fermer la fenêtre sans choisir une action
        ov.protocol("WM_DELETE_WINDOW", lambda: None)

        card = tk.Frame(ov, bg=SURFACE,
                        highlightbackground=BORDER, highlightthickness=1,
                        padx=40, pady=30)
        card.pack(padx=20, pady=20)

        if ia_solved:
            # L'IA a résolu — message consolation
            tk.Label(card, text="", font=("Helvetica", 40), bg=SURFACE).pack()
            tk.Label(card, text="L'IA a résolu le puzzle",
                     font=("Helvetica", 20, "bold"), fg=ACCENT2, bg=SURFACE
                     ).pack(pady=(4, 2))
            tk.Label(card, text="Tu réussiras une prochaine fois ! ",
                     font=("Helvetica", 11), fg=MUTED, bg=SURFACE
                     ).pack(pady=(0, 12))
        else:
            # Le joueur a résolu tout seul — message victoire
            tk.Label(card, text="", font=("Helvetica", 40), bg=SURFACE).pack()
            tk.Label(card, text="Bravo !",
                     font=("Helvetica", 26, "bold"), fg=ACCENT, bg=SURFACE
                     ).pack(pady=(4, 2))
            tk.Label(card, text="Tu as réussi tout seul !",
                     font=("Helvetica", 11), fg=MUTED, bg=SURFACE
                     ).pack(pady=(0, 12))

        # Stats
        stats = tk.Frame(card, bg=SURFACE2, padx=20, pady=12)
        stats.pack(fill="x", pady=(0, 10))
        tk.Label(stats, text=f"⏱  Temps  :  {m:02d}:{s:02d}",
                 font=FONT_STAT, fg=TEXT, bg=SURFACE2).pack()
        tk.Label(stats, text=f"  Coups  :  {self.moves}",
                 font=FONT_STAT, fg=TEXT, bg=SURFACE2).pack(pady=3)
        if self.current_user and not ia_solved:
            tk.Label(stats, text=f"  Score   :  {score} pts",
                     font=FONT_STAT, fg=ACCENT, bg=SURFACE2).pack(pady=3)

        if is_record and self.current_user:
            tk.Label(card, text=" Nouveau record personnel !",
                     font=("Helvetica", 10, "bold"), fg=JOKER, bg=SURFACE
                     ).pack(pady=(0, 8))

        def _nouvelle():
            ov.destroy()
            self._build_setup()

        def _accueil():
            ov.destroy()
            self._build_splash()

        self._btn(card, "Nouvelle partie", _nouvelle, "primary", width=20
                  ).pack(pady=(6, 4), fill="x")
        self._btn(card, "Accueil", _accueil, "ghost", width=20).pack(fill="x")

        ov.update_idletasks()
        x = self.winfo_x() + (self.winfo_width()  - ov.winfo_width())  // 2
        y = self.winfo_y() + (self.winfo_height() - ov.winfo_height()) // 2
        ov.geometry(f"+{x}+{y}")

    # ── Toast ────────────────────────────────────────────────────────────────
    def _toast(self, msg):
        t = tk.Toplevel(self)
        t.overrideredirect(True)
        t.configure(bg=SURFACE2)
        t.attributes("-alpha", 0.93)
        tk.Label(t, text=msg, font=FONT_LABEL, fg=TEXT,
                 bg=SURFACE2, padx=18, pady=9).pack()
        self.update_idletasks()
        tw, th = 290, 36
        tx = self.winfo_x() + (self.winfo_width() - tw) // 2
        ty = self.winfo_y() + self.winfo_height() - 72
        t.geometry(f"{tw}x{th}+{tx}+{ty}")
        self.after(2600, t.destroy)


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    try:
        from PIL import Image, ImageTk
    except ImportError:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Pillow manquant",
            "La bibliothèque Pillow est requise pour les images.\n\n"
            "Installe-la avec :\n    pip install Pillow\n\n"
            "Le jeu fonctionnera quand même sans image.")
        root.destroy()

    app = TaquinApp()
    app.mainloop()