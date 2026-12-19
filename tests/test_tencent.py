from mystock.market.tencent import TencentQuoteClient

def sample_line(code="sh600519"):
    fields = [f"f{i}" for i in range(50)]
    fields[1], fields[2], fields[3] = "贵州茅台", "600519", "1500.00"
    fields[4], fields[5], fields[6] = "1490.00", "1495.00", "12345"
    fields[9], fields[10], fields[19], fields[20] = "1499.00", "100", "1501.00", "200"
    fields[30], fields[31], fields[32] = "2026-12-19 10:00:00", "10.00", "0.67"
    fields[33], fields[34], fields[37] = "1510.00", "1480.00", "98765"
    return f'v_{code}="' + "~".join(fields) + '";'

def test_parse_tencent_quote():
    quote = TencentQuoteClient.parse_line(sample_line(), "2026-12-19T10:00:01+08:00")
    assert quote.code == "600519"
    assert quote.name == "贵州茅台"
    assert quote.latest_price == "1500.00"
    assert quote.change_percent == "0.67"
    assert quote.collected_at == "2026-12-19T10:00:01+08:00"

def test_reject_short_payload():
    try:
        TencentQuoteClient.parse_line('v_sh600519="a~b~c";')
    except ValueError as exc:
        assert "字段不足" in str(exc)
    else:
        raise AssertionError("short payload should be rejected")
