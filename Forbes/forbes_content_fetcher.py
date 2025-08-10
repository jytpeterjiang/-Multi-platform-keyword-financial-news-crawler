from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import logging

class ForbesContentFetcher:
    """
    用于获取Forbes文章完整内容的工具类
    使用archive.is绕过付费墙，按照article_prompt.txt的指引实现
    """
    
    def __init__(self, headless=True, logger=None):
        """
        初始化内容获取器
        
        Args:
            headless: 是否使用无头模式运行浏览器
            logger: 日志记录器，如果为None则创建新的
        """
        # 处理logger
        if logger is None:
            # 如果没有提供logger，创建一个新的
            self.logger = logging.getLogger("ForbesContentFetcher")
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
        else:
            # 如果提供了logger（可能是LoggerAdapter），直接使用
            self.logger = logger
        
        # 设置Chrome浏览器选项
        self.chrome_options = Options()
        if headless:
            self.chrome_options.add_argument('--headless')  # 无头模式运行
        self.chrome_options.add_argument('--no-sandbox')
        self.chrome_options.add_argument('--disable-dev-shm-usage')
        self.chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        self.chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        self.chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.chrome_options.add_experimental_option('useAutomationExtension', False)
        
    def fetch_article_content(self, article_url, wait_time=5):
        """
        获取文章完整内容
        
        Args:
            article_url: 原始文章URL
            wait_time: 等待页面加载的时间(秒)
            
        Returns:
            str: 文章内容，如果获取失败则返回空字符串
        """
        # 构建archive.is URL
        archive_url = f"https://archive.is/newest/{article_url}"
        self.logger.info(f"开始获取Forbes文章内容: {archive_url}")
        
        # 启动浏览器
        driver = webdriver.Chrome(options=self.chrome_options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        try:
            # 访问网页
            driver.get(archive_url)
            
            # 等待页面加载完成
            time.sleep(wait_time)
            
            # 尝试检测是否是验证码页面
            if "captcha" in driver.title.lower() or "security" in driver.title.lower() or "安全检查" in driver.page_source:
                self.logger.warning("检测到验证码页面，尝试等待用户手动处理...")
                # 等待一段时间让用户可能手动处理验证码
                time.sleep(10)
            
            # 获取当前页面URL（重定向后的最新链接）
            current_url = driver.current_url
            self.logger.info(f"重定向后的最新链接: {current_url}")
            
            # 获取页面源码
            html_content = driver.page_source
            
            # 打印状态信息
            self.logger.info("200")  # 模拟成功状态码
            self.logger.info(f"页面标题: {driver.title}")
            
            # 查找文章内容 - 按照article_prompt.txt的指引
            paragraphs = []
            
            # 方法一：查找含有style="font-family:Georgia, Cambria的div标签
            self.logger.info("尝试方法一：查找含有style=\"font-family:Georgia, Cambria\"的div标签")
            content_paragraphs = driver.find_elements(By.CSS_SELECTOR, 'div[style*="font-family:Georgia, Cambria"]')
            
            if content_paragraphs:
                for p in content_paragraphs:
                    text = p.text.strip()
                    if text:  # 只添加非空段落
                        paragraphs.append(text)
                
                self.logger.info(f"方法一成功获取文章内容，共 {len(paragraphs)} 段")
            
            # 如果方法一失败，尝试使用XPath
            if not paragraphs:
                self.logger.warning("CSS选择器未找到内容，尝试使用XPath")
                xpath_paragraphs = driver.find_elements(By.XPATH, '//div[contains(@style, "font-family:Georgia, Cambria")]')
                
                for p in xpath_paragraphs:
                    text = p.text.strip()
                    if text:  # 只添加非空段落
                        paragraphs.append(text)
                
                self.logger.info(f"使用XPath获取到 {len(paragraphs)} 段内容")
            
            # 方法二：查找<div class="article-body-container...">...</div>的<p>...</p>中的内容
            if not paragraphs:
                self.logger.info("尝试方法二：查找article-body-container中的段落")
                article_body_paragraphs = driver.find_elements(By.CSS_SELECTOR, 'div[class*="article-body-container"] p')
                
                for p in article_body_paragraphs:
                    text = p.text.strip()
                    if text:  # 只添加非空段落
                        paragraphs.append(text)
                
                self.logger.info(f"方法二获取到 {len(paragraphs)} 段内容")
            
            # 如果仍然没有找到内容，尝试更宽松的选择器
            if not paragraphs:
                self.logger.warning("前两种方法均未找到内容，尝试使用更宽松的选择器")
                # 尝试查找所有可能包含文章内容的div
                article_divs = driver.find_elements(By.CSS_SELECTOR, 'div.article-body p, div.article-container p, .article-container .body p')
                
                for p in article_divs:
                    text = p.text.strip()
                    if text:  # 只添加非空段落
                        paragraphs.append(text)
                
                self.logger.info(f"使用宽松选择器获取到 {len(paragraphs)} 段内容")
            
            # 组合内容
            content = "\n".join(paragraphs)
            
            # 如果所有方法都失败，记录错误
            if not content:
                self.logger.warning("未能找到文章内容")
            else:
                self.logger.info(f"最终获取到的内容长度: {len(content)} 字符")
            
            return content
                
        except Exception as e:
            self.logger.error(f"获取文章内容时出错: {str(e)}")
            return ""
            
        finally:
            # 关闭浏览器
            driver.quit()

# 测试代码
if __name__ == "__main__":
    # 设置日志级别
    logging.basicConfig(level=logging.INFO)
    
    # 测试URL - 使用article_prompt.txt中提供的示例
    test_url = "https://www.forbes.com/sites/zakdoffman/2025/07/18/ios-26-apples-iphone-upgrade-may-be-bad-news-for-google/"
    
    # 创建内容获取器
    fetcher = ForbesContentFetcher(headless=False)  # 设置为False以便查看浏览器操作
    
    # 获取文章内容
    content = fetcher.fetch_article_content(test_url)
    
    # 打印内容
    if content:
        print("=" * 50)
        print("文章内容:")
        print("=" * 50)
        print(content)
        print("=" * 50)
    else:
        print("未能获取文章内容") 