---
title: Evolution of large language models 
summary: A comprehensive look at Evolution of large language models .
tags: ["Machine Learning", "Artificial Intelligence"]
date: 2026-06-26T00:37:20.669132
readingTime: 3 min read
wordCount: 515
slug: evolution-of-large-language-models-
---

## Introduction to Model Quantization

## Introduction to Model Quantization

Large Language Models (LLMs) have revolutionized natural language understanding, but their massive memory footprints pose significant deployment challenges. Model quantization is the process of mapping high-precision floating-point weights (typically FP32 or FP16) to lower-precision formats (like INT8, INT4, or even 2-bit weights). This reduction dramatically decreases the RAM required for model serving, enabling models that previously required multiple graphics cards to run on consumer hardware.

Mathematically, quantizing a value $x$ from a range $[x_{min}, x_{max}]$ into an integer range $[q_{min}, q_{max}]$ is defined as:

$$q = \text{round}\left(\frac{x}{S}\right) + Z$$

Where $S$ is the scale factor and $Z$ is the zero-point mapping. By storing weights in INT4/INT8 formats, we reduce memory bandwidth bottlenecks, which are often the primary limiting factor in LLM inference speed.

## Deep Dive: Post-Training Quantization (PTQ)

## Deep Dive: Post-Training Quantization (PTQ)

Post-Training Quantization (PTQ) is a highly efficient technique that quantizes a pre-trained model's weights and activations without retraining. The process requires a small calibration dataset to measure the typical range of activation values during inference.

| Precision | Weight size (Billions) | Memory (GB) | Relative Accuracy |
|-----------|------------------------|-------------|-------------------|
| FP16      | 70B                    | 140 GB      | 100.0%            |
| INT8      | 70B                    | 70 GB       | ~99.5%            |
| INT4      | 70B                    | 35 GB       | ~98.2%            |

PTQ methods focus on minimizing the quantization error. While weights are static, activations depend on the input. Calibration sets help determine the optimal scaling factor $S$ to prevent clipping outliers.

## Quantization-Aware Training (QAT)

## Quantization-Aware Training (QAT)

Quantization-Aware Training (QAT) simulates quantization errors during the training or fine-tuning phase. This allows the network's weights to adapt to the precision loss, maintaining high accuracy even at ultra-low bit widths (e.g., INT4 or INT3).

```python
# PyTorch pseudocode for simulating quantization error
class QuantizedLinear(nn.Module):
    def __init__(self, in_features, out_features):
        super().__init__()
        self.weight = nn.Parameter(torch.randn(out_features, in_features))
        
    def forward(self, x):
        # Simulate quantization error in forward pass
        q_weight = quantize_and_dequantize(self.weight)
        return F.linear(x, q_weight)
```

During backpropagation, we use the Straight-Through Estimator (STE) to pass gradients past the non-differentiable rounding operations, optimizing weights to be highly quantization-resilient.

## Advanced Techniques: AWQ and GPTQ

## Advanced Techniques: AWQ and GPTQ

Two state-of-the-art quantization algorithms dominate modern deployments: **GPTQ** (Generalized Post-Training Quantization) and **AWQ** (Activation-aware Weight Quantization).

1. **GPTQ**: Formulated as a second-order optimization problem. It updates weights column-by-column by solving an inverse Hessian matrix, allowing 4-bit quantization with virtually zero perplexity loss.
2. **AWQ**: Observes that not all weights are created equal. By analyzing activation distributions, AWQ identifies the top 1% of 'salient' weights that contribute most to accuracy and protects them from heavy quantization, leaving them in higher precision while aggressively compressing the rest.

## Hardware Acceleration & Practical Summary

## Hardware Acceleration & Practical Summary

Quantized models run highly efficiently on modern hardware. Frameworks like `llama.cpp` use custom SIMD matrix-multiplication kernels to speed up quantized INT4 execution on standard CPUs, Apple Silicon, and NVIDIA GPUs. 

Deployment of quantized models translates directly to massive cost savings in cloud infrastructure, opening the door for hyper-scalable edge-based AI assistants.

