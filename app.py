import hashlib
import json
import urllib.request

import pandas as pd
import pymysql
import streamlit as st

# 数据库连接配置：和 batch_import.py 保持一致
DB = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '852159zx',
    'database': 'steam_tracker',
    'charset': 'utf8mb4',
}

MONEY_COLS = ('原价', '史低价', '最新售价', '售价')

st.set_page_config(page_title='Steam 愿望单与史低价格追踪系统', layout='wide',
                   initial_sidebar_state='collapsed')

st.markdown("""
<style>
  /* Steam 配色：主背景 #1b2838，卡片 #2a475e，强调蓝 #66c0f4 */
  .stApp { background: linear-gradient(180deg, #171a21 0%, #1b2838 45%, #16202d 100%); }
  h1, h2, h3 { color: #ffffff; letter-spacing: 0.5px; }
  div[data-testid="stMetric"] {
      background: #2a475e; border: 1px solid #4582b4; border-radius: 14px;
      padding: 16px 20px; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
  }
  div[data-testid="stMetricLabel"] p { color: #a4d0f0; font-size: 0.95rem; }
  div[data-testid="stMetricValue"] { color: #66c0f4; }
  div[data-testid="stVerticalBlockBorderWrapper"] {
      background: #22384d; border: 1px solid #4582b4; border-radius: 14px;
  }
  .sub { color: #8f98a0; font-size: 0.9rem; margin-top: -6px; }
  .section { color: #ffffff; font-weight: 600; font-size: 1.05rem; margin: 14px 0 6px 0; }
  .badge { display: inline-block; padding: 3px 12px; border-radius: 999px;
           background: #2a475e; border: 1px solid #4582b4; color: #66c0f4;
           font-size: 0.85rem; margin-bottom: 8px; }
  .badge.green { background: #1d4436; border-color: #3f7d5f; color: #8fe3b0; }
  .badge.grey { background: #2b2f33; border-color: #4a5158; color: #9aa4ad; }
  .card { background: #22384d; border: 1px solid #4582b4; border-radius: 12px;
          padding: 14px 18px; margin-bottom: 10px; }
  .card .name { color: #ffffff; font-weight: 600; font-size: 1rem; }
  .card .meta { color: #c7d5e0; font-size: 0.9rem; margin-top: 6px; }
  .card .meta span { margin-right: 18px; }
  /* 隐藏侧边栏、Deploy、右上角菜单、顶栏 */
  div[data-testid="stSidebar"], #MainMenu, div[data-testid="stAppDeployButton"],
  [data-testid="stToolbar"], div[data-testid="stMainMenu"],
  header[data-testid="stHeader"] { display: none !important; }
  div[data-testid="stAppViewContainer"] div[data-testid="stAppViewBlockContainer"] {
      padding-top: 1.2rem;
  }
</style>
""", unsafe_allow_html=True)


def sha256(text):
    """把密码转成 SHA-256 十六进制串，数据库中不保存明文密码。"""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def run_sql(sql, params=None):
    """执行查询，把结果转成 DataFrame。"""
    conn = pymysql.connect(**DB)
    cursor = conn.cursor()
    # pi-lens-ignore: python-sql-injection -- SQL 来自本文件，参数用 %s 绑定
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    columns = [col[0] for col in cursor.description]
    cursor.close()
    conn.close()
    return pd.DataFrame(rows, columns=columns)


def run_change(sql, params=None):
    """执行插入/修改/删除并提交事务。"""
    conn = pymysql.connect(**DB)
    cursor = conn.cursor()
    # pi-lens-ignore: python-sql-injection -- SQL 来自本文件，参数用 %s 绑定
    cursor.execute(sql, params)
    conn.commit()
    cursor.close()
    conn.close()


