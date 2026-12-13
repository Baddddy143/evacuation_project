"""冻结配置的只读校验入口。"""

import argparse
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="核对配置文件的 SHA-256。当前为 G1 命令行骨架。",
        allow_abbrev=False,
    )
    parser.add_argument("--config", type=Path, help="M1 交付的配置文件路径")
    parser.add_argument("--expect-hash", required=True, help="冻结配置的 SHA-256 十六进制值")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    # TODO(G2): 对照 M1 冻结配置的原始字节校验，不修改文件。
    parser.exit(1, "G1 stub: 尚未校验配置哈希\n")


if __name__ == "__main__":
    raise SystemExit(main())
