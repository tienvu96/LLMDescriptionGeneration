#!/usr/bin/python
# -*- coding: utf-8 -*-

import concurrent.futures
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional, Dict

import pandas as pd
import threading
import const
import preprocess
import chatgpt
import prompt_question
import file_preparation
import thread_processing


def init_generator(workers: int = None) -> Dict:
    """
    Khởi tạo generator với cấu hình

    Args:
        workers: Số thread tối đa (None = auto-detect)

    Returns:
        Dict: Configuration object chứa settings
    """
    max_workers = workers or min(32, (os.cpu_count() or 1) + 4)

    config = {
        'max_workers': max_workers,
        'write_lock': threading.Lock(),
        'reference_files': [],
        'reference_text': "",
        'is_fallback_mode': False
    }

    print(f"🧵 Multithread enabled: {max_workers} workers")

    # Xóa proxy nếu có
    try:
        del os.environ['http_proxy']
        del os.environ['https_proxy']
    except Exception:
        pass

    return config


def process_csv_file(config: Dict, input_file: str, output_file: str,
                     reference_file_list: List[str] = None,
                     batch_size: int = 10,
                     start_row: Optional[int] = None,
                     end_row: Optional[int] = None,
                     max_examples_per_file: int = 30):
    """
    Xử lý file CSV chính với nhiều file reference và range dòng tùy chọn
    NEW: Hỗ trợ đọc cột datatype và thêm cột AI marker

    Args:
        config: Configuration object
        input_file: File CSV input
        output_file: File CSV output
        reference_file_list: List các file reference Excel/CSV
        batch_size: Số trường xử lý mỗi batch
        start_row: Dòng bắt đầu (0-indexed, None = từ đầu file)
        end_row: Dòng kết thúc (0-indexed, None = đến cuối file)
        max_examples_per_file: Số examples tối đa từ mỗi file reference
    """
    write_lock = config['write_lock']
    max_workers = config['max_workers']

    print(f"🚀 Bắt đầu xử lý file: {input_file}")
    print(f"📋 Chế độ: ENHANCED JSON CLEANUP MODE + DATATYPE SUPPORT + AI MARKER")

    # Đọc file input
    try:
        df = pd.read_csv(input_file, encoding='utf-8')
        print(f"✅ Đọc file input thành công")
    except:
        try:
            df = pd.read_csv(input_file, encoding='utf-8-sig') #latin-1 utf-8-sig
            print(f"✅ Đọc file input thành công (UTF-8-BOM)")
        except Exception as e:
            print(f"❌ Lỗi đọc file input: {e}")
            return

    print(f"📊 Số dòng ban đầu: {len(df)}")

    # Validate và apply range dòng
    if start_row is not None or end_row is not None:
        # Validation cho start_row
        if start_row is not None:
            assert start_row >= 0, f"❌ start_row phải >= 0, nhận được: {start_row}"
            assert start_row < len(df), f"❌ start_row ({start_row}) phải < số dòng trong file ({len(df)})"
        else:
            start_row = 0

        # Validation cho end_row
        if end_row is not None:
            assert end_row >= start_row, f"❌ end_row ({end_row}) phải >= start_row ({start_row})"
            assert end_row <= len(df), f"❌ end_row ({end_row}) phải <= số dòng trong file ({len(df)})"
        else:
            end_row = len(df)

        # Apply range
        df = df.iloc[start_row:end_row].copy()
        print(f"🎯 Xử lý range: dòng {start_row} đến {end_row - 1} ({len(df)} dòng)")
    else:
        print(f"📄 Xử lý toàn bộ file")

    # Làm sạch dữ liệu
    df = preprocess.clean_data(df)

    # Chuẩn bị nhiều file reference
    has_reference = False
    if reference_file_list:
        has_reference = file_preparation.prepare_reference_files(config, reference_file_list, max_examples_per_file)

    if not has_reference:
        print("⚠️  Sẽ dựa vào kiến thức general của AI")

    # Kiểm tra các cột cần thiết
    required_cols = {}

    # Tìm cột SOURCE_NAME
    for col in const.AVAILABLE_SOURCE_NAME:
        if col in df.columns:
            required_cols['source_name'] = col
            break

    # Tìm cột TABLE_NAME
    for col in const.AVAILABLE_TABLE_NAME:
        if col in df.columns:
            required_cols['table_name'] = col
            break

    # Tìm cột COLUMN_NAME
    for col in const.AVAILABLE_COLUMN_NAME:
        if col in df.columns:
            required_cols['column_name'] = col
            break

    # NEW: Tìm cột DATATYPE (optional)
    datatype_col = None
    for col in const.AVAILABLE_DATATYPE:
        if col in df.columns:
            datatype_col = col
            required_cols['datatype'] = col
            break

    if 'column_name' not in required_cols:
        print("❌ Không tìm thấy cột chứa tên trường!")
        print(f"Các cột có sẵn: {list(df.columns)}")
        return

    print(f"✅ Đã detect các cột:")
    for key, col in required_cols.items():
        print(f"   - {key}: {col}")

    # NEW: Thông báo về datatype
    if datatype_col:
        print(f"📊 Có thông tin datatype từ cột: {datatype_col}")
    else:
        print("📊 Không có thông tin datatype")

    # Kiểm tra cột ý nghĩa
    meaning_col = None
    for col in const.AVAILABLE_MEANING:
        if col in df.columns:
            meaning_col = col
            break

    if meaning_col is None:
        df['Ý nghĩa'] = ''
        meaning_col = 'Ý nghĩa'
        print("✅ Đã thêm cột 'Ý nghĩa' mới")
    else:
        print(f"✅ Sử dụng cột '{meaning_col}' làm cột ý nghĩa")

    # NEW: Thêm cột AI marker
    ai_marker_col = const.AI_GENERATED_COLUMN
    if ai_marker_col not in df.columns:
        df[ai_marker_col] = ''
        print(f"✅ Đã thêm cột '{ai_marker_col}' để đánh dấu AI-generated")
    else:
        print(f"✅ Sử dụng cột '{ai_marker_col}' có sẵn")

    # Lọc các dòng cần xử lý
    mask = df[meaning_col].isna() | (df[meaning_col] == '') | (df[meaning_col].str.strip() == '')
    rows_to_process = df[mask]

    print(f"📋 Số dòng cần xử lý: {len(rows_to_process)}")
    print(f"📋 Số dòng đã có ý nghĩa: {len(df) - len(rows_to_process)}")

    if len(rows_to_process) == 0:
        print("🎉 Tất cả các dòng đã có ý nghĩa!")
        return

    # Chuẩn bị batch data với context đầy đủ (bao gồm datatype)
    batch_items = []
    for _, row in rows_to_process.iterrows():
        item = {
            'column_name': row[required_cols['column_name']],
            'source_name': row.get(required_cols.get('source_name'), 'N/A'),
            'table_name': row.get(required_cols.get('table_name'), 'N/A'),
            'row_index': row.name  # Để update lại DataFrame
        }

        # NEW: Thêm thông tin datatype nếu có
        if datatype_col:
            datatype_value = row.get(datatype_col, '')
            if pd.notna(datatype_value):
                item['datatype'] = str(datatype_value).strip()
            else:
                item['datatype'] = ''
        else:
            item['datatype'] = ''

        batch_items.append(item)

    # Xử lý theo batch: Batch 1 tuần tự, Batch 2+ multithread
    total_batches = (len(batch_items) - 1) // batch_size + 1
    print(f"🔄 Sẽ xử lý {total_batches} batch(es), mỗi batch {batch_size} trường")

    if total_batches > 1:
        print(f"📋 Strategy: Batch 1 tuần tự (tạo file), Batch 2-{total_batches} multithread ({max_workers} threads)")
    else:
        print(f"📋 Strategy: 1 batch duy nhất, xử lý tuần tự")

    processed_count = 0
    start_time = time.time()

    # BATCH 1: Xử lý tuần tự để tạo file đầu tiên
    first_batch = batch_items[:batch_size]
    first_batch_data = {
        'batch_info': {'batch_num': 1, 'total_batches': total_batches},
        'batch_items': first_batch,
        'df': df,
        'meaning_col': meaning_col,
        'ai_marker_col': ai_marker_col  # NEW: Pass AI marker column
    }

    print(f"\n📦 [Sequential] Xử lý Batch 1 để tạo file...")
    first_result = thread_processing.process_batch_thread_safe(batch_data=first_batch_data, config=config)
    processed_count += first_result['batch_updated']

    # Apply results to DataFrame và tạo file đầu tiên
    for row_idx, meaning in first_result['processed_results'].items():
        df.loc[row_idx, meaning_col] = meaning

    # NEW: Apply AI marker results
    if 'ai_marker_results' in first_result:
        for row_idx, ai_marker in first_result['ai_marker_results'].items():
            df.loc[row_idx, ai_marker_col] = ai_marker

    try:
        processed_df = df.loc[first_result['all_rows_indices']].copy()
        processed_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"💾 Batch 1 - Đã tạo file với {len(first_result['all_rows_indices'])} dòng: {output_file}")
    except Exception as e:
        print(f"❌ Lỗi tạo file batch 1: {e}")
        return

    # BATCH 2+: Xử lý multithread nếu còn batches
    if total_batches > 1:
        remaining_items = batch_items[batch_size:]
        batch_data_list = []

        for i in range(0, len(remaining_items), batch_size):
            batch = remaining_items[i:i + batch_size]
            batch_num = (i // batch_size) + 2  # Bắt đầu từ batch 2

            batch_data = {
                'batch_info': {'batch_num': batch_num, 'total_batches': total_batches},
                'batch_items': batch,
                'df': df,
                'meaning_col': meaning_col,
                'ai_marker_col': ai_marker_col  # NEW: Pass AI marker column
            }
            batch_data_list.append(batch_data)

        print(f"\n🧵 Xử lý {len(batch_data_list)} batches còn lại với multithread...")

        # Multithread processing cho batch 2+
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_batch = {
                executor.submit(thread_processing.process_batch_thread_safe, batch_data, config):
                    batch_data['batch_info']['batch_num']
                for batch_data in batch_data_list
            }

            print(f"🚀 Đã submit {len(future_to_batch)} batches để xử lý song song...")

            # Thu thập kết quả
            completed_results = {}
            for future in concurrent.futures.as_completed(future_to_batch):
                batch_num = future_to_batch[future]
                try:
                    result = future.result()
                    completed_results[result['batch_num']] = result
                    processed_count += result['batch_updated']

                    print(
                        f"✅ [Main] Batch {result['batch_num']} hoàn thành: {result['success_rate']:.1f}% - {result['processing_time']:.1f}s")

                except Exception as exc:
                    print(f"❌ [Main] Batch {batch_num} generated exception: {exc}")

        # THREAD-SAFE APPEND - Ghi các batch 2+ theo thứ tự
        print(f"\n💾 Append các batch còn lại theo thứ tự...")

        with write_lock:
            try:
                # Ghi file theo thứ tự batch_num (từ batch 2+)
                for batch_num in sorted(completed_results.keys()):
                    result = completed_results[batch_num]

                    # Apply results to DataFrame
                    for row_idx, meaning in result['processed_results'].items():
                        df.loc[row_idx, meaning_col] = meaning

                    # NEW: Apply AI marker results
                    if 'ai_marker_results' in result:
                        for row_idx, ai_marker in result['ai_marker_results'].items():
                            df.loc[row_idx, ai_marker_col] = ai_marker

                    # Append to file
                    processed_df = df.loc[result['all_rows_indices']].copy()
                    processed_df.to_csv(output_file, mode='a', header=False, index=False, encoding='utf-8-sig')
                    print(f"💾 Batch {batch_num} - Append {len(result['all_rows_indices'])} dòng")

            except Exception as e:
                print(f"❌ Lỗi append file: {e}")

    total_time = time.time() - start_time

    # Thống kê cuối với performance metrics
    total_with_meaning = len(df[df[meaning_col].notna() & (df[meaning_col] != '')])
    ai_generated_count = len(df[df[ai_marker_col] == const.AI_GENERATED_VALUE])
    avg_batch_time = total_time / total_batches if total_batches > 0 else 0
    throughput = processed_count / total_time if total_time > 0 else 0

    print(f"\n📊 THỐNG KÊ CUỐI:")
    print(f"   📋 Tổng số trường: {len(df)}")
    print(f"   ✅ Đã có ý nghĩa: {total_with_meaning}")
    print(f"   🤖 AI generated: {ai_generated_count}")
    print(f"   🆕 Vừa xử lý: {processed_count}")
    print(f"   ❓ Chưa có ý nghĩa: {len(df) - total_with_meaning}")
    print(f"   🎯 Tỷ lệ hoàn thành: {total_with_meaning / len(df) * 100:.1f}%")
    print(f"   📁 File cuối cùng: {output_file}")
    print(f"\n⚡ PERFORMANCE METRICS:")
    print(f"   🕐 Tổng thời gian: {total_time:.1f}s")
    print(f"   📦 Thời gian trung bình/batch: {avg_batch_time:.1f}s")
    print(f"   🚀 Throughput: {throughput:.1f} trường/giây")
    print(f"   🧵 Threads sử dụng: {max_workers}")
    print(f"\n🎉 Hoàn thành xử lý! (Multithread + Datatype + AI Marker enabled)")


def main():
    """Example usage - Cấu hình nhiều file reference với multithread processing + datatype support"""
    print("=" * 80)
    print("CSV MEANING GENERATOR - ENHANCED VERSION")
    print("✨ Multithread + Enhanced JSON cleanup + Datatype support + AI Marker")
    print("=" * 80)

    # Multithread configuration
    workers = None  # Auto-detect optimal thread count
    # workers = 8   # Manual thread count

    # Khởi tạo generator và lấy config object
    config = init_generator(workers=workers)

    # Cấu hình files và parameters - CHỈNH SỬA PHẦN NÀY
    input_file = const.INPUT_FILE
    output_file = const.OUTPUT_FILE

    # Danh sách các file reference (có thể nhiều file)
    reference_file_list = const.REFERENCE_LIST

    # Range xử lý dòng (0-indexed)
    start_row = const.START_ROW
    end_row = const.END_ROW
    batch_size = const.BATCH_SIZE
    max_examples_per_file = const.MAX_EXAMPLES_PER_FILE

    # Kiểm tra file input
    if not os.path.exists(input_file):
        print(f"❌ File input không tồn tại: {input_file}")
        print("📋 Format file input cần:")
        print("   - SOURCE_NAME, TABLE_NAME, COLUMN_NAME")
        print("   - DATATYPE (optional)")
        return

    # Kiểm tra reference files
    existing_refs = [f for f in reference_file_list if os.path.exists(f)]

    if existing_refs:
        print(f"✅ Tìm thấy {len(existing_refs)} file reference:")
        for ref_file in existing_refs:
            file_size = os.path.getsize(ref_file) / 1024 / 1024
            print(f"   📁 {os.path.basename(ref_file)} ({file_size:.1f}MB)")
    else:
        print("⚠️  Không tìm thấy file reference nào")
        print("📋 File reference giúp AI học patterns đặt tên")
        print("📄 Format: COLUMN_NAME | Ý nghĩa | DATATYPE (optional)")
        print("\n🚀 Tiếp tục xử lý mà không có reference...")
        existing_refs = None

    # Hiển thị cấu hình
    print(f"\n📋 CẤU HÌNH XỬ LÝ:")
    print(f"   📥 Input: {os.path.basename(input_file)}")
    print(f"   📤 Output: {os.path.basename(output_file)}")
    print(f"   📚 Reference files: {len(existing_refs) if existing_refs else 0}")
    print(f"   🔢 Max examples per file: {max_examples_per_file}")

    if start_row is not None or end_row is not None:
        range_text = f"Dòng {start_row if start_row is not None else 0} đến {end_row - 1 if end_row is not None else 'cuối file'}"
        print(f"   🎯 Row range: {range_text}")
    else:
        print(f"   📄 Xử lý: Toàn bộ file")

    print(f"   📦 Batch size: {batch_size}")
    print(f"   🧵 Max workers: {config['max_workers']} threads")
    print(f"   🔑 JSON format: Composite key (SOURCE.TABLE.COLUMN)")
    print(f"   📊 Datatype support: Enabled")
    print(f"   🤖 AI marker column: {const.AI_GENERATED_COLUMN}")
    print(f"   🛡️  Enhanced JSON cleanup: Smart quotes, malformed structure")
    print(f"   🔄 Retry logic: Max {const.MAX_RETRY_ROUND} attempts per batch")
    print(f"   💾 Save mode: Thread-safe incremental append")
    print(f"   🎯 Complete batch: Retry missing fields trong batch")
    print(f"   📝 Request/Response logging: ./req_log/ and ./res_log directory")

    # Xử lý file với config object
    process_csv_file(
        config=config,
        input_file=input_file,
        output_file=output_file,
        reference_file_list=existing_refs,
        batch_size=batch_size,
        start_row=start_row,
        end_row=end_row,
        max_examples_per_file=max_examples_per_file
    )


if __name__ == "__main__":
    main()