def show_table(df):
    """表格统一展示：金额补 ¥、折扣补 %。"""
    for col in df.columns:
        if col in MONEY_COLS:
            df[col] = df[col].map(lambda v: '-' if pd.isna(v) else f'¥{float(v):.2f}')
        elif '折扣' in col:
            df[col] = df[col].map(lambda v: '-' if pd.isna(v) else f'{v}%')
    st.dataframe(df, use_container_width=True, hide_index=True)


def fetch_steam_price(app_id):
    """调用 Steam 商店公开接口（国区）取当前售价与折扣，返回 (售价, 折扣)；取不到返回 None。"""
    app_id = int(app_id)
    url = ('https://store.steampowered.com/api/appdetails?appids=' + str(app_id)
           + '&cc=cn&l=chinese&filters=price_overview')
    if not url.startswith('https://'):
        return None
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as resp:  # pi-lens-ignore: S310 -- 固定 https 地址
            data = json.load(resp)
    except Exception:
        return None
    detail = data.get(str(app_id)) or {}
    info = (detail.get('data') or {}).get('price_overview')
    if not info:
        return None
    return round(info['final'] / 100, 2), int(info['discount_percent'])


# ==================== 登录 / 注册 ====================
def login_page():
    st.markdown('<h1 style="text-align:center;margin-top:60px;">'
                'Steam 愿望单与史低价格追踪系统</h1>', unsafe_allow_html=True)

    col_left, col_mid, col_right = st.columns([1, 1.1, 1])
    with col_mid:
        tab_login, tab_register = st.tabs(['登录', '注册'])

    with tab_login, st.form('login_form'):
        name = st.text_input('用户名')
        pwd = st.text_input('密码', type='password')
        if st.form_submit_button('登录', use_container_width=True):
            row = run_sql('SELECT user_id, username FROM user '
                          'WHERE username = %s AND password_hash = %s',
                          (name.strip(), sha256(pwd)))
            if row.empty:
                st.error('用户名或密码不正确。')
            else:
                st.session_state['user_id'] = row['user_id'][0]
                st.session_state['username'] = row['username'][0]
                st.rerun()

    with tab_register, st.form('register_form'):
        new_name = st.text_input('用户名（至少 2 个字符）')
        new_pwd = st.text_input('密码（至少 6 位）', type='password')
        new_pwd2 = st.text_input('确认密码', type='password')
        if st.form_submit_button('注册', use_container_width=True):
            if len(new_name.strip()) < 2:
                st.error('用户名太短。')
            elif len(new_pwd) < 6:
                st.error('密码至少 6 位。')
            elif new_pwd != new_pwd2:
                st.error('两次输入的密码不一致。')
            else:
                try:
                    run_change('INSERT INTO user (username, password_hash) '
                               'VALUES (%s, %s)',
                               (new_name.strip(), sha256(new_pwd)))
                    st.success('注册成功，请到“登录”标签页登录。')
                except pymysql.err.IntegrityError:
                    st.error('该用户名已被注册。')



if 'user_id' not in st.session_state:
    login_page()
    st.stop()

user_id = st.session_state['user_id']
username = st.session_state['username']

# ==================== 顶部标题栏 ====================
last_sync = run_sql('SELECT COALESCE(MAX(recorded_at), "-") AS t FROM price_history')['t'][0]
head_left, head_right = st.columns([3, 2])
head_left.title('Steam 愿望单与史低价格追踪系统')


with head_right:
    badge_col, sync_col = st.columns([1, 2])
    badge_col.markdown(f'<div class="badge">当前用户　{username}</div>',
                       unsafe_allow_html=True)
    sync_clicked = sync_col.button('一键同步全库 Steam 实时价格', use_container_width=True)
    btn_col1, btn_col2 = st.columns(2)
    refresh_clicked = btn_col1.button('刷新数据', use_container_width=True)
    logout_clicked = btn_col2.button('退出登录', use_container_width=True)

if logout_clicked:
    st.session_state.clear()
    st.rerun()

if refresh_clicked:
    st.rerun()

