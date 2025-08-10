import scrapy
import datetime
import math
import time
import logging
import os
import json
import sys
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from news_crawler.items import NewsItem
from news_crawler.proxy_config import get_selenium_proxy

# 添加项目根目录到系统路径，以便导入Financial_Times目录下的模块
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from Financial_Times.ft_content_fetcher import FinancialTimesContentFetcher


class FinancialTimesSpider(scrapy.Spider):
    name = "financial_times_spider"
    allowed_domains = ["ft.com"]
    
    def __init__(self, keyword=None, count=10, use_proxy=True, fetch_full_content=False, *args, **kwargs):
        super(FinancialTimesSpider, self).__init__(*args, **kwargs)
        self.keyword = keyword
        self.count = int(count)
        self.items_per_page = 25  # FT每页显示25条新闻
        self.current_count = 0
        self.collected_items = []  # 存储爬取到的items
        self.use_proxy = use_proxy
        self.fetch_full_content = str(fetch_full_content).lower() == "true"  # 转换为布尔值
        self.logger.setLevel(logging.INFO)
        self.logger.info(f"初始化Financial Times爬虫，关键词: {keyword}, 数量: {count}, 使用代理: {use_proxy}, 获取完整内容: {self.fetch_full_content}")
        
        # 设置Chrome选项
        self.chrome_options = Options()
        self.chrome_options.add_argument("--headless")  # 无头模式
        self.chrome_options.add_argument("--disable-gpu")
        self.chrome_options.add_argument("--no-sandbox")
        self.chrome_options.add_argument("--disable-dev-shm-usage")
        self.chrome_options.add_argument("--window-size=1920,1080")
        self.chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        # 添加更多的headers来避免406错误
        self.chrome_options.add_argument("--accept=text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7")
        self.chrome_options.add_argument("--accept-language=zh-CN,zh;q=0.9,en;q=0.8")
        self.chrome_options.add_argument("--sec-ch-ua=\"Google Chrome\";v=\"120\", \"Chromium\";v=\"120\", \"Not-A.Brand\";v=\"24\"")
        self.chrome_options.add_argument("--sec-ch-ua-mobile=?0")
        self.chrome_options.add_argument("--sec-ch-ua-platform=\"Windows\"")
        
        # 如果启用代理，添加代理配置
        if self.use_proxy:
            proxy = get_selenium_proxy()
            self.logger.info(f"使用代理: {proxy}")
            # 使用正确的代理格式
            self.chrome_options.add_argument(f'--proxy-server=http://{proxy}')
        
        # 如果需要获取完整内容，初始化内容获取器
        if self.fetch_full_content:
            self.content_fetcher = FinancialTimesContentFetcher(logger=self.logger)
            self.logger.info("初始化内容获取器")
    
    def start_requests(self):
        # 由于FT网站需要使用Selenium，我们直接在parse方法中处理，这里只是创建一个虚拟请求
        url = f"https://www.ft.com/search?q={self.keyword}&page=1&sort=relevance"
        self.logger.info(f"开始处理: {url}")
        
        # 直接使用Selenium，不通过Scrapy的请求
        self.parse_with_selenium(url)
        
        # 返回一个虚拟请求，用于触发closed信号
        yield scrapy.Request(
            url="https://example.com",  # 一个不会被实际请求的URL
            callback=self.return_collected_items,
            dont_filter=True
        )
    
    def return_collected_items(self, response):
        """返回收集到的items，按post_time从新到旧排序"""
        self.logger.info(f"返回收集到的 {len(self.collected_items)} 条新闻")
        
        # 按post_time从新到旧排序
        sorted_items = sorted(
            self.collected_items,
            key=lambda x: x['post_time'] if x['post_time'] else '0000-00-00 00:00:00',
            reverse=True  # 从新到旧排序
        )
        
        self.logger.info(f"已按post_time从新到旧排序，共 {len(sorted_items)} 条新闻")
        
        for item in sorted_items:
            yield item
    
    def parse_with_selenium(self, url):
        """使用Selenium直接处理URL"""
        try:
            self.logger.info(f"使用Selenium打开: {url}")
            
            # 创建Chrome浏览器实例
            try:
                driver = webdriver.Chrome(options=self.chrome_options)
                self.logger.info("Chrome浏览器实例创建成功")
            except Exception as e:
                self.logger.error(f"创建Chrome浏览器实例失败: {str(e)}")
                return
            
            try:
                # 打开URL
                driver.get(url)
                self.logger.info(f"已加载页面: {url}")
                
                # 保存页面源码以便调试
                with open("ft_page_source.html", "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                self.logger.info("已保存页面源码到ft_page_source.html")
                
                # 检查是否有代理错误
                if "ERR_NO_SUPPORTED_PROXIES" in driver.page_source:
                    self.logger.error("代理错误: ERR_NO_SUPPORTED_PROXIES")
                    self.logger.info("尝试不使用代理重新加载页面")
                    # 重新创建不使用代理的浏览器实例
                    driver.quit()
                    
                    new_options = Options()
                    new_options.add_argument("--headless")
                    new_options.add_argument("--disable-gpu")
                    new_options.add_argument("--no-sandbox")
                    new_options.add_argument("--disable-dev-shm-usage")
                    new_options.add_argument("--window-size=1920,1080")
                    new_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
                    new_options.add_argument("--accept=text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7")
                    new_options.add_argument("--accept-language=zh-CN,zh;q=0.9,en;q=0.8")
                    
                    driver = webdriver.Chrome(options=new_options)
                    driver.get(url)
                    self.logger.info("不使用代理重新加载页面完成")
                    
                    # 保存新的页面源码
                    with open("ft_page_source_no_proxy.html", "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                    self.logger.info("已保存无代理页面源码到ft_page_source_no_proxy.html")
                
                # 检查是否加载了客户端挑战页面而不是实际内容
                if "Client Challenge" in driver.title:
                    self.logger.error("页面加载了客户端挑战而不是实际内容")
                    # 尝试等待更长时间
                    time.sleep(10)
                    # 刷新页面
                    driver.refresh()
                    time.sleep(5)
                    self.logger.info("刷新页面后重新尝试")
                    
                    # 保存客户端挑战后的页面源码
                    with open("ft_page_source_after_challenge.html", "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                    self.logger.info("已保存客户端挑战后的页面源码到ft_page_source_after_challenge.html")
                
                # 等待页面加载
                try:
                    # 首先尝试等待搜索结果列表加载
                    WebDriverWait(driver, 30).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".search-results__list-item"))
                    )
                    self.logger.info("页面加载完成，找到search-results__list-item元素")
                except TimeoutException:
                    try:
                        # 如果找不到搜索结果列表，尝试等待o-teaser元素
                        WebDriverWait(driver, 20).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, ".o-teaser"))
                        )
                        self.logger.info("页面加载完成，找到o-teaser元素")
                    except TimeoutException:
                        self.logger.error("等待页面元素超时")
                        # 尝试查看页面源码，了解问题
                        self.logger.error(f"页面源码片段: {driver.page_source[:500]}...")
                        driver.quit()
                        return
                
                # 获取所有新闻项
                search_items = driver.find_elements(By.CSS_SELECTOR, ".search-results__list-item")
                if search_items:
                    self.logger.info(f"找到 {len(search_items)} 条搜索结果项")
                    
                    for item in search_items:
                        if self.current_count >= self.count:
                            break
                        
                        try:
                            # 在搜索结果中查找新闻项
                            news_item = item.find_element(By.CSS_SELECTOR, ".search-item")
                            teaser = news_item.find_element(By.CSS_SELECTOR, ".o-teaser")
                            
                            # 提取标题和URL
                            try:
                                title_element = teaser.find_element(By.CSS_SELECTOR, ".o-teaser__heading a")
                                # 尝试多种方式获取文本内容
                                title = title_element.text.strip()
                                if not title:
                                    # 如果text属性为空，尝试使用get_attribute('textContent')
                                    title = title_element.get_attribute('textContent').strip()
                                if not title:
                                    # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                    title = title_element.get_attribute('innerHTML').strip()
                                if not title:
                                    # 如果仍然为空，尝试使用JavaScript执行
                                    title = driver.execute_script("return arguments[0].textContent", title_element).strip()
                                url = title_element.get_attribute("href")
                                self.logger.info(f"提取到标题: {title}")
                            except NoSuchElementException:
                                self.logger.error("未找到标题元素")
                                continue
                            
                            # 提取摘要
                            try:
                                summary_element = teaser.find_element(By.CSS_SELECTOR, ".o-teaser__standfirst a")
                                # 尝试多种方式获取文本内容
                                summary = summary_element.text.strip()
                                if not summary:
                                    # 如果text属性为空，尝试使用get_attribute('textContent')
                                    summary = summary_element.get_attribute('textContent').strip()
                                if not summary:
                                    # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                    summary = summary_element.get_attribute('innerHTML').strip()
                                if not summary:
                                    # 如果仍然为空，尝试使用JavaScript执行
                                    summary = driver.execute_script("return arguments[0].textContent", summary_element).strip()
                                self.logger.info(f"提取到摘要: {summary}")
                            except NoSuchElementException:
                                self.logger.warning("未找到摘要元素，使用空字符串")
                                summary = ""
                            
                            # 提取时间
                            try:
                                time_element = teaser.find_element(By.CSS_SELECTOR, "time.o-teaser__timestamp-date")
                                datetime_str = time_element.get_attribute("datetime")
                            except NoSuchElementException:
                                self.logger.warning("未找到时间元素，使用空字符串")
                                datetime_str = ""
                            
                            # 创建新闻项
                            item = NewsItem()
                            item['platform'] = 'Financial_Times'
                            item['type'] = 'main_post'
                            item['title'] = title
                            item['summary'] = summary
                            item['content'] = ''
                            item['likes_count'] = 0
                            item['comments_count'] = 0
                            item['reposts_count'] = 0
                            
                            # 处理时间
                            if datetime_str:
                                # 格式通常为 "2025-07-31T23:33:41+0000"
                                try:
                                    dt = datetime.datetime.strptime(datetime_str, '%Y-%m-%dT%H:%M:%S%z')
                                    item['post_time'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                                except Exception as e:
                                    self.logger.error(f"时间转换错误: {str(e)}, 原始时间: {datetime_str}")
                                    item['post_time'] = ''
                            else:
                                item['post_time'] = ''
                            
                            item['url'] = url
                            item['created_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            
                            # 如果需要获取完整内容，则调用内容获取器
                            if self.fetch_full_content and url:
                                try:
                                    self.logger.info(f"开始获取文章完整内容: {url}")
                                    content = self.content_fetcher.fetch_article_content(url)
                                    if content:
                                        item['content'] = content
                                        self.logger.info(f"成功获取文章完整内容，长度: {len(content)} 字符")
                                    else:
                                        self.logger.warning(f"未能获取文章完整内容: {url}")
                                except Exception as e:
                                    self.logger.error(f"获取文章完整内容时出错: {str(e)}")
                            
                            self.current_count += 1
                            self.logger.info(f"爬取到第 {self.current_count} 条新闻: {item['title']}")
                            
                            # 将item添加到收集列表
                            self.collected_items.append(item)
                            
                            # 如果已经达到目标数量，退出循环
                            if self.current_count >= self.count:
                                break
                            
                        except Exception as e:
                            self.logger.error(f"提取Financial Times新闻项时出错: {str(e)}")
                            continue
                else:
                    # 如果没有找到搜索结果列表，尝试直接查找o-teaser元素
                    self.logger.info("未找到搜索结果列表，尝试直接查找o-teaser元素")
                    news_items = driver.find_elements(By.CSS_SELECTOR, ".o-teaser")
                    self.logger.info(f"找到 {len(news_items)} 条o-teaser元素")
                    
                    for news in news_items:
                        if self.current_count >= self.count:
                            break
                        
                        try:
                            # 提取标题和URL
                            try:
                                title_element = news.find_element(By.CSS_SELECTOR, ".o-teaser__heading a")
                                # 尝试多种方式获取文本内容
                                title = title_element.text.strip()
                                if not title:
                                    # 如果text属性为空，尝试使用get_attribute('textContent')
                                    title = title_element.get_attribute('textContent').strip()
                                if not title:
                                    # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                    title = title_element.get_attribute('innerHTML').strip()
                                if not title:
                                    # 如果仍然为空，尝试使用JavaScript执行
                                    title = driver.execute_script("return arguments[0].textContent", title_element).strip()
                                url = title_element.get_attribute("href")
                                self.logger.info(f"提取到标题: {title}")
                            except NoSuchElementException:
                                self.logger.error("未找到标题元素")
                                continue
                            
                            # 提取摘要
                            try:
                                summary_element = news.find_element(By.CSS_SELECTOR, ".o-teaser__standfirst a")
                                # 尝试多种方式获取文本内容
                                summary = summary_element.text.strip()
                                if not summary:
                                    # 如果text属性为空，尝试使用get_attribute('textContent')
                                    summary = summary_element.get_attribute('textContent').strip()
                                if not summary:
                                    # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                    summary = summary_element.get_attribute('innerHTML').strip()
                                if not summary:
                                    # 如果仍然为空，尝试使用JavaScript执行
                                    summary = driver.execute_script("return arguments[0].textContent", summary_element).strip()
                                self.logger.info(f"提取到摘要: {summary}")
                            except NoSuchElementException:
                                summary = ""
                            
                            # 提取时间
                            try:
                                time_element = news.find_element(By.CSS_SELECTOR, "time.o-teaser__timestamp-date")
                                datetime_str = time_element.get_attribute("datetime")
                            except NoSuchElementException:
                                datetime_str = ""
                            
                            # 创建新闻项
                            item = NewsItem()
                            item['platform'] = 'Financial_Times'
                            item['type'] = 'main_post'
                            item['title'] = title
                            item['summary'] = summary
                            item['content'] = ''
                            item['likes_count'] = 0
                            item['comments_count'] = 0
                            item['reposts_count'] = 0
                            
                            # 处理时间
                            if datetime_str:
                                # 格式通常为 "2025-07-31T23:33:41+0000"
                                try:
                                    dt = datetime.datetime.strptime(datetime_str, '%Y-%m-%dT%H:%M:%S%z')
                                    item['post_time'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                                except Exception as e:
                                    self.logger.error(f"时间转换错误: {str(e)}, 原始时间: {datetime_str}")
                                    item['post_time'] = ''
                            else:
                                item['post_time'] = ''
                            
                            item['url'] = url
                            item['created_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            
                            # 如果需要获取完整内容，则调用内容获取器
                            if self.fetch_full_content and url:
                                try:
                                    self.logger.info(f"开始获取文章完整内容: {url}")
                                    content = self.content_fetcher.fetch_article_content(url)
                                    if content:
                                        item['content'] = content
                                        self.logger.info(f"成功获取文章完整内容，长度: {len(content)} 字符")
                                    else:
                                        self.logger.warning(f"未能获取文章完整内容: {url}")
                                except Exception as e:
                                    self.logger.error(f"获取文章完整内容时出错: {str(e)}")
                            
                            self.current_count += 1
                            self.logger.info(f"爬取到第 {self.current_count} 条新闻: {item['title']}")
                            
                            # 将item添加到收集列表
                            self.collected_items.append(item)
                            
                            # 如果已经达到目标数量，退出循环
                            if self.current_count >= self.count:
                                break
                            
                        except Exception as e:
                            self.logger.error(f"提取Financial Times新闻项时出错: {str(e)}")
                            continue
                
                # 关闭浏览器
                driver.quit()
                self.logger.info("浏览器已关闭")
                
                # 如果还需要更多数据且有下一页，则请求下一页
                if self.current_count < self.count:
                    self.current_page = 2  # 从第2页开始
                    while self.current_count < self.count and self.current_page <= math.ceil(self.count / self.items_per_page):
                        next_url = f"https://www.ft.com/search?q={self.keyword}&page={self.current_page}&sort=relevance"
                        self.logger.info(f"处理下一页: {next_url}")
                        self.parse_next_page(next_url)
                        self.current_page += 1
            
            except Exception as e:
                self.logger.error(f"Selenium处理过程中出错: {str(e)}")
                driver.quit()
                
        except Exception as e:
            self.logger.error(f"解析Financial Times数据时出错: {str(e)}")
    
    def parse_next_page(self, url):
        """处理下一页"""
        try:
            # 创建不使用代理的浏览器实例
            new_options = Options()
            new_options.add_argument("--headless")
            new_options.add_argument("--disable-gpu")
            new_options.add_argument("--no-sandbox")
            new_options.add_argument("--disable-dev-shm-usage")
            new_options.add_argument("--window-size=1920,1080")
            new_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            new_options.add_argument("--accept=text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7")
            new_options.add_argument("--accept-language=zh-CN,zh;q=0.9,en;q=0.8")
            
            driver = webdriver.Chrome(options=new_options)
            driver.get(url)
            
            # 检查是否加载了客户端挑战页面而不是实际内容
            if "Client Challenge" in driver.title:
                self.logger.error("页面加载了客户端挑战而不是实际内容")
                # 尝试等待更长时间
                time.sleep(10)
                # 刷新页面
                driver.refresh()
                time.sleep(5)
                self.logger.info("刷新页面后重新尝试")
            
            # 等待页面加载
            try:
                # 首先尝试等待搜索结果列表加载
                WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".search-results__list-item"))
                )
            except TimeoutException:
                try:
                    # 如果找不到搜索结果列表，尝试等待o-teaser元素
                    WebDriverWait(driver, 20).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".o-teaser"))
                    )
                except TimeoutException:
                    self.logger.error(f"等待下一页元素超时: {url}")
                    driver.quit()
                    return
            
            # 获取所有新闻项
            search_items = driver.find_elements(By.CSS_SELECTOR, ".search-results__list-item")
            if search_items:
                self.logger.info(f"找到 {len(search_items)} 条搜索结果项")
                
                for item in search_items:
                    if self.current_count >= self.count:
                        break
                    
                    try:
                        # 在搜索结果中查找新闻项
                        news_item = item.find_element(By.CSS_SELECTOR, ".search-item")
                        teaser = news_item.find_element(By.CSS_SELECTOR, ".o-teaser")
                        
                        # 提取标题和URL
                        try:
                            title_element = teaser.find_element(By.CSS_SELECTOR, ".o-teaser__heading a")
                            # 尝试多种方式获取文本内容
                            title = title_element.text.strip()
                            if not title:
                                # 如果text属性为空，尝试使用get_attribute('textContent')
                                title = title_element.get_attribute('textContent').strip()
                            if not title:
                                # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                title = title_element.get_attribute('innerHTML').strip()
                            if not title:
                                # 如果仍然为空，尝试使用JavaScript执行
                                title = driver.execute_script("return arguments[0].textContent", title_element).strip()
                            url = title_element.get_attribute("href")
                            self.logger.info(f"提取到标题: {title}")
                        except NoSuchElementException:
                            self.logger.error("未找到标题元素")
                            continue
                        
                        # 提取摘要
                        try:
                            summary_element = teaser.find_element(By.CSS_SELECTOR, ".o-teaser__standfirst a")
                            # 尝试多种方式获取文本内容
                            summary = summary_element.text.strip()
                            if not summary:
                                # 如果text属性为空，尝试使用get_attribute('textContent')
                                summary = summary_element.get_attribute('textContent').strip()
                            if not summary:
                                # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                summary = summary_element.get_attribute('innerHTML').strip()
                            if not summary:
                                # 如果仍然为空，尝试使用JavaScript执行
                                summary = driver.execute_script("return arguments[0].textContent", summary_element).strip()
                            self.logger.info(f"提取到摘要: {summary}")
                        except NoSuchElementException:
                            summary = ""
                        
                        # 提取时间
                        try:
                            time_element = teaser.find_element(By.CSS_SELECTOR, "time.o-teaser__timestamp-date")
                            datetime_str = time_element.get_attribute("datetime")
                        except NoSuchElementException:
                            datetime_str = ""
                        
                        # 创建新闻项
                        item = NewsItem()
                        item['platform'] = 'Financial_Times'
                        item['type'] = 'main_post'
                        item['title'] = title
                        item['summary'] = summary
                        item['content'] = ''
                        item['likes_count'] = 0
                        item['comments_count'] = 0
                        item['reposts_count'] = 0
                        
                        # 处理时间
                        if datetime_str:
                            try:
                                dt = datetime.datetime.strptime(datetime_str, '%Y-%m-%dT%H:%M:%S%z')
                                item['post_time'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                            except:
                                item['post_time'] = ''
                        else:
                            item['post_time'] = ''
                        
                        item['url'] = url
                        item['created_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        
                        # 如果需要获取完整内容，则调用内容获取器
                        if self.fetch_full_content and url:
                            try:
                                self.logger.info(f"开始获取文章完整内容: {url}")
                                content = self.content_fetcher.fetch_article_content(url)
                                if content:
                                    item['content'] = content
                                    self.logger.info(f"成功获取文章完整内容，长度: {len(content)} 字符")
                                else:
                                    self.logger.warning(f"未能获取文章完整内容: {url}")
                            except Exception as e:
                                self.logger.error(f"获取文章完整内容时出错: {str(e)}")
                        
                        self.current_count += 1
                        self.logger.info(f"爬取到第 {self.current_count} 条新闻: {item['title']}")
                        
                        # 将item添加到收集列表
                        self.collected_items.append(item)

                    except Exception as e:
                        self.logger.error(f"提取下一页新闻项时出错: {str(e)}")
                        continue
            else:
                # 如果没有找到搜索结果列表，尝试直接查找o-teaser元素
                news_items = driver.find_elements(By.CSS_SELECTOR, ".o-teaser")
                
                for news in news_items:
                    if self.current_count >= self.count:
                        break
                    
                    try:
                        # 提取标题和URL
                        try:
                            title_element = news.find_element(By.CSS_SELECTOR, ".o-teaser__heading a")
                            # 尝试多种方式获取文本内容
                            title = title_element.text.strip()
                            if not title:
                                # 如果text属性为空，尝试使用get_attribute('textContent')
                                title = title_element.get_attribute('textContent').strip()
                            if not title:
                                # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                title = title_element.get_attribute('innerHTML').strip()
                            if not title:
                                # 如果仍然为空，尝试使用JavaScript执行
                                title = driver.execute_script("return arguments[0].textContent", title_element).strip()
                            url = title_element.get_attribute("href")
                            self.logger.info(f"提取到标题: {title}")
                        except NoSuchElementException:
                            self.logger.error("未找到标题元素")
                            continue
                        
                        # 提取摘要
                        try:
                            summary_element = news.find_element(By.CSS_SELECTOR, ".o-teaser__standfirst a")
                            # 尝试多种方式获取文本内容
                            summary = summary_element.text.strip()
                            if not summary:
                                # 如果text属性为空，尝试使用get_attribute('textContent')
                                summary = summary_element.get_attribute('textContent').strip()
                            if not summary:
                                # 如果仍然为空，尝试使用get_attribute('innerHTML')
                                summary = summary_element.get_attribute('innerHTML').strip()
                            if not summary:
                                # 如果仍然为空，尝试使用JavaScript执行
                                summary = driver.execute_script("return arguments[0].textContent", summary_element).strip()
                            self.logger.info(f"提取到摘要: {summary}")
                        except NoSuchElementException:
                            summary = ""
                        
                        # 提取时间
                        try:
                            time_element = news.find_element(By.CSS_SELECTOR, "time.o-teaser__timestamp-date")
                            datetime_str = time_element.get_attribute("datetime")
                        except NoSuchElementException:
                            datetime_str = ""
                        
                        # 创建新闻项
                        item = NewsItem()
                        item['platform'] = 'Financial_Times'
                        item['type'] = 'main_post'
                        item['title'] = title
                        item['summary'] = summary
                        item['content'] = ''
                        item['likes_count'] = 0
                        item['comments_count'] = 0
                        item['reposts_count'] = 0
                        
                        # 处理时间
                        if datetime_str:
                            try:
                                dt = datetime.datetime.strptime(datetime_str, '%Y-%m-%dT%H:%M:%S%z')
                                item['post_time'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                            except:
                                item['post_time'] = ''
                        else:
                            item['post_time'] = ''
                        
                        item['url'] = url
                        item['created_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        
                        # 如果需要获取完整内容，则调用内容获取器
                        if self.fetch_full_content and url:
                            try:
                                self.logger.info(f"开始获取文章完整内容: {url}")
                                content = self.content_fetcher.fetch_article_content(url)
                                if content:
                                    item['content'] = content
                                    self.logger.info(f"成功获取文章完整内容，长度: {len(content)} 字符")
                                else:
                                    self.logger.warning(f"未能获取文章完整内容: {url}")
                            except Exception as e:
                                self.logger.error(f"获取文章完整内容时出错: {str(e)}")
                        
                        self.current_count += 1
                        self.logger.info(f"爬取到第 {self.current_count} 条新闻: {item['title']}")
                        
                        # 将item添加到收集列表
                        self.collected_items.append(item)
                        
                    except Exception as e:
                        self.logger.error(f"提取下一页新闻项时出错: {str(e)}")
                        continue
            
            driver.quit()
            
        except Exception as e:
            self.logger.error(f"处理下一页时出错: {str(e)}")
    
    def parse(self, response):
        """这个方法在这个爬虫中不会被调用，因为我们直接使用Selenium"""
        pass
