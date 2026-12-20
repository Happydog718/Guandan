"""双人掼蛋桌面版，运行 python gui.py。"""
import sys
from concurrent.futures import ThreadPoolExecutor
from random import Random

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget, QPushButton, QComboBox

from fireworks import Fireworks
from game import Game, deal
from players import select_move
from rules import LABELS, PASS, expand, identify


def label(p, box, text, size, color, family="Microsoft YaHei UI"):
    font = QFont(family)
    font.setPixelSize(size)
    font.setWeight(QFont.Weight.DemiBold)
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(box, Qt.AlignmentFlag.AlignCenter, text)


def panel(p, rect, fill, edge, radius=8):
    p.setBrush(QColor(fill))
    p.setPen(QPen(QColor(edge), 1))
    p.drawRoundedRect(rect, radius, radius)


def card_back():
    image = QPixmap(180, 256)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.scale(2, 2)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    panel(p, QRectF(1, 1, 88, 126), "#fff5db", "#dbcda6")
    panel(p, QRectF(5, 5, 80, 118), "#233e69", "#243555", 5)
    p.save()
    p.setClipRect(QRectF(7, 7, 76, 114))
    p.setPen(QPen(QColor("#49628a"), .8))
    for x in range(-120, 215, 12):
        for dx in (-120, 120):
            p.drawLine(x, 4, x + dx, 124)
    p.restore()
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QColor("#d2b980"))
    p.drawRoundedRect(QRectF(9, 9, 72, 110), 3, 3)
    p.translate(45, 64)
    p.rotate(45)
    panel(p, QRectF(-18, -18, 36, 36), "#233e69", "#dfc483", 3)
    p.rotate(-45)
    label(p, QRectF(-17, -19, 34, 36), "♠", 25, "#f3d699", "Segoe UI Symbol")
    p.end()
    return image


