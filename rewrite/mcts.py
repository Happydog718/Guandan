"""完全信息双人 MCTS。所有节点的 wins 均从根玩家视角统计。"""
from math import log, sqrt
from random import Random

from agents import choose
from game import Game
from rules import Move


class Node:
    def __init__(self, state: Game):
        self.state = state
        self.untried = list(state.actions)
        self.children: dict[Move, Node] = {}
        self.visits = self.wins = 0

    def select(self, root_player: int):
        """仅在全部子节点都已访问时调用。双方各自最大化自己的胜率。"""
        exploration = 2 * log(self.visits)

        def uct(child):
            rate = child.wins / child.visits
            if self.state.player != root_player:
                rate = 1 - rate
            return rate + sqrt(exploration / child.visits)

        return max(self.children.values(), key=uct)

    def expand(self, rng: Random):
        move = self.untried.pop(rng.randrange(len(self.untried)))
        state = self.state.clone()
        state.step(move)
        child = Node(state)
        self.children[move] = child
        return child

    def best_move(self) -> Move:
        # 真实出牌不再加探索奖励，访问次数相同则比较胜率。
        return max(self.children, key=lambda m: (
            self.children[m].visits, self.children[m].wins
        ))


def simulate(state: Game, policy: str, rng: Random) -> int:
    game = state.clone()
    while game.winner is None:
        game.step(choose(policy, game.hand, game.actions, rng))
    return game.winner


def search(game: Game, rng: Random, iterations=300, rollout="random") -> Node:
    """返回根节点，便于查看每个动作的访问次数、胜场和子树。"""
    if game.winner is not None or iterations < 1:
        raise ValueError("需要未结束的牌局和正数迭代预算")
    if rollout not in ("random", "greedy"):
        raise ValueError("模拟策略仅支持 random 或 greedy")
    root = Node(game.clone())
    for _ in range(iterations):
        node = root
        path = [node]

        # 1. 选择。沿已有树向下走，直到终局或仍有未尝试的动作。
        while node.state.winner is None and not node.untried:
            node = node.select(root.state.player)
            path.append(node)

        # 2. 扩展。每次最多创建一个新节点。
        if node.untried:
            node = node.expand(rng)
            path.append(node)

        # 3. 模拟。已到终局时直接使用胜者。
        winner = simulate(node.state, rollout, rng)

        # 4. 回传。路径中包括根节点和本次扩展的节点。
        for visited in reversed(path):
            visited.visits += 1
            visited.wins += int(winner == root.state.player)
    return root


def decide(game: Game, rng: Random, iterations=300, rollout="random") -> Move:
    if game.winner is not None:
        raise ValueError("牌局已结束")
    if len(game.actions) == 1:
        return game.actions[0]
    # 能直接获胜时，不让有限预算下的采样误差影响结果。
    size = sum(game.hand)
    for move in game.actions:
        if len(move.cards) == size:
            return move
    return search(game, rng, iterations, rollout).best_move()
