# 多平台关键词财经新闻爬虫 Multi-platform keyword financial news crawler

## 项目概述

本项目是一个基于Python Scrapy框架的新闻爬虫系统，能够爬取多个知名财经媒体平台的新闻内容，并将结果保存为JSON格式文件。项目支持关键词搜索、多平台爬取、以及获取文章完整内容等功能。

## 支持的新闻平台

1. Forbes（福布斯）
2. CNBC（消费者新闻与商业频道）
3. Financial Times（金融时报）
4. The Economist（经济学人）
5. Bloomberg（彭博社）

## 数据格式

```json
[
  {
    "platform": "平台名称",
    "type": "main_post",
    "title": "文章标题",
    "summary": "文章摘要",
    "content": "文章完整内容（可选）",
    "likes_count": 0,
    "comments_count": 0,
    "reposts_count": 0,
    "post_time": "发布时间",
    "url": "文章链接",
    "created_at": "数据创建时间"
  }
]
```

## 技术特性

- 使用Scrapy框架进行高效爬取
- 利用 https://archive.is 网页存档绕过付费墙获取新闻完整内容
- 自动重试机制处理网络不稳定情况
- 详细的日志记录便于调试和监控
- JSON格式输出便于后续数据处理

## 环境要求

### 必需环境

- Python 3.6或更高版本
- Chrome浏览器
- ChromeDriver（需要与Chrome浏览器版本匹配）
- 稳定的网络连接（需要梯子）

### 可选环境

- 代理服务器（推荐使用，避免IP被封禁）

## 安装指南

### 1. 克隆项目

