import os
import const

def log_request_response(batch_num: int, retry_round: int, prompt: str, response_content: str):
    """Log request và response để debug"""
    try:
        # Tạo thư mục log nếu chưa có
        os.makedirs(const.REQ_LOG, exist_ok=True)
        os.makedirs(const.RES_LOG, exist_ok=True)

        # Log request
        request_filename = f"{const.REQ_LOG}/request_batch_{batch_num}_retry_{retry_round}.txt"
        with open(request_filename, 'w', encoding='utf-8') as f:
            f.write(f"BATCH: {batch_num}, RETRY: {retry_round}\n")
            f.write("=" * 60 + "\n")
            f.write(prompt)

        # Log response
        response_filename = f"{const.RES_LOG}/response_batch_{batch_num}_retry_{retry_round}.txt"
        with open(response_filename, 'w', encoding='utf-8') as f:
            f.write(f"BATCH: {batch_num}, RETRY: {retry_round}\n")
            f.write("=" * 60 + "\n")
            f.write(response_content)

        print(f"   📝 Logged: {os.path.basename(request_filename)} & {os.path.basename(response_filename)}")
    except Exception as e:
        print(f"   ⚠️  Lỗi log request/response: {e}")