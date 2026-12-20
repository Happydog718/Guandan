"""同一副手牌交换策略位置，各打一局。"""
import argparse
from random import Random
from time import perf_counter

from players import PLAYERS, add_search_options, select_move
from game import Game, deal


def evaluate(names, pairs, seed, iterations=300, rollout="random"):
    rng = Random(seed)
    wins, turns, elapsed = [0, 0], [0, 0], [0., 0.]
    for _ in range(pairs):
        hands = deal(rng)
        for swap in (0, 1):
            game = Game(hands)
            players = [Random(rng.getrandbits(64)) for _ in names]
            while game.winner is None:
                i = game.player ^ swap
                start = perf_counter()
                move = select_move(names[i], game, players[i], iterations, rollout)
                elapsed[i] += perf_counter() - start
                turns[i] += 1
                game.step(move)
            wins[game.winner ^ swap] += 1
    games = pairs * 2
    print(f"{games} 局，平均每局 {sum(turns)/games:.1f} 次行动（含过牌）")
    for i, name in enumerate(names):
        print(f"{name}  胜 {wins[i]} 局  胜率 {wins[i]/games:.1%}  "
              f"平均决策 {elapsed[i]*1000/turns[i]:.3f} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", choices=PLAYERS)
    parser.add_argument("second", choices=PLAYERS)
    add_search_options(parser)
    parser.add_argument("--pairs", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.pairs < 1:
        parser.error("--pairs 必须为正数")
    evaluate((args.first, args.second), args.pairs, args.seed, args.iterations, args.rollout)
