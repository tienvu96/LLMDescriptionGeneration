from typing import List, Dict


def get_payload(prompt: str):
    return {
        "max_tokens": 4096,
        "messages": [
            {
                "role": "system",
                "content": "Bạn là một chuyên gia cơ sở dữ liệu. Hãy trả lời chính xác theo định dạng JSON được yêu cầu. Sử dụng straight quotes, không có smart quotes."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0,
        "modelId": "gpt-4o-mini",
        "stream": False
    }


def create_context_prompt(batch_data: List[Dict], reference_text: str, reference_files: List) -> str:
    """Tạo prompt với context đầy đủ cho batch, bao gồm thông tin datatype"""

    base_prompt = """Bạn là một chuyên gia về cơ sở dữ liệu và hệ thống thông tin.
Nhiệm vụ của bạn là giải thích ý nghĩa của các tên trường (column name) trong cơ sở dữ liệu bằng tiếng Việt một cách ngắn gọn và chính xác.

Quy tắc:
1. Giải thích bằng tiếng Việt dễ hiểu
2. Ngắn gọn, súc tích (tối đa 10-15 từ)
3. Tập trung vào mục đích/chức năng của trường dữ liệu
4. Sử dụng thuật ngữ chuyên ngành khi phù hợp
5. Học từ các patterns và quy tắc để hiểu cách đặt tên
6. Chú ý đến kiểu dữ liệu (datatype) để hiểu rõ hơn về mục đích của trường
7. Sau đây 1 số ví dụ về danh mục các từ viết tắt mà bạn thường thấy trong file reference:
    AC	    Account
    ACCRD	Accrued
    ACNT	Account
    ACR	    Accrued
    ACTUL	Actual
    ADDR	Address
    ADJ	    Adjustment
    ADJMT	Adjustment
    ADVNC	Advance
    AGE	    Age
    AGRMT	Agreement
    AGRT	Agreement
    ALCD	Allocated
    AMT	    Amount
    APPN	Application
    APPR	Approval
    APPRVD	Approved
    AR	    Arrangement
    AST	    Asset
    AUTH	Authorization
    AUTO	Automatic
    AV	    Average
    AVL	    Available
    BAL	    Balance
    BKDWN	Breakdown
    BLKD	Blocked
    BNFC	Beneficiary
    BNFCR	Beneficiary
    BNK	    Bank
    BNKNG	Banking
    BR	    Branch
    BRTH	Birth
    BSC	    Basic
    BTCH	Batch
    BUZ	    Business
    CAL	    Calculate
    CATG	Category
    CATGRY	Category
    CHCK	Check
    CHCKNG	Checking
    CHG	    Charge
    CHNG	Change
    CHNL	Channel
    CHQ	    Cheque
    CHRG	Charge
    CIF	    Customer Information File
    CL	    Class
    CLR	    Clear
    CLRD	Cleared
    CLS	    Classification
    CLSNG	Closing
    CMPLTD	Completed
    CMPNT	Component
    CNL	    Channel
    CODE	Code
    COLL	Collection
    COMM	Commission
    CORR	Correspondent
    CR	    Credit
    CRT	    Create
    CST	    Cost
    CSTMR	Customer
    CTY	    Country
    CUR	    Currency
    CURR	Current
    CUST	Customer
    DB	    Database
    DFRD	Deferred
    DPST	Deposit
    DR	    Debit
    DSCRPTN	Description
    DT	    Date
    DTLS	Details
    EFF	    Effective
    EQVLNT	Equivalent
    ESTMTD	Estimated
    EXP	    Expiry
    FCY	    Foreign Currency
    FEE	    Fee
    FLG	    Flag
    FND	    Fund
    FREQ	Frequency
    FTP	    Funds Transfer Pricing
    FX	    Foreign Exchange
    GL	    General Ledger
    GRP	    Group
    HLD	    Hold
    ID	    Identifier
    IMPRD	Impaired
    INCM	Income
    INDV	Individual
    INFO	Information
    INST	Instruction
    INT	    Interest
    INTL	International
    INTRST	Interest
    IP	    Internet Protocol
    ITM	    Item
    LBY	    Liability
    LCL	    Local
    LCY	    Local Currency
    LMT	    Limit
    LOC	    Location
    LOGIN	Login
    LST	    Last
    MAINT	Maintenance
    MAX	    Maximum
    MIN	    Minimum
    MRGNL	Marginal
    MTD	    Month To Date
    NBR	    Number
    NM	    Name
    NO	    Number
    NOTFCTN	Notification
    NPRFRMNG	Non-Performing
    NUM	    Number
    OF	    Of
    OFCR	Officer
    OPNG	Opening
    ORG	    Organization
    OVDFT	Overdraft
    OVRD	Override
    PARM	Parameter
    PH	    Phone
    PLCY	Policy
    PLGD	Pledged
    PNDNG	Pending
    PNLTY	Penalty
    PRDCT	Product
    PRFL	Profile
    PRFRMNG	Performing
    PRJCTD	Projected
    PRMRY	Primary
    PRNCPL	Principal
    PRTY	Priority
    PRVSN	Provision
    PYMNT	Payment
    PYMT	Payment
    QTD	    Quarter To Date
    RATE	Rate
    RCRD	Record
    RCVD	Received
    REF	    Reference
    RELN	Relation
    RLTNP	Relationship
    ROLLING	Rolling
    RQST	Request
    RSTRCTN	Restriction
    RSTRTD	Restricted
    RVSD	Revised
    SCHDL	Schedule
    SETL	Settlement
    SRC	    Source
    STAT	Status
    STATION	Station
    STM	    System
    SVC	    Service
    SVNG	Saving
    SYS	    System
    TAX	    Tax
    TDY	    Today
    TFR	    Transfer
    TM	    Time
    TMP	    Template
    TOT	    Total
    TP	    Type
    TRNSCTN	Transaction
    TXN	    Transaction
    UNALCD	Unallocated
    UNCLRD	Uncleared
    UNIMPRD	Unimpaired
    UNPLGD	Unpledged
    UNQ	    Unique
    UNRSTRTD	Unrestricted
    UPD	    Update
    USR	    User
    VAL	    Value
    VER	    Version
    WRK	    Work
    WTHDRWL	Withdrawal
    XCHNG	Exchange
    XFER	Transfer
    YTD	    Year To Date
    ....

Mẹo về datatype:
- VARCHAR/NVARCHAR: thường là text, tên, mô tả, mã code
- NUMERIC/DECIMAL: số tiền, tỷ lệ, tỷ số, giá trị tính toán
- DATE: ngày tháng, thời gian
- NUMBER(1): thường là flag (0/1), status
- CHAR(n) với n nhỏ: mã code ngắn, flag
"""

    # Thêm reference examples từ nhiều file
    if reference_text:
        base_prompt += f"""
Tham khảo các ví dụ sau từ {len(reference_files)} file reference để hiểu quy tắc đặt tên:
{reference_text}

Áp dụng patterns từ các ví dụ trên để giải thích các trường mới dưới đây.

"""

    # NEW: Tạo context cho từng trường với SOURCE_NAME, TABLE_NAME, COLUMN_NAME và DATATYPE
    context_lines = []
    for item in batch_data:
        source = item.get('source_name', 'N/A')
        table = item.get('table_name', 'N/A')
        column = item.get('column_name', 'N/A')
        datatype = item.get('datatype', '')

        if datatype:
            context_lines.append(f"- {column} (từ {source}.{table}, kiểu: {datatype})")
        else:
            context_lines.append(f"- {column} (từ {source}.{table})")

    context_text = "\n".join(context_lines)

    prompt = base_prompt + f"""
Hãy giải thích ý nghĩa của các trường sau, chú ý context SOURCE_NAME.TABLE_NAME và kiểu dữ liệu để hiểu rõ hơn:
{context_text}

Trả về kết quả theo định dạng JSON CHUẨN với composite key:
{{"SOURCE1.TABLE1.COLUMN1":"Ý nghĩa tiếng Việt","SOURCE2.TABLE2.COLUMN2":"Ý nghĩa tiếng Việt"}}

QUAN TRỌNG - JSON PHẢI TUÂN THỦ:
1. Sử dụng dấu nháy thẳng " (straight quotes) KHÔNG ĐƯỢC dùng " " (smart quotes)
2. Không có spaces sau dấu : và ,
3. Kết thúc bằng }} ngay lập tức, không có spaces/tabs thừa
4. Một dòng duy nhất, compact format
5. Không sử dụng markdown code blocks
6. GIỮ NGUYÊN tên SOURCE_NAME.TABLE_NAME.COLUMN_NAME - KHÔNG được thay đổi hoặc viết tắt
7. Đặc biệt: Giữ nguyên dấu gạch dưới _ trong tên, KHÔNG thay thành dấu chấm

Ví dụ ĐÚNG: {{"ADMIN.AC_FND_TFR_AR.COLUMN1":"Mô tả ngắn gọn","ADMIN.AC_FND_TFR_AR.COLUMN2":"Mô tả khác"}}
Ví dụ SAI: {{"ADMIN.AC.FUND.TRF.AR.COLUMN1":"..."}}

Chỉ trả về JSON thuần túy."""

    return prompt