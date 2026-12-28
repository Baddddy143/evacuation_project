"""散场仿真命令行入口。"""

import argparse
import sys
from pathlib import Path

# 兼容在仓库外用脚本绝对路径调用，避免依赖当前工作目录。
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sim.config import DEFAULT_CONFIG
from sim.runner_g2 import GROUP_STRATEGIES, resolve_strategy, run_simulation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="G2 仿真，未核输入输出 draft，合成夹具另存。",
        allow_abbrev=False,
    )
    parser.add_argument("--graph", type=Path, help="冻结图或 synthetic=true 夹具")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG,
                        help="JSON 兼容的配置，默认使用仓库的 config/config.yaml")
    parser.add_argument("--group", choices=GROUP_STRATEGIES, default="E1", help="G2 场景 E1/E2、E3/E4、E5/E6、E9/E10，B1–B3")
    parser.add_argument("--seed", type=int, default=1, help="非负随机种子，默认 1")
    parser.add_argument(
        "--duration", type=int, default=7200, help="时长（秒），0 至 7200，须为配置步长的整数倍"
    )
    parser.add_argument(
        "--strategy", choices=("default", "route", "route+mode"),
        help="默认按组别确定。E1 至 E12 和 B1 只能使用 default",
    )
    parser.add_argument("--assign", type=Path, help="B2 至 B4 使用的分配方案（JSON）")
    parser.add_argument("--dry", action="store_true", help="干跑，不写运行记录")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.seed < 0:
        parser.error("--seed 必须是非负整数")
    try:
        args.strategy = resolve_strategy(args.group, args.strategy, args.assign)
    except ValueError as exc:
        parser.error(str(exc))

    from jsonschema import ValidationError

    try:
        output = run_simulation(**vars(args))
    except ValidationError as exc:
        parser.error(f"运行记录不符合 W3 约束 {exc.json_path} {exc.message}")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    except NotImplementedError as exc:
        parser.exit(1, f"{exc}\n")
    if output is not None:
        print(output)
    else:
        print("干跑已通过 Schema 校验，未写入结果。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
