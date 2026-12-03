# Steam 愿望单与史低价格追踪系统

数据库设计与嵌入式编程作业：MySQL 建表 + Python(PyMySQL) 批量入库 + Streamlit 网页界面。

## 文件说明

| 文件 | 作用 |
| --- | --- |
| `sql/建表.sql` | 建库建表：`user`、`publisher`、`game`、`price_history`、`wishlist` 五张表 + 初始数据 + 演示账号 |
| `steam_prices.txt` | 批量导入数据源，18 条历史折扣记录，格式：`AppID,售价,折扣,记录时间` |
| `batch_import.py` | 读 txt → `executemany` 批量插入 `price_history` → 提交事务 |
| `app.py` | Streamlit 界面：登录注册 + 史低看板 / 组合查询 / 数据录入 |
| `.streamlit/config.toml` | Steam 深蓝主题（含表格配色） |
| `ER图.png` / `ER图.svg` | 更新后的 E-R 图（含 `user` 实体，PNG 可直接插入报告，SVG 可再编辑） |
| `docs/screenshots/` | 本机实跑截图 |

## 运行步骤

```bash
pip install streamlit pandas pymysql

# 1. 建库建表（脚本开头会删表重建，已有旧表时会清空）
mysql -u root -p --default-character-set=utf8mb4 < sql/建表.sql

# 2. 批量导入价格历史
python batch_import.py        # 输出：成功批量入库 18 条价格波动记录！

# 3. 启动网页
streamlit run app.py          # 浏览器打开 http://localhost:8501
```

两个 py 文件开头的 `DB` 字典里填本机 MySQL 账号密码（默认 `localhost:3306 / root`）。

## 访问控制与隐私

- 注册时密码做 **SHA-256** 哈希后存 `user.password_hash`，数据库里看不到明文；
- 未登录只能看到登录 / 注册页；
- 愿望单写入和查询都绑定 `st.session_state` 里的 `user_id`，
  `wishlist` 通过 `user_id` 外键关联用户，不同账号看不到彼此的心愿数据；
- 演示账号：`demo / 123456`、`阿响 / 123456`、`小林 / 123456`。

## 三个页面模块

1. **史低价格看板**：`LEFT JOIN + GROUP BY + MIN` 出每款游戏的原价、史低价、最新售价、当前折扣，
   并用 `CASE WHEN 史低价 = 最新售价 THEN '平史低'` 给出状态；下面是当前用户的心愿达标卡片（含可省金额）。
   右上角 **一键同步全库 Steam 实时价格**：遍历 `game` 表所有 AppID，逐个调 `appdetails?cc=cn` 拉价，
   批量写入 `price_history` 后自动 `st.rerun()` 重绘，主表与史低状态当场更新。
2. **多条件组合查询**：游戏类型下拉 + 名称关键词 `LIKE` + 原价区间滑块 + “仅看平史低”复选框，
   结果带最新售价与折扣力度。
3. **我的愿望单（个人中心）**：心愿列表的完整 CRUD——
   - 增/改：选游戏 + 填目标价，同一游戏重复提交则更新目标价（`ON DUPLICATE KEY UPDATE`）；
   - 查：列出当前用户全部心愿（达标与未达标），带状态徽章和“还差 ¥xx”；
   - 删：每行一个“移出”按钮，`DELETE FROM wishlist WHERE wish_id = %s AND user_id = %s`。

> 网页端不再提供“手动补录价格”和“上传 .txt 批量导入”这类运维功能：
> 批量导入继续用命令行 `python batch_import.py`（数据源 `steam_prices.txt`），
> 需要人工补录时直接跑 SQL 或改 txt 后重新导入即可，页面只保留面向普通用户的功能。

## 常见问题

- `Access denied`：`DB['password']` 没改成自己的 MySQL 密码。
- `Unknown database 'steam_tracker'`：还没执行 `sql/建表.sql`。
- 看板史低价为空：先跑 `python batch_import.py`，再点“刷新数据”。
- 点“拉取最新价格并入库”提示取不到价格：说明当前网络访问不了 Steam 商店接口，
  这是预期内的兜底提示，可改用上传 txt 或手动补录。
- 中文乱码：导入 SQL 时加 `--default-character-set=utf8mb4`，txt 保存为 UTF-8。
