# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT CLI 入口。

提供三个子命令：
  - findhome run     : 运行完整 APT 流水线
  - findhome search  : 运行 POI 搜索
  - findhome export  : 导出数据到 Excel
"""

from __future__ import annotations

import argparse
import sys


def main() -> int:
    """APT CLI 主入口，解析命令行参数并分发到对应子命令。"""
    parser = argparse.ArgumentParser(
        prog="apt",
        description="APT - 房屋信息与 POI 地理信息整合分析工具 v0.1.0",
    )
    subparsers = parser.add_subparsers(dest="command", help="可用子命令")

    # ── run 子命令 ─────────────────────────────────────────────────
    run_parser = subparsers.add_parser("run", help="运行完整 APT 流水线")
    run_parser.add_argument(
        "--config", "-c", default=None,
        help="YAML 配置文件路径",
    )
    run_parser.add_argument(
        "--root-dir", default=None,
        help="项目根目录（默认当前目录）",
    )
    run_parser.add_argument(
        "--output-dir", "-o", default=None,
        help="输出目录（默认与根目录相同）",
    )

    # ── search 子命令 ──────────────────────────────────────────────
    search_parser = subparsers.add_parser("search", help="运行 POI 搜索")
    search_parser.add_argument(
        "--query", "-q", required=True,
        help="POI 搜索关键词",
    )
    search_parser.add_argument(
        "--region", "-r", default="浙江省杭州市",
        help="搜索区域（默认：浙江省杭州市）",
    )
    search_parser.add_argument(
        "--radius", type=int, default=3000,
        help="搜索半径（米，默认：3000）",
    )
    search_parser.add_argument(
        "--output", "-o", default=None,
        help="搜索结果保存路径（默认不保存）",
    )

    # ── export 子命令 ──────────────────────────────────────────────
    export_parser = subparsers.add_parser("export", help="导出数据到 Excel")
    export_parser.add_argument(
        "--mode", "-m", default="MV",
        choices=["MV", "VA", "VVc"],
        help="输出模式（默认：MV）",
    )
    export_parser.add_argument(
        "--addname", default="",
        help="导出文件名附加后缀",
    )
    export_parser.add_argument(
        "--data-dir", default=None,
        help="数据目录（默认从配置读取）",
    )
    export_parser.add_argument(
        "--output-dir", "-o", default=None,
        help="输出目录（默认与数据目录相同）",
    )

    args = parser.parse_args()

    # 无子命令时打印帮助
    if args.command is None:
        parser.print_help()
        return 0

    # 分发子命令
    if args.command == "run":
        return cmd_run(args)

    if args.command == "search":
        return cmd_search(args)

    if args.command == "export":
        return cmd_export(args)

    parser.print_help()
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """运行完整 APT 流水线：采集房屋数据 + POI 搜索 + 分析导出。"""
    print("APT 运行完整流水线")
    print(f"  配置: {args.config or '(默认配置)'}")
    print(f"  根目录: {args.root_dir or '.'}")
    print(f"  输出目录: {args.output_dir or '(与根目录相同)'}")
    print()
    print("功能开发中，敬请期待。")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    """运行 POI 搜索并可选保存结果。"""
    print("APT POI 搜索")
    print(f"  关键词: {args.query}")
    print(f"  区域: {args.region}")
    print(f"  半径: {args.radius}m")
    if args.output:
        print(f"  保存至: {args.output}")
    print()
    print("功能开发中，敬请期待。")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    """导出数据到 Excel。"""
    print("APT 导出数据到 Excel")
    print(f"  模式: {args.mode}")
    if args.addname:
        print(f"  附加后缀: {args.addname}")
    print(f"  数据目录: {args.data_dir or '(从配置读取)'}")
    print(f"  输出目录: {args.output_dir or '(与数据目录相同)'}")
    print()
    print("功能开发中，敬请期待。")
    return 0


if __name__ == "__main__":
    sys.exit(main())