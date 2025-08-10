# 代理隧道配置

# 隧道域名:端口号
tunnel = ""

# 用户名密码方式
username = ""
password = ""

# 获取代理配置
def get_proxy_dict():
    """返回代理配置字典"""
    return {
        "http": "http://%(user)s:%(pwd)s@%(proxy)s/" % {"user": username, "pwd": password, "proxy": tunnel},
        "https": "http://%(user)s:%(pwd)s@%(proxy)s/" % {"user": username, "pwd": password, "proxy": tunnel}
    }

# 获取Scrapy代理中间件配置
def get_proxy_meta():
    """返回Scrapy请求的meta代理配置"""
    proxy = f"http://{username}:{password}@{tunnel}"
    return {"proxy": proxy}

# 获取Selenium代理配置
def get_selenium_proxy():
    """返回Selenium代理配置字符串"""
    return f"{username}:{password}@{tunnel}" 