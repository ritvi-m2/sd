#- handles the game logic, turns, rules etc

import random
from data_structures import Stack, CircularDoublyLinkedList, merge_sort
from cards import (
    Card, NumberCard, SkipCard, ReverseCard, DrawTwoCard,
    WildCard, WildDrawFourCard, create_deck,
)


class Player:

    def __init__(self, name, is_ai=False):
        self.name = name
        self.is_ai = is_ai
        self._hand = {}  # card_id -> Card object

    def add_card(self, card):
        self._hand[card.card_id] = card

    def remove_card(self, card):
        return self._hand.pop(card.card_id, None)

    def get_card_by_id(self, card_id):
        return self._hand.get(card_id, None)

    @property
    def hand(self):
        # returns sorted hand using merge sort
        return merge_sort(list(self._hand.values()))

    @property
    def hand_unsorted(self):
        return list(self._hand.values())

    @property
    def hand_size(self):
        return len(self._hand)

    def get_playable_cards(self, top_card, current_colour):
        return [c for c in self._hand.values()
                if c.can_play_on(top_card, current_colour)]

    def __repr__(self):
        return f"Player({self.name}, cards={self.hand_size})"


class GameEngine:

    HAND_SIZE = 7

    def __init__(self, player_names, ai_flags=None):
        if ai_flags is None:
            ai_flags = [False] * len(player_names)

        self.players = {}
        self.turn_order = CircularDoublyLinkedList()
        for name, is_ai in zip(player_names, ai_flags):
            p = Player(name, is_ai)
            self.players[name] = p
            self.turn_order.append(name)

        self.draw_pile = Stack()
        self.discard_pile = []  # last element = top

        self.current_colour = None
        self.top_card = None
        self.winner = None
        self.game_over = False
        self.played_cards_log = []
        self.last_recycle = False

        num_advances = random.randint(0, len(player_names) - 1)
        for _ in range(num_advances):
            self.turn_order.advance()

        self._setup_game()

    def _setup_game(self):
        deck = create_deck()
        random.shuffle(deck)

        self.draw_pile.push_many(deck)

        for _ in range(self.HAND_SIZE):
            for name in self.turn_order.to_list():
                card = self.draw_pile.pop()
                self.players[name].add_card(card)

        # cant start with wild draw four
        first_card = self.draw_pile.pop()
        while isinstance(first_card, WildDrawFourCard):
            self.draw_pile.push(first_card)
            self.draw_pile.shuffle()
            first_card = self.draw_pile.pop()

        self.discard_pile.append(first_card)
        self.top_card = first_card

        if isinstance(first_card, WildCard):
            self.current_colour = random.choice(["red", "green", "blue", "yellow"])
        else:
            self.current_colour = first_card.colour

        if isinstance(first_card, SkipCard):
            self.turn_order.advance()
        elif isinstance(first_card, ReverseCard):
            self.turn_order.reverse_direction()
        elif isinstance(first_card, DrawTwoCard):
            target = self.turn_order.current
            self._draw_cards(target, 2)
            self.turn_order.advance()

    def current_player_name(self):
        return self.turn_order.current

    def current_player(self):
        return self.players[self.current_player_name()]

    def get_player(self, name):
        return self.players.get(name)

    def _recycle_discard_pile(self):
        self.last_recycle = False
        if self.draw_pile.size() > 0:
            return
        if len(self.discard_pile) <= 1:
            return
        top = self.discard_pile.pop()
        for card in self.discard_pile:
            if isinstance(card, (WildCard, WildDrawFourCard)):
                card.colour = "wild"
            self.draw_pile.push(card)
        self.discard_pile = [top]
        self.draw_pile.shuffle()
        self.last_recycle = True

    def _draw_cards(self, player_name, count):
        drawn = []
        for _ in range(count):
            self._recycle_discard_pile()
            if self.draw_pile.is_empty():
                break
            card = self.draw_pile.pop()
            self.players[player_name].add_card(card)
            drawn.append(card)
        return drawn

    def draw_card(self):
        name = self.current_player_name()
        drawn = self._draw_cards(name, 1)
        return drawn[0] if drawn else None

    def validate_play(self, card, player_name=None):
        if player_name is None:
            player_name = self.current_player_name()
        player = self.players[player_name]

        if player.get_card_by_id(card.card_id) is None:
            return False

        return card.can_play_on(self.top_card, self.current_colour)

    def play_card(self, card, chosen_colour=None):
        player_name = self.current_player_name()
        player = self.players[player_name]
        player.remove_card(card)

        gs = {
            "top_card": self.top_card,
            "current_colour": self.current_colour,
            "skip_next": False,
            "reverse": False,
            "draw_penalty": 0,
        }

        result = card.play_card(gs)

        self.top_card = gs["top_card"]
        self.discard_pile.append(card)

        if isinstance(card, (WildCard, WildDrawFourCard)):
            self.current_colour = chosen_colour
        else:
            self.current_colour = gs["current_colour"]

        self.played_cards_log.append({
            "player": player_name,
            "card": card.to_dict(),
            "resulting_colour": self.current_colour,
        })

        if player.hand_size == 0:
            self.winner = player_name
            self.game_over = True
            return result

        if gs["reverse"]:
            self.turn_order.reverse_direction()

        self.turn_order.advance()

        if gs["skip_next"]:
            target_name = self.current_player_name()
            if gs["draw_penalty"] > 0:
                self._draw_cards(target_name, gs["draw_penalty"])
            self.turn_order.advance()

        return result

    def pass_turn_after_draw(self):
        self.turn_order.advance()
