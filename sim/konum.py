"""Konum kestirimi: uydu konumu (gurultulu) + teker hizi + donme hizi -> genisletilmis Kalman suzgeci (x, y, yon)."""
import numpy as np

from sim.arac import aci


class KonumSuzgeci:
    def __init__(self, x, y, yon, gnss=0.3):
        self.z = np.array([x, y, yon], float)
        self.P = np.diag([0.05, 0.05, np.radians(2) ** 2])
        self.R = np.eye(2) * gnss ** 2

    def ilerle(self, dt, v, donme):
        x, y, t = self.z
        o = t + 0.5 * donme * dt
        self.z = np.array([x + v * np.cos(o) * dt, y + v * np.sin(o) * dt, float(aci(t + donme * dt))])
        F = np.array([[1, 0, -v * np.sin(o) * dt], [0, 1, v * np.cos(o) * dt], [0, 0, 1]])
        q = abs(v) * dt
        self.P = F @ self.P @ F.T + np.diag([1e-6 + 1.5e-4 * q, 1e-6 + 1.5e-4 * q, 1e-7 + 1e-5 * dt + 1e-5 * q])

    def duzelt(self, gx, gy):
        K = self.P[:, :2] @ np.linalg.inv(self.P[:2, :2] + self.R)
        self.z = self.z + K @ (np.array([gx, gy]) - self.z[:2])
        self.z[2] = float(aci(self.z[2]))
        self.P = (np.eye(3) - np.hstack([K, np.zeros((3, 1))])) @ self.P
