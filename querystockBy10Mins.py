import csv
import requests
import re
from datetime import datetime
import time
import os


def load_config(config_file='config.ini'):
    """从配置文件加载股票列表和时间范围（支持多行 cron 表达式）"""
    stocks = {}
    cron_lines = []

    # 用正则从原始文件内容中解析
    current_section = None
    with open(config_file, 'r', encoding='utf-8') as f:
        for line in f:
            line_stripped = line.strip()

            # 检测节头
            sec_match = re.match(r'^\[(.+)\]$', line_stripped)
            if sec_match:
                current_section = sec_match.group(1).strip()
                continue

            # 跳过注释和空行
            if not line_stripped or line_stripped.startswith('#'):
                continue

            # 解析键值对
            kv_match = re.match(r'^(\S+)\s*=\s*(.*)$', line_stripped)
            if kv_match:
                key = kv_match.group(1).strip()
                value = kv_match.group(2).strip()

                if current_section == 'stocks' and key != 'cron_expression':
                    stocks[key] = value
                elif key == 'cron_expression':
                    cron_lines.append(value)

    if not cron_lines:
        cron_lines = ["*/10 * * * *"]
    return stocks, cron_lines


def parse_cron_field(field, max_val):
    """解析 cron 单个字段（支持 *, 具体值, 范围, 步长, 逗号分隔）"""
    result = set()
    for part in field.split(','):
        part = part.strip()
        if '/' in part:
            base, step = part.split('/', 1)
            step = int(step)
            if base == '*':
                start, stop = 0, max_val + 1
            elif '-' in base:
                a, b = base.split('-', 1)
                start, stop = max(0, int(a)), min(max_val + 1, int(b) + 1)
            else:
                start, stop = int(base), max_val + 1
            for v in range(start, stop, step):
                result.add(v)
        elif '-' in part:
            a, b = part.split('-', 1)
            a, b = max(0, int(a)), min(max_val, int(b))
            for v in range(a, b + 1):
                result.add(v)
        elif part == '*':
            for v in range(max_val + 1):
                result.add(v)
        else:
            v = int(part)
            if 0 <= v <= max_val:
                result.add(v)
    return result


def expand_cron(cron_expr):
    """
    展开单个 cron 表达式，返回所有 (minute, hour) 时间点对
    """
    parts = cron_expr.strip().split()
    if len(parts) < 5:
        raise ValueError(f"无效的 cron 表达式: {cron_expr}")

    minutes = parse_cron_field(parts[0], 59)
    hours = parse_cron_field(parts[1], 23)

    pairs = set()
    for m in minutes:
        for h in hours:
            pairs.add((h, m))
    return pairs


def merge_cron_expressions(cron_lines):
    """合并多个 cron 表达式，返回所有精确的 (hour, minute) 时间点对"""
    all_pairs = set()
    for line in cron_lines:
        pairs = expand_cron(line)
        all_pairs.update(pairs)
    return all_pairs


def should_run(now, trigger_pairs):
    """判断当前时间是否在精确触发点对中"""
    return (now.hour, now.minute) in trigger_pairs


def query_stock(code):
    """查询单只股票的实时行情"""
    url = f"http://qt.gtimg.cn/q={code}"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        raw_bytes = resp.content
        raw = raw_bytes.decode("gbk").strip()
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
    """解析接口返回的数据，返回字典 - 包含48个字段"""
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
        "逐笔成交片段": parts[29].strip() if len(parts) > 29 else "",
        "行情更新时间": parts[30].strip() if len(parts) > 30 else "",
        "涨跌额": parts[31].strip() if len(parts) > 31 else "",
        "涨跌幅": parts[32].strip() if len(parts) > 32 else "",
        "今日最高价": parts[33].strip() if len(parts) > 33 else "",
        "今日最低价": parts[34].strip() if len(parts) > 34 else "",
        "分时汇总串": parts[35].strip() if len(parts) > 35 else "",
        "成交量": parts[36].strip() if len(parts) > 36 else "",
        "成交总金额": parts[37].strip() if len(parts) > 37 else "",
        "换手率": parts[38].strip() if len(parts) > 38 else "",
        "静态市盈率": parts[39].strip() if len(parts) > 39 else "",
        "备用空字段": parts[40].strip() if len(parts) > 40 else "",
        "日内最高2": parts[41].strip() if len(parts) > 41 else "",
        "日内最低2": parts[42].strip() if len(parts) > 42 else "",
        "振幅": parts[43].strip() if len(parts) > 43 else "",
        "流通市值": parts[44].strip() if len(parts) > 44 else "",
        "总市值": parts[45].strip() if len(parts) > 45 else "",
        "市净率": parts[46].strip() if len(parts) > 46 else "",
        "涨停价": parts[47].strip() if len(parts) > 47 else "",
        "跌停价": parts[48].strip() if len(parts) > 48 else "",
    }


