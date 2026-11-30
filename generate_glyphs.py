#!/usr/bin/env python3
import os
import re
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

# -------------------------------
# 設定
# -------------------------------
FONT_API_URL = "https://googleapis.com"
FONT_FILE = "Yomogi-Regular.ttf"
OUTPUT_DIR = Path("Pack/font")
CELL_SIZE = 64     # 1マスのサイズ
FONT_SIZE = 48     # フォントサイズ（はみ出し防止のためマスの75%程度に設定）
GRID_SIZE = 16     # 1ページの横・縦文字数
TOTAL_PAGES = 256  # 生成するページ数 (0x00 〜 0xFF)

# -------------------------------
# 出力フォルダ作成
# -------------------------------
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------
# Google Fonts API から TTF を取得
# -------------------------------
if not os.path.exists(FONT_FILE):
    print(f"Fetching CSS from {FONT_API_URL}...")
    # User-Agentを指定しない（または古いブラウザにする）ことでTTFのURLを取得する
    css_res = requests.get(FONT_API_URL, headers={"User-Agent": "Mozilla/5.0"})
    css_res.raise_for_status()

    # CSS内から .ttf のURLを抽出
    match = re.search(r"url\((https://fonts\.gstatic\.com/[^)]+\.ttf)\)", css_res.text)
    if not match:
        raise ValueError("Google FontsのCSSからTTFのURLが見つかりませんでした。")

    ttf_url = match.group(1)
    print(f"Downloading font from {ttf_url}...")
    font_res = requests.get(ttf_url)
    font_res.raise_for_status()

    with open(FONT_FILE, "wb") as f:
        f.write(font_res.content)
    print(f"Font saved to {FONT_FILE}")
else:
    print(f"Font {FONT_FILE} already exists.")

# -------------------------------
# フォント読み込み
# -------------------------------
font = ImageFont.truetype(FONT_FILE, FONT_SIZE, layout_engine=ImageFont.Layout.BASIC)

# フォント全体の上下メトリクスを取得してベースライン位置を固定する
ascent, descent = font.getmetrics()
total_height = ascent + descent
baseline_y = (CELL_SIZE - total_height) // 2 + ascent

# -------------------------------
# ページ単位 PNG 生成
# -------------------------------
def generate_glyph_page(page_index):
    page_img = Image.new("RGBA", (GRID_SIZE * CELL_SIZE, GRID_SIZE * CELL_SIZE), (0, 0, 0, 0))
    base_code = page_index * 256

    for idx in range(256):
        code_point = base_code + idx

        # サロゲートペア領域 (U+D800〜U+DFFF) はスキップ
        if 0xD800 <= code_point <= 0xDFFF:
            continue

        char = chr(code_point)

        # 制御文字や空白はスキップ
        if not char.isprintable() or char == " ":
            continue

        # 1文字専用の64x64キャンバスを作成（隣への侵食を完全に防ぐ）
        char_img = Image.new("RGBA", (CELL_SIZE, CELL_SIZE), (0, 0, 0, 0))
        char_draw = ImageDraw.Draw(char_img)

        # 文字の左端の余白（ベアリング）を取得してX=0に詰める
        bbox = font.getbbox(char)
        left_offset = bbox[0] if bbox else 0

        # 左詰め(x = -left_offset)・ベースライン揃え(anchor="ls")で描画
        char_draw.text((-left_offset, baseline_y), char, font=font, fill=(255, 255, 255, 255), anchor="ls")

        cell_x = (idx % GRID_SIZE) * CELL_SIZE
        cell_y = (idx // GRID_SIZE) * CELL_SIZE
        page_img.paste(char_img, (cell_x, cell_y))

    filename = OUTPUT_DIR / f"glyph_{page_index:02X}.png"
    page_img.save(filename)
    print(f"Generated {filename}")

# -------------------------------
# 全256ページ (U+0000 〜 U+FFFF) を生成
# -------------------------------
for page_index in range(TOTAL_PAGES):
    generate_glyph_page(page_index)

print("All 256 glyph pages (00-FF) generated successfully.")
