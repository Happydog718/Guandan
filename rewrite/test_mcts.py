import unittest
from random import Random

from game import Game, deal
from mcts import Node, decide, search
from rules import PASS, make_hand, parse


def snapshot(game):
    return tuple(game.hands), game.player, game.previous, game.winner, game.actions


class TestMCTS(unittest.TestCase):
    def test_tree_and_state(self):
        game = Game(deal(Random(42)))
        game.step(parse("3"))
        before = snapshot(game)
        root = search(game, Random(7), 150)
        self.assertEqual(snapshot(game), before)
        self.assertEqual(snapshot(root.state), before)
        self.assertEqual(root.visits, 150)
        self.assertEqual(set(root.children), set(game.actions))
        self.assertTrue(any(c.children for c in root.children.values()))

        def check(node):
            self.assertTrue(0 <= node.wins <= node.visits)
            if node.state.winner is not None:
                self.assertFalse(node.children)
                self.assertEqual(node.wins, node.visits if node.state.winner == game.player else 0)
                return
            self.assertEqual(sum(c.visits for c in node.children.values()),
                             node.visits - int(node is not root))
            for move, child in node.children.items():
                expected = node.state.clone()
                expected.step(move)
                self.assertEqual(snapshot(child.state), snapshot(expected))
                check(child)
        check(root)

    def test_adversarial_selection(self):
        node = Node(Game((make_hand([0, 2]), make_hand([1]))))
        a, b = node.expand(Random(1)), node.expand(Random(2))
        node.visits = 20
        a.visits = b.visits = 10
        a.wins, b.wins = 9, 2
        self.assertIs(node.select(0), a)
        self.assertIs(node.select(1), b)

    def test_forced_win(self):
        # 先出 5 则对手只能过，随后出 3 获胜。先出 3 则对手可直接打完 4。
        for policy in ("random", "greedy"):
            game = Game((make_hand([0, 2]), make_hand([1])))
            root = search(game, Random(42), 100, policy)
            self.assertEqual(root.best_move(), parse("5"))
            five = root.children[parse("5")]
            self.assertEqual(five.wins, five.visits)
            self.assertIn(parse("3"), five.children[PASS].children)

    def test_shortcuts(self):
        game = Game((make_hand([2, 2]), make_hand([1])))
        self.assertEqual(decide(game, Random(0)), parse("5 5"))
        game.step(parse("5"))
        self.assertEqual(decide(game, Random(0)), PASS)
        game.step(PASS)
        game.step(parse("5"))
        with self.assertRaises(ValueError):
            search(game, Random(0))

    def test_budget(self):
        game = Game(deal(Random(42)))
        with self.assertRaises(ValueError):
            search(game, Random(1), 0)
        root = search(game, Random(1), 1)
        self.assertIn(root.best_move(), game.actions)
        self.assertEqual(len(root.children), 1)


if __name__ == "__main__":
    unittest.main()
