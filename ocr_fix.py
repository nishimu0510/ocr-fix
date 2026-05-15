#!/usr/bin/env python3
"""OCRテキストの誤字・スペース修正 → クリップボードへ"""

import os
import subprocess
import sys
import json
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
GOOGLE_API_KEY = os.environ["GOOGLE_API_KEY"]
MODEL = "gemini-3.1-flash-lite"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:streamGenerateContent?alt=sse&key={GOOGLE_API_KEY}"

CHUNK_SIZE = 15000  # 1回のAPIコールあたりの文字数上限

SYSTEM_PROMPT = """あなたはOCRテキストの校正専門家です。
以下のルールを厳守してください：
- 文章中の不自然なスペース（半角・全角）はすべて削除する。英単語間など意味のあるスペースも含め、文章内のスペースは残さない
- OCRの誤認識による文字化け・誤字を、前後の文脈から正しい文字に修正する（例：「ロ」→「口」、「ー」→「一」など形の似た文字の誤認識）
- 明らかに欠落している文字を文脈から補完する
- 意味をなさない文字列（画像・図・罫線・ページ区切り由来と思われるランダムな記号列・文字列）は行ごと削除する
- 段落・改行・文章構造は変えない（ただし削除行を除く）
- 内容の追加・要約・言い換えはしない
- `<` と `>` は削除する
- 修正したテキストだけを出力する（説明・コメント一切不要）"""

def get_clipboard():
    result = subprocess.run(["pbpaste"], capture_output=True, text=True)
    return result.stdout

def set_clipboard(text):
    subprocess.run(["pbcopy"], input=text, text=True)

def split_into_chunks(text, size):
    """改行を区切りとしてsize文字以内のチャンクに分割する"""
    chunks = []
    lines = text.splitlines(keepends=True)
    current = ""
    for line in lines:
        if len(current) + len(line) > size and current:
            chunks.append(current)
            current = line
        else:
            current += line
    if current:
        chunks.append(current)
    return chunks

def fix_ocr_text(text):
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {"temperature": 0.1}
    }
    result = ""
    with requests.post(API_URL, json=payload, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            line = line.decode("utf-8")
            if line.startswith("data: "):
                data = json.loads(line[6:])
                try:
                    chunk = data["candidates"][0]["content"]["parts"][0]["text"]
                    result += chunk
                    print(".", end="", flush=True)
                except (KeyError, IndexError):
                    pass
    print()
    return result

def main():
    text = get_clipboard()
    if not text.strip():
        print("クリップボードが空です")
        sys.exit(1)

    chunks = split_into_chunks(text, CHUNK_SIZE)
    total = len(chunks)
    print(f"処理中... ({len(text)}文字 / {total}チャンク)")

    results = []
    for i, chunk in enumerate(chunks, 1):
        print(f"[{i}/{total}] ", end="", flush=True)
        results.append(fix_ocr_text(chunk))

    fixed = "".join(results)
    set_clipboard(fixed)
    print(f"完了。クリップボードに{len(fixed)}文字をコピーしました。")

if __name__ == "__main__":
    main()
