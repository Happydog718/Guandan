"""游戏环境。0 号先手，过牌后另一方重新领出。"""
from copy import copy
from random import Random

from rules import PASS, Hand, Move, legal_moves, make_hand, remove


def deal(rng: Random):
    deck = rng.sample(list(range(13)) * 8, 54)
    return make_hand(deck[:27]), make_hand(deck[27:])


class Game:
    def __init__(self, hands: tuple[Hand, Hand]):
        self.hands = list(hands)
        self.player = 0
        self.previous: Move | None = None
        self.winner: int | None = None
        self.actions = tuple(legal_moves(hands[0]))

    @property
    def hand(self):
        return self.hands[self.player]

    def clone(self):
        """手牌元组和动作均不可变，只需隔离存放双方手牌的列表。"""
        other = copy(self)
        other.hands = self.hands.copy()
        return other

    def step(self, move: Move):
        if self.winner is not None or move not in self.actions:
            raise ValueError("不能这样出牌，请检查手牌数量、牌型和大小")
        self.hands[self.player] = remove(self.hand, move)
        if not any(self.hand):
            self.winner = self.player
            self.actions = ()
            return
        self.previous = None if move == PASS else move
        self.player = 1 - self.player
        self.actions = tuple(legal_moves(self.hand, self.previous))
