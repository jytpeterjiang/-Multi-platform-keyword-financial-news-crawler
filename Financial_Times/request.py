import requests

url = "https://www.ft.com/search?q=apple&page=1&sort=relevance"

response = requests.get(url)
print(response.status_code)
filename = "ft.html"
with open(filename, "w", encoding="utf-8") as f:
    f.write(response.text)
    print(f"✅ {filename} 保存成功")
    