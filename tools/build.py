#!/usr/bin/env python3
"""LocalTrip static-site generator.

Renders every country guide page, the country hub cards/chips, sitemaps, RSS,
llms files and machine-readable data.json from content/*.json.
"""
import json, os, re, html, glob, datetime, zipfile
import dbx_render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://fortus0080-ctrl.github.io/localtrip'
TODAY = '2026-12-07'

BRANDS = {
    'china': dict(name='차이나패스', en='ChinaPass', badge='CN', title='차이나패스 (ChinaPass)',
                  tagline='중국 로컬 위챗 미니프로그램 예약·소통 포털',
                  cta='대행 요청', cta_anchor='#request',
                  nav=[('전체 가이드', '#guides'), ('에러 해결', '#errors'), ('소통카드', '#talk-cards')],
                  accent='#b91c1c'),
    'australia': dict(name='오지캠프', en='AussieCamp', badge='AU', title='오지캠프 (AussieCamp)',
                      tagline='호주 로컬 캠핑장·숙박·캠핑카 자사몰 통합 포털',
                      cta='일정·예약 문의', cta_anchor='#request',
                      nav=[('지역·캠핑카 가이드', '#guides'), ('현지인 노하우', '#tips')],
                      accent='#0f766e'),
    'cancun': dict(name='칸쿤다이렉트', en='CancunDirect', badge='MX', title='칸쿤다이렉트 (CancunDirect)',
                   tagline='거품 뺀 멕시코 칸쿤 호텔·테마파크 자사몰 직거래 포털',
                   cta='견적 비교 문의', cta_anchor='#request',
                   nav=[('자사몰 직거래', '#guides'), ('바가지 방어', '#tips')],
                   accent='#0284c7'),
}

CATS = {
    'china': {'scenic': '풍경구·명소', 'museum': '박물관·유적', 'airport': '공항·라운지',
              'transport': '고속철·교통·결제', 'food': '맛집·줄서기', 'app': '앱·위챗 설정',
              'tour': '투어·체험', 'park': '숙소·거점'},
    'australia': {'campervan': '캠핑카·리로케이션', 'park': '홀리데이 파크·캐빈',
                  'national': '국립공원·캠핑장', 'tour': '투어·체험·페리',
                  'rental': '렌터카·공항', 'city': '도시·먹거리'},
    'cancun': {'hotel': '올인클루시브 호텔', 'park': '테마파크', 'transport': '공항 픽업·교통',
               'tour': '투어·액티비티', 'money': '팁·결제·안전', 'site': '유적·세노떼'},
}

# Hand-built DB pages that must never be regenerated.
PROTECTED = {
    'china': {'changbaishan'},
    'australia': {'wa-esperance-bay-park'},
    'cancun': {'xcaret-parks'},
}

LEGACY_META = {
    'china': {
        '12306-rail': ('transport', '12306 고속철 정가 예매', '전국 공통'),
        'beijing-museum-wall': ('museum', '국가박물관·만리장성'),
        'changbaishan': ('scenic', '백두산 북파·서파 입장권'),
        'chengdu-panda': ('scenic', '청두 판다기지'),
        'chongqing-cablecar': ('scenic', '충칭 장강 케이블카'),
        'chongqing-hongyadong': ('scenic', '충칭 홍야동 야경'),
        'forbidden-city': ('museum', '자금성 오픈컷'),
        'guangzhou-canton-fair': ('transport', '캔톤페어 바이어 배지'),
        'guangzhou-canton-tower': ('scenic', '광저우 캔톤타워'),
        'hangzhou-airport': ('airport', '항저우 샤오산 공항'),
        'hangzhou-westlake': ('scenic', '서호·영은사 유람선'),
        'jinan-lounge': ('airport', '지난 국제공항 라운지'),
        'local-queue': ('food', '하이디라오 원격 줄서기', '전국 공통'),
        'qingdao-beer': ('food', '칭다오 맥주박물관'),
        'shanghai-airport': ('airport', '푸동·홍차오 라운지'),
        'shanghai-disney': ('scenic', '상하이 디즈니랜드'),
        'shanghai-museum': ('museum', '상하이 박물관'),
        'sichuan-airport-food': ('airport', '청두 톈푸공항 라운지'),
        'sichuan-sanxingdui': ('museum', '삼성퇴·구채구'),
        'yanji-travel': ('scenic', '연길 양꼬치·온천'),
        'zhangjiajie': ('scenic', '장가계 천문산'),
        'zhangjiajie-glassbridge': ('scenic', '장가계 대협곡 유리다리'),
    },
    'australia': {
        'campervan-brands': ('campervan', '캠핑카 브랜드·보험 비교'),
        'campsite-apps': ('national', 'WikiCamps·Dump Point'),
        'holiday-parks': ('park', 'BIG4·Discovery 직거래'),
        'nsw-parks': ('national', 'NSW 국립공원'),
        'nt-uluru': ('national', '울룰루·에어즈록'),
        'qld-parks': ('national', 'QLD 국립공원'),
        'relocation-deals': ('campervan', '$1~$5 편도 특가'),
        'tas-parks': ('national', 'TAS 국립공원'),
        'vic-parks': ('national', 'VIC 그레이트오션로드'),
        'wa-parks': ('national', '서호주 Park Stay WA'),
    },
    'cancun': {
        'airport-shuttle': ('transport', '공항 정찰제 셔틀', '공항·교통'),
        'cancun-tipping': ('money', '페소·팁·바가지', '전역(팁·결제)'),
        'hotel-xcaret': ('hotel', '호텔 스칼렛 자사몰', '리비에라 마야'),
        'hyatt-ziva-leblanc': ('hotel', '하얏트 지바·르블랑', '칸쿤 호텔존'),
        'isla-mujeres': ('tour', '여인의 섬 페리', '여인의 섬·코즈멜'),
        'xcaret-parks': ('park', '스칼렛·셀하·익스플로르', '리비에라 마야'),
    },
}


