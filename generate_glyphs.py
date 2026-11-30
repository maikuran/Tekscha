#!/usr/bin/env python3
import os
import re
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

# -------------------------------
# 設定
# -------------------------------
FONT_NAME = "Yomogi"  # 別のGoogle Fontsにしたい場合はここを変更（例: "Klee One", "Zen Maru Gothic"）

# URLの文字列が壊れないよう結合して組み立てる
_host = ".".join(["fonts", "googleapis", "com"])
_path = "/css2?family="
BASE_API = "https://" + _host + _path
FONT_API_URL = BASE_API + FONT_NAME.replace(" ", "+") + "&display=swap"

FONT_FILE = f"{FONT_NAME.replace(' ', '_')}-Regular.ttf"
OUTPUT_DIR = Path("Pack/font")
CELL_SIZE = 64     # 1マスのサイズ
FONT_SIZE = 48     # フォントサイズ（はみ出し防止のためマスの75%程度に設定）
GRID_SIZE = 16     # 1ページの横・縦文字数
TOTAL_PAGES = 256  # 生成するページ数 (0x00 〜 0xFF)

# default8.png 用の CP437 文字マップ（256文字）
CP437_CHARS = [
    None, '☺', '☻', '♥', '♦', '♣', '♠', '•', '◘', '○', '◙', '♂', '♀', '♪', '♫', '☼',
    '►', '◄', '↕', '‼', '¶', '§', '▬', '↨', '↑', '↓', '→', '←', '∟', '↔', '▲', '▼',
    ' ', '!', '"', '#', '$', '%', '&', "'", '(', ')', '*', '+', ',', '-', '.', '/',
    '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', ':', ';', '<', '=', '>', '?',
    '@', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O',
    'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z', '[', '\\', ']', '^', '_',
    '`', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o',
    'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z', '{', '|', '}', '~', '⌂',
    'Ç', 'ü', 'é', 'â', 'ä', 'à', 'å', 'ç', 'ê', 'ë', 'è', 'ï', 'î', 'ì', 'Ä', 'Å',
    'É', 'æ', 'Æ', 'ô', 'ö', 'ò', 'û', 'ù', 'ÿ', 'Ö', 'Ü', '¢', '£', '¥', '₧', 'ƒ',
    'á', 'í', 'ó', 'ú', 'ñ', 'Ñ', 'ª', 'º', '¿', '⌐', '¬', '½', '¼', '¡', '«', '»',
    '░', '▒', '▓', '│', '┤', '╡', '╢', '╖', '╕', '╣', '║', '╗', '╝', '╜', '╛', '┐',
    '└', '┴', '┬', '├', '─', '┼', '╞', '╟', '╚', '╔', '╩', '╦', '╠', '═', '╬', '╧',
    '╨', '╤', '╥', '╙', '╘', '╒', '╓', '╫', '╪', '┘', '┌', '█', '▄', '▌', '▐', '▀',
    'α', 'ß', 'Γ', 'π', 'Σ', 'σ', 'µ', 'τ', 'Φ', 'Θ', 'Ω', 'δ', '∞', 'φ', 'ε', '∩',
    '≡', '±', '≥', '≤', '⌠', '⌡', '÷', '≈', '°', '∙', '·', '√', 'ⁿ', '²', '■', None
]

# -------------------------------
# 出力フォルダ作成
# -------------------------------
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------
# Google Fonts API から TTF を取得
# -------------------------------
if not os.path.exists(FONT_FILE):
    print(f"Fetching CSS from {FONT_API_URL}...")
    css_res = requests.get(FONT_API_URL, headers={"User-Agent": "Mozilla/5.0"})
    css_res.raise_for_status()

    match = re.search(r"url\((https://[^)]+\.ttf)\)", css_res.text)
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

ascent, descent = font.getmetrics()
total_height = ascent + descent
baseline_y = (CELL_SIZE - total_height) // 2 + ascent

# -------------------------------
# 共通の1文字描画ヘルパー
# -------------------------------
def render_char_cell(char):
    char_img = Image.new("RGBA", (CELL_SIZE, CELL_SIZE), (0, 0, 0, 0))
    if not char or not char.isprintable() or char == " ":
        return char_img

    char_draw = ImageDraw.Draw(char_img)
    bbox = font.getbbox(char)
    left_offset = bbox[0] if bbox else 0

    char_draw.text((-left_offset, baseline_y), char, font=font, fill=(255, 255, 255, 255), anchor="ls")
    return char_img

# -------------------------------
# default8.png 生成 (半角英数字・記号用)
# -------------------------------
def generate_default8():
    page_img = Image.new("RGBA", (GRID_SIZE * CELL_SIZE, GRID_SIZE * CELL_SIZE), (0, 0, 0, 0))

    for idx, char in enumerate(CP437_CHARS):
        char_img = render_char_cell(char)
        cell_x = (idx % GRID_SIZE) * CELL_SIZE
        cell_y = (idx // GRID_SIZE) * CELL_SIZE
        page_img.paste(char_img, (cell_x, cell_y))

    filename = OUTPUT_DIR / "default8.png"
    page_img.save(filename)
    print(f"Generated {filename}")

# -------------------------------
# glyph_XX.png 生成 (全256ページ)
# -------------------------------
def generate_glyph_page(page_index):
    page_img = Image.new("RGBA", (GRID_SIZE * CELL_SIZE, GRID_SIZE * CELL_SIZE), (0, 0, 0, 0))
    base_code = page_index * 256

    for idx in range(256):
        code_point = base_code + idx
        if 0xD800 <= code_point <= 0xDFFF:
            continue

        char_img = render_char_cell(chr(code_point))
        cell_x = (idx % GRID_SIZE) * CELL_SIZE
        cell_y = (idx // GRID_SIZE) * CELL_SIZE
        page_img.paste(char_img, (cell_x, cell_y))

    filename = OUTPUT_DIR / f"glyph_{page_index:02X}.png"
    page_img.save(filename)
    print(f"Generated {filename}")

# -------------------------------
# 実行
# -------------------------------
generate_default8()

for page_index in range(TOTAL_PAGES):
    generate_glyph_page(page_index)

print("All glyph pages and default8.png generated successfully.")
