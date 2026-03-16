import os
from typing import List, Dict

import preprocess


def prepare_reference_files(config: Dict, reference_file_list: List[str], max_examples_per_file: int) -> bool:
    """Chuẩn bị nhiều file reference 1 lần duy nhất"""

    if not reference_file_list:
        print("⚠️  Không có file reference")
        return False

    # Filter existing files
    existing_files = [f for f in reference_file_list if os.path.exists(f)]

    if not existing_files:
        print("❌ Không có file reference nào tồn tại")
        return False

    print(f"📎 Chuẩn bị {len(existing_files)} file reference:")
    total_size = 0

    for ref_file in existing_files:
        file_size = os.path.getsize(ref_file) / 1024 / 1024  # MB
        total_size += file_size
        print(f"   📁 {os.path.basename(ref_file)}: {file_size:.1f}MB")

    print(f"📊 Tổng kích thước: {total_size:.1f}MB")

    # Update config instead of global variables
    config['reference_files'] = existing_files

    # Load tất cả thành text (vì API không support file upload)
    config['reference_text'] = preprocess.load_multiple_references_as_text(
        reference_file_list=existing_files,
        max_examples_per_file=max_examples_per_file
    )
    config['is_fallback_mode'] = True  # Dùng text mode luôn

    if config['reference_text']:
        print("✅ Đã chuẩn bị reference examples thành công")
        print("💡 Sẽ sử dụng text examples cho tất cả batch")
        return True
    else:
        print("❌ Không load được examples từ reference files")
        return False