def esc(s):
    return html.escape(str(s), quote=True)


def load_entries(country):
    entries = []
    legacy = json.load(open(os.path.join(ROOT, 'content', 'legacy.json'), encoding='utf-8'))[country]
    meta = LEGACY_META[country]
    for e in legacy:
        cm = meta.get(e['id'], ('scenic', e['title'][:18]))
        cat, short = cm[0], cm[1]
        e['cat'] = cat
        e['short'] = short
        if len(cm) > 2 and cm[2]:
            e['region'] = cm[2]
        e['area'] = e.get('area') or e['region']
        e['verified'] = e.get('verified', False)
        entries.append(e)
    for p in sorted(glob.glob(os.path.join(ROOT, 'content', f'{country}_*.json'))):
        for e in json.load(open(p, encoding='utf-8')):
            e['country'] = country
            entries.append(e)
    seen = set()
    for e in entries:
        assert e['id'] not in seen, e['id']
        seen.add(e['id'])
    return entries


def faq_ld(entry):
    if not entry.get('faqs'):
        return ''
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
        for q, a in entry['faqs']]}
    return '  <script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>\n'


def render_guide(entry, country, entries):
    b = BRANDS[country]
    cat_ko = CATS[country][entry['cat']]
    url = f"{BASE}/{country}/guides/{entry['id']}.html"
    title_suffix = entry['title'] if len(entry['title']) <= 40 else entry['short']
    meta_title = entry.get('meta_title') or f"{entry['title']} | {b['name']}"
    if b['name'] not in meta_title:
        meta_title = f"{meta_title} | {b['name']}"
    desc = entry['description'] if entry.get('description') else entry['summary']
    kw = entry.get('keywords', '')
    steps = '\n'.join(f'<li>{esc(s)}</li>' for s in entry['steps'])
    faqs = '\n'.join(
        f'<div class="card" style="margin-bottom:12px;"><h3 style="margin:0 0 6px;font-size:16px;">Q. {esc(q)}</h3>'
        f'<p style="margin:0;color:#374151;font-size:14px;">{esc(a)}</p></div>' for q, a in entry['faqs'])
    same = [x for x in entries if x['region'] == entry['region'] and x['id'] != entry['id']][:5]
    others = [x for x in entries if x['region'] != entry['region'] and x['id'] != entry['id']][:3]
    rel = (same + others)[:6]
    rel_html = '\n'.join(
        f'<li><a href="{esc(x["id"])}.html">[{esc(x["region"])}] {esc(x["short"])}</a></li>' for x in rel)
    official = entry.get('officialName', '')
    official_disp = f'{esc(official)}'
    if entry.get('officialUrl'):
        official_disp += f' ({esc(entry["officialUrl"])})'
    verified_badge = '<span class="badge ok">직접 예약·이용 경로</span>' if entry.get('verified') else ''
    note_html = ''
    if entry.get('note'):
        note_html = (f'<div class="card" style="margin:0 0 20px;background:#fffbeb;border-left:4px solid #f59e0b;">'
                     f'<p style="margin:0;color:#92400e;font-size:14px;">{esc(entry["note"])}</p></div>')
    canon = f'\n  <link rel="canonical" href="{url}" />'
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(meta_title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="keywords" content="{esc(kw)}" />
  <meta property="og:title" content="{esc(meta_title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{url}" />
  <link rel="stylesheet" href="../styles.css" />{canon}
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4344637937510386" crossorigin="anonymous"></script>
  <meta name="google-adsense-account" content="ca-pub-4344637937510386">
{faq_ld(entry)}</head>
<body>
  <header class="topbar">
    <div class="container topbar-inner">
      <a href="../index.html" class="logo"><span class="logo-badge">{b['badge']}</span><span>{b['name']}</span></a>
      <nav class="nav-links">
        <a href="../index.html#guides">전체 가이드</a>
        <a href="../index.html#tips">현지인 노하우</a>
        <a href="../index.html{b['cta_anchor']}" class="nav-cta">{b['cta']}</a>
      </nav>
    </div>
  </header>
  <main class="section">
    <div class="container narrow">
      <p class="muted"><a href="../index.html">홈</a> &gt; {esc(entry['region'])} &gt; {esc(entry['short'])}</p>
      <div class="badge-row" style="margin-top:10px;">
        <span class="badge">{esc(entry.get('area') or entry['region'])}</span>
        <span class="badge">{esc(cat_ko)}</span>{verified_badge}
      </div>
      <h1 style="margin:8px 0 12px;font-size:28px;line-height:1.3;">{esc(entry['title'])}</h1>
      <p style="color:#4b5563;font-size:16px;">{esc(entry['summary'])}</p>
      {note_html}
      <div class="card" style="margin:20px 0;">
        <div class="mini-meta">
          <div><strong>공식 예약처(자사몰):</strong> {official_disp}</div>
          <div><strong>핵심 포인트:</strong> {esc(entry.get('savingTip',''))}</div>
        </div>
      </div>
      <section style="margin:28px 0;">
        <h2>예약·이용 순서</h2>
        <ol class="modal-list" style="line-height:1.8;">{steps}</ol>
      </section>
      <section style="margin:28px 0;">
        <h2>실전 팁</h2>
        <div class="card" style="border-left:4px solid {b['accent']};background:#f8fafc;">
          <p style="margin:0;color:#1f2937;font-weight:600;">{esc(entry['tips'])}</p>
        </div>
      </section>
      <section style="margin:28px 0;">
        <h2>자주 묻는 질문 (FAQ)</h2>
        {faqs}
      </section>
      <section style="margin:32px 0;padding-top:20px;border-top:1px solid #e5e8ef;">
        <h3>함께 보면 좋은 {esc(b['name'])} 가이드</h3>
        <ul style="line-height:1.9;">{rel_html}</ul>
      </section>
    </div>
  </main>
  <footer class="footer">
    <div class="container footer-inner">
      <div><strong>{b['title']}</strong><p class="muted">{b['tagline']}</p></div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;font-size:13px;">
        <a href="../about.html" style="color:#646b78;text-decoration:none;">소개·문의</a>
        <a href="../privacy.html" style="color:#646b78;text-decoration:none;">개인정보처리방침</a>
        <a href="../terms.html" style="color:#646b78;text-decoration:none;">이용약관</a>
      </div>
    </div>
  </footer>
</body>
</html>
'''


def card_html(entry, country):
    b = BRANDS[country]
    cat_ko = CATS[country][entry['cat']]
    search = ' '.join([entry['title'], entry.get('area', ''), entry['region'], entry.get('officialName', ''),
                       entry['summary'], entry.get('keywords', '')]).lower()
    search = re.sub(r'\s+', ' ', search)
    badge_extra = '<span class="badge ok">직접 이용</span>' if entry.get('verified') else f'<span class="badge ok">{esc(cat_ko)}</span>'
    return f'''    <article class="card guide-card" data-region="{esc(entry['region'])}" data-state="{esc(entry['region'])}" data-city="{esc(entry['region'])}" data-cat="{esc(entry['cat'])}" data-search="{esc(search)}">
      <div>
        <div class="badge-row"><span class="badge">{esc(entry.get('area') or entry['region'])}</span>{badge_extra}</div>
        <h3><a href="guides/{esc(entry['id'])}.html" style="color:inherit;text-decoration:none;">{esc(entry['short'])}</a></h3>
        <p>{esc(entry['summary'])}</p>
      </div>
      <div class="mini-meta">
        <div><strong>예약처:</strong> {esc(entry.get('officialName',''))}</div>
        <div><strong>포인트:</strong> {esc(entry.get('savingTip',''))}</div>
      </div>
      <div class="btn-row">
        <a href="guides/{esc(entry['id'])}.html" class="btn-primary">가이드 보기</a>
        <a href="#request" class="btn-secondary">문의하기</a>
      </div>
    </article>'''


def region_chip_block(country, entries, current_id):
    regions = []
    for e in entries:
        if e['region'] not in regions:
            regions.append(e['region'])
    out = [f'          <button type="button" class="chip active" data-region="전체">전체</button>']
    for r in regions:
        out.append(f'          <button type="button" class="chip" data-region="{esc(r)}">{esc(r)}</button>')
    return '\n'.join(out)


def cat_chip_block(country):
    out = ['          <button type="button" class="chip active" data-cat="all">유형 전체</button>']
    for k, v in CATS[country].items():
        out.append(f'          <button type="button" class="chip" data-cat="{k}">{esc(v)}</button>')
    return '\n'.join(out)


def report_section(country):
    b = BRANDS[country]
    back = f"{BASE}/{country}/index.html"
    return f"""
    <section id="report" class="section section-alt">
      <div class="container narrow">
        <div class="section-head">
          <h2>모두가 만드는 현지인처럼 여행하기 — 로컬 노하우·예약 비법 제보</h2>
          <span class="muted">fortus0080@gmail.com 으로 접수됩니다</span>
        </div>
        <p class="muted" style="margin:0 0 14px;">중국·호주·멕시코 칸쿤 외에 다녀오신 나라의 <strong>현지 자사몰, 예약 비법, 바가지 방어 노하우</strong>를 알려주세요. 채택된 제보는 새 국가·지역 가이드로 정리해 이 포털에 올립니다.</p>
        <form action="https://formsubmit.co/fortus0080@gmail.com" method="POST" class="card form-card">
          <input type="hidden" name="_subject" value="[모두가 만드는 현지인처럼 여행하기] 새 로컬 노하우 제보" />
          <input type="hidden" name="_captcha" value="false" />
          <input type="hidden" name="_next" value="{back}#report-done" />
          <input type="hidden" name="접수경로" value="{b['name']}({country}) 포털 제보 폼" />
          <div class="form-row"><label>국가 / 도시명</label><input name="국가_도시" required placeholder="예: 일본 오사카, 스위스 인터라켄, 아이슬란드, 베트남 다낭" /></div>
          <div class="form-row"><label>공식 자사몰·예약처 URL</label><input name="공식_예약처_URL" placeholder="예: https://www.example.com (모르면 비워두셔도 됩니다)" /></div>
          <div class="form-row"><label>현지인 예약 비법·꿀팁</label><textarea name="제보_내용" rows="4" required placeholder="어디서, 어떻게 예약하면 얼마나 아끼는지 / 바가지 피하는 방법 / 현장에서 통한 팁"></textarea></div>
          <div class="form-row"><label>제보자 닉네임·회신 연락처 (선택)</label><input name="제보자_연락처" placeholder="닉네임 또는 이메일·카톡 ID" /></div>
          <button type="submit" class="btn-primary">제보 보내기</button>
        </form>
        <div id="report-done" class="card" hidden style="margin-top:14px;border-left:4px solid #047857;background:#f0fdf4;">
          <p style="margin:0;color:#065f46;font-weight:600;">✅ 제보가 접수되었습니다. 확인 후 새 지역 가이드로 정리해 올리겠습니다.</p>
        </div>
      </div>
    </section>
"""


def patch_index(country, entries):
    path = os.path.join(ROOT, 'content', 'index_templates', country + '.html')
    src = open(path, encoding='utf-8').read()
    # region chips: reuse an existing chip container id when present
    m = re.search(r'(<div class="category-chips" id="(?:cityChips|stateChips)"[^>]*>)(.*?)(\n\s*</div>)', src, re.S)
    if m:
        src = src[:m.start(2)] + '\n' + region_chip_block(country, entries, None) + src[m.end(2):]
    else:
        # add a region chip row before the category chips
        mcat = re.search(r'(\s*)(<div class="category-chips" id="categoryChips">)', src)
        block = ('\n      <div class="category-chips" id="stateChips" style="margin-bottom:10px;">\n'
                 + region_chip_block(country, entries, None) + '\n      </div>')
        src = src[:mcat.start(2)] + block.strip('\n') + src[mcat.start(2):]
    # category chips
    m = re.search(r'(<div class="category-chips" id="categoryChips">)(.*?)(\n\s*</div>)', src, re.S)
    src = src[:m.start(2)] + '\n' + cat_chip_block(country) + src[m.end(2):]
    # grid
    start = src.index('<div id="guideGrid" class="guide-grid">')
    mend = re.search(r'</div>\s*</div>\s*</section>', src[start:])
    end = start + mend.start()
    cards = '\n'.join(card_html(e, country) for e in entries)
    src = src[:start] + '<div id="guideGrid" class="guide-grid">\n' + cards + '\n    ' + src[end:]
    # count placeholder (JS recomputes, but keep SSR value right)
    src = re.sub(r'<span id="resultCount" class="muted">.*?</span>',
                 f'<span id="resultCount" class="muted">{len(entries)}개 가이드</span>', src, count=1)
    # '모두가 만드는' 제보 섹션 (없으면 1회 삽입)
    if 'id="report"' not in src:
        src = src.replace('  </main>', report_section(country) + '  </main>', 1)
    # nav에 제보 링크 추가
    if '#report' not in src.split('<main>')[0]:
        src = re.sub(r'(<nav class="nav-links">)', r'\1\n        <a href="#report">제보</a>', src, count=1)
    return src


APP_JS = '''const state = { region: "전체", category: "all", query: "" };
const cards = Array.from(document.querySelectorAll(".guide-card"));
const resultCount = document.getElementById("resultCount");
const searchInput = document.getElementById("searchInput");
const searchClear = document.getElementById("searchClear");
const regionBox = document.getElementById("regionChips") || document.getElementById("cityChips") || document.getElementById("stateChips");
const categoryChips = document.getElementById("categoryChips");

function cardRegion(card) {
  return card.dataset.region || card.dataset.city || card.dataset.state || "전체";
}

function filterGuides() {
  const q = state.query.trim().toLowerCase();
  let visible = 0;
  cards.forEach((card) => {
    const matchRegion = state.region === "전체" || cardRegion(card) === state.region;
    const matchCat = state.category === "all" || card.dataset.cat === state.category;
    const matchQuery = !q || (card.dataset.search || "").includes(q);
    const show = matchRegion && matchCat && matchQuery;
    card.style.display = show ? "flex" : "none";
    if (show) visible += 1;
  });
  if (resultCount) resultCount.textContent = `${visible}개 가이드`;
}

window.prefillRequest = (title) => {
  const el = document.getElementById("reqFacility");
  if (el) el.value = title;
};

regionBox?.addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  regionBox.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
  btn.classList.add("active");
  state.region = btn.dataset.region || btn.dataset.city || btn.dataset.state || "전체";
  filterGuides();
});

