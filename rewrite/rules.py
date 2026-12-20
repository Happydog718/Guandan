"""双人简化掼蛋。手牌用 13 个计数表示，动作使用从小到大的点数。"""
from collections import Counter
from functools import lru_cache
from dataclasses import dataclass
from enum import Enum

LABELS = "3 4 5 6 7 8 9 10 J Q K A 2".split()
VALUES = {label: i for i, label in enumerate(LABELS)}
Hand = tuple[int, ...]


def make_hand(cards) -> Hand:
    counts = [0] * len(LABELS)
    for r in cards:
        if r not in range(13) or counts[r] >= 8:
            raise ValueError("牌面或数量超出两副牌的范围")
        counts[r] += 1
    return tuple(counts)


def expand(hand: Hand):
    return tuple(r for r, n in enumerate(hand) for _ in range(n))


def display(cards):
    return " ".join(LABELS[r] for r in cards)


class Kind(Enum):
    SINGLE = "单张"
    PAIR = "对子"
    TRIPLE = "三张"
    FULL = "三带二"
    STRAIGHT = "顺子"
    PAIRS = "三连对"
    TRIPLES = "钢板"
    BOMB = "炸弹"
    PASS = "过"


@dataclass(frozen=True)
class Move:
    kind: Kind
    rank: int
    cards: tuple[int, ...]

    def __str__(self):
        return f"{self.kind.value} {display(self.cards)}".rstrip()


PASS = Move(Kind.PASS, -1, ())


def identify(cards) -> Move:
    cards = tuple(sorted(cards))
    if not cards or cards[0] < 0 or cards[-1] >= 13:
        raise ValueError("请提供有效的牌")
    counts = Counter(cards)
    pattern = sorted(counts.values())
    if len(counts) == 1 and len(cards) <= 8:
        kind = {1: Kind.SINGLE, 2: Kind.PAIR, 3: Kind.TRIPLE}.get(len(cards), Kind.BOMB)
        return Move(kind, cards[0], cards)
    if pattern == [2, 3]:
        return Move(Kind.FULL, cards[2], cards)
    if cards[-1] - cards[0] + 1 == len(counts):
        if len(counts) >= 5 and len(cards) == len(counts):
            return Move(Kind.STRAIGHT, cards[-1], cards)
        if pattern == [2, 2, 2]:
            return Move(Kind.PAIRS, cards[-1], cards)
        if pattern == [3, 3]:
            return Move(Kind.TRIPLES, cards[-1], cards)
    raise ValueError("牌型不合法")


def parse(text: str) -> Move:
    tokens = text.upper().split()
    if tokens == ["E"]:
        return PASS
    try:
        return identify(VALUES[t] for t in tokens)
    except KeyError as err:
        raise ValueError(f"无法识别牌面 {err.args[0]}") from None


def beats(move: Move, previous: Move | None):
    if move == PASS:
        return previous is not None
    if previous is None:
        return True
    if move.kind == Kind.BOMB:
        return previous.kind != Kind.BOMB or (
            len(move.cards), move.rank
        ) > (len(previous.cards), previous.rank)
    return (move.kind == previous.kind and len(move.cards) == len(previous.cards)
            and move.rank > previous.rank)


def remove(hand: Hand, move: Move) -> Hand:
    remaining = list(hand)
    for r in move.cards:
        remaining[r] -= 1
        if remaining[r] < 0:
            raise ValueError("手牌不足")
    return tuple(remaining)


def combinations_by_type(hand: Hand):
    """直接构造点数组合。同点数的实体牌无需区分。"""
    for r, count in enumerate(hand):
        for size in range(1, count + 1):
            yield (r,) * size
        if count >= 3:
            for p, n in enumerate(hand):
                if p != r and n >= 2:
                    yield (r,) * 3 + (p,) * 2

    # 每个点数的重复次数、最短连续长度、最长连续长度
    for repeat, low, high in [(1, 5, 13), (2, 3, 3), (3, 2, 2)]:
        for start in range(14 - low):
            run = ()
            for end in range(start, min(start + high, 13)):
                if hand[end] < repeat:
                    break
                run += (end,) * repeat
                if end - start + 1 >= low:
                    yield run


@lru_cache(maxsize=4096)
def all_moves(hand: Hand):
    """搜索会反复遇到相同手牌，缓存与上一手无关的全部动作。"""
    return tuple(map(identify, combinations_by_type(hand)))


def legal_moves(hand: Hand, previous: Move | None = None):
    for move in all_moves(hand):
        if beats(move, previous):
            yield move
    if previous is not None:
        yield PASS
