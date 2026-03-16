import json
import re
from typing import Dict

import requests

import const
import log
import prompt_question


def call_chatgpt_api(prompt: str, max_retries: int = 10, batch_num: int = 0, retry_round: int = 0) -> Dict:
    """Gọi ChatGPT API với enhanced JSON cleanup để handle malformed responses"""
    api_url = const.API_URL

    payload = prompt_question.get_payload(prompt=prompt)

    for attempt in range(max_retries):
        try:
            response = requests.post(
                api_url,
                json=payload,
                headers={"Content-Type": "application/json; charset=utf-8"},
                timeout=120
            )

            if response.status_code == 200:
                result = response.json()

                # Extract content từ response
                content = ""
                if 'choices' in result and len(result['choices']) > 0:
                    content = result['choices'][0]['message']['content']
                elif 'content' in result:
                    content = result['content']
                else:
                    print(f"   ⚠️  Attempt {attempt + 1}: Unexpected response format: {result}")
                    continue  # Retry

                # Log request và response để debug
                log.log_request_response(batch_num, retry_round, prompt, content)

                # ENHANCED JSON CLEANUP để handle malformed responses
                try:
                    # Loại bỏ markdown code blocks
                    content_clean = content.replace('```json', '').replace('```', '').strip()

                    start_idx = content_clean.find('{')
                    end_idx = content_clean.rfind('}') + 1

                    if start_idx >= 0 and end_idx > start_idx:
                        json_str = content_clean[start_idx:end_idx]

                        # STEP 1: Fix smart quotes → straight quotes
                        json_str = json_str.replace('"', '"').replace('"', '"')  # Smart quotes
                        json_str = json_str.replace(''', "'").replace(''', "'")  # Smart apostrophes

                        # STEP 2: Remove anything after final closing brace (như dấu . thừa)
                        final_brace_idx = json_str.rfind('}')
                        if final_brace_idx >= 0:
                            json_str = json_str[:final_brace_idx + 1]

                        # STEP 3: Remove trailing comma before closing brace
                        json_str = re.sub(r',\s*}$', '}', json_str)
                        json_str = re.sub(r',\s*]$', ']', json_str)

                        # STEP 4: Fix malformed keys với spaces (như "ADMIN.AR_AVY AR_AVY_ID")
                        json_str = re.sub(r'"([^"]+)\s+([^"]+)"\s*:', r'"\1.\2":', json_str)

                        # STEP 5: Fix excessive spacing around colons and commas
                        json_str = re.sub(r'"\s*:\s*"', '":"', json_str)  # "key" : "value" → "key":"value"
                        json_str = re.sub(r'",\s+"', '","', json_str)  # "value" , "key" → "value","key"

                        # STEP 6: Remove malformed duplicate patterns (A.R._AV.Y_SHD_ITM: A.R._AV.Y_SHD_ITM:)
                        json_str = re.sub(r'"[^"]*:\s*[^"]*:\s*[^"]*:\s*[^"]*"\s*:\s*"[^"]*"[,}]?', '', json_str)

                        # STEP 7: Clean up broken entries với dots (như "AD.MIN.", "A.R.")
                        json_str = re.sub(r'"[A-Z]+\.[A-Z]*\.?"\s*,?\s*', '', json_str)

                        # STEP 8: Fix double quotes in middle (như trong values)
                        json_str = re.sub(r'""([^"]*)"', r'"\1"', json_str)

                        # STEP 9: Clean up any remaining malformed entries
                        json_str = re.sub(r',,+', ',', json_str)  # Multiple commas
                        json_str = re.sub(r'{,', '{', json_str)  # Leading comma
                        json_str = re.sub(r',}', '}', json_str)  # Trailing comma

                        result = json.loads(json_str)
                        print(f"   ✅ Parse JSON thành công (attempt {attempt + 1}): {len(result)} trường")
                        return result
                    else:
                        print(f"   ⚠️  Attempt {attempt + 1}: Không tìm thấy JSON trong response")
                        continue  # Retry

                except json.JSONDecodeError as e:
                    print(f"   ❌ Attempt {attempt + 1}: Lỗi parse JSON: {e}")
                    if attempt + 1 < max_retries:
                        print(f"   🔄 Thử lại lần {attempt + 2}...")
                        continue
                    else:
                        # Last attempt, show debug info
                        print(f"JSON string: {json_str[-100:]}...")
                        if e.colno and e.colno <= len(json_str):
                            char_at_error = json_str[e.colno - 1:e.colno + 1]
                            print(
                                f"Ký tự tại vị trí lỗi: '{char_at_error}' (hex: {char_at_error.encode('utf-8').hex()})")
                        return {}

            else:
                print(f"   ⚠️  Attempt {attempt + 1}: API Error: {response.status_code} - {response.text}")
                if attempt + 1 < max_retries:
                    print(f"   🔄 Thử lại lần {attempt + 2}...")
                    continue
                else:
                    return {}

        except Exception as e:
            print(f"   ❌ Attempt {attempt + 1}: Lỗi gọi API: {e}")
            if attempt + 1 < max_retries:
                print(f"   🔄 Thử lại lần {attempt + 2}...")
                continue
            else:
                return {}

    print(f"   💀 Đã thử {max_retries} lần nhưng vẫn thất bại")
    return {}


