from flask import Flask, Response, jsonify, send_file
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import xml.etree.ElementTree as ET
from xml.dom import minidom
import re
import io

app = Flask(__name__)

class AVerdadeRSS:
    def __init__(self):
        self.base_url = "https://averdade.org.br"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.favicon_url = "https://averdade.org.br/wp-content/uploads/2022/05/39bdf6b7-logo-16.png"
    
    def parse_date(self, date_str):
        meses_pt = {
            'janeiro': '01', 'fevereiro': '02', 'março': '03', 'abril': '04',
            'maio': '05', 'junho': '06', 'julho': '07', 'agosto': '08',
            'setembro': '09', 'outubro': '10', 'novembro': '11', 'dezembro': '12'
        }
        match = re.search(r'(\d+)\s+de\s+(\w+)\s+de\s+(\d{4})', date_str)
        if match:
            dia, mes, ano = match.groups()
            mes_num = meses_pt.get(mes.lower(), '01')
            return f"{ano}-{mes_num}-{dia.zfill(2)}T00:00:00Z"
        return datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    
    def fetch_articles(self):
        try:
            response = requests.get(self.base_url, headers=self.headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            articles = []
            article_containers = soup.find_all('h3')
            
            for title_tag in article_containers:
                link_tag = title_tag.find('a')
                if not link_tag: continue
                title = title_tag.get_text(strip=True)
                link = link_tag.get('href', '')
                if any(a['link'] == link for a in articles): continue
                
                module_container = None
                curr = title_tag.parent
                for _ in range(5):
                    if not curr or curr.name == '[document]': break
                    classes = curr.get('class', [])
                    if any(c in classes for c in ['td_module_wrap', 'td-animation-stack', 'td-module-container', 'td_module_slide', 'td-slider']):
                        module_container = curr
                        break
                    curr = curr.parent

                author_tag = date_tag = category_tag = desc_tag = image_url = None
                if module_container:
                    author_tag = module_container.find(['a', 'span'], class_=re.compile(r'author|td-post-author'))
                    date_tag = module_container.find(['time', 'span'], class_=re.compile(r'date|td-post-date'))
                    category_tag = module_container.find(['a', 'span'], class_=re.compile(r'category|td-post-category'))
                    desc_tag = module_container.find(['p', 'div'], class_=re.compile(r'excerpt|td-excerpt'))
                    
                    # Busca avançada de imagem
                    img_tag = module_container.find('img')
                    if img_tag:
                        image_url = img_tag.get('src') or img_tag.get('data-src') or img_tag.get('data-lazy-src')
                    
                    if not image_url:
                        # Tenta encontrar span com data-img-url (comum no tema Newspaper)
                        img_span = module_container.find('span', attrs={'data-img-url': True})
                        if img_span:
                            image_url = img_span.get('data-img-url')
                    
                    if not image_url:
                        # Tenta background-image
                        bg_el = module_container.find(style=re.compile(r'background-image'))
                        if not bg_el and 'background-image' in str(module_container.get('style', '')): bg_el = module_container
                        if bg_el:
                            bg_style = bg_el.get('style', '')
                            bg_match = re.search(r'url\((["\']?)(.*?)\1\)', bg_style)
                            if bg_match: image_url = bg_match.group(2)

                articles.append({
                    'title': title,
                    'link': link,
                    'author': author_tag.get_text(strip=True).strip('- ') if author_tag else 'Redação',
                    'pub_date': self.parse_date(date_tag.get_text(strip=True)) if date_tag else datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
                    'category': category_tag.get_text(strip=True) if category_tag else 'Geral',
                    'description': desc_tag.get_text(strip=True)[:300] if desc_tag else '',
                    'image': image_url
                })
                if len(articles) >= 30: break
            return articles
        except Exception as e:
            print(f"Erro: {e}")
            return []
    
    def generate_rss_string(self, articles):
        rss = ET.Element('rss', version='2.0')
        rss.set('xmlns:atom', 'http://www.w3.org/2005/Atom')
        rss.set('xmlns:content', 'http://purl.org/rss/1.0/modules/content/')
        rss.set('xmlns:media', 'http://search.yahoo.com/mrss/')
        
        channel = ET.SubElement(rss, 'channel')
        ET.SubElement(channel, 'title').text = 'Jornal A Verdade'
        ET.SubElement(channel, 'link').text = self.base_url
        ET.SubElement(channel, 'description').text = 'Um jornal dos trabalhadores na luta pelo socialismo'
        ET.SubElement(channel, 'language').text = 'pt-BR'
        ET.SubElement(channel, 'lastBuildDate').text = datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0000")
        
        image = ET.SubElement(channel, 'image')
        ET.SubElement(image, 'url').text = self.favicon_url
        ET.SubElement(image, 'title').text = 'Jornal A Verdade'
        ET.SubElement(image, 'link').text = self.base_url
        
        for article in articles:
            item = ET.SubElement(channel, 'item')
            ET.SubElement(item, 'title').text = article['title']
            ET.SubElement(item, 'link').text = article['link']
            ET.SubElement(item, 'author').text = article['author']
            ET.SubElement(item, 'pubDate').text = article['pub_date']
            ET.SubElement(item, 'category').text = article['category']
            
            desc_text = article['description']
            if article.get('image'):
                desc_text = f'<img src="{article["image"]}" style="max-width:100%;height:auto;display:block;margin-bottom:10px;"/><br/>' + desc_text
                media_content = ET.SubElement(item, 'media:content')
                media_content.set('url', article['image'])
                media_content.set('medium', 'image')
            
            ET.SubElement(item, 'description').text = desc_text
            ET.SubElement(item, 'guid', isPermaLink='true').text = article['link']
        
        xml_str = ET.tostring(rss, encoding='unicode')
        dom = minidom.parseString(xml_str)
        lines = [line for line in dom.toprettyxml(indent='  ').split('\n') if line.strip()]
        return '\n'.join(lines)

scraper = AVerdadeRSS()

@app.route('/')
def index():
    return """
    <html>
    <head>
        <title>RSS A Verdade</title>
        <link rel="icon" href="/favicon.ico" type="image/x-icon">
        <style>
            body { font-family: sans-serif; max-width: 600px; margin: 50px auto; text-align: center; background: #f5f5f5; }
            .card { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
            h1 { color: #c41e3a; }
            a { display: inline-block; margin: 10px; padding: 10px 20px; background: #c41e3a; color: white; text-decoration: none; border-radius: 5px; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>🗞️ RSS A Verdade</h1>
            <p>Feed RSS atualizado com thumbnails e favicon.</p>
            <a href="/rss">Acessar Feed RSS</a>
            <a href="/json">Acessar JSON</a>
        </div>
    </body>
    </html>
    """

@app.route('/favicon.ico')
def favicon():
    try:
        r = requests.get(scraper.favicon_url, stream=True)
        return Response(r.content, mimetype='image/png')
    except:
        return "", 404

@app.route('/rss')
@app.route('/rss.xml')
def rss_feed():
    articles = scraper.fetch_articles()
    return Response(scraper.generate_rss_string(articles), mimetype='application/rss+xml')

@app.route('/json')
def json_feed():
    articles = scraper.fetch_articles()
    return jsonify({'feed_info': {'title': 'Jornal A Verdade', 'total': len(articles)}, 'articles': articles})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