# 一键同步：遍历库里所有游戏，逐个调 Steam 接口，成功后写库并重绘页面
if sync_clicked:
    games = run_sql('SELECT game_id, title FROM game ORDER BY game_id')
    done, failed = 0, []
    with st.spinner('正在逐个拉取 Steam 国区价格，请稍候…'):
        for _, game in games.iterrows():
            got = fetch_steam_price(game['game_id'])
            if got is None:
                failed.append(game['title'])
                continue
            price, discount = got
            run_change("""
                INSERT INTO price_history (game_id, current_price, discount_rate, recorded_at)
                VALUES (%s, %s, %s, NOW())
            """, (game['game_id'], price, discount))
            done += 1
    if failed:
        st.session_state['flash'] = (f'同步完成：成功 {done} 款，失败 {len(failed)} 款'
                                     f'（{"、".join(failed)}，可能是网络访问不了 Steam）。')
    else:
        st.session_state['flash'] = f'同步完成：{done} 款游戏的最新售价已入库，看板数据已更新。'
    st.rerun()

flash = st.session_state.pop('flash', None)
if flash:
    st.success(flash)

TAB_LABELS = ['史低价格看板', '多条件组合查询', '我的愿望单']
try:
    # key 让当前标签页在数据变更触发 st.rerun() 后保持不变
    _tabs = st.tabs(TAB_LABELS, key='main_tabs')
except TypeError:  # 老版本 Streamlit 不支持 key 参数
    _tabs = st.tabs(TAB_LABELS)
tab_board, tab_query, tab_wish = _tabs

# ==================== 模块 1：史低价格看板 ====================
with tab_board:
    board = run_sql("""
        SELECT g.game_id AS AppID,
               g.title AS 游戏名称,
               p.pub_name AS 发行商,
               g.genre AS 类型,
               g.base_price AS 原价,
               MIN(h.current_price) AS 史低价,
               lp.current_price AS 最新售价,
               lp.discount_rate AS 当前折扣,
               CASE WHEN MIN(h.current_price) = lp.current_price
                    THEN '平史低' ELSE '高于史低' END AS 状态
        FROM game g
        LEFT JOIN publisher p ON g.pub_id = p.pub_id
        LEFT JOIN price_history h ON h.game_id = g.game_id
        LEFT JOIN (SELECT x.game_id, x.current_price, x.discount_rate
                   FROM price_history x
                   JOIN (SELECT game_id, MAX(record_id) AS r
                         FROM price_history GROUP BY game_id) m
                     ON m.r = x.record_id) lp ON lp.game_id = g.game_id
        GROUP BY g.game_id, g.title, p.pub_name, g.genre, g.base_price,
                 lp.current_price, lp.discount_rate
        ORDER BY 状态, 史低价
    """)
    stats = run_sql('SELECT COUNT(*) AS n FROM price_history')
    mine = run_sql('SELECT COUNT(*) AS n FROM wishlist WHERE user_id = %s', (user_id,))

    col1, col2, col3, col4 = st.columns(4)
    col1.metric('收录游戏', f'{len(board)} 款')
    col2.metric('平史低游戏', f"{(board['状态'] == '平史低').sum()} 款")
    col3.metric('价格记录', f"{stats['n'][0]} 条")
    col4.metric('我的心愿', f"{mine['n'][0]} 条")

    st.markdown('<div class="section">原价 · 史低价 · 最新售价对比</div>',
                unsafe_allow_html=True)
    with st.container(border=True):
        show_table(board)

    st.markdown('<div class="section">我的心愿单达标提醒</div>', unsafe_allow_html=True)
    alerts = run_sql("""
        SELECT g.title AS 游戏名称,
               w.target_price AS 目标价,
               lp.current_price AS 最新售价,
               CONCAT('可省 ¥', FORMAT(w.target_price - lp.current_price, 2)) AS 差价空间,
               lp.discount_rate AS 当前折扣
        FROM wishlist w
        JOIN game g ON w.game_id = g.game_id
        JOIN (SELECT x.game_id, x.current_price, x.discount_rate
              FROM price_history x
              JOIN (SELECT game_id, MAX(record_id) AS r
                    FROM price_history GROUP BY game_id) m
                ON m.r = x.record_id) lp ON lp.game_id = w.game_id
        WHERE w.user_id = %s AND lp.current_price <= w.target_price
        ORDER BY w.target_price - lp.current_price DESC
    """, (user_id,))

    if alerts.empty:
        st.markdown('<div class="card"><div class="meta">'
                    '当前没有降到心理目标价的心愿，可到“我的愿望单”里添加心愿或修改目标价。'
                    '</div></div>', unsafe_allow_html=True)
    else:
        for _, row in alerts.iterrows():
            st.markdown(
                '<div class="card">'
                f'<div class="name">{row["游戏名称"]}'
                '<span class="badge green" style="margin-left:10px;">已达目标价</span></div>'
                f'<div class="meta"><span>心理目标价 ¥{row["目标价"]}</span>'
                f'<span>最新售价 ¥{row["最新售价"]}</span>'
                f'<span>当前折扣 {row["当前折扣"]}%</span>'
                f'<span>{row["差价空间"]}</span></div>'
                '</div>', unsafe_allow_html=True)

