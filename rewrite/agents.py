"""策略只接收自己的手牌和合法动作。"""
from functools import lru_cache
from random import Random

from rules import PASS, Hand, Kind, Move, legal_moves, remove


def greedy_key(move: Move):
    return move.kind == Kind.BOMB, -len(move.cards), move.rank, move.cards


def make_solver(hand: Hand):
    """求不受对手干扰时的最少出牌手数，缓存仅在本次决策中使用。"""
    groups = [[] for _ in hand]
    for move in legal_moves(hand):
        if move.cards[0] != move.cards[-1]:
            groups[move.cards[0]].append(move)
    for group in groups:
        group.sort(key=lambda m: -len(m.cards))

    @lru_cache(maxsize=None)
    def solve(state: Hand) -> int:
        if not any(state):
            return 0
        # 拆牌方案可以任意重排，先处理含最小点数的那一手即可。
        r = next(i for i, n in enumerate(state) if n)
        # 若所有该点数的牌都不参与跨点数组合，一次出完最优。
        best = 1 + solve(state[:r] + (0,) + state[r+1:])
        for move in groups[r]:
            try:
                rest = remove(state, move)
            except ValueError:
                continue
            best = min(best, 1 + solve(rest))
            if best == 1:
                break
        return best

    return solve


STRATEGIES = ("random", "greedy", "dp")


def choose(strategy: str, hand: Hand, actions: tuple[Move, ...], rng: Random) -> Move:
    if strategy == "random":
        return rng.choice(actions)
    if strategy not in STRATEGIES:
        raise ValueError("未知策略")
    playable = [m for m in actions if m != PASS]
    if not playable:
        return PASS
    size = sum(hand)
    for move in playable:
        if len(move.cards) == size:
            return move
    if strategy == "greedy" or len(playable) == 1:
        return min(playable, key=greedy_key)
    solve = make_solver(hand)
    return min(playable, key=lambda m: (solve(remove(hand, m)), greedy_key(m)))
