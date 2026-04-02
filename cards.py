
class Card:
    _next_id = 0

    def __init__(self, colour, value, points):
        self.card_id = Card._next_id
        Card._next_id += 1
        self.colour = colour
        self.value = value
        self.points = points

    def can_play_on(self, top_card, current_colour):
        pass

    def play_card(self, game_state):
        pass

    def __repr__(self):
        return f"{self.colour} {self.value}"

    def to_dict(self):
        return {
            "card_id": self.card_id,
            "colour": self.colour,
            "value": self.value,
            "type": type(self).__name__,
        }

class NumberCard(Card):

    def __init__(self, colour, number):
        super().__init__(colour, number, points=number)

    def can_play_on(self, top_card, current_colour):
        return self.colour == current_colour or self.value == top_card.value

    def play_card(self, game_state):
        game_state["top_card"] = self
        game_state["current_colour"] = self.colour
        return {"action": "number", "card": self}

class SkipCard(Card):

    def __init__(self, colour):
        super().__init__(colour, "skip", points=20)

    def can_play_on(self, top_card, current_colour):
        return self.colour == current_colour or top_card.value == "skip"

    def play_card(self, game_state):
        game_state["top_card"] = self
        game_state["current_colour"] = self.colour
        game_state["skip_next"] = True
        return {"action": "skip", "card": self}

class ReverseCard(Card):

    def __init__(self, colour):
        super().__init__(colour, "reverse", points=20)

    def can_play_on(self, top_card, current_colour):
        return self.colour == current_colour or top_card.value == "reverse"

    def play_card(self, game_state):
        game_state["top_card"] = self
        game_state["current_colour"] = self.colour
        game_state["reverse"] = True
        return {"action": "reverse", "card": self}

class DrawTwoCard(Card):

    def __init__(self, colour):
        super().__init__(colour, "draw_two", points=20)

    def can_play_on(self, top_card, current_colour):
        return self.colour == current_colour or top_card.value == "draw_two"

    def play_card(self, game_state):
        game_state["top_card"] = self
        game_state["current_colour"] = self.colour
        game_state["draw_penalty"] = 2
        game_state["skip_next"] = True
        return {"action": "draw_two", "card": self}

class WildCard(Card):

    def __init__(self):
        super().__init__("wild", "wild", points=50)

    def can_play_on(self, top_card, current_colour):
        return True

    def play_card(self, game_state):
        game_state["top_card"] = self
        return {"action": "wild", "card": self}  # colour gets set by caller

class WildDrawFourCard(Card):

    def __init__(self):
        super().__init__("wild", "wild_draw_four", points=50)

    def can_play_on(self, top_card, current_colour):
        return True

    def play_card(self, game_state):
        game_state["top_card"] = self
        game_state["draw_penalty"] = 4
        game_state["skip_next"] = True
        return {"action": "wild_draw_four", "card": self}

def create_deck():
    deck = []
    colours = ["red", "green", "blue", "yellow"]

    for colour in colours:
        deck.append(NumberCard(colour, 0))  # one 0 per colour
        for number in range(1, 10):  # two each of 1-9
            deck.append(NumberCard(colour, number))
            deck.append(NumberCard(colour, number))
        for _ in range(2):
            deck.append(SkipCard(colour))
            deck.append(ReverseCard(colour))
            deck.append(DrawTwoCard(colour))

    for _ in range(4):
        deck.append(WildCard())
        deck.append(WildDrawFourCard())

    return deck