categoryChips?.addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  categoryChips.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
  btn.classList.add("active");
  state.category = btn.dataset.cat;
  filterGuides();
});

searchInput?.addEventListener("input", (e) => {
  state.query = e.target.value;
  if (searchClear) searchClear.hidden = !state.query;
  filterGuides();
});

searchClear?.addEventListener("click", () => {
  state.query = "";
  if (searchInput) searchInput.value = "";
  searchClear.hidden = true;
  filterGuides();
});

if (window.location.hash === "#report-done") {
  const rbox = document.getElementById("report-done");
  if (rbox) { rbox.hidden = false; }
}

if (window.location.hash === "#request-done") {
  const box = document.getElementById("formResult");
  if (box) { box.hidden = false; box.textContent = "✅ 문의가 정상 접수되었습니다!"; }
}

filterGuides();
'''


def write_robots(country):
    open(os.path.join(ROOT, country, 'robots.txt'), 'w', encoding='utf-8').write(
        'User-agent: *\nAllow: /\n\nSitemap: ' + f'{BASE}/{country}/sitemap.xml' + '\n')
    if not os.path.exists(os.path.join(ROOT, country, 'ads.txt')):
        open(os.path.join(ROOT, country, 'ads.txt'), 'w', encoding='utf-8').write(
            '# Google AdSense 승인 후 pub-0000000000000000 교체\n')


def write_sitemap(country, entries):
    urls = [f'{BASE}/{country}/index.html', f'{BASE}/{country}/about.html',
            f'{BASE}/{country}/privacy.html', f'{BASE}/{country}/terms.html']
    urls += [f'{BASE}/{country}/guides/{e["id"]}.html' for e in entries]
    body = '\n'.join(f'  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>' for u in urls)
    open(os.path.join(ROOT, country, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + body + '\n</urlset>\n')


def write_rss(country, entries):
    b = BRANDS[country]
    items = '\n'.join(
        f'''  <item>
    <title>{esc(e['title'])}</title>
    <link>{BASE}/{country}/guides/{e['id']}.html</link>
    <guid>{BASE}/{country}/guides/{e['id']}.html</guid>
    <description>{esc(e['summary'])}</description>
    <pubDate>Sun, 07 Dec 2026 09:00:00 +0900</pubDate>
  </item>''' for e in entries[:60])
    open(os.path.join(ROOT, country, 'rss.xml'), 'w', encoding='utf-8').write(
        f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>{esc(b['title'])}</title>
  <link>{BASE}/{country}/index.html</link>
  <description>{esc(b['tagline'])}</description>
  <language>ko</language>
{items}
</channel>
</rss>
''')


