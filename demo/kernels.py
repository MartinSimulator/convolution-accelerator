# This file contains the kernels used for image processing operations.

KERNELS = {
    "identity": [0, 0, 0, 0, 16, 0, 0, 0, 0],

    "gaussian": [1, 2, 1, 2, 4, 2, 1, 2, 1],

    "sharpen": [0, -16, 0, -16, 80, -16, 0, -16, 0],

    "sobel_x": [-16, 0, 16, -32, 0, 32, -16, 0, 16],

    "sobel_y": [-16, -32, -16, 0, 0, 0, 16, 32, 16],
}