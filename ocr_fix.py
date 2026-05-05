#!/usr/bin/env python3
"""OCRテキストの誤字・スペース修正 → クリップボードへ"""

import os
import subprocess
import sys
import requests
from dotenv import load_dotenv

load_dotenv()
GOOGLE_API_KEY = os.environ["GOOGLE_API_KEY"]
MODEL = "gemini-3.1-flash-lite-preview"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={GOOGLE_API_KEY}"

SYSTEM_PROMPT = """あなたはOCRテキストの校正者です。
以下のルールを厳守してください：
- 誤字・脱字を修正する
- 不自然なスペース（半角・全角）を修正する
- 段落構成・文章構造は一切変えない
- 内容の追加・削除・言い換えはしない
- 修正したテキストだけを出力する（説明・コメント不要）"""

def get_clipboard():
    result = subprocess.run(["pbpaste"], capture_output=True, text=True)
    return result.stdout

def set_clipboard(text):
    subprocess.run(["pbcopy"], input=text, text=True)

def fix_ocr_text(text):
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {"temperature": 0.1}
    }
    resp = requests.post(API_URL, json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

def main():
    text = get_clipboard()
    if not text.strip():
        print("クリップボードが空です")
        sys.exit(1)

    print(f"処理中... ({len(text)}文字)")
    fixed = fix_ocr_text(text)
    set_clipboard(fixed)
    print(f"完了。クリップボードに{len(fixed)}文字をコピーしました。")

if __name__ == "__main__":
    main()
