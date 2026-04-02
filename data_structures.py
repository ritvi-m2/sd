# stack, circular linked list, and merge sort for the game

import random

# ---- Stack ----
class Stack:

    def __init__(self):
        self._items = []

    def push(self, item):
        self._items.append(item)

    def pop(self):
        return self._items.pop()

    def peek(self):
        return self._items[-1]

    def is_empty(self):
        return len(self._items) == 0

    def size(self):
        return len(self._items)

    def shuffle(self):
        random.shuffle(self._items)

    def push_many(self, items):
        for item in items:
            self.push(item)


class CDLLNode:
    def __init__(self, data):
        self.data = data
        self.next = None
        self.prev = None


class CircularDoublyLinkedList:

    def __init__(self):
        self.head = None
        self._size = 0
        self._current = None
        self._clockwise = True  # direction of play

    def append(self, data):
        new_node = CDLLNode(data)
        if self.head is None:
            self.head = new_node
            new_node.next = new_node
            new_node.prev = new_node
            self._current = new_node
        else:
            tail = self.head.prev
            tail.next = new_node
            new_node.prev = tail
            new_node.next = self.head
            self.head.prev = new_node
        self._size += 1

    @property
    def current(self):
        return self._current.data

    def advance(self):
        if self._clockwise:
            self._current = self._current.next
        else:
            self._current = self._current.prev
        return self._current.data

    def reverse_direction(self):
        self._clockwise = not self._clockwise

    @property
    def direction_clockwise(self):
        return self._clockwise

    def peek_next(self):
        if self._clockwise:
            return self._current.next.data
        else:
            return self._current.prev.data

    def skip_next(self):
        # skip a player (advance twice)
        self.advance()
        return self.advance()

    def set_current_by_data(self, data):
        node = self.head
        for _ in range(self._size):
            if node.data == data:
                self._current = node
                return
            node = node.next

    def size(self):
        return self._size

    def to_list(self):
        result = []
        node = self.head
        for _ in range(self._size):
            result.append(node.data)
            node = node.next
        return result


# ---- Merge Sort for sorting player hands ----

_COLOUR_ORDER = {"red": 0, "green": 1, "blue": 2, "yellow": 3, "wild": 4}

_VALUE_ORDER = {
    "skip": 10, "reverse": 11, "draw_two": 12,
    "wild": 13, "wild_draw_four": 14,
}


def _card_sort_key(card):
    colour_rank = _COLOUR_ORDER.get(card.colour, 5)
    val = card.value
    if isinstance(val, int):
        value_rank = val
    else:
        value_rank = _VALUE_ORDER.get(val, 15)
    return (colour_rank, value_rank)


def merge_sort(cards):
    if len(cards) <= 1:
        return list(cards)

    mid = len(cards) // 2
    left = merge_sort(cards[:mid])
    right = merge_sort(cards[mid:])

    return _merge(left, right)


def _merge(left, right):
    result = []
    i = j = 0

    while i < len(left) and j < len(right):
        if _card_sort_key(left[i]) <= _card_sort_key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    result.extend(left[i:])
    result.extend(right[j:])
    return result