def append_to_csv(row, data_dir, filename):
    """追加数据到 CSV，自动创建表头"""
    filepath = os.path.join(data_dir, filename)
    file_exists = os.path.isfile(filepath)

    if not file_exists:
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=row.keys())
            writer.writeheader()
            writer.writerow(row)
    else:
        with open(filepath, 'a', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=row.keys())
            writer.writerow(row)


def write_log(message):
    """写入采集日志"""
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "collect.log")
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {message}\n")


def main():
    print("=" * 50)
    print("股票数据采集程序（每10分钟）")
    print("=" * 50)

    stocks, cron_lines = load_config()
    if not stocks:
        print("错误：未找到股票配置或配置为空")
        return

    try:
        trigger_pairs = merge_cron_expressions(cron_lines)
    except ValueError as e:
        print(f"错误：{e}")
        return

    sorted_points = sorted(trigger_pairs)

    print(f"配置股票: {len(stocks)} 只")
    for stk_code, stk_name in stocks.items():
        print(f"  {stk_code} - {stk_name}")

    print(f"\nCron 配置行数: {len(cron_lines)}")
    for i, line in enumerate(cron_lines, 1):
        print(f"  第{i}行: {line}")
    print(f"\n触发时间点（共 {len(sorted_points)} 次）:")
    for h, m in sorted_points:
        print(f"  {h:02d}:{m:02d}")

    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    print(f"\n数据输出目录: {data_dir}")
    print(f"按 Ctrl+C 停止采集\n")

    write_log("程序启动 - 采集运行中")
    print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} [LOG] 程序已启动，正在采集...")

    last_minute_key = None

    try:
        while True:
            now = datetime.now()
            in_schedule = should_run(now, trigger_pairs)

            if in_schedule:
                current_minute_key = now.strftime("%Y-%m-%d %H:%M")
                if current_minute_key != last_minute_key:
                    last_minute_key = current_minute_key
                    print(f"\n[{now.strftime('%Y-%m-%d %H:%M:%S')}] 开始采集...")

                    for stk_code, stk_name in stocks.items():
                        full_name = stk_name
                        parts = query_stock(stk_code)
                        if parts:
                            parsed = parse_stock_data(parts)
                            if parsed.get("名称"):
                                full_name = parsed["名称"]

                            csv_filename = f"{stk_code}_{full_name}.csv"
                            row = {
                                "采集时间": now.strftime("%Y-%m-%d %H:%M:%S"),
                                **parsed
                            }
                            append_to_csv(row, data_dir, csv_filename)
                            print(f"  [{stk_code}] {full_name} -> {csv_filename}")
                        else:
                            csv_filename = f"{stk_code}_{full_name}.csv"
                            row = {
                                "采集时间": now.strftime("%Y-%m-%d %H:%M:%S"),
                                "名称": full_name,
                                "代码": stk_code,
                            }
                            append_to_csv(row, data_dir, csv_filename)
                            print(f"  [{stk_code}] {full_name} -> {csv_filename} (查询失败)")

                    print(f"[{now.strftime('%H:%M:%S')}] 采集完成")
                    write_log(f"采集完成 - {len(stocks)} 只")
                    time.sleep(60)
                    continue
                else:
                    time.sleep(60)
                    continue
            else:
                wait_seconds = 999999
                found_today = False

                # 计算下一个触发点
                for h, m in sorted_points:
                    if h > now.hour:
                        secs = (h - now.hour) * 3600 + (m - now.minute) * 60 - now.second
                        if secs > 0 and secs < wait_seconds:
                            wait_seconds = secs
                            found_today = True
                        break
                    elif h == now.hour:
                        if m > now.minute:
                            secs = (m - now.minute) * 60 - now.second
                            if secs > 0 and secs < wait_seconds:
                                wait_seconds = secs
                                found_today = True
                            break

                if not found_today:
                    # 跳到明天第一个触发点
                    if sorted_points:
                        first_h, first_m = sorted_points[0]
                        secs = (24 - now.hour + first_h) * 3600 + (first_m - now.minute) * 60 - now.second
                        if secs > 0 and secs < wait_seconds:
                            wait_seconds = secs

                if wait_seconds < 1:
                    wait_seconds = 1

                print(f"等待中.. 距离下次采集还有 {wait_seconds} 秒", end='\r')
                time.sleep(min(wait_seconds, 50))

    except KeyboardInterrupt:
        write_log("程序已停止")
        print("\n\n程序已停止")


if __name__ == "__main__":
    main()