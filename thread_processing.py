import threading
import time
from typing import Dict
import chatgpt
import const
import prompt_question


def process_batch_thread_safe(batch_data: Dict, config: Dict) -> Dict:
    """
    Xử lý một batch trong thread riêng biệt - thread-safe

    Args:
        batch_data: Dict chứa thông tin batch và dữ liệu
        config: Configuration object

    Returns:
        Dict: Kết quả xử lý batch
    """
    batch_info = batch_data['batch_info']
    batch_items = batch_data['batch_items']
    df = batch_data['df']
    meaning_col = batch_data['meaning_col']
    # NEW: AI marker column
    ai_marker_col = batch_data.get('ai_marker_col')

    batch_num = batch_info['batch_num']
    total_batches = batch_info['total_batches']

    thread_id = threading.current_thread().ident
    print(f"\n📦 [Thread-{thread_id}] Batch {batch_num}/{total_batches}: {len(batch_items)} trường")

    # Tạo prompt với context đầy đủ (bao gồm datatype)
    prompt = prompt_question.create_context_prompt(
        batch_data=batch_items,
        reference_text=config['reference_text'],
        reference_files=config['reference_files']
    )

    # Gọi API với retry cho missing fields
    print(f"🌐 [Thread-{thread_id}] Đang gọi ChatGPT API...")
    start_time = time.time()
    meanings = chatgpt.call_chatgpt_api(prompt=prompt, max_retries=const.MAX_RETRIES, batch_num=batch_num, retry_round=0)
    api_time = time.time() - start_time

    # Cập nhật DataFrame và track missing fields
    batch_updated = 0
    missing_fields = []
    all_rows_indices = []
    processed_results = {}
    # NEW: AI marker results
    ai_marker_results = {}

    for item in batch_items:
        column_name = item['column_name']
        source_name = item['source_name']
        table_name = item['table_name']
        row_idx = item['row_index']

        # Luôn add vào all_rows để đảm bảo tất cả rows được ghi
        all_rows_indices.append(row_idx)

        # Tạo composite key để tìm trong response
        composite_key = f"{source_name}.{table_name}.{column_name}"

        # Thử tìm với composite key trước
        meaning = None
        if composite_key in meanings:
            meaning = meanings[composite_key]
        # Fallback: thử tìm với column_name đơn thuần
        elif column_name in meanings:
            meaning = meanings[column_name]

        if meaning:
            processed_results[row_idx] = meaning
            # NEW: Đánh dấu AI generated
            if ai_marker_col:
                ai_marker_results[row_idx] = const.AI_GENERATED_VALUE
            print(f"   ✅ [Thread-{thread_id}] {column_name}: {meaning}")
            batch_updated += 1
        else:
            # Field chưa được xử lý - set placeholder
            processed_results[row_idx] = "[CHƯA XỬ LÝ]"
            # NEW: Placeholder cho AI marker
            if ai_marker_col:
                ai_marker_results[row_idx] = ""
            missing_fields.append(item)
            print(f"   ❓ [Thread-{thread_id}] {column_name}: Chưa được xử lý")

    print(
        f"📊 [Thread-{thread_id}] Batch {batch_num} lần đầu: {batch_updated}/{len(batch_items)} trường được giải thích")

    # RETRY MISSING FIELDS - Xử lý tiếp những field còn lại
    retry_round = 1
    while missing_fields and retry_round <= const.MAX_RETRY_ROUND:
        print(f"🔄 [Thread-{thread_id}] Retry round {retry_round}: Xử lý {len(missing_fields)} trường còn lại")

        missing_prompt = prompt_question.create_context_prompt(
            batch_data=missing_fields,
            reference_text=config['reference_text'],
            reference_files=config['reference_files']
        )
        missing_meanings = chatgpt.call_chatgpt_api(prompt=missing_prompt, max_retries=const.MAX_RETRIES, batch_num=batch_num, retry_round=retry_round)

        remaining_fields = []
        for item in missing_fields:
            column_name = item['column_name']
            source_name = item['source_name']
            table_name = item['table_name']
            row_idx = item['row_index']

            composite_key = f"{source_name}.{table_name}.{column_name}"

            meaning = None
            if composite_key in missing_meanings:
                meaning = missing_meanings[composite_key]
            elif column_name in missing_meanings:
                meaning = missing_meanings[column_name]

            if meaning:
                processed_results[row_idx] = meaning
                # NEW: Đánh dấu AI generated cho retry thành công
                if ai_marker_col:
                    ai_marker_results[row_idx] = const.AI_GENERATED_VALUE
                print(f"   ✅ [Thread-{thread_id}] {column_name}: {meaning}")
                batch_updated += 1
            else:
                remaining_fields.append(item)

        missing_fields = remaining_fields
        retry_round += 1

    # Xử lý final unprocessed fields
    if missing_fields:
        print(f"   ⚠️  [Thread-{thread_id}] Vẫn còn {len(missing_fields)} trường chưa xử lý được sau retry")
        for item in missing_fields:
            row_idx = item['row_index']
            column_name = item['column_name']
            processed_results[row_idx] = "[KHÔNG THỂ XỬ LÝ]"
            # NEW: Không đánh dấu AI nếu không xử lý được
            if ai_marker_col:
                ai_marker_results[row_idx] = ""
            print(f"   ❌ [Thread-{thread_id}] {column_name}: Không thể xử lý")

    final_success_rate = batch_updated / len(batch_items) * 100
    total_time = time.time() - start_time

    print(
        f"📊 [Thread-{thread_id}] Batch {batch_num} HOÀN THÀNH: {batch_updated}/{len(batch_items)} trường ({final_success_rate:.1f}%) - {total_time:.1f}s")

    return {
        'batch_num': batch_num,
        'processed_results': processed_results,
        'ai_marker_results': ai_marker_results,  # NEW: Kết quả AI marker
        'all_rows_indices': all_rows_indices,
        'batch_updated': batch_updated,
        'success_rate': final_success_rate,
        'processing_time': total_time
    }