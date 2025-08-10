@echo off
echo 测试Financial Times爬虫的内容获取功能

REM 设置默认参数
set KEYWORD=apple
set COUNT=1
set USE_PROXY=--use_proxy

REM 如果提供了命令行参数，则使用该参数作为关键词
if not "%~1"=="" set KEYWORD=%~1
if not "%~2"=="" set COUNT=%~2
if "%~3"=="no_proxy" set USE_PROXY=

echo 使用关键词: %KEYWORD%
echo 获取数量: %COUNT%
echo 使用代理: %USE_PROXY%

python test_spider.py --platform financial_times --keyword "%KEYWORD%" --count %COUNT% %USE_PROXY% --fetch_full_content

echo.
echo 测试完成，按任意键退出...
pause > nul 