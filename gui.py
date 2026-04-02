# all  tkinter UI stuff
# login, menu, game board, game over screens etc

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import os

from database import DatabaseManager
from game_engine import GameEngine, Player
from ai_bot import AIBot
from hint_system import dijkstra_best_move
from cards import WildCard, WildDrawFourCard, NumberCard, SkipCard, ReverseCard, DrawTwoCard

COLOUR_MAP = {
    "red": "#E74C3C",
    "green": "#27AE60",
    "blue": "#2980B9",
    "yellow": "#F1C40F",
    "wild": "#7F8C8D",
}

BG_COLOUR = "#1a1a2e"
PANEL_COLOUR = "#16213e"
ACCENT_COLOUR = "#0f3460"
TEXT_COLOUR = "#EAEAEA"
BUTTON_COLOUR = "#e94560"

CARD_WIDTH = 70
CARD_HEIGHT = 105

# timing for animations and AI delays
AI_THINK_DELAY_MS = 1500
AI_PLAY_DELAY_MS = 1200
DRAW_ANIM_STEPS = 12
DRAW_ANIM_INTERVAL = 35
PLAY_ANIM_STEPS = 10
PLAY_ANIM_INTERVAL = 30

def draw_card_on_canvas(canvas, x, y, card, tag=None, facedown=False):
    if facedown:
        fill = "#34495E"
        outline = "#95A5A6"
        canvas.create_rectangle(
            x, y, x + CARD_WIDTH, y + CARD_HEIGHT,
            fill=fill, outline=outline, width=2, tags=tag or ()
        )
        canvas.create_text(
            x + CARD_WIDTH // 2, y + CARD_HEIGHT // 2,
            text="UNO", fill="#ECF0F1", font=("Arial", 11, "bold"), tags=tag or ()
        )
        return

    fill = COLOUR_MAP.get(card.colour, "#7F8C8D")
    outline = "#FFFFFF"

    canvas.create_rectangle(
        x, y, x + CARD_WIDTH, y + CARD_HEIGHT,
        fill=fill, outline=outline, width=2, tags=tag or ()
    )

    canvas.create_oval(
        x + 10, y + 20, x + CARD_WIDTH - 10, y + CARD_HEIGHT - 20,
        fill="white", outline=fill, width=2, tags=tag or ()
    )

    display = _card_display_text(card.value)

    font_size = 18 if len(display) <= 2 else 14
    canvas.create_text(
        x + CARD_WIDTH // 2, y + CARD_HEIGHT // 2,
        text=display, fill=fill if fill != "#F1C40F" else "#B7950B",
        font=("Arial", font_size, "bold"), tags=tag or ()
    )

    canvas.create_text(
        x + 8, y + 10, text=display, fill="white",
        font=("Arial", 8, "bold"), anchor="nw", tags=tag or ()
    )


def _card_display_text(card_value):
    if isinstance(card_value, int):
        return str(card_value)
    return {
        "skip": "⊘", "reverse": "⇄", "draw_two": "+2",
        "wild": "W", "wild_draw_four": "+4",
    }.get(card_value, str(card_value))