# ==================== 模块 2：多条件组合查询 ====================
with tab_query:
    st.markdown('<div class="section">按类型、关键词、价格区间、史低状态查询</div>',
                unsafe_allow_html=True)
    genres = run_sql('SELECT DISTINCT genre FROM game ORDER BY genre')['genre'].tolist()

    col1, col2, col3, col4 = st.columns([1, 1.4, 1.6, 1])
    genre = col1.selectbox('游戏类型', ['全部'] + genres)
    keyword = col2.text_input('游戏名称关键词', placeholder='例如：Hades、空洞')
    low, high = col3.slider('原价区间（元）', 0, 300, (0, 300))
    only_low = col4.checkbox('仅看平史低')

    genre_like = '%' if genre == '全部' else genre
    sql = """
        SELECT * FROM (
            SELECT g.game_id AS AppID,
                   g.title AS 游戏名称,
                   p.pub_name AS 发行商,
                   g.genre AS 类型,
                   g.base_price AS 原价,
                   lp.current_price AS 最新售价,
                   lp.discount_rate AS 折扣力度,
                   MIN(h.current_price) AS 史低价,
                   CASE WHEN MIN(h.current_price) = lp.current_price
                        THEN '平史低' ELSE '高于史低' END AS 状态
            FROM game g
            LEFT JOIN publisher p ON g.pub_id = p.pub_id
            LEFT JOIN price_history h ON h.game_id = g.game_id
            LEFT JOIN (SELECT x.game_id, x.current_price, x.discount_rate
                       FROM price_history x
                       JOIN (SELECT game_id, MAX(record_id) AS r
                             FROM price_history GROUP BY game_id) m
                         ON m.r = x.record_id) lp ON lp.game_id = g.game_id
            WHERE g.genre LIKE %s AND g.title LIKE %s
              AND g.base_price BETWEEN %s AND %s
            GROUP BY g.game_id, g.title, p.pub_name, g.genre, g.base_price,
                     lp.current_price, lp.discount_rate
        ) t
    """
    if only_low:
        sql += " WHERE t.状态 = '平史低'"
    sql += ' ORDER BY t.原价 DESC'

    result = run_sql(sql, (genre_like, '%' + keyword + '%', low, high))
    st.markdown(f'<div class="sub">共命中 {len(result)} 款游戏</div>', unsafe_allow_html=True)
    with st.container(border=True):
        show_table(result)

