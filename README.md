# 掼蛋

## 项目简介

- 这是南大大一AI专业小白所做人工智能程序设计课程设计，选题为掼蛋，使用Python语言实现

## Python环境

- 该程序使用Python3.11版本
- IDE环境使用PyCharm
- 可能会使用到PyQT制作图形用户界面

---

## 大四重写版

大一写这份 README 时，我提到可能会用 PyQt 做个图形界面。大四重新翻出这个项目，终于把界面做出来了，也重写了出牌逻辑和 AI。[大一的原版](GuanDan/main.py) 还在，新代码都放在 [rewrite](rewrite/) 目录下。

![双人掼蛋桌面版，选中三张 4 和两张 5](rewrite/preview.png)

### 这次改了什么

- **桌面对战**　用 PyQt6 实现了叠放手牌、选牌动画和剩余张数显示。点击手牌会向上滑出，再点一次取消，选好后按「出牌」提交。赢了还有烟花。
- **出牌规则**　沿用双人简化玩法，每人 27 张牌，不计花色和大小王。用 13 个点数的出现次数表示手牌，按牌型直接生成合法动作，避免重复枚举相同点数的牌。
- **四种 AI**　可以和随机、贪心、动态规划或蒙特卡洛树搜索（MCTS）策略对战。动态规划估算剩余手牌最少几手能出完，MCTS 则把对手的应对也纳入搜索。

**关于明牌**　桌面版只显示对手的牌背，但目前 MCTS 能看到双方的真实手牌。其他三种策略只使用自己的手牌和合法动作。

### 运行重写版

使用 Python 3.10 或更高版本，在仓库根目录执行以下命令。

```bash
cd rewrite
python -m pip install PyQt6
python gui.py
```

如果只想在命令行里对战或测试 AI，进入 `rewrite` 目录后即可直接运行，无需安装 PyQt6。

```bash
python main.py --ai mcts
python evaluate.py mcts greedy --pairs 5
python -m unittest
```

更多游戏规则、搜索参数和评测方法见 [重写版说明](rewrite/README.md)。
