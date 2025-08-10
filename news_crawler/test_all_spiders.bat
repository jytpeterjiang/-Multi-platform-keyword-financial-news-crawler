@echo off
echo 测试所有爬虫...

REM 设置是否保存到data目录，1表示保存，0表示不保存
set SAVE_TO_DATA=1

REM 设置是否使用代理，1表示使用，0表示不使用
set USE_PROXY=1

echo.
echo 配置:
echo - 保存到data目录: %SAVE_TO_DATA% (1=是, 0=否)
echo - 使用代理: %USE_PROXY% (1=是, 0=否)
echo.

echo.
echo 测试Forbes爬虫...
python test_spider.py forbes_spider apple 3 %SAVE_TO_DATA% %USE_PROXY%
timeout /t 5

echo.
echo 测试CNBC爬虫...
python test_spider.py cnbc_spider apple 3 %SAVE_TO_DATA% %USE_PROXY%
timeout /t 5

echo.
echo 测试Financial Times爬虫...
python test_spider.py financial_times_spider apple 3 %SAVE_TO_DATA% %USE_PROXY%
timeout /t 5

echo.
echo 测试The Economist爬虫...
python test_spider.py the_economist_spider apple 3 %SAVE_TO_DATA% %USE_PROXY%
timeout /t 5

echo.
echo 测试Bloomberg爬虫...
python test_spider.py bloomberg_spider apple 3 %SAVE_TO_DATA% %USE_PROXY%

echo.
echo 所有爬虫测试完成！

REM 如果保存到data目录，则显示保存位置
if %SAVE_TO_DATA%==1 (
    echo.
    echo 数据保存位置:
    echo - data/apple/
)

pause 