```bash
git clone https://github.com/jytpeterjiang/Multi-Platform-Keyword-Financial-News-Crawler.git
cd news_crawler
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 安装ChromeDriver

确保系统中已安装Chrome浏览器，并下载与Chrome版本匹配的ChromeDriver。

ChromeDriver下载地址：https://chromedriver.chromium.org/

将ChromeDriver添加到系统PATH环境变量中，或放在项目目录下。

## 使用方法

### 1. 启动爬虫

在项目根目录news_crawler下运行：

```bash
python main.py
```

### 2. 操作流程

程序运行后会按照以下步骤进行操作：

1. **平台连接检测**：自动检测各新闻平台的连接性
2. **重试机制**：对于连接失败的平台，可选择重试
3. **关键词输入**：输入需要搜索的关键词（多个关键词用空格分隔）
4. **平台选择**：从可连接的平台中选择需要爬取的平台
5. **数量设置**：设置每个关键词需要爬取的新闻数量
6. **代理设置**：选择是否使用代理服务器
7. **内容提取**：选择是否获取文章的完整内容
8. **开始爬取**：程序开始爬取并保存数据

### 3. 输出文件

爬取的数据将保存在`data`目录下，按关键词分类存储：

```
data/
├── 关键词1/
│   ├── Forbes_关键词1_数量_时间.json
│   ├── CNBC_关键词1_数量_时间.json
│   └── ...
├── 关键词2/
│   ├── Forbes_关键词2_数量_时间.json
│   ├── CNBC_关键词2_数量_时间.json
│   └── ...
└── ...
```

## 配置说明

### Scrapy配置 (news_crawler/settings.py)

主要配置项包括：

- USER_AGENT：用户代理设置
- DOWNLOAD_DELAY：下载延迟
- CONCURRENT_REQUESTS：并发请求数
- AUTOTHROTTLE_ENABLED：自动限速开关
- RETRY_ENABLED：重试机制开关

### 代理配置 (news_crawler/proxy_config.py)

如需使用代理，需要在proxy_config.py中配置代理服务器信息。

## 故障排除

### 常见问题

1. **爬虫返回空结果或无平台数据**
   - 解决方案：检查关键词是否正确，平台是否可访问，archive.is是否有收录该网页(某些平台的最新新闻的完整内容可能未被收录，需要手动上传收录)
  
2. **耗时过久或没反应**
   - 解决方案：尝试减少爬取数量和爬取平台，修改scrapy的配置

3. **Selenium相关错误**
   - 解决方案：检查ChromeDriver版本是否与Chrome浏览器匹配

4. **JSON解析错误**
   - 解决方案：检查返回的数据格式是否正确

5. **平台连接失败**
   - 解决方案：使用重试机制或检查网络连接，开启或关闭代理

6. **数据未保存到data目录**
   - 解决方案：检查目录权限，确保程序有写入权限

7. **代理连接错误**
   - 解决方案：检查代理配置是否正确

### 调试技巧

1. 运行时添加`--loglevel=DEBUG`参数获取详细日志
2. 检查网络连接和防火墙设置
3. 确认ChromeDriver版本与Chrome浏览器匹配
4. 查看具体平台的测试脚本进行单独测试
5. 已编写各个平台的prompt用于辅助AI完成代码，可以参考

## 开发指南

### 项目结构

```
news_crawler/
├── Bloomberg/                             # Bloomberg平台相关文件
│   ├── article_example.html               # 文章示例HTML
│   ├── article_prompt.txt                 # 文章提取提示
│   ├── bloomberg_content_fetcher.py       # Bloomberg内容提取器
│   ├── prompt.txt                         # 提示文件
│   ├── request_headers.txt                # 请求头信息
│   ├── response_example.json              # 响应示例
│   ├── response_headers.txt               # 响应头信息
│   ├── test_bloomberg_content_only.py     # 内容提取测试脚本
│   └── test_content.bat                   # 内容测试批处理脚本
├── CNBC/                                  # CNBC平台相关文件
│   ├── article_example.html               # 文章示例HTML
│   ├── article_prompt.txt                 # 文章提取提示
│   ├── cnbc_content_fetcher.py            # CNBC内容提取器
│   ├── prompt.txt                         # 提示文件
│   ├── request_headers.txt                # 请求头信息
│   ├── response_example.json              # 响应示例
│   ├── response_headers.txt               # 响应头信息
│   ├── run_test.bat                       # 运行测试批处理脚本
│   ├── test_cnbc_content.py               # 内容提取测试脚本
│   └── test_cnbc_content.txt              # 内容提取测试结果
├── Financial_Times/                       # Financial Times平台相关文件
│   ├── article_prompt.txt                 # 文章提取提示
│   ├── ft_content_fetcher.py              # Financial Times内容提取器
│   ├── prompt.txt                         # 提示文件
│   ├── request.py                         # 请求脚本
│   ├── request_headers.txt                # 请求头信息
│   ├── response_example.html              # 响应示例
│   ├── response_headers.txt               # 响应头信息
│   ├── run_test.bat                       # 运行测试批处理脚本
│   ├── test_ft_content.py                 # 内容提取测试脚本
│   └── test_ft_content.txt                # 内容提取测试结果
├── Forbes/                                # Forbes平台相关文件
│   ├── article_prompt.txt                 # 文章提取提示
│   ├── forbes_content_fetcher.py          # Forbes内容提取器
│   ├── prompt.txt                         # 提示文件
│   ├── request_headers.txt                # 请求头信息
│   ├── response_example.json              # 响应示例
│   ├── response_headers.txt               # 响应头信息
│   ├── test_both_methods.bat              # 双方法测试批处理脚本
│   ├── test_method1.py                    # 方法1测试脚本
│   ├── test_method1_content.txt           # 方法1测试结果
│   ├── test_method2.py                    # 方法2测试脚本
│   └── test_method2_content.txt           # 方法2测试结果
├── The_Economist/                         # The Economist平台相关文件
│   ├── article_prompt.txt                 # 文章提取提示
│   ├── economist_content_fetcher.py       # The Economist内容提取器
│   ├── prompt.txt                         # 提示文件
│   ├── request_headers.txt                # 请求头信息
│   ├── response_example.html              # 响应示例
│   ├── response_headers.txt               # 响应头信息
│   ├── run_test.bat                       # 运行测试批处理脚本
│   ├── test_economist_content.py          # 内容提取测试脚本
│   └── test_economist_content.txt         # 内容提取测试结果
├── news_crawler/                          # Scrapy项目主目录
│   ├── __init__.py                        # Python包初始化文件
│   ├── items.py                           # 数据模型定义
│   ├── middlewares.py                     # 中间件定义
│   ├── pipelines.py                       # 数据处理管道
│   ├── proxy_config.py                    # 代理配置
│   ├── settings.py                        # Scrapy配置
│   └── spiders/                           # 爬虫模块
│       ├── __init__.py                    # Python包初始化文件
│       ├── bloomberg_spider.py            # Bloomberg爬虫
│       ├── cnbc_spider.py                 # CNBC爬虫
│       ├── financial_times_spider.py      # Financial Times爬虫
│       ├── forbes_spider.py               # Forbes爬虫
│       └── the_economist_spider.py        # The Economist爬虫
├── main.py                                # 主程序入口
├── scrapy.cfg                             # Scrapy配置文件
├── requirements.txt                       # 项目依赖
├── test_all_spiders.bat                   # 测试所有爬虫批处理脚本
├── test_bloomberg.bat                     # 测试Bloomberg爬虫批处理脚本
├── test_cnbc.bat                          # 测试CNBC爬虫批处理脚本
├── test_economist.bat                     # 测试The Economist爬虫批处理脚本
├── test_forbes.bat                        # 测试Forbes爬虫批处理脚本
├── test_ft.bat                            # 测试Financial Times爬虫批处理脚本
└── test_spider.py                         # 爬虫测试脚本
```

### 添加新平台

1. 在news_crawler/spiders/目录下创建新的爬虫文件
2. 继承scrapy.Spider类并实现相应方法
3. 在main.py中导入并注册新的爬虫
4. 如需要内容提取功能，创建对应的content_fetcher.py文件

### 扩展功能

1. **增加新的数据字段**：修改items.py和对应的爬虫文件
2. **支持新的输出格式**：修改pipelines.py添加新的输出格式
3. **增强代理功能**：修改proxy_config.py和相关中间件

## 性能优化建议

1. 合理设置DOWNLOAD_DELAY，避免对目标网站造成过大压力
2. 根据网络情况调整CONCURRENT_REQUESTS参数
3. 使用代理服务器分散请求，降低单个IP被封风险
4. 定期更新ChromeDriver以确保兼容性
5. 对于大量数据爬取，考虑分批进行

## 注意事项

1. 请遵守各网站的robots.txt协议和使用条款
2. 合理控制爬取频率，避免对目标网站造成过大压力
3. 建议使用代理服务器进行爬取，以避免IP被封禁
4. 爬取的数据仅用于学习和研究目的，请遵守相关法律法规
5. 定期检查和更新ChromeDriver版本，确保与Chrome浏览器兼容

## 许可证

本项目仅供学习和研究使用，请在遵守相关法律法规的前提下使用。

## 贡献

欢迎提交Issue和Pull Request来改进本项目。

## 联系方式

如有问题，请提交Issue或通过邮件联系项目维护者。
