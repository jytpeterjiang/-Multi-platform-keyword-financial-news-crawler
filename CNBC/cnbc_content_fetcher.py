from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import logging

class CnbcContentFetcher:
    """
    用于获取CNBC文章完整内容的工具类
    使用archive.is绕过付费墙，与Bloomberg的实现保持一致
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
            self.logger = logging.getLogger("CnbcContentFetcher")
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
        # 构建archive.is URL，与Bloomberg的实现保持一致
        archive_url = f"https://archive.is/newest/{article_url}"
        self.logger.info(f"开始获取CNBC文章内容: {archive_url}")
        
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
            
            # 提取内容
            content = ""
            
            # 尝试方法1: 查找RegularArticle-ArticleBody标签中的span
            try:
                article_body = driver.find_element(By.CSS_SELECTOR, 'div[id^="RegularArticle-ArticleBody"][style*="box-sizing:border-box;display:block;min-height:1000px;position:relative;"]')
                if article_body:
                    spans = article_body.find_elements(By.CSS_SELECTOR, 'span[style*="font-size:24px;line-height:32px;box-sizing:border-box;"]')
                    if spans:
                        content = " ".join([span.text.strip() for span in spans if span.text.strip()])
                        self.logger.info(f"使用方法1成功获取文章内容，长度: {len(content)} 字符")
            except Exception as e:
                self.logger.info(f"方法1未找到内容: {str(e)}")
            
            # 如果方法1失败，尝试方法2: 查找articleBodyText
            if not content:
                try:
                    article_body_text = driver.find_elements(By.CSS_SELECTOR, '[class*="articleBodyText"]')
                    if article_body_text:
                        content = " ".join([p.text.strip() for p in article_body_text if p.text.strip()])
                        self.logger.info(f"使用方法2成功获取文章内容，长度: {len(content)} 字符")
                except Exception as e:
                    self.logger.info(f"方法2未找到内容: {str(e)}")
            
            # 如果方法2失败，尝试方法3: 查找特定样式的div
            if not content:
                try:
                    paragraphs = driver.find_elements(By.CSS_SELECTOR, 'div[style*="box-sizing:border-box;display:block;margin-block-end:18px;margin-block-start:18px;margin-inline-end:0px;margin-inline-start:0px;padding-right:20px;position:relative;"]')
                    if paragraphs:
                        content = " ".join([p.text.strip() for p in paragraphs if p.text.strip()])
                        self.logger.info(f"使用方法3成功获取文章内容，长度: {len(content)} 字符")
                except Exception as e:
                    self.logger.info(f"方法3未找到内容: {str(e)}")
            
            # 如果所有方法都失败，记录错误
            if not content:
                self.logger.warning("未能找到文章内容，所有方法均失败")
            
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
    
    # 测试URL
    test_url = "https://www.cnbc.com/2025/07/31/tim-cook-apple-ai-acquisitions.html"
    
    # 创建内容获取器
    fetcher = CnbcContentFetcher(headless=False)  # 设置为False以便查看浏览器操作
    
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