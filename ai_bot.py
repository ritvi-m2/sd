# the AI opponent logic (heuristic scoring + minimax)

import random
from cards import (
    NumberCard, SkipCard, ReverseCard, DrawTwoCard,
    WildCard, WildDrawFourCard,
)


class HeuristicAnalyser:

    @staticmethod
    def colour_count(hand, colour):
        return sum(1 for c in hand if c.colour == colour)

    @staticmethod
    def score_card(card, hand, opponent_hand_size, top_card, current_colour):
        score = 0.0
        hand_size = len(hand)

        if isinstance(card, WildDrawFourCard):
            score += 50
        elif isinstance(card, WildCard):
            score += 40
        elif isinstance(card, DrawTwoCard):
            score += 30
        elif isinstance(card, SkipCard):
            score += 25
        elif isinstance(card, ReverseCard):
            score += 20
        elif isinstance(card, NumberCard):
            score += card.value

        if card.colour != "wild":
            count = HeuristicAnalyser.colour_count(hand, card.colour)
            score += count * 3

        # if opponent is nearly out, play aggressively
        if opponent_hand_size <= 2:
            if isinstance(card, (DrawTwoCard, WildDrawFourCard, SkipCard)):
                score += 35
            elif isinstance(card, ReverseCard):
                score += 15

        # endgame: dump high point cards
        if hand_size <= 3:
            score += card.points * 0.5

        # dont waste wilds too early
        if isinstance(card, (WildCard, WildDrawFourCard)) and hand_size > 4:
            score -= 15

        return score

    @staticmethod
    def best_colour_for_hand(hand):
        counts = {"red": 0, "green": 0, "blue": 0, "yellow": 0}
        for card in hand:
            if card.colour in counts:
                counts[card.colour] += 1
        best = max(counts, key=counts.get)
        if counts[best] == 0:
            return random.choice(["red", "green", "blue", "yellow"])
        return best

class MinimaxSolver:
    # opponent hand is unknown so we simulate with random plausible cards

    MAX_DEPTH = 3

    def __init__(self, ai_hand, top_card, current_colour,
                 opponent_hand_size, discard_pile_cards):
        self.ai_hand = list(ai_hand)
        self.top_card = top_card
        self.current_colour = current_colour
        self.opponent_hand_size = opponent_hand_size
        self.discard_pile_cards = discard_pile_cards

    def _simulate_opponent_hand(self):
        # builds a plausible opponent hand from unseen cards
        from cards import create_deck

        known_ids = set()
        for c in self.ai_hand:
            known_ids.add(c.card_id)
        for c in self.discard_pile_cards:
            if hasattr(c, "card_id"):
                known_ids.add(c.card_id)
        known_ids.add(self.top_card.card_id)

        all_cards = create_deck()
        unknown = [c for c in all_cards if c.card_id not in known_ids]
        random.shuffle(unknown)

        hand_size = min(self.opponent_hand_size, len(unknown))
        return unknown[:hand_size]

    def evaluate_state(self, ai_hand, opp_hand_size, top_card, current_colour):
        if len(ai_hand) == 0:
            return 1000
        if opp_hand_size == 0:
            return -1000

        score = 0
        score -= len(ai_hand) * 10
        score += opp_hand_size * 10

        playable = [c for c in ai_hand
                    if c is not None and c.can_play_on(top_card, current_colour)]
        score += len(playable) * 5

        return score

    def minimax(self, ai_hand, opp_hand, top_card, current_colour,
                depth, is_maximising, alpha=-float("inf"), beta=float("inf")):
        if len(ai_hand) == 0:
            return 1000 - depth
        if len(opp_hand) == 0:
            return -1000 + depth
        if depth >= self.MAX_DEPTH:
            return self.evaluate_state(
                ai_hand, len(opp_hand), top_card, current_colour
            )

        if is_maximising:
            max_eval = -float("inf")
            playable = [c for c in ai_hand
                        if c is not None and c.can_play_on(top_card, current_colour)]
            if not playable:
                val = self.evaluate_state(
                    ai_hand, len(opp_hand), top_card, current_colour
                ) - 5
                return val

            for card in playable:
                new_hand = [c for c in ai_hand if c.card_id != card.card_id]
                new_colour = current_colour
                new_opp_hand = list(opp_hand)

                if isinstance(card, (WildCard, WildDrawFourCard)):
                    new_colour = HeuristicAnalyser.best_colour_for_hand(new_hand)
                else:
                    new_colour = card.colour

                if isinstance(card, DrawTwoCard):
                    new_opp_hand.extend([None, None])
                elif isinstance(card, WildDrawFourCard):
                    new_opp_hand.extend([None, None, None, None])

                skip_opponent = isinstance(card, (SkipCard, DrawTwoCard, WildDrawFourCard))

                if skip_opponent:
                    val = self.minimax(
                        new_hand, new_opp_hand, card, new_colour,
                        depth + 1, True, alpha, beta
                    )
                else:
                    val = self.minimax(
                        new_hand, new_opp_hand, card, new_colour,
                        depth + 1, False, alpha, beta
                    )

                max_eval = max(max_eval, val)
                alpha = max(alpha, val)
                if beta <= alpha:
                    break

            return max_eval

        else:
            min_eval = float("inf")
            playable = [c for c in opp_hand
                        if c is not None and c.can_play_on(top_card, current_colour)]
            if not playable:
                val = self.evaluate_state(
                    ai_hand, len(opp_hand), top_card, current_colour
                ) + 5
                return val

            for card in playable[:5]:  # limit branching so it doesnt take forever
                new_opp = [c for c in opp_hand if c is None or c.card_id != card.card_id]
                new_colour = current_colour
                new_ai = list(ai_hand)

                if isinstance(card, (WildCard, WildDrawFourCard)):
                    new_colour = random.choice(["red", "green", "blue", "yellow"])
                elif card.colour != "wild":
                    new_colour = card.colour

                if isinstance(card, DrawTwoCard):
                    new_ai.extend([None, None])
                elif isinstance(card, WildDrawFourCard):
                    new_ai.extend([None, None, None, None])

                skip_ai = isinstance(card, (SkipCard, DrawTwoCard, WildDrawFourCard))

                if skip_ai:
                    val = self.minimax(
                        new_ai, new_opp, card, new_colour,
                        depth + 1, False, alpha, beta
                    )
                else:
                    val = self.minimax(
                        new_ai, new_opp, card, new_colour,
                        depth + 1, True, alpha, beta
                    )

                min_eval = min(min_eval, val)
                beta = min(beta, val)
                if beta <= alpha:
                    break

            return min_eval

