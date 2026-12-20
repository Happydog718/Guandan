"""运行 python main.py 开始人机对战。"""
import argparse
from random import Random

from players import PLAYERS, add_search_options, select_move
from game import Game, deal
from rules import display, expand, parse


def play(strategy, rng, iterations=300, rollout="random"):
    game = Game(deal(rng))
    print(f"对手为 {strategy}。牌面以空格分隔，E 过牌，? 查看合法动作，Q 退出。")
    while game.winner is None:
        if game.player == 0:
            if strategy == "mcts":
                print(f"明牌模式，AI 手牌  {display(expand(game.hands[1]))}")
            print(f"\n你的手牌 ({sum(game.hand)})  {display(expand(game.hand))}")
            print("你先出牌" if game.previous is None else f"需要压过 {game.previous}")
            while True:
                line = input("出牌 > ").strip().upper()
                if line == "Q":
                    return
                if line == "?":
                    print(" / ".join(map(str, game.actions)))
                    continue
                try:
                    game.step(parse(line))
                    break
                except ValueError as err:
                    print(err)
        else:
            move = select_move(strategy, game, rng, iterations, rollout)
            game.step(move)
            print(f"AI {move}，剩余 {sum(game.hands[1])} 张")
    print("你赢了！" if game.winner == 0 else "AI 赢了。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="双人简化掼蛋")
    parser.add_argument("--ai", choices=PLAYERS, default="greedy")
    add_search_options(parser)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    try:
        play(args.ai, Random(args.seed), args.iterations, args.rollout)
    except (EOFError, KeyboardInterrupt):
        print("\n对局结束")
