#!/usr/bin/env python3
import os
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

# -------------------------------
# 設定
# -------------------------------
FONT_URL = "https://raw.githubusercontent.com"  # ※元の正しいURLに書き換えてください
FONT_FILE = "Yomogi-Regular.ttf"
OUTPUT_DIR = Path("Pack/font")  # 統合版の標準パスは font/glyph_XX.png です
CELL_SIZE = 64     # 1マスのサイズ
FONT_SIZE = 48     # フォントサイズ（はみ出し防止のためマスの75%程度に設定）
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
# フォント読み込み
# -------------------------------
font = ImageFont.truetype(FONT_FILE, FONT_SIZE, layout_engine=ImageFont.Layout.BASIC)

# フォント全体の上下メトリクスを取得してベースライン位置を固定する
ascent, descent = font.getmetrics()
total_height = ascent + descent
# マス内で上下中央付近に収まるベースラインのY座標を計算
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
