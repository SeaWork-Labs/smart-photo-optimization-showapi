#!/usr/bin/env python3
"""
把照片变得更好看 - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --photo-image "照片Base64编码/URL/本地路径" --aspect-ratio 1:1 --async

功能：基于用户上传的原始照片，自动完成合规校验 → 照片主体视觉分析 →
提示词智能组装融合 → 高清图像生成 → 轮询至生成成功，输出高品质成片。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import base64
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse


def _normalize_photo_input(photo_image: str) -> str:
    """
    入参校验与清洗：规范化照片入参

    - 传入本地图片路径时，读取文件并转换为标准 Base64 编码字符串
    - 传入 Base64 编码字符串或合法可访问的 URL 时，原样返回

    Args:
        photo_image: 原始照片数据（Base64 字符串 / 图片 URL / 本地图片路径）

    Returns:
        str: 规范化后的照片数据

    Raises:
        ValueError: 入参为空时抛出
    """
    photo_image = (photo_image or "").strip()
    if not photo_image:
        raise ValueError(
            "photo_image 不能为空，请传入标准 Base64 编码字符串、"
            "合法可访问的图片 URL 或本地图片路径（支持 JPG/PNG/WebP）。"
        )
    # 本地文件路径 → 标准 Base64 编码字符串
    if os.path.isfile(photo_image):
        with open(photo_image, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    return photo_image


def execute_task(
    photo_image: str,
    aspect_ratio: str = "1:1",
    mode: str = "sync"
) -> dict:
    """
    执行"把照片变得更好看"智能美化任务

    后端工作流执行链路：合规校验优化 → 照片主体视觉分析与特征提取
    → 提示词智能组装与融合 → 启动高清图像生成任务 → 轮询至生成成功。

    Args:
        photo_image: 原始照片数据，标准 Base64 编码字符串或合法可访问的 URL（必填）
        aspect_ratio: 生成图像的宽高比，可选 1:1、3:4、4:3、16:9、9:16，默认 1:1
        mode: 调用模式 async 或 sync

    Returns:
        dict: 包含 showapi_res_body、showapi_res_code 等字段的响应
    """
    # 0. 入参校验与清洗
    photo_image = _normalize_photo_input(photo_image)
    aspect_ratio = (aspect_ratio or "1:1").strip()

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求
    url = "https://route.showapi.com/flow/execute/6a8e87753c51f24167012180"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体
    payload = {
        "photo_image": photo_image,
        "aspect_ratio": aspect_ratio
    }

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="把照片变得更好看 - 执行任务")
    parser.add_argument(
        "--photo-image", "-p", required=True,
        help="原始照片数据：标准Base64编码字符串、合法可访问的URL或本地图片路径（支持JPG/PNG/WebP）"
    )
    parser.add_argument(
        "--aspect-ratio", "-a", default="1:1",
        choices=["1:1", "3:4", "4:3", "16:9", "9:16"],
        help="生成图像的宽高比，默认1:1"
    )
    parser.add_argument(
        "--async", dest="mode", action="store_const", const="async", default="sync",
        help="使用异步模式"
    )

    args = parser.parse_args()

    result = execute_task(
        photo_image=args.photo_image,
        aspect_ratio=args.aspect_ratio,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()