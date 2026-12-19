from mystock.config import load_stock_pool

def test_load_stock_pool_and_duplicate_options(tmp_path):
    path = tmp_path / "config.ini"
    path.write_text("[stocks]\nsh600519=贵州茅台\nsz000001=平安银行\n"
                    "[schedule]\ncron_expression = 0 9 * * *\ncron_expression = 5 9 * * *\n",
                    encoding="utf-8")
    assert load_stock_pool(path) == {"sh600519": "贵州茅台", "sz000001": "平安银行"}
