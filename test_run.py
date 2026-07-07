import csv
import requests
import configparser
from datetime import datetime
import os

def load_config(config_file='config.ini'):
    config = configparser.ConfigParser()
    config.read(config_file, encoding='utf-8')
    stocks = {}
    start_hour = 0
    end_hour = 24
    if config.has_section('stocks'):
        for key, value in config.items('stocks'):
            stocks[key.strip()] = value.strip()
    if config.has_section('schedule'):
        if config.has_option('schedule', 'start_hour'):
            start_hour = int(config.get('schedule', 'start_hour'))
        if config.has_option('schedule', 'end_hour'):
            end_hour = int(config.get('schedule', 'end_hour'))
    return stocks, start_hour, end_hour

def query_stock(code):
    url = f"http://qt.gtimg.cn/q={code}"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = "gbk"
        raw = resp.text.strip()
        if '"' not in raw:
            return None
        data_str = raw.split('"')[1]
        parts = data_str.split("~")
        if len(parts) < 40:
            return None
        return parts
    except Exception as e:
        print(f"查询 {code} 失败: {e}")
        return None

def parse_stock_data(parts):
    return {
        "类型": parts[0].strip() if len(parts) > 0 else "",
        "名称": parts[1].strip() if len(parts) > 1 else "",
        "代码": parts[2].strip() if len(parts) > 2 else "",
        "现价": parts[3].strip() if len(parts) > 3 else "",
        "昨收": parts[4].strip() if len(parts) > 4 else "",
        "今开": parts[5].strip() if len(parts) > 5 else "",
        "成交量(手)": parts[6].strip() if len(parts) > 6 else "",
        "内盘": parts[7].strip() if len(parts) > 7 else "",
        "外盘": parts[8].strip() if len(parts) > 8 else "",
        "买一报价": parts[9].strip() if len(parts) > 9 else "",
        "买一量": parts[10].strip() if len(parts) > 10 else "",
        "买二报价": parts[11].strip() if len(parts) > 11 else "",
        "买二量": parts[12].strip() if len(parts) > 12 else "",
        "买三报价": parts[13].strip() if len(parts) > 13 else "",
        "买三量": parts[14].strip() if len(parts) > 14 else "",
        "买四报价": parts[15].strip() if len(parts) > 15 else "",
        "买四量": parts[16].strip() if len(parts) > 16 else "",
        "买五报价": parts[17].strip() if len(parts) > 17 else "",
        "买五量": parts[18].strip() if len(parts) > 18 else "",
        "卖一报价": parts[19].strip() if len(parts) > 19 else "",
        "卖一量": parts[20].strip() if len(parts) > 20 else "",
        "卖二报价": parts[21].strip() if len(parts) > 21 else "",
        "卖二量": parts[22].strip() if len(parts) > 22 else "",
        "卖三报价": parts[23].strip() if len(parts) > 23 else "",
        "卖三量": parts[24].strip() if len(parts) > 24 else "",
        "卖四报价": parts[25].strip() if len(parts) > 25 else "",
        "卖四量": parts[26].strip() if len(parts) > 26 else "",
        "卖五报价": parts[27].strip() if len(parts) > 27 else "",
        "卖五量": parts[28].strip() if len(parts) > 28 else "",
        "最近逐笔成交": parts[29].strip() if len(parts) > 29 else "",
        "时间": parts[30].strip() if len(parts) > 30 else "",
        "涨跌": parts[31].strip() if len(parts) > 31 else "",
        "涨跌幅": parts[32].strip() if len(parts) > 32 else "",
        "最高": parts[33].strip() if len(parts) > 33 else "",
        "最低": parts[34].strip() if len(parts) > 34 else "",
        "均价/成交量/成交额": parts[35].strip() if len(parts) > 35 else "",
        "成交量(手)_2": parts[36].strip() if len(parts) > 36 else "",
        "成交额(元)": parts[37].strip() if len(parts) > 37 else "",
        "换手率%": parts[38].strip() if len(parts) > 38 else "",
        "市盈率": parts[39].strip() if len(parts) > 39 else "",
        "流通市值": parts[40].strip() if len(parts) > 40 else "",
        "总市值": parts[41].strip() if len(parts) > 41 else "",
        "市净率": parts[42].strip() if len(parts) > 42 else "",
        "振幅%": parts[43].strip() if len(parts) > 43 else "",
        "流通市值_2": parts[44].strip() if len(parts) > 44 else "",
        "总市值_2": parts[45].strip() if len(parts) > 45 else "",
        "市净率_2": parts[46].strip() if len(parts) > 46 else "",
        "涨停价": parts[47].strip() if len(parts) > 47 else "",
        "跌停价": parts[48].strip() if len(parts) > 48 else "",
        "涨停限制%": parts[49].strip() if len(parts) > 49 else "",
    }

stocks, start_hour, end_hour = load_config()
print(f"配置股票: {len(stocks)} 只")
print(f"采集模式: {start_hour:02d}:00 ~ {end_hour:02d}:00")
print(f"24小时模式: {end_hour >= 24}")

data_dir = "E:/AI/stock/data"
os.makedirs(data_dir, exist_ok=True)

fieldnames = [
    "采集时间", "类型", "名称", "代码", "现价", "昨收", "今开",
    "成交量(手)", "内盘", "外盘",
    "买一报价", "买一量", "买二报价", "买二量", "买三报价", "买三量",
    "买四报价", "买四量", "买五报价", "买五量",
    "卖一报价", "卖一量", "卖二报价", "卖二量", "卖三报价", "卖三量",
    "卖四报价", "卖四量", "卖五报价", "卖五量",
    "最近逐笔成交", "时间", "涨跌", "涨跌幅",
    "最高", "最低", "均价/成交量/成交额", "成交量(手)_2", "成交额(元)",
    "换手率%", "市盈率", "流通市值", "总市值",
    "市净率", "振幅%", "流通市值_2", "总市值_2",
    "市净率_2", "涨停价", "跌停价", "涨停限制%"
]

now = datetime.now()
test_time = now.strftime("%Y-%m-%d %H:%M:%S")
print(f"\n测试采集时间: {test_time}")
print(f"是否在采集范围内: {True if end_hour >= 24 or (now.hour >= start_hour and now.hour < end_hour) else False}")

success = 0
fail = 0
for code, name in stocks.items():
    parts = query_stock(code)
    if parts:
        parsed = parse_stock_data(parts)
        full_name = parsed.get("名称", name)
        csv_filename = f"{code}_{full_name}.csv"
        filepath = os.path.join(data_dir, csv_filename)
        file_exists = os.path.exists(filepath)
        row = {"采集时间": test_time, **parsed}
        with open(filepath, 'a', newline='', encoding='utf-8-sig') as csvf:
            writer = csv.DictWriter(csvf, fieldnames=fieldnames, extrasaction='ignore')
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
        print(f"  [OK] {code} {full_name} -> {csv_filename}")
        success += 1
    else:
        print(f"  [FAIL] {code} {name}")
        fail += 1

print(f"\n结果: {success} 成功, {fail} 失败")
print(f"CSV文件目录: {data_dir}")