class Table(QWidget):
    def __init__(self, seed=None):
        super().__init__()
        self.setWindowTitle("双人掼蛋")
        self.setMinimumSize(880, 576)
        self.rng = Random(seed)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.back = card_back()
        self.setStyleSheet("""
            QPushButton, QComboBox {color:#fff6df; background:#10453e;
                border:1px solid #629287; border-radius:8px; font-weight:600}
            QPushButton:hover, QComboBox:hover {background:#246459}
            QPushButton:disabled {color:#7ca19a; border-color:#377269}
            QPushButton#play {background:#f5cb78; color:#263429; border:none}
            QPushButton#play:hover {background:#ffe0a0}
            QPushButton#play:disabled {background:#709487}
            QComboBox {padding-left:10px}
            QComboBox QAbstractItemView {background:#10453e; color:white}
        """)
        self.strategy = QComboBox(self)
        for name, key in [("贪心 AI", "greedy"), ("随机 AI", "random"),
                          ("动态规划 AI", "dp"), ("MCTS · 明牌 AI", "mcts")]:
            self.strategy.addItem(name, key)
        self.restart = QPushButton("重新发牌", self)
        self.play = QPushButton("出 牌", self)
        self.play.setObjectName("play")
        self.skip = QPushButton("过 牌", self)
        self.controls = [(self.strategy, 780, 14, 174, 36),
                         (self.restart, 966, 14, 108, 36),
                         (self.skip, 411, 453, 118, 46),
                         (self.play, 545, 453, 144, 46)]
        self.restart.clicked.connect(self.new_game)
        self.play.clicked.connect(self.submit)
        self.skip.clicked.connect(lambda: self.commit(PASS))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)
        self.resize(1100, 720)
        self.new_game()

    def resizeEvent(self, event):
        self.scale = min(self.width()/1100, self.height()/720)
        self.origin = QPointF((self.width()-1100*self.scale)/2,
                              (self.height()-720*self.scale)/2)
        for widget, x, y, w, h in self.controls:
            rect = QRectF(x*self.scale, y*self.scale, w*self.scale, h*self.scale)
            widget.setGeometry(rect.translated(self.origin).toRect())
            font = widget.font()
            font.setPixelSize(round((18 if y > 400 else 15)*self.scale))
            widget.setFont(font)

    def new_game(self):
        self.fireworks = None
        self.game = Game(deal(self.rng))
        self.selected = set()
        self.lifts = {}
        self.last = None
        self.future = None
        self.refresh()

    def refresh(self):
        self.cards = expand(self.game.hands[0])
        active = self.game.winner is None and self.game.player == 0
        self.play.setEnabled(active)
        self.skip.setEnabled(active and PASS in self.game.actions)
        self.strategy.setEnabled(self.future is None)
        self.restart.setEnabled(self.future is None)
        self.update()

    def submit(self):
        try:
            move = identify(self.cards[i] for i in self.selected)
        except ValueError:
            return
        self.commit(move)

    def commit(self, move):
        if self.game.player != 0 or move not in self.game.actions:
            return
        self.game.step(move)
        self.selected.clear()
        self.lifts.clear()
        self.last = (0, move)
        if self.game.winner == 0:
            self.fireworks = Fireworks()
        if self.game.winner is None:
            self.future = self.pool.submit(select_move, self.strategy.currentData(),
                                           self.game.clone(), Random(self.rng.getrandbits(64)),
                                           300, "random")
            self.delay = 40
        self.refresh()

    def tick(self):
        if self.fireworks is not None:
            if self.fireworks.finished():
                self.fireworks = None
            self.update()
        # 每个手牌位置独立动画，重复点数也可以分别选中。
        for i, y in list(self.lifts.items()):
            target = 36 if i in self.selected else 0
            if y != target:
                self.lifts[i] = y + (4 if target else -4)
                self.update()
        if self.future is not None:
            self.delay -= 1
            if self.delay <= 0 and self.future.done():
                move = self.future.result()
                self.future = None
                self.game.step(move)
                self.last = (1, move)
                self.refresh()

    def closeEvent(self, event):
        self.timer.stop()
        self.pool.shutdown(wait=False, cancel_futures=True)
        super().closeEvent(event)

    def card_rect(self, i, count, human):
        width = 90 + (count-1)*32
        y = 555 - self.lifts.get(i, 0) if human else 88
        return QRectF(597-width/2 + i*32, y, 90, 128)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.play.isEnabled():
            return
        point = (event.position()-self.origin)/self.scale
        for i in reversed(range(len(self.cards))):
            if self.card_rect(i, len(self.cards), True).contains(point):
                self.selected.symmetric_difference_update({i})
                self.lifts.setdefault(i, 0)
                self.update()
                break

    def face(self, p, rect, rank, raised=False):
        p.save()
        p.translate(rect.topLeft())
        p.scale(rect.width()/90, rect.height()/128)
        panel(p, QRectF(0, 0, 89, 127), "#fff2ca" if raised else "#fffcf3",
              "#f8c354" if raised else "#b6b7ab")
        ink = "#b83536" if rank % 2 else "#192f42"
        label(p, QRectF(0, 4, 32, 29), LABELS[rank], 22, ink, "Arial")
        label(p, QRectF(0, 29, 32, 19), "♦" if rank % 2 else "♠",
              16, ink, "Segoe UI Symbol")
        label(p, QRectF(32, 39, 56, 64), LABELS[rank], 38, ink, "Georgia")
        p.restore()

    def draw_hand(self, p, human):
        n = len(self.cards) if human else sum(self.game.hands[1])
        y = 555 if human else 88
        x = 597 - (90 + max(n-1, 0)*32)/2 - 100
        panel(p, QRectF(x, y+22, 78, 84), "#103e39", "#69978a", 12)
        label(p, QRectF(x, y+26, 78, 29), "我方" if human else "对手", 15, "#c7ddd3")
        label(p, QRectF(x, y+51, 78, 49), str(n), 32, "#ffdb93", "Arial")
        for i in range(n):
            r = self.card_rect(i, n, human)
            panel(p, r.translated(1, 4), "#44051e1a", "#00000000")
            if human:
                self.face(p, r, self.cards[i], i in self.selected)
            else:
                p.drawPixmap(r.toRect(), self.back)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform)
        bg = QRadialGradient(QPointF(self.width()/2, self.height()/2), self.width()*.65)
        bg.setColorAt(0, QColor("#21836b"))
        bg.setColorAt(1, QColor("#073b36"))
        p.fillRect(0, 0, self.width(), self.height(), bg)
        p.translate(self.origin)
        p.scale(self.scale, self.scale)
        p.fillRect(0, 0, 1100, 64, QColor("#092f2e"))
        label(p, QRectF(24, 9, 36, 44), "♠", 30, "#f6ce83", "Segoe UI Symbol")
        label(p, QRectF(64, 8, 104, 46), "双人掼蛋", 23, "#fff5de")
        self.draw_hand(p, False)
        self.draw_hand(p, True)
        if self.fireworks is not None:
            self.fireworks.draw(p)
        if self.game.winner is not None:
            status = "你赢了！" if self.game.winner == 0 else "对手获胜"
        elif self.future is not None:
            status = "对手思考中…"
        elif self.last is None:
            status = "你先出牌"
        else:
            status = "轮到你出牌" if self.game.previous else "对手过牌，你先出牌"
        if self.last and self.last[1] != PASS:
            who, move = self.last
            label(p, QRectF(200, 232, 700, 32),
                  ("对手" if who else "我方") + "  ·  " + move.kind.value, 17, "#e1f0e6")
            for i, rank in enumerate(move.cards):
                x = 550 - 36 + (i-(len(move.cards)-1)/2)*32
                self.face(p, QRectF(x, 272, 72, 102), rank)
            label(p, QRectF(200, 385, 700, 44), status, 21, "#ffdf9a")
        else:
            label(p, QRectF(200, 292, 700, 56), status, 29, "#fff0c7")
            tip = "点击手牌选中，再次点击取消" if self.future is None else "我方过牌"
            label(p, QRectF(200, 351, 700, 35), tip, 16, "#c0e0d3")
        p.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    table = Table()
    table.show()
    sys.exit(app.exec())
