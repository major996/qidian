import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
from typing import List, Dict

# 请求头，模拟浏览器访问
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

# 起点中文网主要分类
CATEGORIES = {
    '玄幻': 'https://www.qidian.com/xuanhuan/',
    '都市': 'https://www.qidian.com/dushi/',
    '历史': 'https://www.qidian.com/lishi/',
    '仙侠': 'https://www.qidian.com/xianxia/',
    '科幻': 'https://www.qidian.com/kehuan/',
    '游戏': 'https://www.qidian.com/youxi/',
    '悬疑': 'https://www.qidian.com/xuanyi/',
    '言情': 'https://www.qidian.com/yanqing/'
}

def get_novel_detail(url: str, category: str) -> Dict:
    """
    爬取小说详情页信息
    """
    try:
        # 随机延时，防止反爬
        time.sleep(random.uniform(0.5, 1.5))
        
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'lxml')
        
        # 提取书名
        title = soup.find('h1').find('em').text.strip() if soup.find('h1') else '未知'
        
        # 提取作者
        author_tag = soup.find('a', class_='writer')
        author = author_tag.text.strip() if author_tag else '未知'
        
        # 提取评分
        score_tag = soup.find('span', class_='score')
        rating = float(score_tag.text.strip()) if score_tag else 0.0
        
        # 提取月阅读量
        read_tag = soup.find('p', class_='monthly-read')
        monthly_read = 0
        if read_tag and read_tag.find('span'):
            read_text = read_tag.find('span').text.strip()
            # 处理单位，比如"10万"转成数字
            if '万' in read_text:
                monthly_read = int(float(read_text.replace('万', '')) * 10000)
            else:
                try:
                    monthly_read = int(read_text)
                except:
                    monthly_read = 0
        
        # 提取简介
        intro_tag = soup.find('div', class_='book-intro')
        intro = ''
        if intro_tag:
            intro_p = intro_tag.find('p')
            intro = intro_p.text.strip() if intro_p else ''
        
        # 提取封面
        cover_tag = soup.find('div', class_='book-img').find('img')
        cover = cover_tag.get('src') if cover_tag else ''
        
        # 提取标签
        tags = []
        tag_tags = soup.find('div', class_='tag')
        if tag_tags:
            tag_list = tag_tags.find_all('a')
            tags = [tag.text.strip() for tag in tag_list]
        
        return {
            'title': title,
            'author': author,
            'category': category,
            'rating': rating,
            'monthly_read': monthly_read,
            'intro': intro,
            'cover': cover,
            'tags': ','.join(tags),
            'url': url
        }
    except Exception as e:
        print(f"爬取详情页失败: {url}, 错误: {e}")
        return None

def crawl_category(category_name: str, url: str, max_pages: int = 3) -> List[Dict]:
    """
    爬取某个分类下的小说
    """
    novels = []
    print(f"开始爬取分类: {category_name}")
    
    for page in range(1, max_pages + 1):
        page_url = f"{url}page/{page}/"
        print(f"爬取页面: {page_url}")
        
        try:
            time.sleep(random.uniform(1, 2))
            response = requests.get(page_url, headers=HEADERS, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'lxml')
            
            # 提取小说列表
            book_items = soup.find_all('div', class_='book-mid-info')
            if not book_items:
                print(f"页面 {page} 没有找到小说，结束爬取")
                break
            
            for item in book_items:
                # 提取详情页链接
                a_tag = item.find('h4').find('a')
                if not a_tag:
                    continue
                novel_url = response.urljoin(a_tag.get('href'))
                
                # 爬取详情
                novel_data = get_novel_detail(novel_url, category_name)
                if novel_data:
                    novels.append(novel_data)
                    print(f"成功爬取: {novel_data['title']}")
            
        except Exception as e:
            print(f"爬取分类页面失败: {page_url}, 错误: {e}")
            continue
    
    return novels

def crawl_all_novels():
    """
    爬取所有分类的小说
    """
    all_novels = []
    
    for category, url in CATEGORIES.items():
        novels = crawl_category(category, url, max_pages=3)
        all_novels.extend(novels)
    
    # 去重
    df = pd.DataFrame(all_novels)
    df = df.drop_duplicates(subset=['title', 'author'], keep='first')
    
    # 保存数据
    df.to_csv('novels.csv', index=False, encoding='utf-8-sig')
    print(f"爬取完成，共获取 {len(df)} 本小说数据，已保存到 novels.csv")
    return df

if __name__ == '__main__':
    crawl_all_novels()
