import pandas as pd
import os
from typing import List

import const


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Xử lý dữ liệu: bỏ các cột null, dòng null"""
    print("🧹 Đang làm sạch dữ liệu...")

    # Bỏ các cột hoàn toàn null
    df = df.dropna(axis=1, how='all')

    # Bỏ các dòng có tất cả giá trị quan trọng là null
    df = df.dropna(how='all')

    # Tìm cột chứa column name
    column_name_col = None
    for col in const.AVAILABLE_COLUMN_NAME:
        if col in df.columns:
            column_name_col = col
            break

    # Bỏ các dòng có column_name null (vì đây là trường bắt buộc)
    if column_name_col:
        df = df.dropna(subset=[column_name_col])

    # Loại bỏ các dòng trùng lặp
    df = df.drop_duplicates()

    print(f"✅ Sau khi làm sạch: {len(df)} dòng")
    return df


def load_multiple_references_as_text(reference_file_list: List[str], max_examples_per_file: int = 30) -> str:
    """Load nhiều file reference và merge thành text examples"""
    if not reference_file_list:
        return ""

    all_examples = []

    for ref_file in reference_file_list:
        if not os.path.exists(ref_file):
            print(f"⚠️  File không tồn tại: {ref_file}")
            continue

        print(f"📖 Đang đọc file reference: {ref_file}")

        try:
            # Đọc file reference
            file_ext = os.path.splitext(ref_file.lower())[1]
            if file_ext in ['.xlsx', '.xls']:
                df_ref = pd.read_excel(ref_file)
            elif file_ext == '.csv':
                try:
                    df_ref = pd.read_csv(ref_file, encoding='utf-8')
                except:
                    df_ref = pd.read_csv(ref_file, encoding='utf-8-sig')
            else:
                print(f"⚠️  Định dạng file không hỗ trợ: {ref_file}")
                continue

            print(f"   📊 File có {len(df_ref)} dòng")

            # Tìm các cột cần thiết
            column_name_col = None
            for col in const.AVAILABLE_COLUMN_NAME:
                if col in df_ref.columns:
                    column_name_col = col
                    break

            meaning_col = None
            for col in const.AVAILABLE_MEANING:
                if col in df_ref.columns:
                    meaning_col = col
                    break

            # NEW: Tìm cột datatype (optional)
            datatype_col = None
            for col in const.AVAILABLE_DATATYPE:
                if col in df_ref.columns:
                    datatype_col = col
                    break

            if not column_name_col or not meaning_col:
                print(f"   ⚠️  Không tìm thấy cột cần thiết: {list(df_ref.columns)}")
                continue

            # Tạo examples từ file này với thông tin datatype nếu có
            file_examples = []
            count = 0
            for _, row in df_ref.iterrows():
                if count >= max_examples_per_file:
                    break

                if pd.notna(row.get(column_name_col)) and pd.notna(row.get(meaning_col)):
                    column_name = str(row[column_name_col]).strip()
                    meaning = str(row[meaning_col]).strip()

                    # NEW: Thêm thông tin datatype nếu có
                    datatype_info = ""
                    if datatype_col and pd.notna(row.get(datatype_col)):
                        datatype = str(row[datatype_col]).strip()
                        if datatype and datatype.lower() not in ['nan', 'null', '']:
                            datatype_info = f" ({datatype})"

                    if column_name and meaning and meaning.lower() not in ['nan', 'null', '']:
                        example = f"- {column_name}{datatype_info}: {meaning}"
                        file_examples.append(example)
                        count += 1

            all_examples.extend(file_examples)
            print(f"   ✅ Đã load {len(file_examples)} examples từ {os.path.basename(ref_file)}")
            if datatype_col:
                print(f"   📊 Có thông tin datatype từ cột: {datatype_col}")

        except Exception as e:
            print(f"   ❌ Lỗi đọc file {ref_file}: {e}")
            continue

    result = "\n".join(all_examples)
    print(f"📝 Tổng cộng {len(all_examples)} examples từ {len(reference_file_list)} file(s)")
    return result