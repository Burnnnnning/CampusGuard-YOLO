#!/usr/bin/env python3
"""
计算数组（列表）所占内存空间大小的工具
"""

import sys

def get_array_size_basic(arr):
    """
    基础版本：计算数组对象本身的内存大小（不包含嵌套元素）
    单位：字节

    Args:
        arr: 要计算大小的数组（列表）

    Returns:
        int: 内存大小（字节）
    """
    return sys.getsizeof(arr)


def get_array_size_complete(arr, seen=None):
    """
    完整版本：递归计算数组及其所有嵌套元素的内存大小
    单位：字节

    Args:
        arr: 要计算大小的数组（列表）
        seen: 用于跟踪已访问对象的集合（防止循环引用）

    Returns:
        int: 总内存大小（字节）
    """
    if seen is None:
        seen = set()

    # 获取对象的内存地址
    arr_id = id(arr)

    # 如果已经访问过这个对象，避免重复计算（处理循环引用）
    if arr_id in seen:
        return 0

    # 标记为已访问
    seen.add(arr_id)

    # 获取数组对象本身的大小
    total_size = sys.getsizeof(arr)

    # 如果数组为空，直接返回
    if not arr:
        return total_size

    # 遍历数组中的每个元素
    for item in arr:
        # 基础类型（int, float, str等）
        total_size += sys.getsizeof(item)

        # 如果元素是可迭代的容器类型（list, dict, set等），递归计算
        if isinstance(item, (list, tuple, set, dict)):
            total_size += get_array_size_complete(item, seen) - sys.getsizeof(item)

    return total_size


def format_size(bytes_size):
    """
    将字节数格式化为更易读的单位

    Args:
        bytes_size: 字节数

    Returns:
        str: 格式化后的字符串
    """
    if bytes_size < 1024:
        return f"{bytes_size} B"
    elif bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.2f} KB"
    else:
        return f"{bytes_size / (1024 * 1024):.2f} MB"


def main():
    """测试和示例"""

    # 示例1：简单的数字数组
    simple_array = [1, 2, 3, 4, 5]
    print("=== 简单数组示例 ===")
    print(f"数组内容: {simple_array}")
    print(f"基础大小: {format_size(get_array_size_basic(simple_array))}")
    print(f"完整大小: {format_size(get_array_size_complete(simple_array))}")
    print()

    # 示例2：字符串数组
    str_array = ["hello", "world", "python", "test"]
    print("=== 字符串数组示例 ===")
    print(f"数组内容: {str_array}")
    print(f"基础大小: {format_size(get_array_size_basic(str_array))}")
    print(f"完整大小: {format_size(get_array_size_complete(str_array))}")
    print()

    # 示例3：嵌套数组
    nested_array = [[1, 2], [3, 4, 5], [6]]
    print("=== 嵌套数组示例 ===")
    print(f"数组内容: {nested_array}")
    print(f"基础大小: {format_size(get_array_size_basic(nested_array))}")
    print(f"完整大小: {format_size(get_array_size_complete(nested_array))}")
    print()

    # 示例4：混合类型数组
    mixed_array = [1, "hello", [1, 2], {"key": "value"}, 3.14]
    print("=== 混合类型数组示例 ===")
    print(f"数组内容: {mixed_array}")
    print(f"基础大小: {format_size(get_array_size_basic(mixed_array))}")
    print(f"完整大小: {format_size(get_array_size_complete(mixed_array))}")
    print()

    # 示例5：大数组
    large_array = list(range(1000))
    print("=== 大数组示例 ===")
    print(f"数组长度: {len(large_array)}")
    print(f"基础大小: {format_size(get_array_size_basic(large_array))}")
    print(f"完整大小: {format_size(get_array_size_complete(large_array))}")
    print()


if __name__ == "__main__":
    main()