#!/usr/bin/env python3
"""Run Chart-Agent on one named TGA curve and save its point series."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from tga_onset import load_points


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--chart-agent", type=Path, default=Path("external/Chart-Agent"))
    parser.add_argument("--curve", required=True, help="exact legend label, with panel/color if needed")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        image = args.image.resolve(strict=True)
        root = args.chart_agent.resolve(strict=True)
        output = args.output.resolve()
        label = args.curve.strip()
        if not image.is_file() or not (root / "run_simple_curve_agent.py").is_file() or not label:
            raise ValueError("supply a chart image, a Chart-Agent checkout and a curve label")
        if output == image:
            raise ValueError("output and input image must be different paths")

        sys.path.insert(0, str(root))
        from data.tga_dataset_loader import build_curve_question
        from evaluation import build_result_path
        from run_simple_curve_agent import main_multiple_run

        prompt = Path(__file__).resolve().parents[1] / "references/tga-chart-prompt.txt"
        question = build_curve_question(label) + "\n" + prompt.read_text(encoding="utf-8").strip()
        item = {
            "id": label, "curve_name": label, "task": "full_series_extraction",
            "image_path": str(image), "question": question,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="chart-agent-", dir=output.parent))
        main_multiple_run([item], max_workers=1, reuse_saved_answers=False, output_root=work)
        result_path = build_result_path(work, item, "agent_result.json")
        if not result_path.is_file():
            raise ValueError(f"Chart-Agent did not produce a result. Run artifacts: {work}")
        load_points(result_path)
        result = json.loads(result_path.read_text(encoding="utf-8"))
        if result.get("id") != label or result.get("task", {}).get("image_path") != str(image):
            raise ValueError("Chart-Agent result does not match the requested curve and image")
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (ImportError, OSError, ValueError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
