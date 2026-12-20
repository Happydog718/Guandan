"""人机对战与自动评测共用的策略入口。"""
from agents import STRATEGIES, choose
from mcts import decide

PLAYERS = (*STRATEGIES, "mcts")


def add_search_options(parser):
    def positive(value):
        n = int(value)
        if n < 1:
            raise ValueError
        return n

    parser.add_argument("--iterations", type=positive, default=300,
                        help="每次 MCTS 决策的迭代次数，默认 300")
    parser.add_argument("--rollout", choices=("random", "greedy"), default="random",
                        help="模拟阶段双方使用的策略")


def select_move(name, game, rng, iterations, rollout):
    if name == "mcts":
        return decide(game, rng, iterations, rollout)
    return choose(name, game.hand, game.actions, rng)
