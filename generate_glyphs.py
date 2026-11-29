#!/usr/bin/env python3
import os
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

# -------------------------------
# 設定
# -------------------------------
FONT_URL = "https://raw.githubusercontent.com"
FONT_FILE = "Yomogi-Regular.ttf"
OUTPUT_DIR = Path("Pack/texts/ja_JP/font")
IMG_SIZE = 64      # 1文字のサイズ
GRID_SIZE = 16     # 1ページの横・縦文字数
TOTAL_PAGES = 256  # 生成するページ数 (0x00 〜 0xFF)

# -------------------------------
# 出力フォルダ作成
# -------------------------------
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------
# フォント取得
# -------------------------------
if not os.path.exists(FONT_FILE):
    print(f"Downloading font from {FONT_URL}...")
    r = requests.get(FONT_URL)
    r.raise_for_status()
    if "text/html" in r.headers.get("Content-Type", ""):
        raise ValueError("フォントではなくHTMLページがダウンロードされました。URLを確認してください。")
    with open(FONT_FILE, "wb") as f:
        f.write(r.content)
    print(f"Font saved to {FONT_FILE}")
else:
    print(f"Font {FONT_FILE} already exists.")

# -------------------------------
# フォント読み込み（Raqmエラー回避のためBASICを指定）
# -------------------------------
font = ImageFont.truetype(FONT_FILE, IMG_SIZE, layout_engine=ImageFont.Layout.BASIC)

# -------------------------------
# ページ単位 PNG 生成
# -------------------------------
def generate_glyph_page(page_index):
    page_img = Image.new("RGBA", (GRID_SIZE * IMG_SIZE, GRID_SIZE * IMG_SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(page_img)
    base_code = page_index * 256

    for idx in range(256):
        code_point = base_code + idx

        # サロゲートペア領域 (U+D800〜U+DFFF) は文字が存在しないためスキップ
        if 0xD800 <= code_point <= 0xDFFF:
            continue

        char = chr(code_point)

        # 制御文字や空白は描画をスキップ（raqm_layoutエラー防止）
        if not char.isprintable() or char == " ":
            continue

        x = (idx % GRID_SIZE) * IMG_SIZE
        y = (idx // GRID_SIZE) * IMG_SIZE
        draw.text((x, y), char, font=font, fill=(255, 255, 255, 255))

    filename = OUTPUT_DIR / f"glyph_{page_index:02X}.png"
    page_img.save(filename)
    print(f"Generated {filename}")

# -------------------------------
# 全256ページ (U+0000 〜 U+FFFF) を生成
# -------------------------------
for page_index in range(TOTAL_PAGES):
    generate_glyph_page(page_index)

print("All 256 glyph pages (00-FF) generated successfully.")
