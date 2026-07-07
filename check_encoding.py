
import requests
resp = requests.get("http://qt.gtimg.cn/q=sh600519")
resp.encoding = "gbk"
parts = resp.text.split("~")
print("名称:", parts[1])
print("代码:", parts[2])
print("现价:", parts[3])
