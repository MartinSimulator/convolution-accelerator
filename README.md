# Convolution Accelerator

## Overview

This repository contains a pipelined 3x3 fixed-point convolution accelerator implemented in SystemVerilog that accepts a stream of 8-bit grayscale image pixels and a configurable filter kernel, then produces a stream of filtered pixel values. It is also my first project using HDL!

## Demo

The kernels used for this demonstration include the identity, gaussian (blur), sharpen, sobel x (horizontal edge detector), sobel y (vertical edge detector)

```math
\small
\underset{\text{Identity}}{\begin{bmatrix}0&0&0 \\
0&1&0 \\
0&0&0\end{bmatrix}}
\quad
\underset{\text{Gaussian}}{\frac{1}{16}\begin{bmatrix}1&2&1 \\
2&4&2 \\
1&2&1\end{bmatrix}}
\quad
\underset{\text{Sharpen}}{\begin{bmatrix}0&-1&0 \\
-1&5&-1 \\
0&-1&0\end{bmatrix}}
\quad
\underset{\text{Sobel X}}{\begin{bmatrix}-1&0&1 \\
-2&0&2 \\
-1&0&1\end{bmatrix}}
\quad
\underset{\text{Sobel Y}}{\begin{bmatrix}-1&-2&-1 \\
0&0&0 \\
1&2&1\end{bmatrix}}
```

### Original images

<p>
  <a href="demo/images/landscape.png"><img src="demo/images/landscape.png" alt="Original landscape" height="220"></a>
  <a href="demo/images/architecture.png"><img src="demo/images/architecture.png" alt="Original architecture" height="220"></a>
</p>

### Filtered images

Both rows follow the kernel order above: **Identity · Gaussian · Sharpen · Sobel X · Sobel Y**.

**Landscape**

<p>
  <a href="demo/images/landscape_identity.png"><img src="demo/images/landscape_identity.png" alt="Landscape with identity filter" title="identity" width="19%"></a>
  <a href="demo/images/landscape_gaussian.png"><img src="demo/images/landscape_gaussian.png" alt="Landscape with Gaussian filter" title="Gaussian" width="19%"></a>
  <a href="demo/images/landscape_sharpen.png"><img src="demo/images/landscape_sharpen.png" alt="Landscape with sharpen filter" title="sharpen" width="19%"></a>
  <a href="demo/images/landscape_sobelx.png"><img src="demo/images/landscape_sobelx.png" alt="Landscape with Sobel X filter" title="Sobel X" width="19%"></a>
  <a href="demo/images/landscape_sobely.png"><img src="demo/images/landscape_sobely.png" alt="Landscape with Sobel Y filter" title="Sobel Y" width="19%"></a>
</p>

**Architecture**

<p>
  <a href="demo/images/architecture_identity.png"><img src="demo/images/architecture_identity.png" alt="Architecture with identity filter" title="identity" width="19%"></a>
  <a href="demo/images/architecture_gaussian.png"><img src="demo/images/architecture_gaussian.png" alt="Architecture with Gaussian filter" title="Gaussian" width="19%"></a>
  <a href="demo/images/architecture_sharpen.png"><img src="demo/images/architecture_sharpen.png" alt="Architecture with sharpen filter" title="sharpen" width="19%"></a>
  <a href="demo/images/architecture_sobelx.png"><img src="demo/images/architecture_sobelx.png" alt="Architecture with Sobel X filter" title="Sobel X" width="19%"></a>
  <a href="demo/images/architecture_sobely.png"><img src="demo/images/architecture_sobely.png" alt="Architecture with Sobel Y filter" title="Sobel Y" width="19%"></a>
</p>

## Datapath

![datapath diagram](./docs/datapath-diagram.png)

## Specifications

| Parameter | Specification |
|---|---|
| Input format | 8-bit unsigned grayscale pixels |
| Kernel size | 3×3 |
| Kernel configuration | Runtime-configurable |
| Coefficient representation | 8-bit signed fixed-point (4 fractional bits) |
| Image dimensions | Parameterized at elaboration time |
| Window generation | Two shift-register line buffers |
| Multiplication | 9 parallel signed multipliers |
| Summation | Balanced binary adder tree |
| MAC pipeline depth | 3 stages |
| Initiation interval | 1 clock cycle |
| Peak throughput | 1 valid output per clock cycle |
| Output format | 20-bit signed fixed-point (4 fractional bits) |
| Border handling | Valid convolution (no padding) |
| Output dimensions | (W−2) × (H−2) |