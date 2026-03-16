# Global variables
API_URL = "http://10.53.114.188:8080/openai_gpt4o"

# Range xử lý dòng (0-indexed)
START_ROW = None  # Bắt đầu từ dòng n
END_ROW = None  # Kết thúc ở dòng n (exclusive)
BATCH_SIZE = 25
MAX_EXAMPLES_PER_FILE = 100
MAX_RETRIES = 10
MAX_RETRY_ROUND = 5
REQ_LOG = "./log/req/"
RES_LOG = "./log/res/"
# Cấu hình files và parameters - CHỈNH SỬA PHẦN NÀY
INPUT_FILE = "./in/ALM_DB_V2.csv"
OUTPUT_FILE = "out/ALM_DB.csv"

# Danh sách các file reference (có thể nhiều file)
REFERENCE_LIST = [
    # "./ref/ODS.xlsx",
    "./ref/ALM_PTTK.xlsx",
    "./ref/Datamart.xlsx",
    "./ref/Prestaging.xlsx",
    "./ref/SOR.xlsx"
    # "./ref/SCH_table_field_des_from_DB.xlsx"
]

AVAILABLE_SOURCE_NAME = ['SOURCE_NAME', 'source_name', 'Source_Name', 'NGUỒN', 'Nguồn', 'SCHEMA_NAME', 'DB_NAME']
AVAILABLE_TABLE_NAME = ['TABLE_NAME', 'table_name', 'Table_Name', 'TÊN BẢNG', 'Tên bảng', 'DATASET_NAME']
AVAILABLE_COLUMN_NAME = ['Column name','COLUMN_NAME', 'column_name', 'Column_Name', 'TÊN TRƯỜNG', 'Tên trường', 'DataElem', 'FIELD_NAME']
AVAILABLE_MEANING = ['Ý nghĩa', 'Y_NGHIA', 'MEANING', 'Ý Nghĩa', 'MÔ TẢ', 'Mô tả', 'DESCRIPTION', 'Description', 'ELEM_DESCRIPTION', 'Thông tin mô tả trường']

# NEW: Thêm các biến thể cho datatype column
AVAILABLE_DATATYPE = ['DATATYPE', 'DATA_TYPE', 'datatype', 'data_type', 'DataType', 'Data_Type',
                      'NATIVETYPE', 'NATIVE_TYPE', 'nativetype', 'native_type', 'NativeType', 'Native_Type',
                      'TYPE', 'type', 'Type', 'COLUMN_TYPE', 'column_type', 'Column_Type',
                      'KIỂU DỮ LIỆU', 'Kiểu dữ liệu', 'LOẠI DỮ LIỆU', 'Loại dữ liệu']

# NEW: Tên cột AI marker
AI_GENERATED_COLUMN = 'Generated_By_AI'
AI_GENERATED_VALUE = 'generated_by_AI'