def write_llms(country, entries):
    b = BRANDS[country]
    lines = [f"# {b['title']}", f"> {b['tagline']}", f"> 전체 {len(entries)}개 가이드 · AI Agent JSON: {BASE}/{country}/data.json", '']
    cur = None
    for e in entries:
        if e['region'] != cur:
            cur = e['region']
            lines.append(f"## {cur}")
        lines.append(f"- [{e['title']}]({BASE}/{country}/guides/{e['id']}.html) — {e['summary']}")
    open(os.path.join(ROOT, country, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    full = [f"# {b['title']} 전체 가이드 원문 요약", '']
    for e in entries:
        full.append(f"## {e['title']}")
        full.append(f"URL: {BASE}/{country}/guides/{e['id']}.html")
        full.append(f"지역: {e['region']} / 유형: {CATS[country][e['cat']]} / 공식 예약처: {e.get('officialName','')} {e.get('officialUrl','')}")
        full.append(f"요약: {e['summary']}")
        full.append("순서: " + ' → '.join(e['steps']))
        full.append(f"팁: {e['tips']}")
        for q, a in e['faqs']:
            full.append(f"Q. {q}\nA. {a}")
        full.append('')
    open(os.path.join(ROOT, country, 'llms-full.txt'), 'w', encoding='utf-8').write('\n'.join(full))


def write_data(country, entries):
    payload = dict(portal=BRANDS[country]['en'], brand=BRANDS[country]['title'],
                   base_url=f'{BASE}/{country}/', updated=TODAY,
                   guide_count=len(entries),
                   guides=[dict(id=e['id'], region=e['region'], area=e.get('area', ''), category=e['cat'],
                                category_ko=CATS[country][e['cat']], short_title=e['short'], title=e['title'],
                                url=f"{BASE}/{country}/guides/{e['id']}.html",
                                officialName=e.get('officialName', ''), officialUrl=e.get('officialUrl', ''),
                                savingTip=e.get('savingTip', ''), summary=e['summary'], steps=e['steps'],
                                tips=e['tips'], faqs=e['faqs'], keywords=e.get('keywords', ''),
                                verified_direct_use=bool(e.get('verified')))
                           for e in entries])
    json.dump(payload, open(os.path.join(ROOT, country, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def build():
    all_entries = {}
    for country in ['china', 'australia', 'cancun']:
        entries = load_entries(country)
        all_entries[country] = entries
        gdir = os.path.join(ROOT, country, 'guides')
        os.makedirs(gdir, exist_ok=True)
        keep = {e['id'] + '.html' for e in entries}
        for f in glob.glob(os.path.join(gdir, '*.html')):
            if os.path.basename(f) not in keep:
                os.remove(f)
        ctx = dict(brand=BRANDS[country], cats=CATS[country], base=BASE, today=TODAY)
        built = 0
        for e in entries:
            if e['id'] in PROTECTED[country]:
                continue
            open(os.path.join(gdir, e['id'] + '.html'), 'w', encoding='utf-8').write(
                dbx_render.render_guide(e, country, entries, ctx))
            built += 1
        print(country, 'dbx pages built:', built, '/ protected:', len(PROTECTED[country]))
        open(os.path.join(ROOT, country, 'index.html'), 'w', encoding='utf-8').write(
            dbx_render.patch_hub(patch_index(country, entries), country, entries, ctx))
        open(os.path.join(ROOT, country, 'app.js'), 'w', encoding='utf-8').write(APP_JS)
        write_robots(country)
        write_sitemap(country, entries)
        write_rss(country, entries)
        write_llms(country, entries)
        write_data(country, entries)
        print(country, len(entries))
    # root sitemap
    urls = [f'{BASE}/', f'{BASE}/about.html', f'{BASE}/privacy.html', f'{BASE}/terms.html',
            f'{BASE}/china/index.html', f'{BASE}/australia/index.html', f'{BASE}/cancun/index.html']
    for c, es in all_entries.items():
        urls += [f'{BASE}/{c}/guides/{e["id"]}.html' for e in es]
    body = '\n'.join(f'  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>' for u in urls)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + body + '\n</urlset>\n')
    root_data = dict(brand='현지인처럼 여행하기 (LocalTrip)', base_url=BASE, updated=TODAY,
                     total_guides=sum(len(v) for v in all_entries.values()),
                     countries={c: f'{BASE}/{c}/index.html' for c in all_entries},
                     counts={c: len(v) for c, v in all_entries.items()},
                     guides={c: json.load(open(os.path.join(ROOT, c, 'data.json'), encoding='utf-8'))['guides']
                             for c in all_entries})
    json.dump(root_data, open(os.path.join(ROOT, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # root rss
    items = []
    for c, es in all_entries.items():
        for e in es[:20]:
            items.append(f'''  <item>
    <title>{esc(CATS and e['title'])}</title>
    <link>{BASE}/{c}/guides/{e['id']}.html</link>
    <guid>{BASE}/{c}/guides/{e['id']}.html</guid>
    <description>{esc(e['summary'])}</description>
  </item>''')
    open(os.path.join(ROOT, 'rss.xml'), 'w', encoding='utf-8').write(
        f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>현지인처럼 여행하기 (LocalTrip)</title>
  <link>{BASE}/</link>
  <description>중국·호주·멕시코 칸쿤 로컬 자사몰 직거래 통합 포털</description>
  <language>ko</language>
{chr(10).join(items)}
</channel>
</rss>
''')
    # root llms
    lines = ['# 현지인처럼 여행하기 (LocalTrip)',
             '> 국가별 로컬 예약·자사몰 직거래 통합 포털 (중국 · 호주 · 멕시코 칸쿤)',
             f'> 총 {sum(len(v) for v in all_entries.values())}개 가이드',
             f'> AI Agent JSON: {BASE}/data.json', '']
    for c, es in all_entries.items():
        lines.append(f"## {BRANDS[c]['title']} — {len(es)}개")
        lines.append(f"- 허브: {BASE}/{c}/index.html")
        for e in es:
            lines.append(f"- [{e['title']}]({BASE}/{c}/guides/{e['id']}.html)")
        lines.append('')
    open(os.path.join(ROOT, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    # root llms-full = concatenation
    parts = []
    for c, es in all_entries.items():
        parts.append(open(os.path.join(ROOT, c, 'llms-full.txt'), encoding='utf-8').read())
    open(os.path.join(ROOT, 'llms-full.txt'), 'w', encoding='utf-8').write('\n'.join(parts))
    # zip
    zpath = os.path.join(ROOT, '..', '..', 'downloads', 'localtrip-hub-mvp.zip')
    zpath = os.path.abspath(zpath)
    os.makedirs(os.path.dirname(zpath), exist_ok=True)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, filenames in os.walk(ROOT):
            if '.git' in dirpath or '__pycache__' in dirpath or '/tools' in dirpath:
                continue
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                if fn == 'localtrip-hub-mvp.zip':
                    continue
                z.write(full, os.path.relpath(full, ROOT))
    print('zip', zpath, round(os.path.getsize(zpath) / 1048576, 2), 'MB')
    print('total', sum(len(v) for v in all_entries.values()))


if __name__ == '__main__':
    build()
