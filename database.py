# handles all the SQLite stuff (users, matches, stats, admin)

import sqlite3
import hashlib
import os
import re
from datetime import datetime

DATABASE_FILE = "uno_game.db"

USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_]{3,20}$")
PASSWORD_REGEX = re.compile(r"^.{8,20}$")
PASSWORD_LETTER = re.compile(r"[A-Za-z]")
PASSWORD_DIGIT = re.compile(r"[0-9]")
PASSWORD_SPECIAL = re.compile(r"[^A-Za-z0-9]")

def hash_password(password, salt=None):
    # hash a password with PBKDF2, returns (hash_hex, salt_hex)
    if salt is None:
        salt = os.urandom(16)
    else:
        if isinstance(salt, str):
            salt = bytes.fromhex(salt)

    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return dk.hex(), salt.hex()


def verify_password(password, stored_hash, stored_salt):
    computed_hash, _ = hash_password(password, stored_salt)
    return computed_hash == stored_hash


# ---- Database Manager ----
class DatabaseManager:

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = DATABASE_FILE
        self.db_path = db_path
        self._connect()
        self._create_tables()

    def _connect(self):
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")

    def _create_tables(self):
        cursor = self.connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Users (
                user_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                username    TEXT    NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt        TEXT    NOT NULL,
                is_admin    INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT    NOT NULL
            )
        """)

    # --- Matches table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Matches (
                match_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time  TEXT    NOT NULL,
                end_time    TEXT,
                winner_id   INTEGER,
                FOREIGN KEY (winner_id) REFERENCES Users(user_id)
            )
        """)

        # MatchPlayers - links matches to players
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS MatchPlayers (
                match_player_id INTEGER PRIMARY KEY AUTOINCREMENT,
                match_id        INTEGER NOT NULL,
                user_id         INTEGER NOT NULL,
                final_hand_size INTEGER DEFAULT 0,
                FOREIGN KEY (match_id) REFERENCES Matches(match_id) ON DELETE CASCADE,
                FOREIGN KEY (user_id)  REFERENCES Users(user_id)
            )
        """)

        # PlayedCards - logs every card play
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS PlayedCards (
                play_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                match_id    INTEGER NOT NULL,
                user_id     INTEGER,
                card_colour TEXT    NOT NULL,
                card_value  TEXT    NOT NULL,
                card_type   TEXT    NOT NULL,
                play_order  INTEGER NOT NULL,
                FOREIGN KEY (match_id) REFERENCES Matches(match_id) ON DELETE CASCADE,
                FOREIGN KEY (user_id)  REFERENCES Users(user_id)
            )
        """)

        self.connection.commit()

    def validate_username(self, username):
        return bool(USERNAME_REGEX.match(username))

    def validate_password(self, password):
        if not PASSWORD_REGEX.match(password):
            return False, "Password must be 8-20 characters long."
        if not PASSWORD_LETTER.search(password):
            return False, "Password must contain at least one letter."
        if not PASSWORD_DIGIT.search(password):
            return False, "Password must contain at least one number."
        if not PASSWORD_SPECIAL.search(password):
            return False, "Password must contain at least one special character."
        return True, ""

    def register_user(self, username, password, is_admin=False):
        if not self.validate_username(username):
            return False, "Username must be 3-20 characters (letters, numbers, underscores)."
        pw_valid, pw_msg = self.validate_password(password)
        if not pw_valid:
            return False, pw_msg

        pw_hash, salt = hash_password(password)
        now = datetime.now().isoformat()

        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT INTO Users (username, password_hash, salt, is_admin, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (username, pw_hash, salt, int(is_admin), now),
            )
            self.connection.commit()
            return True, cursor.lastrowid
        except sqlite3.IntegrityError:
            return False, "Username already exists."

    def login_user(self, username, password):
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT * FROM Users WHERE username = ?", (username,)
        )
        row = cursor.fetchone()
        if row is None:
            return False, "User not found."
        if not verify_password(password, row["password_hash"], row["salt"]):
            return False, "Incorrect password."
        return True, dict(row)

    def get_user_by_id(self, user_id):
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM Users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def is_admin(self, user_id):
        user = self.get_user_by_id(user_id)
        return user and user["is_admin"] == 1

    def start_match(self, user_ids):
        now = datetime.now().isoformat()
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO Matches (start_time) VALUES (?)", (now,)
        )
        match_id = cursor.lastrowid

        for uid in user_ids:
            if uid is not None:
                cursor.execute(
                    "INSERT INTO MatchPlayers (match_id, user_id) VALUES (?, ?)",
                    (match_id, uid),
                )

        self.connection.commit()
        return match_id

    def end_match(self, match_id, winner_user_id, player_hand_sizes=None):
        now = datetime.now().isoformat()
        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE Matches SET end_time = ?, winner_id = ? WHERE match_id = ?",
            (now, winner_user_id, match_id),
        )

        if player_hand_sizes:
            for uid, size in player_hand_sizes.items():
                if uid is not None:
                    cursor.execute(
                        "UPDATE MatchPlayers SET final_hand_size = ? "
                        "WHERE match_id = ? AND user_id = ?",
                        (size, match_id, uid),
                    )

        self.connection.commit()

    def log_played_card(self, match_id, user_id, card_dict, play_order):
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO PlayedCards "
            "(match_id, user_id, card_colour, card_value, card_type, play_order) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (match_id, user_id, card_dict["colour"],
             str(card_dict["value"]), card_dict["type"], play_order),
        )
        self.connection.commit()

    def get_user_stats(self, user_id):
        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT COUNT(*) AS total_games
            FROM MatchPlayers
            INNER JOIN Matches ON MatchPlayers.match_id = Matches.match_id
            WHERE MatchPlayers.user_id = ?
              AND Matches.end_time IS NOT NULL
        """, (user_id,))
        total = cursor.fetchone()["total_games"]

        cursor.execute("""
            SELECT COUNT(*) AS wins
            FROM Matches
            WHERE winner_id = ?
              AND end_time IS NOT NULL
        """, (user_id,))
        wins = cursor.fetchone()["wins"]

        losses = total - wins
        ratio = (wins / total * 100) if total > 0 else 0.0

        return {
            "total_games": total,
            "wins": wins,
            "losses": losses,
            "win_ratio": round(ratio, 1),
        }

    def get_match_history(self, user_id, limit=20):
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT
                Matches.match_id,
                Matches.start_time,
                Matches.end_time,
                Matches.winner_id,
                MatchPlayers.final_hand_size,
                CASE
                    WHEN Matches.winner_id = ? THEN 'Win'
                    ELSE 'Loss'
                END AS result
            FROM MatchPlayers
            INNER JOIN Matches ON MatchPlayers.match_id = Matches.match_id
            WHERE MatchPlayers.user_id = ?
              AND Matches.end_time IS NOT NULL
            ORDER BY Matches.end_time DESC
            LIMIT ?
        """, (user_id, user_id, limit))
        return [dict(row) for row in cursor.fetchall()]

    def get_played_cards_for_match(self, match_id):
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT
                PlayedCards.card_colour,
                PlayedCards.card_value,
                PlayedCards.card_type,
                PlayedCards.play_order,
                Users.username
            FROM PlayedCards
            INNER JOIN Users ON PlayedCards.user_id = Users.user_id
            WHERE PlayedCards.match_id = ?
            ORDER BY PlayedCards.play_order ASC
        """, (match_id,))
        return [dict(row) for row in cursor.fetchall()]

    def get_leaderboard(self, top_n=10):
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT
                Users.username,
                COUNT(MatchPlayers.match_id) AS total_games,
                SUM(CASE WHEN Matches.winner_id = Users.user_id THEN 1 ELSE 0 END) AS wins,
                ROUND(
                    SUM(CASE WHEN Matches.winner_id = Users.user_id THEN 1.0 ELSE 0.0 END)
                    / COUNT(MatchPlayers.match_id) * 100, 1
                ) AS win_rate
            FROM Users
            INNER JOIN MatchPlayers ON Users.user_id = MatchPlayers.user_id
            INNER JOIN Matches ON MatchPlayers.match_id = Matches.match_id
            WHERE Matches.end_time IS NOT NULL
            GROUP BY Users.user_id
            HAVING total_games > 0
            ORDER BY wins DESC, win_rate DESC
            LIMIT ?
        """, (top_n,))
        return [dict(row) for row in cursor.fetchall()]

    # --- Admin stuff ---
    def admin_delete_matches_before(self, date_str, admin_user_id):
        if not self.is_admin(admin_user_id):
            return 0, "Permission denied: not an admin."

        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM Matches WHERE end_time < ?",
            (date_str,)
        )
        count = cursor.fetchone()["cnt"]

        cursor.execute(
            "DELETE FROM Matches WHERE end_time < ?", (date_str,)
        )
        self.connection.commit()
        return count, f"Deleted {count} match(es) before {date_str}."

    def admin_delete_match_by_id(self, match_id, admin_user_id):
        if not self.is_admin(admin_user_id):
            return False, "Permission denied."

        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM Matches WHERE match_id = ?", (match_id,))
        self.connection.commit()
        return cursor.rowcount > 0, "Deleted." if cursor.rowcount > 0 else "Not found."

    def admin_delete_all_matches(self, admin_user_id):
        if not self.is_admin(admin_user_id):
            return 0, "Permission denied: not an admin."

        cursor = self.connection.cursor()
        cursor.execute("SELECT COUNT(*) AS cnt FROM Matches")
        count = cursor.fetchone()["cnt"]

        cursor.execute("DELETE FROM Matches")
        self.connection.commit()
        return count, f"Deleted all {count} match record(s)."

    def admin_delete_user(self, target_username, admin_user_id):
        # cant delete yourself
        if not self.is_admin(admin_user_id):
            return False, "Permission denied: not an admin."

        cursor = self.connection.cursor()
        cursor.execute("SELECT user_id FROM Users WHERE username = ?", (target_username,))
        row = cursor.fetchone()
        if row is None:
            return False, f"User '{target_username}' not found."

        target_id = row["user_id"]
        if target_id == admin_user_id:
            return False, "Cannot delete your own account."

        cursor.execute("DELETE FROM MatchPlayers WHERE user_id = ?", (target_id,))
        cursor.execute("DELETE FROM PlayedCards WHERE user_id = ?", (target_id,))
        cursor.execute("UPDATE Matches SET winner_id = NULL WHERE winner_id = ?", (target_id,))
        cursor.execute("DELETE FROM Users WHERE user_id = ?", (target_id,))
        self.connection.commit()
        return True, f"User '{target_username}' and their data have been deleted."

    def admin_get_all_users(self, admin_user_id):
        if not self.is_admin(admin_user_id):
            return []

        cursor = self.connection.cursor()
        cursor.execute("SELECT username, is_admin, created_at FROM Users ORDER BY username")
        return [dict(row) for row in cursor.fetchall()]

    def admin_reset_user_stats(self, target_username, admin_user_id):
        if not self.is_admin(admin_user_id):
            return False, "Permission denied: not an admin."

        cursor = self.connection.cursor()
        cursor.execute("SELECT user_id FROM Users WHERE username = ?", (target_username,))
        row = cursor.fetchone()
        if row is None:
            return False, f"User '{target_username}' not found."

        target_id = row["user_id"]
        cursor.execute("DELETE FROM PlayedCards WHERE user_id = ?", (target_id,))
        cursor.execute("DELETE FROM MatchPlayers WHERE user_id = ?", (target_id,))
        cursor.execute("UPDATE Matches SET winner_id = NULL WHERE winner_id = ?", (target_id,))
        self.connection.commit()
        return True, f"All match data for '{target_username}' has been reset."

    def update_username(self, user_id, new_username):
        if not self.validate_username(new_username):
            return False, "Username must be 3-20 characters (letters, numbers, underscores)."
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE Users SET username = ? WHERE user_id = ?",
                (new_username, user_id),
            )
            self.connection.commit()
            return True, new_username
        except sqlite3.IntegrityError:
            return False, "Username already exists."

    def update_password(self, user_id, current_password, new_password):
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT password_hash, salt FROM Users WHERE user_id = ?", (user_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return False, "User not found."
        if not verify_password(current_password, row["password_hash"], row["salt"]):
            return False, "Current password is incorrect."

        pw_valid, pw_msg = self.validate_password(new_password)
        if not pw_valid:
            return False, pw_msg

        pw_hash, salt = hash_password(new_password)
        cursor.execute(
            "UPDATE Users SET password_hash = ?, salt = ? WHERE user_id = ?",
            (pw_hash, salt, user_id),
        )
        self.connection.commit()
        return True, "Password updated successfully."

    # ---
    def close(self):
        self.connection.close()
        self.connection = None
