"""胜利烟花。使用牌桌逻辑坐标和独立随机数，不影响下一局发牌。"""
from math import cos, sin, tau, exp
from random import Random
from time import monotonic

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPen, QRadialGradient


class Fireworks:
    def __init__(self):
        self.start = monotonic()
        rng = Random()
        self.bursts = []
        for delay, x, y, color in [
            (0, 230, 305, "#ffd15b"), (.28, 880, 285, "#ff7aa6"),
            (.65, 550, 172, "#94efff"), (1.15, 135, 390, "#a3fded"),
            (1.45, 950, 398, "#ffbe62"), (2.1, 350, 235, "#ffa0da"),
            (2.15, 750, 230, "#8ccfff"), (2.55, 550, 190, "#ffd358")
        ]:
            sparks = []
            for i in range(68):
                angle = tau * (i + rng.random()) / 68
                speed = rng.uniform(125, 245) if i % 3 else rng.uniform(55, 120)
                sparks.append((speed*cos(angle), speed*sin(angle),
                               rng.uniform(.9, 1.55), color if i % 4 else "#fff7cb"))
            self.bursts.append((delay, x, y, color, sparks))

    def finished(self):
        return monotonic() - self.start > 4.6

    def draw(self, p):
        elapsed = monotonic() - self.start
        p.save()
        p.setClipRect(0, 65, 1100, 655)
        for delay, x, y, color, sparks in self.bursts:
            t = elapsed - delay - .45
            if not -.45 <= t < 1.55:
                continue
            if t < 0:
                height = y + 1100*t*t - 150*t
                p.setPen(QPen(QColor(color), 3))
                p.drawLine(QPointF(x, height), QPointF(x, height + 7 - 55*t))
                continue
            if t < .35:
                glow = QRadialGradient(x, y, 75)
                center = QColor(color)
                center.setAlphaF(1 - t/.35)
                glow.setColorAt(0, center)
                glow.setColorAt(1, QColor("transparent"))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(glow)
                p.drawEllipse(QPointF(x, y), 75, 75)

            # 阻力使火花逐渐减速，重力让尾迹向下弯曲。
            def point(vx, vy, age):
                distance = (1 - exp(-1.3*age))/1.3
                return QPointF(x + vx*distance, y + vy*distance + 64*age*age)

            for vx, vy, life, tint in sparks:
                if t >= life:
                    continue
                ink = QColor(tint)
                head = point(vx, vy, t)
                ink.setAlphaF(.58*(1 - (t/life)**2))
                p.setPen(QPen(ink, 1.8))
                p.drawLine(point(vx, vy, max(0, t-.085)), head)
                ink.setAlphaF(1 - (t/life)**3)
                p.setPen(QPen(ink, 3.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawPoint(head)
        p.restore()
