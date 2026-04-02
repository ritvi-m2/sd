import heapq
from cards import (
    NumberCard, SkipCard, ReverseCard, DrawTwoCard,
    WildCard, WildDrawFourCard,
)


class HandState:

    def __init__(self, card_ids_frozenset, top_card, current_colour):
        self.card_ids = card_ids_frozenset
        self.top_card_repr = (top_card.colour, top_card.value)
        self.current_colour = current_colour

    def as_key(self):
        return (self.card_ids, self.top_card_repr, self.current_colour)

    def __eq__(self, other):
        return self.as_key() == other.as_key()

    def __hash__(self):
        return hash(self.as_key())

    def __lt__(self, other):
        return len(self.card_ids) < len(other.card_ids)

def _edge_weight(card, hand_size, opponent_hand_size):
    weight = 10.0

    if isinstance(card, WildDrawFourCard):
        weight = 1.0
    elif isinstance(card, WildCard):
        weight = 2.0
    elif isinstance(card, DrawTwoCard):
        weight = 3.0
    elif isinstance(card, SkipCard):
        weight = 4.0
    elif isinstance(card, ReverseCard):
        weight = 5.0
    elif isinstance(card, NumberCard):
        weight = 6.0 + (9 - card.value) * 0.3

    # if opponent is about to win, action cards become much more valuable
    if opponent_hand_size <= 2:
        if isinstance(card, (DrawTwoCard, WildDrawFourCard, SkipCard)):
            weight *= 0.3

    # when we're close to winning too, any play is good
    if hand_size <= 3:
        weight *= 0.5

    return weight

def dijkstra_best_move(player_hand, top_card, current_colour, opponent_hand_size):
    # finds the best card to play by treating hand states as a graph
    # returns (best_card, reason) or (None, message)
    card_map = {c.card_id: c for c in player_hand}
    start_ids = frozenset(card_map.keys())

    start_state = HandState(start_ids, top_card, current_colour)

    dist = {start_state.as_key(): 0.0}
    visited = set()

    pq = [(0.0, start_state)]

    best_terminal = None
    best_terminal_dist = float("inf")

    first_card_map = {}

    iterations = 0
    max_iterations = 5000

    while pq and iterations < max_iterations:
        iterations += 1
        current_dist, current_state = heapq.heappop(pq)
        state_key = current_state.as_key()

        if state_key in visited:
            continue
        visited.add(state_key)

        if len(current_state.card_ids) == 0:
            if current_dist < best_terminal_dist:
                best_terminal_dist = current_dist
                best_terminal = state_key
            continue

        current_top = _reconstruct_card_ref(current_state.top_card_repr, card_map)
        hand_cards = [card_map[cid] for cid in current_state.card_ids if cid in card_map]

        for card in hand_cards:
            if not card.can_play_on(current_top, current_state.current_colour):
                continue

            new_ids = current_state.card_ids - {card.card_id}
            if isinstance(card, (WildCard, WildDrawFourCard)):
                new_colour = _best_colour_from_ids(new_ids, card_map)
            else:
                new_colour = card.colour

            new_state = HandState(new_ids, card, new_colour)
            new_key = new_state.as_key()

            weight = _edge_weight(card, len(current_state.card_ids), opponent_hand_size)
            new_dist = current_dist + weight

            if new_key not in dist or new_dist < dist[new_key]:
                dist[new_key] = new_dist
                heapq.heappush(pq, (new_dist, new_state))

                if state_key == start_state.as_key():
                    first_card_map[new_key] = card.card_id
                elif state_key in first_card_map:
                    first_card_map[new_key] = first_card_map[state_key]

    # --- trace back to find what we should play first ---
    if best_terminal and best_terminal in first_card_map:
        best_first_id = first_card_map[best_terminal]
        best_card = card_map.get(best_first_id)
        if best_card:
            return best_card, f"Play {best_card} — shortest path to empty hand (cost {best_terminal_dist:.1f})"

    playable = [c for c in player_hand if c.can_play_on(top_card, current_colour)]
    if not playable:
        return None, "No playable cards — you must draw."

    best = min(playable, key=lambda c: _edge_weight(c, len(player_hand), opponent_hand_size))
    return best, f"Suggested: play {best} (best immediate strategic move)"

def _reconstruct_card_ref(card_repr, card_map):
    colour, value = card_repr
    for c in card_map.values():
        if c.colour == colour and c.value == value:
            return c
    # card isnt in hand anymore, make a dummy for comparison
    return _DummyCard(colour, value)


class _DummyCard:
    # standin for a card thats been played already
    def __init__(self, colour, value):
        self.colour = colour
        self.value = value
        self.card_id = -1


def _best_colour_from_ids(card_ids, card_map):
    counts = {"red": 0, "green": 0, "blue": 0, "yellow": 0}
    for cid in card_ids:
        c = card_map.get(cid)
        if c and c.colour in counts:
            counts[c.colour] += 1
    best = max(counts, key=counts.get)
    if counts[best] == 0:
        return "red"
    return best