class AIBot:

    def __init__(self):
        self.heuristic = HeuristicAnalyser()

    def choose_card(self, ai_player, game_engine):
        hand = ai_player.hand_unsorted
        top_card = game_engine.top_card
        current_colour = game_engine.current_colour
        playable = ai_player.get_playable_cards(top_card, current_colour)

        if not playable:
            return None, None

        opponent_sizes = {
            name: p.hand_size
            for name, p in game_engine.players.items()
            if name != ai_player.name
        }
        min_opp_size = min(opponent_sizes.values())

        scored = []
        for card in playable:
            h_score = self.heuristic.score_card(
                card, hand, min_opp_size, top_card, current_colour
            )
            scored.append((card, h_score))

        scored.sort(key=lambda x: x[1], reverse=True)

        top_candidates = scored[:4]

        discard_cards = game_engine.discard_pile

        solver = MinimaxSolver(
            ai_hand=hand,
            top_card=top_card,
            current_colour=current_colour,
            opponent_hand_size=min_opp_size,
            discard_pile_cards=discard_cards,
        )
        opp_hand = solver._simulate_opponent_hand()

        best_card = None
        best_score = -float("inf")

        for card, h_score in top_candidates:
            new_hand = [c for c in hand if c.card_id != card.card_id]
            new_colour = current_colour
            if isinstance(card, (WildCard, WildDrawFourCard)):
                new_colour = HeuristicAnalyser.best_colour_for_hand(new_hand)
            else:
                new_colour = card.colour

            m_score = solver.minimax(
                new_hand, opp_hand, card, new_colour,
                depth=1, is_maximising=False,
            )

            combined = h_score * 0.6 + m_score * 0.4
            if combined > best_score:
                best_score = combined
                best_card = card

        chosen_colour = None
        if isinstance(best_card, (WildCard, WildDrawFourCard)):
            remaining = [c for c in hand if c.card_id != best_card.card_id]
            chosen_colour = HeuristicAnalyser.best_colour_for_hand(remaining)

        return best_card, chosen_colour

    def choose_colour_after_draw(self, ai_player, drawn_card, game_engine):
        remaining = [c for c in ai_player.hand_unsorted
                     if c.card_id != drawn_card.card_id]
        return HeuristicAnalyser.best_colour_for_hand(remaining)
