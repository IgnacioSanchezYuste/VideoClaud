"""Provisional."""
import numpy as np
from .comun import SR
def compon(mu, dura, momentos):
    return np.zeros(int(dura * SR), np.float32) + 1e-6
