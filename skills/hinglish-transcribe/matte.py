#!/usr/bin/env python3
"""
matte.py — person matte (RGBA) for a still, using the imgly ISNet ONNX model.

Usage: python3 matte.py IMAGE OUT_RGBA.png [--model PATH] [--green OUT_GREEN.png]
Model: /home/user/.cache/models/models_medium.bin (fetch with scripts/fetch_matting_model.sh)
Pipeline (verified): RGB -> resize 1024x1024 -> (pixel-128)/256 -> onnx 'input' ->
'output' = direct alpha 0..1 (NO sigmoid).
"""
from __future__ import annotations

import argparse
import os

import cv2
import numpy as np
import onnxruntime as ort

DEFAULT_MODEL = "/home/user/.cache/models/models_medium.bin"


def matte_rgba(bgr: np.ndarray, sess: ort.InferenceSession) -> np.ndarray:
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    img = cv2.resize(rgb, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)
    x = ((img - 128.0) / 256.0).transpose(2, 0, 1)[None]
    alpha = sess.run(["output"], {"input": x})[0][0, 0]
    a = (alpha * 255).astype(np.uint8)
    a = cv2.resize(a, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_LINEAR)
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = a
    return rgba


def main():
    p = argparse.ArgumentParser()
    p.add_argument("image"); p.add_argument("out")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--green", default="", help="also write composite on green bg for review")
    a = p.parse_args()
    sess = ort.InferenceSession(a.model, providers=["CPUExecutionProvider"])
    bgr = cv2.imread(a.image)
    rgba = matte_rgba(bgr, sess)
    cv2.imwrite(a.out, rgba)
    print("wrote", a.out)
    if a.green:
        alpha = rgba[:, :, 3].astype(np.float32) / 255.0
        green = np.full_like(bgr, (80, 200, 60), np.uint8)
        comp = (bgr * alpha[..., None] + green * (1 - alpha[..., None])).astype(np.uint8)
        cv2.imwrite(a.green, comp)
        print("wrote", a.green)


if __name__ == "__main__":
    main()
