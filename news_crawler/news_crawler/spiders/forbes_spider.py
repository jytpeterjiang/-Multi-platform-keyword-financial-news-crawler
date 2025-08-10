import json
import scrapy
import datetime
import logging
import sys
import os
from news_crawler.items import NewsItem
from news_crawler.proxy_config import get_proxy_meta

# 添加项目根目录到系统路径，以便导入Forbes目录下的模块
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from Forbes.forbes_content_fetcher import ForbesContentFetcher


class ForbesSpider(scrapy.Spider):
    name = "forbes_spider"
    allowed_domains = ["forbes.com"]
    
    def __init__(self, keyword=None, count=10, use_proxy=True, fetch_full_content=False, *args, **kwargs):
        super(ForbesSpider, self).__init__(*args, **kwargs)
        self.keyword = keyword
        self.count = int(count)
        self.api_url = f"https://www.forbes.com/search/api-genai/genai-search/v2?question={keyword}"
        self.use_proxy = use_proxy
        self.fetch_full_content = str(fetch_full_content).lower() == "true"  # 转换为布尔值
        self.logger.setLevel(logging.INFO)
        self.logger.info(f"初始化Forbes爬虫，关键词: {keyword}, 数量: {count}, 使用代理: {use_proxy}, 获取完整内容: {self.fetch_full_content}")
        
        # 如果需要获取完整内容，初始化内容获取器
        if self.fetch_full_content:
            self.content_fetcher = ForbesContentFetcher(logger=self.logger)
            self.logger.info("初始化内容获取器")
    
    def start_requests(self):
        self.logger.info(f"开始请求: {self.api_url}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': 'https://www.forbes.com/search/',
            'Origin': 'https://www.forbes.com'
        }
        
        # 准备请求元数据
        meta = {
            'dont_redirect': True, 
            'handle_httpstatus_list': [302, 403, 404, 500]
        }
        
        # 如果启用代理，添加代理配置
        if self.use_proxy:
            proxy_meta = get_proxy_meta()
            self.logger.info(f"使用代理: {proxy_meta['proxy']}")
            meta.update(proxy_meta)
        
        yield scrapy.Request(
            url=self.api_url, 
            callback=self.parse,
            headers=headers,
            meta=meta,
            errback=self.errback_httpbin
        )
    
    def errback_httpbin(self, failure):
        self.logger.error(f"请求失败: {failure}")
    
    def parse(self, response):
        self.logger.info(f"收到响应: {response.status}")
        
        if response.status != 200:
            self.logger.error(f"响应状态码异常: {response.status}")
            self.logger.error(f"响应内容: {response.text[:200]}...")
            return
        
        try:
            data = json.loads(response.text)
            self.logger.info(f"响应数据结构: {list(data.keys())}")
            
            # 检查新的响应格式
            news_items = []
            
            # 首先尝试从message.searchResults获取数据
            if 'message' in data and 'searchResults' in data['message']:
                self.logger.info("从message.searchResults中获取数据")
                news_items = data['message']['searchResults']
                self.logger.info(f"获取到 {len(news_items)} 条新闻")
            
            # 如果上面没有找到，尝试从message.reply.searchResults获取
            elif 'message' in data and 'reply' in data['message'] and 'searchResults' in data['message']['reply']:
                self.logger.info("从message.reply.searchResults中获取数据")
                news_items = data['message']['reply']['searchResults']
                self.logger.info(f"获取到 {len(news_items)} 条新闻")
            
            # 如果上面都没有找到，尝试从message.overviewResults获取
            elif 'message' in data and 'overviewResults' in data['message']:
                self.logger.info("从message.overviewResults中获取数据")
                news_items = data['message']['overviewResults']
                self.logger.info(f"获取到 {len(news_items)} 条新闻")
            
            # 如果还是没有找到，创建一个基于summary的单条新闻
            elif 'message' in data and 'reply' in data['message'] and 'summary' in data['message']['reply']:
                self.logger.warning("未找到新闻列表，使用summary创建单条新闻")
                reply = data['message']['reply']
                news_items = [{
                    'title': f"关于 {reply['userInput']} 的信息",
                    'description': reply['summary'],
                    'url': f"https://www.forbes.com/search/?q={self.keyword}",
                    'date': int(datetime.datetime.now().timestamp() * 1000)
                }]
            
            # 如果还是没有找到任何数据
            else:
                self.logger.error(f"无法从响应中提取新闻数据: {response.text[:200]}...")
                return
            
            # 解析新闻项
            parsed_items = []
            count = 0
            for news in news_items:
                if count >= self.count:
                    break
                
                try:
                    # 创建新闻项
                    item = NewsItem()
                    item['platform'] = 'forbes'
                    item['type'] = 'main_post'
                    item['title'] = news.get('title', '')
                    item['summary'] = news.get('description', '')
                    item['content'] = ''
                    item['likes_count'] = 0
                    item['comments_count'] = 0
                    item['reposts_count'] = 0
                    
                    # 处理时间
                    timestamp = news.get('date')
                    if timestamp:
                        # 如果是时间戳（数字）
                        if isinstance(timestamp, (int, float)):
                            try:
                                post_time = datetime.datetime.fromtimestamp(timestamp/1000)
                                item['post_time'] = post_time.strftime('%Y-%m-%d %H:%M:%S')
                            except Exception as e:
                                self.logger.error(f"时间戳转换错误: {str(e)}")
                                item['post_time'] = ''
                        # 如果是字符串格式（如"07/11/2025"）
                        elif isinstance(timestamp, str):
                            try:
                                if '/' in timestamp:
                                    # 美式日期格式 MM/DD/YYYY
                                    post_time = datetime.datetime.strptime(timestamp, '%m/%d/%Y')
                                    item['post_time'] = post_time.strftime('%Y-%m-%d %H:%M:%S')
                                else:
                                    item['post_time'] = timestamp
                            except Exception as e:
                                self.logger.error(f"字符串日期转换错误: {str(e)}")
                                item['post_time'] = timestamp
                        else:
                            item['post_time'] = str(timestamp)
                    else:
                        item['post_time'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    
                    item['url'] = news.get('url', '')
                    item['created_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    
                    # 如果需要获取完整内容，则调用内容获取器
                    if self.fetch_full_content and item['url']:
                        try:
                            self.logger.info(f"开始获取文章完整内容: {item['url']}")
                            content = self.content_fetcher.fetch_article_content(item['url'])
                            if content:
                                item['content'] = content
                                self.logger.info(f"成功获取文章完整内容，长度: {len(content)} 字符")
                            else:
                                self.logger.warning(f"未能获取文章完整内容: {item['url']}")
                        except Exception as e:
                            self.logger.error(f"获取文章完整内容时出错: {str(e)}")
                    
                    parsed_items.append(dict(item))
                    count += 1
                    self.logger.info(f"爬取到第 {count} 条新闻: {item['title']}")
                except Exception as e:
                    self.logger.error(f"处理新闻项时出错: {str(e)}")
            
            # 按post_time从新到旧排序
            sorted_items = sorted(
                parsed_items, 
                key=lambda x: x['post_time'] if x['post_time'] else '0000-00-00', 
                reverse=True
            )
            
            # 返回排序后的结果
            for item in sorted_items:
                yield item
                
        except json.JSONDecodeError:
            self.logger.error(f"JSON解析错误，响应内容: {response.text[:200]}...")
        except Exception as e:
            self.logger.error(f"解析Forbes数据时出错: {str(e)}")