# ==================== 模块 3：我的愿望单 ====================
with tab_wish:
    games = run_sql('SELECT game_id, title FROM game ORDER BY title')
    titles = games['title'].tolist()

    def game_id_of(title):
        return games.loc[games['title'] == title, 'game_id'].iloc[0]

    st.markdown('<div class="section">添加 / 修改心愿</div>', unsafe_allow_html=True)
    with st.container(border=True), st.form('wish_form'):
        form_col1, form_col2, form_col3 = st.columns([2, 1, 1])
        wish_pick = form_col1.selectbox('游戏', titles)
        target = form_col2.number_input('心理目标价（元）', 0.0, 9999.0, 0.0, 1.0)
        form_col3.markdown('<div style="height:28px"></div>', unsafe_allow_html=True)
        wish_submitted = form_col3.form_submit_button('保存心愿', use_container_width=True)
    if wish_submitted:
        if target <= 0:
            st.error('心理目标价必须大于 0。')
        else:
            run_change("""
                INSERT INTO wishlist (user_id, game_id, target_price)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE target_price = VALUES(target_price)
            """, (user_id, game_id_of(wish_pick), target))
            st.session_state['flash'] = f'已保存心愿：{wish_pick}，目标价 ¥{target:.2f}'
            st.rerun()

    wishes = run_sql("""
        SELECT w.wish_id AS 编号,
               g.title AS 游戏名称,
               CONCAT('¥', FORMAT(w.target_price, 2)) AS 目标价,
               CASE WHEN lp.current_price IS NULL THEN '—'
                    ELSE CONCAT('¥', FORMAT(lp.current_price, 2)) END AS 最新售价,
               CASE WHEN lp.current_price IS NULL THEN '暂无价格'
                    WHEN lp.current_price <= w.target_price THEN '已达目标价'
                    ELSE '继续观望' END AS 状态,
               CASE WHEN lp.current_price IS NULL THEN ''
                    WHEN lp.current_price <= w.target_price THEN '已达标'
                    ELSE CONCAT('还差 ¥', FORMAT(lp.current_price - w.target_price, 2))
                    END AS 差额说明,
               w.added_at AS 添加时间
        FROM wishlist w
        JOIN game g ON w.game_id = g.game_id
        LEFT JOIN (SELECT x.game_id, x.current_price
                   FROM price_history x
                   JOIN (SELECT game_id, MAX(record_id) AS r
                         FROM price_history GROUP BY game_id) m
                     ON m.r = x.record_id) lp ON lp.game_id = w.game_id
        WHERE w.user_id = %s
        ORDER BY w.wish_id DESC
    """, (user_id,))

    reached = (wishes['状态'] == '已达目标价').sum() if not wishes.empty else 0
    st.markdown(f'<div class="section">我的心愿列表（共 {len(wishes)} 条，其中 {reached} 条已达目标价）</div>',
                unsafe_allow_html=True)

    if wishes.empty:
        st.markdown('<div class="card"><div class="meta">'
                    '你还没有添加任何心愿，用上面的表单把喜欢的游戏加进来吧。'
                    '</div></div>', unsafe_allow_html=True)
    else:
        header_labels = ('游戏名称', '目标价', '最新售价', '状态 / 还差', '')
        for index, col in enumerate(st.columns([3, 2, 2, 3, 1])):
            col.markdown(f'<div class="sub" style="margin:0;">{header_labels[index]}</div>',
                         unsafe_allow_html=True)

        for _, row in wishes.iterrows():
            badge_class = 'badge green' if row['状态'] == '已达目标价' else 'badge grey'

            c1, c2, c3, c4, c5 = st.columns([3, 2, 2, 3, 1])
            c1.markdown(f'**{row["游戏名称"]}**')
            c2.write(row['目标价'])
            c3.write(row['最新售价'])
            c4.markdown(f'<span class="{badge_class}">{row["状态"]}</span> {row["差额说明"]}',
                        unsafe_allow_html=True)
            if c5.button('移出', key=f'delete_{row["编号"]}', use_container_width=True):
                run_change('DELETE FROM wishlist WHERE wish_id = %s AND user_id = %s',
                           (row['编号'], user_id))
                st.session_state['flash'] = f'已把 {row["游戏名称"]} 移出愿望单。'
                st.rerun()