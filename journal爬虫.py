import requests
import json
import re
import random
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By


def get_base_info_from_crossref(doi):
    """通过Crossref API获取文章基础元数据"""
    crossref_url = f"https://api.crossref.org/works/{doi}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
        'Accept': 'application/json'
    }
    try:
        response = requests.get(crossref_url, headers=headers, timeout=15)
        if response.status_code == 200:
            data = response.json()['message']
            # 提取基础信息
            base_info = {
                'title': data.get('title', ['未找到'])[0].strip() if data.get('title') else '未找到',
                'authors': [
                    f"{author.get('given', '')} {author.get('family', '')}".strip()
                    for author in data.get('author', [])
                    if (author.get('given') or author.get('family'))
                ] or ['未找到'],
                'journal': data.get('container-title', ['未找到'])[0].strip() if data.get('container-title') else '未找到',
                'volume': data.get('volume') or '未找到',
                'issue': data.get('issue') or '未找到',
                'page': data.get('page') or '未找到',
                'published': data.get('published', {}).get('date-parts', [[None]])[0],  # 完整日期
                'year': data.get('published', {}).get('date-parts', [[None]])[0][0] or '未找到',
                'doi': data.get('DOI') or doi,
                'url': f"https://doi.org/{data.get('DOI') or doi}",  # 标准DOI链接
                'abstract': '未获取到',
                'keywords': '未获取到'
            }
            return base_info
        else:
            print(f"Crossref API 错误：状态码 {response.status_code}")
            return None
    except Exception as e:
        print(f"Crossref API 请求失败：{str(e)}")
        return None


def get_abstract_keywords_from_web(page_url):
    """从网页提取摘要和关键词"""
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # 无头模式
    chrome_options.add_argument(f'user-agent={random.choice([
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15"
    ])}')
    driver = webdriver.Chrome(options=chrome_options)
    try:
        driver.get(page_url)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(2)  # 等待动态内容加载

        # 提取摘要
        abstract = "未获取到"
        try:
            abstract_elements = driver.find_elements(By.XPATH, '//*[@id="abstractId1"]/p')
            if abstract_elements:
                abstract_text = "\n".join([elem.text.strip() for elem in abstract_elements if elem.text.strip()])
                abstract = abstract_text if abstract_text else "未获取到"
        except Exception as e:
            print(f"摘要提取失败：{str(e)}")

        # 提取关键词
        keywords = "未获取到"
        try:
            keyword_elements = driver.find_elements(By.CSS_SELECTOR, "a.kwd-btn.keyword-click")
            if keyword_elements:
                keywords_list = [elem.text.strip() for elem in keyword_elements if elem.text.strip()]
                keywords = list(set(keywords_list)) if keywords_list else "未获取到"
        except Exception as e:
            print(f"关键词提取失败：{str(e)}")

        return {"abstract": abstract, "keywords": keywords}

    except Exception as e:
        print(f"网页爬取失败：{str(e)}")
        return {"abstract": "未获取到", "keywords": "未获取到"}
    finally:
        driver.quit()


def main(doi, output_file="article_info.json"):
    # 获取基础元数据（整合p2和p4的基础信息提取功能）
    base_info = get_base_info_from_crossref(doi)
    if not base_info:
        print("基础元数据获取失败")
        return

    # 补充提取摘要和关键词（p4的网页提取功能）
    print(f"补充摘要和关键词：{base_info['url']}")
    web_data = get_abstract_keywords_from_web(base_info['url'])

    # 整合所有数据
    base_info['abstract'] = web_data['abstract']
    base_info['keywords'] = web_data['keywords']

    # 保存结果
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(base_info, f, indent=2, ensure_ascii=False)
    print(f"结果已保存到 {output_file}")
    print("\n摘要预览：", base_info['abstract'][:100] + "...")


if __name__ == "__main__":
    target_doi = "10.1080/07421222.2025.2520170"  # 替换为目标DOI
    main(target_doi)