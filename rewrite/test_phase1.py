import unittest
from functools import lru_cache
from itertools import combinations, product
from random import Random

from agents import STRATEGIES, choose, make_solver
from game import Game, deal
from rules import PASS, Kind, beats, identify, legal_moves, make_hand, parse, remove


def hand(text):
    from rules import VALUES
    return make_hand(VALUES[t] for t in text.split())


class PhaseOne(unittest.TestCase):
    def test_deal(self):
        a, b = deal(Random(42))
        self.assertEqual((sum(a), sum(b)), (27, 27))
        self.assertTrue(all(x+y <= 8 for x, y in zip(a, b)))

    def test_types(self):
        for text, kind in [
            ("2", Kind.SINGLE), ("j J", Kind.PAIR), ("3 3 3", Kind.TRIPLE),
            ("4 4 4 4", Kind.BOMB), ("3 3 4 4 4", Kind.FULL),
            ("4 4 3 3 5 5", Kind.PAIRS), ("5 5 5 6 6 6", Kind.TRIPLES),
            ("10 J Q K A 2", Kind.STRAIGHT),
        ]:
            self.assertEqual(parse(text).kind, kind)
        for invalid in ("", "E 3", "X", "3 4", "3 3 5 5 7 7", "3 3 3 5 5 5",
                        "3 3 3 3 4 4", "3 4 5 6", "3 3 3 3 3 3 3 3 3"):
            with self.assertRaises(ValueError):
                parse(invalid)

    def test_compare(self):
        self.assertTrue(beats(parse("3 3 3 3"), parse("2 2")))
        self.assertTrue(beats(parse("3 3 3 3 3"), parse("2 2 2 2")))
        self.assertFalse(beats(parse("4 5 6 7 8 9"), parse("3 4 5 6 7")))
        self.assertFalse(beats(parse("5 5 5 A A"), parse("3 3 5 5 5")))
        self.assertTrue(beats(parse("A A"), parse("K K")))

    def test_legal_moves_against_subsets(self):
        rng = Random(8)
        samples = [list(range(10)), [0, 0, 1, 1, 2, 2], [3]*8]
        samples += [rng.sample(list(range(6))*8, 9) for _ in range(60)]
        for cards in samples:
            expected = set()
            for n in range(1, len(cards)+1):
                for subset in combinations(cards, n):
                    try:
                        expected.add(identify(subset))
                    except ValueError:
                        pass
            moves = list(legal_moves(make_hand(cards)))
            self.assertEqual(set(moves), expected)
            self.assertEqual(len(moves), len(expected))

    def test_pass_win_and_invalid(self):
        game = Game((hand("3 4"), hand("3")))
        for move in (PASS, parse("3 3")):
            with self.assertRaises(ValueError):
                game.step(move)
        self.assertEqual(game.hand, hand("3 4"))
        game.step(parse("4"))
        self.assertEqual(game.actions, (PASS,))
        game.step(PASS)
        self.assertIsNone(game.previous)
        game.step(parse("3"))
        self.assertEqual(game.winner, 0)
        self.assertEqual(game.actions, ())

    def test_dp(self):
        cards = hand("3 3 3 4 4 5 6 7 8 9")
        solve = make_solver(cards)
        self.assertEqual(solve(cards), 2)
        self.assertEqual(solve(remove(cards, parse("3 4 5 6 7"))), 4)
        cards = hand("3 3 4 4 5 5 6 7 8 9 10")
        self.assertEqual(make_solver(cards)(cards), 2)

    def test_dp_against_exhaustive_search(self):
        @lru_cache(None)
        def brute(state):
            if not any(state):
                return 0
            return 1 + min(brute(remove(state, m)) for m in legal_moves(state))

        for counts in product(range(4), repeat=3):
            cards = counts + (1, 1) + (0,) * 8
            self.assertEqual(make_solver(cards)(cards), brute(cards))

    def test_all_matchups(self):
        rng = Random(1)
        for names in product(STRATEGIES, repeat=2):
            game = Game(deal(rng))
            for _ in range(108):
                move = choose(names[game.player], game.hand, game.actions, rng)
                game.step(move)
                if game.winner is not None:
                    break
            self.assertIsNotNone(game.winner)
            self.assertFalse(any(game.hands[game.winner]))


if __name__ == "__main__":
    unittest.main()
