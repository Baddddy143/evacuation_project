"""组内多种子运行结果汇总入口。"""

import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="按实验组汇总多种子记录，向标准输出写入 CSV。当前为 G1 命令行骨架。",
        allow_abbrev=False,
    )
    parser.add_argument("--group", required=True, help="要汇总的实验组，例如 E1")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    # TODO(G2): 汇总前复核配置和策略，排除合成记录。
    parser.exit(1, "G1 stub: 尚未执行汇总，未输出 CSV 数据\n")


if __name__ == "__main__":
    raise SystemExit(main())