class UNOApp:

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("UNO — NEA Project")
        self.root.geometry("1200x750")
        self.root.minsize(1080, 700)
        self.root.configure(bg=BG_COLOUR)

        # try to set window icon
        base_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(base_dir, "logo.ico")
        png_path = os.path.join(base_dir, "logo.png")
        try:
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
            elif os.path.exists(png_path):
                icon_img = tk.PhotoImage(file=png_path)
                self.root.iconphoto(True, icon_img)
                self._icon_ref = icon_img
        except Exception:
            pass  # icon is optional

        self.db = DatabaseManager()

        self.current_user = None
        self.game_engine = None
        self.ai_bot = AIBot()
        self.match_id = None
        self.play_counter = 0
        self.num_ai_opponents = 1
        self._animating = False
        self._opponent_layout = {}

        self.container = tk.Frame(self.root, bg=BG_COLOUR)
        self.container.pack(fill="both", expand=True)

        self._show_login_screen()

    def _clear_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def run(self):
        self.root.mainloop()

    def _show_login_screen(self):
        self._clear_container()

        frame = tk.Frame(self.container, bg=PANEL_COLOUR, padx=40, pady=40)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        base_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(base_dir, "logo.png")
        try:
            if os.path.exists(logo_path):
                self._login_logo_img = tk.PhotoImage(file=logo_path)
                # Subsample to resize if needed (approx 120x120)
                w = self._login_logo_img.width()
                factor = max(1, w // 120)
                if factor > 1:
                    self._login_logo_img = self._login_logo_img.subsample(factor, factor)
                tk.Label(frame, image=self._login_logo_img,
                         bg=PANEL_COLOUR).pack(pady=(0, 10))
        except Exception:
            pass  # logo is optional

        tk.Label(frame, text="UNO BOT", font=("Arial", 48, "bold"),
                 fg=BUTTON_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 5))
        tk.Label(frame, text="Login or Register to Play", font=("Arial", 13),
                 fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 20))

        tk.Label(frame, text="Username", fg=TEXT_COLOUR, bg=PANEL_COLOUR,
                 font=("Arial", 11)).pack(anchor="w")
        self._login_user_var = tk.StringVar()
        tk.Entry(frame, textvariable=self._login_user_var, font=("Arial", 12),
                 width=28).pack(pady=(2, 10))

        tk.Label(frame, text="Password", fg=TEXT_COLOUR, bg=PANEL_COLOUR,
                 font=("Arial", 11)).pack(anchor="w")
        self._login_pass_var = tk.StringVar()
        tk.Entry(frame, textvariable=self._login_pass_var, font=("Arial", 12),
                 width=28, show="*").pack(pady=(2, 15))

        btn_frame = tk.Frame(frame, bg=PANEL_COLOUR)
        btn_frame.pack()

        tk.Button(btn_frame, text="Login", font=("Arial", 12, "bold"),
                  bg=BUTTON_COLOUR, fg="white", width=12,
                  command=self._handle_login).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Register", font=("Arial", 12, "bold"),
                  bg=ACCENT_COLOUR, fg="white", width=12,
                  command=self._handle_register).pack(side="left", padx=5)

        self._admin_var = tk.BooleanVar(value=False)
        rules_frame = tk.Frame(frame, bg=PANEL_COLOUR)
        rules_frame.pack(pady=(10, 0))
        rules_text = (
            "Registration Rules:\n"
            "• Username: 3-20 characters (letters, numbers, underscores)\n"
            "• Usernames must be unique\n"
            "• Password: 8-20 characters\n"
            "• Must contain at least one letter, one number,\n"
            "   and one special character (e.g. !@#$%)"
        )
        tk.Label(rules_frame, text=rules_text, font=("Arial", 9),
                 fg="#888", bg=PANEL_COLOUR, justify="left").pack(anchor="w")

        self._admin_var = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="Register as Admin", variable=self._admin_var,
                       fg=TEXT_COLOUR, bg=PANEL_COLOUR, selectcolor=PANEL_COLOUR,
                       activebackground=PANEL_COLOUR, activeforeground=TEXT_COLOUR,
                       font=("Arial", 9)).pack(pady=(10, 0))

    def _handle_login(self):
        username = self._login_user_var.get().strip()
        password = self._login_pass_var.get().strip()
        success, result = self.db.login_user(username, password)
        if success:
            self.current_user = result
            self._show_main_menu()
        else:
            messagebox.showerror("Login Failed", result)

    def _handle_register(self):
        username = self._login_user_var.get().strip()
        password = self._login_pass_var.get().strip()
        is_admin = self._admin_var.get()
        success, result = self.db.register_user(username, password, is_admin=is_admin)
        if success:
            messagebox.showinfo("Success", "Account created! You can now log in.")
        else:
            messagebox.showerror("Registration Failed", result)

    def _show_main_menu(self):
        self._clear_container()
        user = self.current_user

        top = tk.Frame(self.container, bg=ACCENT_COLOUR, height=60)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(top, text=f"Welcome, {user['username']}!",
                 font=("Arial", 16, "bold"), fg="white",
                 bg=ACCENT_COLOUR).pack(side="left", padx=20)
        tk.Button(top, text="Logout", font=("Arial", 10),
                  bg=BUTTON_COLOUR, fg="white",
                  command=self._logout).pack(side="right", padx=20, pady=15)

        main = tk.Frame(self.container, bg=BG_COLOUR)
        main.pack(fill="both", expand=True, padx=30, pady=20)

        left = tk.Frame(main, bg=PANEL_COLOUR, width=350, padx=20, pady=20)
        left.pack(side="left", fill="y", padx=(0, 15))
        left.pack_propagate(False)

        tk.Label(left, text="Your Statistics", font=("Arial", 16, "bold"),
                 fg=BUTTON_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 15))

        stats = self.db.get_user_stats(user["user_id"])
        stats_text = (
            f"Total Games:  {stats['total_games']}\n"
            f"Wins:              {stats['wins']}\n"
            f"Losses:           {stats['losses']}\n"
            f"Win Rate:        {stats['win_ratio']}%"
        )
        tk.Label(left, text=stats_text, font=("Consolas", 13),
                 fg=TEXT_COLOUR, bg=PANEL_COLOUR, justify="left").pack(anchor="w")

        tk.Label(left, text="\nRecent Matches", font=("Arial", 13, "bold"),
                 fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(anchor="w", pady=(10, 5))

        history = self.db.get_match_history(user["user_id"], limit=5)
        if history:
            for m in history:
                result_str = m["result"]
                colour = "#27AE60" if result_str == "Win" else "#E74C3C"
                dt = m["end_time"][:16] if m["end_time"] else "?"
                tk.Label(left, text=f"  {dt}  —  {result_str}",
                         font=("Consolas", 10), fg=colour,
                         bg=PANEL_COLOUR).pack(anchor="w")
        else:
            tk.Label(left, text="  No matches yet.", font=("Consolas", 10),
                     fg="#888", bg=PANEL_COLOUR).pack(anchor="w")

        right = tk.Frame(main, bg=BG_COLOUR)
        right.pack(side="left", fill="both", expand=True)

        tk.Button(right, text="▶   Play vs AI", font=("Arial", 20, "bold"),
                  bg=BUTTON_COLOUR, fg="white", width=20, height=2,
                  command=self._show_player_count_screen).pack(pady=(20, 15))

        tk.Button(right, text="⚙  Account Settings", font=("Arial", 14, "bold"),
                  bg=ACCENT_COLOUR, fg="white", width=20, height=1,
                  command=self._show_settings_dialog).pack(pady=(0, 15))

        if self.db.is_admin(user["user_id"]):
            admin_frame = tk.Frame(right, bg=PANEL_COLOUR, padx=15, pady=15)
            admin_frame.pack(fill="x", pady=(10, 0))
            tk.Label(admin_frame, text="⚙  Admin Panel", font=("Arial", 13, "bold"),
                     fg="#E67E22", bg=PANEL_COLOUR).pack(anchor="w", pady=(0, 8))

            btn_grid = tk.Frame(admin_frame, bg=PANEL_COLOUR)
            btn_grid.pack(fill="x")

            tk.Button(btn_grid, text="Delete Old Matches",
                      font=("Arial", 10), bg="#922B21", fg="white", width=22,
                      command=self._admin_delete_matches).grid(row=0, column=0, padx=3, pady=3, sticky="w")
            tk.Button(btn_grid, text="Delete All Matches",
                      font=("Arial", 10), bg="#922B21", fg="white", width=22,
                      command=self._admin_delete_all_matches).grid(row=0, column=1, padx=3, pady=3, sticky="w")
            tk.Button(btn_grid, text="Delete User Account",
                      font=("Arial", 10), bg="#922B21", fg="white", width=22,
                      command=self._admin_delete_user).grid(row=1, column=0, padx=3, pady=3, sticky="w")
            tk.Button(btn_grid, text="Reset User Stats",
                      font=("Arial", 10), bg="#922B21", fg="white", width=22,
                      command=self._admin_reset_user_stats).grid(row=1, column=1, padx=3, pady=3, sticky="w")
            tk.Button(btn_grid, text="View All Users",
                      font=("Arial", 10), bg="#6C3483", fg="white", width=22,
                      command=self._admin_view_users).grid(row=2, column=0, padx=3, pady=3, sticky="w", columnspan=2)

    def _logout(self):
        self.current_user = None
        self._show_login_screen()

    def _show_settings_dialog(self):
        # settings window for changing username/password
        win = tk.Toplevel(self.root)
        win.title("Account Settings")
        win.geometry("420x480")
        win.configure(bg=PANEL_COLOUR)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="⚙  Account Settings", font=("Arial", 18, "bold"),
                 fg=BUTTON_COLOUR, bg=PANEL_COLOUR).pack(pady=(20, 5))
        tk.Label(win, text=f"Logged in as: {self.current_user['username']}",
                 font=("Arial", 11), fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 20))

        uname_frame = tk.LabelFrame(win, text="Change Username", font=("Arial", 11, "bold"),
                                    fg=TEXT_COLOUR, bg=PANEL_COLOUR, padx=15, pady=10)
        uname_frame.pack(fill="x", padx=20, pady=(0, 15))

        tk.Label(uname_frame, text="New Username", fg=TEXT_COLOUR, bg=PANEL_COLOUR,
                 font=("Arial", 10)).pack(anchor="w")
        new_uname_var = tk.StringVar()
        tk.Entry(uname_frame, textvariable=new_uname_var, font=("Arial", 11),
                 width=30).pack(pady=(2, 8))

        def _change_username():
            new_name = new_uname_var.get().strip()
            if not new_name:
                messagebox.showwarning("Warning", "Please enter a new username.", parent=win)
                return
            success, result = self.db.update_username(self.current_user["user_id"], new_name)
            if success:
                self.current_user["username"] = result
                messagebox.showinfo("Success", f"Username changed to '{result}'.", parent=win)
                win.destroy()
                self._show_main_menu()
            else:
                messagebox.showerror("Error", result, parent=win)

        tk.Button(uname_frame, text="Update Username", font=("Arial", 10, "bold"),
                  bg=BUTTON_COLOUR, fg="white", command=_change_username).pack(anchor="e")

        pw_frame = tk.LabelFrame(win, text="Change Password", font=("Arial", 11, "bold"),
                                 fg=TEXT_COLOUR, bg=PANEL_COLOUR, padx=15, pady=10)
        pw_frame.pack(fill="x", padx=20, pady=(0, 15))

        tk.Label(pw_frame, text="Current Password", fg=TEXT_COLOUR, bg=PANEL_COLOUR,
                 font=("Arial", 10)).pack(anchor="w")
        cur_pw_var = tk.StringVar()
        tk.Entry(pw_frame, textvariable=cur_pw_var, font=("Arial", 11),
                 width=30, show="*").pack(pady=(2, 8))

        tk.Label(pw_frame, text="New Password", fg=TEXT_COLOUR, bg=PANEL_COLOUR,
                 font=("Arial", 10)).pack(anchor="w")
        new_pw_var = tk.StringVar()
        tk.Entry(pw_frame, textvariable=new_pw_var, font=("Arial", 11),
                 width=30, show="*").pack(pady=(2, 8))

        def _change_password():
            cur_pw = cur_pw_var.get().strip()
            new_pw = new_pw_var.get().strip()
            if not cur_pw or not new_pw:
                messagebox.showwarning("Warning", "Please fill in both password fields.", parent=win)
                return
            success, result = self.db.update_password(
                self.current_user["user_id"], cur_pw, new_pw
            )
            if success:
                messagebox.showinfo("Success", result, parent=win)
                win.destroy()
            else:
                messagebox.showerror("Error", result, parent=win)

        tk.Button(pw_frame, text="Update Password", font=("Arial", 10, "bold"),
                  bg=BUTTON_COLOUR, fg="white", command=_change_password).pack(anchor="e")

        rules_text = (
            "Password rules: 8-20 chars, at least one letter,\n"
            "one number, and one special character."
        )
        tk.Label(win, text=rules_text, font=("Arial", 9), fg="#888",
                 bg=PANEL_COLOUR, justify="left").pack(padx=20, anchor="w")

    def _admin_delete_matches(self):
        date_str = simpledialog.askstring(
            "Delete Matches",
            "Delete all matches before (YYYY-MM-DD):",
            parent=self.root,
        )
        if date_str:
            count, msg = self.db.admin_delete_matches_before(
                date_str, self.current_user["user_id"]
            )
            messagebox.showinfo("Admin", msg)
            self._show_main_menu()

    def _admin_delete_all_matches(self):
        if messagebox.askyesno("Confirm", "Delete ALL match records?\nThis cannot be undone."):
            count, msg = self.db.admin_delete_all_matches(self.current_user["user_id"])
            messagebox.showinfo("Admin", msg)
            self._show_main_menu()

    def _admin_delete_user(self):
        username = simpledialog.askstring(
            "Delete User",
            "Enter the username to delete:",
            parent=self.root,
        )
        if username:
            if messagebox.askyesno("Confirm", f"Delete user '{username}' and all their data?"):
                success, msg = self.db.admin_delete_user(
                    username, self.current_user["user_id"]
                )
                messagebox.showinfo("Admin", msg)
                self._show_main_menu()

    def _admin_reset_user_stats(self):
        username = simpledialog.askstring(
            "Reset User Stats",
            "Enter the username whose stats to reset:",
            parent=self.root,
        )
        if username:
            if messagebox.askyesno("Confirm", f"Reset all match data for '{username}'?"):
                success, msg = self.db.admin_reset_user_stats(
                    username, self.current_user["user_id"]
                )
                messagebox.showinfo("Admin", msg)
                self._show_main_menu()

    def _admin_view_users(self):
        users = self.db.admin_get_all_users(self.current_user["user_id"])
        if not users:
            messagebox.showinfo("Admin", "No users found.")
            return

        win = tk.Toplevel(self.root)
        win.title("All Users")
        win.geometry("450x400")
        win.configure(bg=PANEL_COLOUR)

        tk.Label(win, text="Registered Users", font=("Arial", 14, "bold"),
                 fg=BUTTON_COLOUR, bg=PANEL_COLOUR).pack(pady=(10, 5))

        text_frame = tk.Frame(win, bg=PANEL_COLOUR)
        text_frame.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side="right", fill="y")

        listbox = tk.Listbox(text_frame, font=("Consolas", 10),
                             bg="#1a1a2e", fg=TEXT_COLOUR,
                             yscrollcommand=scrollbar.set)
        listbox.pack(fill="both", expand=True)
        scrollbar.config(command=listbox.yview)

        for u in users:
            admin_tag = "  [ADMIN]" if u["is_admin"] else ""
            created = u["created_at"][:10] if u["created_at"] else "?"
            listbox.insert("end", f"  {u['username']}{admin_tag}  —  joined {created}")

    def _show_player_count_screen(self):
        self._clear_container()

        frame = tk.Frame(self.container, bg=PANEL_COLOUR, padx=50, pady=40)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(frame, text="How Many Players?", font=("Arial", 28, "bold"),
                 fg=BUTTON_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 10))
        tk.Label(frame, text="Choose total player count (you + AI opponents)",
                 font=("Arial", 12), fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 25))

        btn_frame = tk.Frame(frame, bg=PANEL_COLOUR)
        btn_frame.pack()

        for count in [2, 3, 4]:
            ai_count = count - 1
            label = f"{count} Players\n(You + {ai_count} AI)"
            tk.Button(
                btn_frame, text=label, font=("Arial", 14, "bold"),
                bg=ACCENT_COLOUR, fg="white", width=14, height=3,
                command=lambda n=ai_count: self._start_game(n)
            ).pack(side="left", padx=10, pady=10)

        tk.Button(frame, text="← Back", font=("Arial", 11),
                  bg="#555", fg="white",
                  command=self._show_main_menu).pack(pady=(20, 0))

    def _start_game(self, num_ai=1):
        self.num_ai_opponents = num_ai
        player_name = self.current_user["username"]

        names = [player_name]
        flags = [False]
        for i in range(1, num_ai + 1):
            names.append(f"AI Bot {i}" if num_ai > 1 else "AI Bot")
            flags.append(True)

        self.game_engine = GameEngine(player_names=names, ai_flags=flags)
        self._opponent_layout = self._get_opponent_layout()

        self.match_id = self.db.start_match([self.current_user["user_id"]])
        self.play_counter = 0

        self._show_game_board()

    def _get_ai_names(self):
        player_name = self.current_user["username"]
        return [n for n in self.game_engine.players if n != player_name]

    def _get_opponent_layout(self):
        ai_names = self._get_ai_names()
        n = len(ai_names)
        if n == 1:
            return {ai_names[0]: "top"}
        elif n == 2:
            return {ai_names[0]: "left", ai_names[1]: "right"}
        else:
            return {ai_names[0]: "left", ai_names[1]: "top", ai_names[2]: "right"}

    def _show_game_board(self):
        self._clear_container()
        self._animating = False

        ge = self.game_engine

        # Guard: if game already ended, go to game over screen
        if ge.game_over:
            self._handle_game_over()
            return

        player_name = self.current_user["username"]
        player = ge.get_player(player_name)
        ai_names = self._get_ai_names()
        current = ge.current_player_name()
        is_player_turn = (current == player_name)
        layout = self._opponent_layout

        top_bar = tk.Frame(self.container, bg=ACCENT_COLOUR, height=45)
        top_bar.pack(fill="x", side="top")
        top_bar.pack_propagate(False)

        direction = "→" if ge.turn_order.direction_clockwise else "←"
        ai_info = "   |   ".join(
            f"{n}: {ge.get_player(n).hand_size} cards" for n in ai_names
        )
        info_text = (
            f"Turn: {current}    |    Direction: {direction}    |    "
            f"Draw Pile: {ge.draw_pile.size()}    |    {ai_info}"
        )
        tk.Label(top_bar, text=info_text, font=("Arial", 11),
                 fg="white", bg=ACCENT_COLOUR).pack(side="left", padx=15)
        tk.Button(top_bar, text="Quit Game", font=("Arial", 9),
                  bg=BUTTON_COLOUR, fg="white",
                  command=self._quit_game).pack(side="right", padx=10, pady=8)

        status_frame = tk.Frame(self.container, bg=PANEL_COLOUR, height=45)
        status_frame.pack(fill="x", side="bottom", padx=10, pady=(0, 5))
        status_frame.pack_propagate(False)

        if is_player_turn:
            status_text = "Your turn — click a highlighted card to play, or click Draw."
        else:
            status_text = f"{current} is thinking..."

        self._status_label = tk.Label(status_frame, text=status_text,
                                       font=("Arial", 11), fg=TEXT_COLOUR,
                                       bg=PANEL_COLOUR)
        self._status_label.pack(side="left", padx=10, pady=10)
        self._status_frame = status_frame

        hand_label = tk.Label(self.container, text="Your Hand:",
                              font=("Arial", 12, "bold"),
                              fg=TEXT_COLOUR, bg=BG_COLOUR)
        hand_label.pack(side="bottom", pady=(5, 0))

        hand_outer = tk.Frame(self.container, bg=BG_COLOUR)
        hand_outer.pack(fill="x", side="bottom", pady=(0, 5))

        self._hand_canvas = tk.Canvas(hand_outer, bg=BG_COLOUR,
                                       height=CARD_HEIGHT + 30,
                                       highlightthickness=0)
        hand_scrollbar = tk.Scrollbar(hand_outer, orient="horizontal",
                                      command=self._hand_canvas.xview)
        self._hand_canvas.configure(xscrollcommand=hand_scrollbar.set)
        hand_scrollbar.pack(side="bottom", fill="x")
        self._hand_canvas.pack(side="top", fill="x")

        game_area = tk.Frame(self.container, bg=BG_COLOUR)
        game_area.pack(fill="both", expand=True)

        # work out which sides have opponents
        top_ai = [n for n, s in layout.items() if s == "top"]
        left_ai = [n for n, s in layout.items() if s == "left"]
        right_ai = [n for n, s in layout.items() if s == "right"]

        if len(ai_names) == 1:
            # 2 players — AI on top, center below
            self._draw_top_opponent(game_area, ge, top_ai[0], row=0, col=0)
            game_area.grid_columnconfigure(0, weight=1)
            game_area.grid_rowconfigure(1, weight=1)
            self._game_canvas = tk.Canvas(game_area, bg=BG_COLOUR,
                                           highlightthickness=0)
            self._game_canvas.grid(row=1, column=0, sticky="nsew")

        elif len(ai_names) == 2:
            # 3 players — AI left + AI right, center in middle
            game_area.grid_columnconfigure(0, weight=0, minsize=120)
            game_area.grid_columnconfigure(1, weight=1)
            game_area.grid_columnconfigure(2, weight=0, minsize=120)
            game_area.grid_rowconfigure(0, weight=1)

            self._draw_side_opponent(game_area, ge, left_ai[0], "left",
                                     row=0, col=0)
            self._draw_side_opponent(game_area, ge, right_ai[0], "right",
                                     row=0, col=2)
            self._game_canvas = tk.Canvas(game_area, bg=BG_COLOUR,
                                           highlightthickness=0)
            self._game_canvas.grid(row=0, column=1, sticky="nsew")

        else:
            # 4 players — AI left + AI top + AI right
            game_area.grid_columnconfigure(0, weight=0, minsize=120)
            game_area.grid_columnconfigure(1, weight=1)
            game_area.grid_columnconfigure(2, weight=0, minsize=120)
            game_area.grid_rowconfigure(0, weight=0)
            game_area.grid_rowconfigure(1, weight=1)

            self._draw_top_opponent(game_area, ge, top_ai[0], row=0, col=1)
            self._draw_side_opponent(game_area, ge, left_ai[0], "left",
                                     row=1, col=0)
            self._draw_side_opponent(game_area, ge, right_ai[0], "right",
                                     row=1, col=2)
            self._game_canvas = tk.Canvas(game_area, bg=BG_COLOUR,
                                           highlightthickness=0)
            self._game_canvas.grid(row=1, column=1, sticky="nsew")

        self._game_canvas.bind(
            "<Configure>",
            lambda e: self._draw_middle_area(ge, is_player_turn),
        )
        self.root.update_idletasks()
        self._draw_middle_area(ge, is_player_turn)

        self._draw_player_hand(ge, player, is_player_turn)

        if not is_player_turn and not ge.game_over:
            self.root.after(AI_THINK_DELAY_MS, self._ai_turn)

    def _draw_top_opponent(self, parent, ge, ai_name, row, col):
        frame = tk.Frame(parent, bg=BG_COLOUR)
        frame.grid(row=row, column=col, sticky="ew", padx=5, pady=(5, 2))

        ai_player = ge.get_player(ai_name)
        is_active = (ai_name == ge.current_player_name())
        label_colour = "#FFD700" if is_active else "#AAA"

        tk.Label(frame, text=f"▼ {ai_name} ({ai_player.hand_size} cards)",
                 font=("Arial", 10, "bold"),
                 fg=label_colour, bg=BG_COLOUR).pack()

        count = ai_player.hand_size
        overlap = 35
        total_w = count * overlap + (CARD_WIDTH - overlap) if count > 0 else CARD_WIDTH
        canvas = tk.Canvas(frame, bg=BG_COLOUR, width=total_w + 10,
                           height=CARD_HEIGHT + 5, highlightthickness=0)
        canvas.pack()
        for i in range(count):
            draw_card_on_canvas(canvas, 5 + i * overlap, 0, None, facedown=True)

    def _draw_side_opponent(self, parent, ge, ai_name, side, row, col):
        frame = tk.Frame(parent, bg=BG_COLOUR)
        frame.grid(row=row, column=col, sticky="ns", padx=5, pady=5)

        ai_player = ge.get_player(ai_name)
        is_active = (ai_name == ge.current_player_name())
        label_colour = "#FFD700" if is_active else "#AAA"

        arrow = "◄" if side == "left" else "►"
        tk.Label(frame, text=f"{arrow} {ai_name}\n({ai_player.hand_size} cards)",
                 font=("Arial", 10, "bold"),
                 fg=label_colour, bg=BG_COLOUR).pack(pady=(0, 3))

        count = ai_player.hand_size
        overlap_v = 25
        total_h = (count * overlap_v + (CARD_HEIGHT - overlap_v)
                   if count > 0 else CARD_HEIGHT)
        # Cap height so it doesn't overflow
        max_h = 400
        if total_h > max_h:
            overlap_v = max(12, (max_h - CARD_HEIGHT) // max(count - 1, 1))
            total_h = count * overlap_v + (CARD_HEIGHT - overlap_v)

        canvas = tk.Canvas(frame, bg=BG_COLOUR, width=CARD_WIDTH + 10,
                           height=total_h + 5, highlightthickness=0)
        canvas.pack()
        for i in range(count):
            draw_card_on_canvas(canvas, 5, i * overlap_v, None, facedown=True)

    def _draw_middle_area(self, ge, is_player_turn):
        canvas = self._game_canvas
        canvas.delete("mid")
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 100 or ch < 50:
            return

        cx = cw // 2
        cy = ch // 2
        tag = "mid"

        dp_x = cx - 120
        dp_y = cy - CARD_HEIGHT // 2
        draw_pile_size = ge.draw_pile.size()
        if draw_pile_size > 0:
            draw_card_on_canvas(canvas, dp_x, dp_y, None, facedown=True, tag=tag)
        else:
            canvas.create_rectangle(
                dp_x, dp_y, dp_x + CARD_WIDTH, dp_y + CARD_HEIGHT,
                fill="#222", outline="#555", width=2, dash=(4, 4), tags=tag
            )
            canvas.create_text(
                dp_x + CARD_WIDTH // 2, dp_y + CARD_HEIGHT // 2,
                text="Empty", fill="#777", font=("Arial", 10), tags=tag
            )
        canvas.create_text(dp_x + CARD_WIDTH // 2, dp_y + CARD_HEIGHT + 12,
                           text=f"Draw ({draw_pile_size})", fill=TEXT_COLOUR,
                           font=("Arial", 9), tags=tag)

        canvas.create_rectangle(dp_x, dp_y, dp_x + CARD_WIDTH, dp_y + CARD_HEIGHT,
                                fill="", outline="", tags="draw_pile_btn")
        if is_player_turn:
            canvas.tag_bind("draw_pile_btn", "<Button-1>",
                            lambda e: self._on_draw())

        disc_x = cx + 50
        disc_y = cy - CARD_HEIGHT // 2
        draw_card_on_canvas(canvas, disc_x, disc_y, ge.top_card, tag=tag)
        canvas.create_text(disc_x + CARD_WIDTH // 2, disc_y + CARD_HEIGHT + 12,
                           text=f"Discard ({len(ge.discard_pile)})",
                           fill=TEXT_COLOUR, font=("Arial", 9), tags=tag)

        cc = ge.current_colour
        colour_hex = COLOUR_MAP.get(cc, "#888")
        ci_x = cx + 170
        ci_y = cy - 25
        canvas.create_text(ci_x, ci_y, text="Active Colour:",
                           fill=TEXT_COLOUR, font=("Arial", 10), tags=tag)
        canvas.create_rectangle(ci_x - 35, ci_y + 10, ci_x + 35, ci_y + 37,
                                fill=colour_hex, outline="white", width=2, tags=tag)
        canvas.create_text(ci_x, ci_y + 23, text=cc.upper(),
                           fill="white", font=("Arial", 11, "bold"), tags=tag)

        hint_x = cx + 270
        hint_y = cy
        canvas.create_rectangle(hint_x - 35, hint_y - 18, hint_x + 35, hint_y + 18,
                                fill="#8E44AD", outline="#A569BD", width=2,
                                tags=("hint_btn", tag))
        canvas.create_text(hint_x, hint_y, text="💡 Hint", fill="white",
                           font=("Arial", 11, "bold"), tags=("hint_btn", tag))
        canvas.tag_bind("hint_btn", "<Button-1>", lambda e: self._show_hint())

        self._draw_pile_pos = (dp_x + CARD_WIDTH // 2, dp_y + CARD_HEIGHT // 2)
        self._discard_pos = (disc_x + CARD_WIDTH // 2, disc_y + CARD_HEIGHT // 2)

    def _draw_player_hand(self, ge, player, is_player_turn):
        canvas = self._hand_canvas
        canvas.delete("all")

        hand = player.hand
        if not hand:
            return

        top_card = ge.top_card
        gap = CARD_WIDTH + 8
        total_width = len(hand) * gap + 20
        canvas.update_idletasks()
        canvas_width = canvas.winfo_width() or 1100

        if total_width <= canvas_width:
            start_x = (canvas_width - total_width) // 2 + 10
            canvas.configure(scrollregion=(0, 0, canvas_width, CARD_HEIGHT + 30))
        else:
            start_x = 10
            canvas.configure(scrollregion=(0, 0, total_width, CARD_HEIGHT + 30))

        for i, card in enumerate(hand):
            x = start_x + i * gap
            ctag = f"card_{card.card_id}"
            draw_card_on_canvas(canvas, x, 5, card, tag=ctag)

            playable = card.can_play_on(top_card, ge.current_colour)

            if is_player_turn and playable:
                canvas.create_rectangle(
                    x - 2, 3, x + CARD_WIDTH + 2, CARD_HEIGHT + 7,
                    outline="#FFD700", width=3, tags=ctag
                )
                canvas.tag_bind(ctag, "<Button-1>",
                                lambda e, c=card: self._on_play_card(c))
            elif is_player_turn and not playable:
                canvas.create_rectangle(
                    x, 5, x + CARD_WIDTH, 5 + CARD_HEIGHT,
                    fill="", outline="#555", width=1, stipple="gray50", tags=ctag
                )

    def _animate_play_card(self, card, from_side, facedown, callback):
        # slide a card to the discard pile
        self._animating = True

        self.container.update_idletasks()
        cw = self.container.winfo_width()
        ch = self.container.winfo_height()

        gc = self._game_canvas
        gc_x = gc.winfo_rootx() - self.container.winfo_rootx()
        gc_y = gc.winfo_rooty() - self.container.winfo_rooty()
        gc_w = gc.winfo_width()
        gc_h = gc.winfo_height()
        ex = gc_x + gc_w // 2 + 25 - CARD_WIDTH // 2
        ey = gc_y + gc_h // 2 - CARD_HEIGHT // 2

        if from_side == "bottom":
            sx = cw // 2 - CARD_WIDTH // 2
            sy = ch - CARD_HEIGHT - 80
        elif from_side == "top":
            sx = cw // 2 - CARD_WIDTH // 2
            sy = 60
        elif from_side == "left":
            sx = 20
            sy = ch // 2 - CARD_HEIGHT // 2
        elif from_side == "right":
            sx = cw - CARD_WIDTH - 20
            sy = ch // 2 - CARD_HEIGHT // 2
        else:
            sx, sy = cw // 2, ch // 2

        anim = tk.Canvas(self.container, width=CARD_WIDTH + 4,
                         height=CARD_HEIGHT + 4, bg=BG_COLOUR,
                         highlightthickness=0)
        draw_card_on_canvas(anim, 2, 2, card, facedown=facedown)
        anim.place(x=sx, y=sy)

        step = [0]
        total = PLAY_ANIM_STEPS

        def _step():
            if step[0] >= total:
                anim.destroy()
                self._animating = False
                if callback:
                    callback()
                return
            step[0] += 1
            t = step[0] / total
            nx = int(sx + (ex - sx) * t)
            ny = int(sy + (ey - sy) * t)
            anim.place(x=nx, y=ny)
            self.root.after(PLAY_ANIM_INTERVAL, _step)

        _step()

    def _animate_draw_to_player(self, card, callback):
        canvas = self._game_canvas
        self._animating = True

        sx, sy = self._draw_pile_pos
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        ex = cw // 2
        ey = ch - 10

        anim_tag = "draw_anim"
        draw_card_on_canvas(canvas, sx - CARD_WIDTH // 2, sy - CARD_HEIGHT // 2,
                            card, tag=anim_tag)

        step = [0]
        dx = (ex - sx) / DRAW_ANIM_STEPS
        dy = (ey - sy) / DRAW_ANIM_STEPS

        def _step():
            if step[0] >= DRAW_ANIM_STEPS:
                canvas.delete(anim_tag)
                self._animating = False
                if callback:
                    callback()
                return
            canvas.move(anim_tag, dx, dy)
            step[0] += 1
            self.root.after(DRAW_ANIM_INTERVAL, _step)

        _step()

    def _animate_draw_to_opponent(self, ai_name, callback):
        canvas = self._game_canvas
        self._animating = True

        sx, sy = self._draw_pile_pos
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()

        side = self._opponent_layout.get(ai_name, "top")
        if side == "top":
            ex, ey = cw // 2, 5
        elif side == "left":
            ex, ey = 5, ch // 2
        elif side == "right":
            ex, ey = cw - 5, ch // 2
        else:
            ex, ey = cw // 2, 5

        anim_tag = "draw_anim_ai"
        draw_card_on_canvas(canvas, sx - CARD_WIDTH // 2, sy - CARD_HEIGHT // 2,
                            None, facedown=True, tag=anim_tag)

        step = [0]
        dx = (ex - sx) / DRAW_ANIM_STEPS
        dy = (ey - sy) / DRAW_ANIM_STEPS

        def _step():
            if step[0] >= DRAW_ANIM_STEPS:
                canvas.delete(anim_tag)
                self._animating = False
                if callback:
                    callback()
                return
            canvas.move(anim_tag, dx, dy)
            step[0] += 1
            self.root.after(DRAW_ANIM_INTERVAL, _step)

        _step()

    def _on_play_card(self, card):
        if self._animating:
            return

        ge = self.game_engine
        player_name = self.current_user["username"]

        if ge.current_player_name() != player_name:
            return
        if not ge.validate_play(card, player_name):
            messagebox.showwarning("Illegal Move", "That card cannot be played!")
            return

        chosen_colour = None
        if isinstance(card, (WildCard, WildDrawFourCard)):
            chosen_colour = self._ask_colour()
            if chosen_colour is None:
                return

        # animate card sliding to discard, then apply game logic
        def _after_anim():
            ge.play_card(card, chosen_colour)
            self.play_counter += 1
            self.db.log_played_card(
                self.match_id, self.current_user["user_id"],
                card.to_dict(), self.play_counter,
            )
            if ge.game_over:
                self._handle_game_over()
            else:
                self._show_game_board()

        self._animate_play_card(card, "bottom", False, _after_anim)

    def _on_draw(self):
        if self._animating:
            return

        ge = self.game_engine
        player_name = self.current_user["username"]

        if ge.current_player_name() != player_name:
            return
        if ge.game_over:
            return

        drawn = ge.draw_card()
        if ge.last_recycle:
            self._set_status("Draw pile empty — discard pile shuffled into new draw pile!")
            self.root.update()
        if drawn is None:
            self._set_status("No cards left to draw!")
            ge.pass_turn_after_draw()
            self.root.after(800, self._show_game_board)
            return

        self._set_status("Drawing a card...")

        def _after_anim():
            if drawn.can_play_on(ge.top_card, ge.current_colour):
                self._show_draw_play_prompt(drawn)
            else:
                self._set_status(f"You drew {drawn} — not playable. Turn passes.")
                ge.pass_turn_after_draw()
                self.root.after(1200, self._show_game_board)

        self._animate_draw_to_player(drawn, _after_anim)

    def _show_draw_play_prompt(self, drawn):
        ge = self.game_engine
        player_name = self.current_user["username"]
        player = ge.get_player(player_name)
        self._draw_player_hand(ge, player, True)

        self._set_status(f"You drew {drawn} — it's playable!")

        btn_frame = tk.Frame(self._status_frame, bg=PANEL_COLOUR)
        btn_frame.pack(side="right", padx=10)

        def _play():
            btn_frame.destroy()
            chosen_colour = None
            if isinstance(drawn, (WildCard, WildDrawFourCard)):
                chosen_colour = self._ask_colour()
                if chosen_colour is None:
                    ge.pass_turn_after_draw()
                    self._show_game_board()
                    return

            def _after_anim():
                ge.play_card(drawn, chosen_colour)
                self.play_counter += 1
                self.db.log_played_card(
                    self.match_id, self.current_user["user_id"],
                    drawn.to_dict(), self.play_counter,
                )
                if ge.game_over:
                    self._handle_game_over()
                else:
                    self._show_game_board()

            self._animate_play_card(drawn, "bottom", False, _after_anim)

        def _keep():
            btn_frame.destroy()
            ge.pass_turn_after_draw()
            self._show_game_board()

        tk.Button(btn_frame, text="▶ Play It", font=("Arial", 10, "bold"),
                  bg="#27AE60", fg="white", command=_play).pack(side="left", padx=3)
        tk.Button(btn_frame, text="✋ Keep", font=("Arial", 10, "bold"),
                  bg="#E67E22", fg="white", command=_keep).pack(side="left", padx=3)

    def _set_status(self, text):
        try:
            self._status_label.config(text=text)
        except Exception:
            pass

    def _ask_colour(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Choose Colour")
        dialog.geometry("300x180")
        dialog.configure(bg=PANEL_COLOUR)
        dialog.resizable(False, False)
        dialog.grab_set()

        chosen = [None]

        tk.Label(dialog, text="Choose a colour:", font=("Arial", 14, "bold"),
                 fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(pady=15)

        btn_frame = tk.Frame(dialog, bg=PANEL_COLOUR)
        btn_frame.pack()

        for colour in ["red", "green", "blue", "yellow"]:
            tk.Button(
                btn_frame, text=colour.upper(), font=("Arial", 12, "bold"),
                bg=COLOUR_MAP[colour], fg="white", width=7,
                command=lambda c=colour: (chosen.__setitem__(0, c), dialog.destroy())
            ).pack(side="left", padx=5, pady=5)

        dialog.wait_window()
        return chosen[0]

    def _ai_turn(self):
        ge = self.game_engine
        current = ge.current_player_name()

        if current == self.current_user["username"] or ge.game_over:
            if ge.game_over:
                self._handle_game_over()
            return

        ai_player = ge.get_player(current)
        if not ai_player.is_ai:
            return

        card, chosen_colour = self.ai_bot.choose_card(ai_player, ge)
        side = self._opponent_layout.get(current, "top")

        if card is None:
            # AI draws
            self._set_status(f"{current} is drawing a card...")
            drawn = ge.draw_card()
            if ge.last_recycle:
                self._set_status("Draw pile empty — discard pile shuffled into new draw pile!")

            def _after_draw_anim():
                if drawn and drawn.can_play_on(ge.top_card, ge.current_colour):
                    c_colour = None
                    if isinstance(drawn, (WildCard, WildDrawFourCard)):
                        c_colour = self.ai_bot.choose_colour_after_draw(
                            ai_player, drawn, ge
                        )
                    self._set_status(f"{current} drew and plays {drawn}!")

                    # Animate the drawn card being played to discard
                    def _after_play_anim():
                        ge.play_card(drawn, c_colour)
                        self.play_counter += 1
                        self.db.log_played_card(
                            self.match_id, None, drawn.to_dict(), self.play_counter
                        )
                        if ge.game_over:
                            self.root.after(AI_PLAY_DELAY_MS,
                                            self._handle_game_over)
                        else:
                            self.root.after(AI_PLAY_DELAY_MS,
                                            self._show_game_board)

                    self.root.after(400,
                                   lambda: self._animate_play_card(
                                       drawn, side, False, _after_play_anim))
                else:
                    self._set_status(f"{current} drew a card (can't play).")
                    ge.pass_turn_after_draw()
                    if ge.game_over:
                        self.root.after(AI_PLAY_DELAY_MS,
                                        self._handle_game_over)
                    else:
                        self.root.after(AI_PLAY_DELAY_MS,
                                        self._show_game_board)

            self._animate_draw_to_opponent(current, _after_draw_anim)
        else:
            # AI plays a card — animate it sliding to the discard pile
            self._set_status(f"{current} plays {card}!")

            def _after_play_anim():
                ge.play_card(card, chosen_colour)
                self.play_counter += 1
                self.db.log_played_card(
                    self.match_id, None, card.to_dict(), self.play_counter
                )
                if ge.game_over:
                    self.root.after(AI_PLAY_DELAY_MS, self._handle_game_over)
                else:
                    self.root.after(AI_PLAY_DELAY_MS, self._show_game_board)

            self._animate_play_card(card, side, False, _after_play_anim)

    def _show_hint(self):
        ge = self.game_engine
        player_name = self.current_user["username"]
        player = ge.get_player(player_name)

        ai_names = self._get_ai_names()
        min_opp = min(ge.get_player(n).hand_size for n in ai_names)

        best_card, reason = dijkstra_best_move(
            player.hand, ge.top_card, ge.current_colour, min_opp
        )

        if best_card:
            messagebox.showinfo("Hint", f"💡 {reason}")
        else:
            messagebox.showinfo("Hint", reason)

    def _handle_game_over(self):
        ge = self.game_engine
        winner = ge.winner
        player_name = self.current_user["username"]

        winner_uid = self.current_user["user_id"] if winner == player_name else None
        hand_sizes = {
            self.current_user["user_id"]: ge.get_player(player_name).hand_size
        }
        self.db.end_match(self.match_id, winner_uid, hand_sizes)
        self._show_game_over_screen(winner)

    def _show_game_over_screen(self, winner):
        self._clear_container()

        player_name = self.current_user["username"]
        is_win = (winner == player_name)

        frame = tk.Frame(self.container, bg=PANEL_COLOUR, padx=50, pady=40)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        title = "🎉  YOU WIN!  🎉" if is_win else "💀  YOU LOSE  💀"
        colour = "#27AE60" if is_win else "#E74C3C"
        tk.Label(frame, text=title, font=("Arial", 36, "bold"),
                 fg=colour, bg=PANEL_COLOUR).pack(pady=(0, 10))

        tk.Label(frame, text=f"Winner: {winner}", font=("Arial", 16),
                 fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 20))

        stats = self.db.get_user_stats(self.current_user["user_id"])
        stats_text = (
            f"Total Games: {stats['total_games']}   |   "
            f"Wins: {stats['wins']}   |   "
            f"Losses: {stats['losses']}   |   "
            f"Win Rate: {stats['win_ratio']}%"
        )
        tk.Label(frame, text=stats_text, font=("Consolas", 12),
                 fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(pady=(0, 20))

        tk.Label(frame, text="Cards Played This Match:", font=("Arial", 13, "bold"),
                 fg=TEXT_COLOUR, bg=PANEL_COLOUR).pack(anchor="w", pady=(10, 5))

        played = self.game_engine.played_cards_log

        log_frame = tk.Frame(frame, bg=BG_COLOUR)
        log_frame.pack(fill="x")

        log_canvas = tk.Canvas(log_frame, bg=BG_COLOUR, height=120,
                               highlightthickness=0)
        log_scroll = tk.Scrollbar(log_frame, orient="horizontal",
                                  command=log_canvas.xview)
        log_canvas.configure(xscrollcommand=log_scroll.set)
        log_scroll.pack(side="bottom", fill="x")
        log_canvas.pack(side="top", fill="x")

        total_w = max(len(played) * 55 + 20, 600)
        log_canvas.configure(scrollregion=(0, 0, total_w, 120))

        for i, entry in enumerate(played):
            x = 10 + i * 55
            cd = entry["card"]
            colour_hex = COLOUR_MAP.get(cd["colour"], "#888")
            log_canvas.create_rectangle(x, 5, x + 48, 85,
                                        fill=colour_hex, outline="white", width=1)
            display = _card_display_text(cd["value"])
            log_canvas.create_text(x + 24, 45, text=display, fill="white",
                                   font=("Arial", 12, "bold"))
            log_canvas.create_text(x + 24, 98, text=entry["player"][:8],
                                   fill=TEXT_COLOUR, font=("Arial", 7))

        btn_frame = tk.Frame(frame, bg=PANEL_COLOUR)
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="Play Again", font=("Arial", 14, "bold"),
                  bg=BUTTON_COLOUR, fg="white", width=14,
                  command=lambda: self._start_game(self.num_ai_opponents)
                  ).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Main Menu", font=("Arial", 14, "bold"),
                  bg=ACCENT_COLOUR, fg="white", width=14,
                  command=self._show_main_menu).pack(side="left", padx=10)

    def _quit_game(self):
        if messagebox.askyesno("Quit",
                               "Are you sure you want to quit? It counts as a loss."):
            self.db.end_match(
                self.match_id, None,
                {self.current_user["user_id"]:
                     self.game_engine.get_player(
                         self.current_user["username"]).hand_size}
            )
            self._show_main_menu()
