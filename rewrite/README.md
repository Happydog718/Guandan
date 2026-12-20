# 双人掼蛋 · 基础策略与完全信息 MCTS

## 桌面版

在 rewrite 目录使用安装了 PyQt6 的 Python 运行 `python gui.py`。下方单击选牌，再次单击取消。按“出牌”提交，非法组合保留原选择。跟牌时可以过牌。右上角切换策略或重新发牌。

上方只显示牌背。默认使用贪心策略，选择 MCTS 时 AI 能读取双方手牌。牌面的花色图案仅作装饰，规则只比较点数和牌型。

![选牌界面](preview.png)

## 第二阶段 · 明牌对战

在 rewrite 目录运行

```powershell
python main.py --ai mcts --seed 42
python evaluate.py mcts greedy --pairs 5 --iterations 300 --rollout random
python evaluate.py mcts dp --pairs 5 --iterations 300 --rollout greedy
python -m unittest
```

使用 mcts 时，玩家和搜索算法都能看到双方手牌。评测中第一阶段的策略仍只使用自己的手牌和合法动作。省略 --seed 可随机发牌。

从 mcts.py 的 search 开始阅读。每轮从根局面沿 UCT 选择子节点，遇到未尝试动作就随机扩展一个。随后在副本中模拟到终局，沿路径更新访问次数和根玩家胜场。对手选择时用 1 减去根玩家胜率，双方的探索项均为 sqrt(2 ln N / n)，N 和 n 分别为父、子节点访问次数。最终选择访问最多的动作，同访问次数时优先胜率高的动作。

每次决策重新建树。默认迭代 300 次，双方模拟策略默认为 random，可选 greedy。只有一个合法动作或能立即出完时直接出牌。根节点每个动作都扩展一次后才会继续往下搜索，因此想观察多层树时，迭代预算应大于当前合法动作数。

可在 Python 中观察搜索统计量

```python
from random import Random
from game import Game, deal
from mcts import search

root = search(Game(deal(Random(42))), Random(7), iterations=300)
for move, child in root.children.items():
    print(move, child.visits, child.wins / child.visits)
print(root.best_move())
```

## 第一阶段 · 基础策略

Python 3.10 及以上，仅使用标准库。在项目根目录运行以下命令。

```powershell
cd rewrite
python main.py --ai dp --seed 42
```

省略 `--seed` 可随机发牌。省略 `--ai` 默认使用 greedy。玩家先出，牌面用空格分隔，例如 `3 3 3 J J`。输入 `?` 查看合法动作，`E` 过牌，`Q` 退出。

## 规则

两副去掉大小王的牌，忽略花色，双方各取 27 张，其余牌不参与。点数依次为 3 到 K、A、2。连续牌也按此顺序，2 可接在 A 后，不能绕回 3。没有级牌、配牌或进贡。

支持单张、对子、三张、三带二、至少五张的顺子、三连对、两组连续三张（钢板）和四至八张炸弹。普通跟牌要求牌型和长度相同、主点数更高。三带二只比三张。炸弹可压普通牌，炸弹之间先比张数再比点数。跟牌时可以主动过牌，对方重新领出。先出完立即获胜。

## 阅读顺序

1. `rules.py` 将点数 3 至 2 编码为下标 0 至 12。手牌是 13 个频次组成的元组，动作记录牌型、主点数和排序后的点数下标。先看 identify 和 beats，再看 combinations_by_type 如何生成组合。
2. `game.py` 用 Game.step 校验动作、扣牌、判胜和切换玩家。previous 为 None 代表自由领出。
3. `agents.py` 接收自己的手牌及合法动作。random 从所有合法动作中均匀抽样，包括可选的过牌。greedy 和 dp 有牌必跟，能一次出完时优先结束。greedy 优先保留炸弹，再优先多出、出小。dp 枚举当前出牌，用记忆化搜索计算剩余手牌在连续领出时需要的最少手数，同分按贪心规则选取。求解器只用于创建时手牌的子集。该估值不预测对手。
4. `main.py` 负责命令行交互。

## 验证

在本目录运行以下命令。

```powershell
python -m unittest -v
python evaluate.py dp greedy --pairs 50 --seed 42
```

每副牌进行两局，双方交换座位，0 号位始终先出。决策耗时只统计策略调用，环境生成合法动作的时间另计。测试包括小手牌子集枚举、最少手数穷举对照和三种策略的全部两两对局。
