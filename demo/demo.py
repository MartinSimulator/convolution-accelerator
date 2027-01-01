import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from cocotb_tools.runner import get_runner
from cocotb_tools.check_results import get_results

from kernels import KERNELS

def run_accelerator(image, kernel, width, height):
    src = Path(__file__).resolve().parent.parent / "src"

    with TemporaryDirectory() as tmp:
        work = Path(tmp)

        input_path = work / "input.json"
        output_path = work / "output.json"

        input_path.write_text(json.dumps({
            "pixels": image,
            "kernel": kernel
        }))

        runner = get_runner("icarus")

        runner.build(
            sources = [
                src / "win_gen.sv",
                src / "conv_core.sv",
                src / "conv_accelerator.sv"
            ],
            hdl_toplevel = "conv_accelerator",
            parameters = {"W": width, "H": height},
            build_dir = work / "build"
        )

        results_file = runner.test(
            hdl_toplevel="conv_accelerator",
            test_module="simulator",
            test_dir=work,
            extra_env={
                "DEMO_INPUT": str(input_path),
                "DEMO_OUTPUT": str(output_path)
            }
        )

        tests, failed = get_results(results_file)

        if tests != 1 or failed:
            raise RuntimeError(f"RTL Simulation Failed")

        return json.loads(output_path.read_text())

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--filter", required=True, choices=KERNELS)
    parser.add_argument("--output", default="output.png")
    args = parser.parse_args()

    # Load the image and convert to grayscale
    image = Image.open(args.image).convert("L")
    width, height = image.size
    pixels = list(image.tobytes())

    if width < 3 or height < 3:
        raise ValueError("Image must be at least 3x3 pixels")

    # execute RTL simulation
    results = run_accelerator(pixels, KERNELS[args.filter], width, height)

    formatted = []

    for result in results:
        if args.filter.startswith("sobel"):
            result = abs(result)

        pixel = max(0, result)
        pixel = (pixel + 8) // 16 # Round to nearest integer
        pixel = min(255, pixel)
        formatted.append(pixel)

    output = Image.frombytes("L", (width-2, height-2), bytes(formatted))
    output.save(args.output)
    print(f"saved filtered image to {args.output}")

if __name__ == "__main__":
    main()
