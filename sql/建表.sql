-- =============================================================
-- Steam 愿望单与史低价格追踪系统  建表脚本
-- 数据库：steam_tracker   字符集：utf8mb4
-- 执行：mysql -u root -p --default-character-set=utf8mb4 < 建表.sql
-- 注意：脚本开头会删表重建，想保留旧数据就把 DROP 那几行注释掉
-- =============================================================

CREATE DATABASE IF NOT EXISTS steam_tracker DEFAULT CHARSET utf8mb4;
USE steam_tracker;

DROP TABLE IF EXISTS wishlist;
DROP TABLE IF EXISTS price_history;
DROP TABLE IF EXISTS game;
DROP TABLE IF EXISTS publisher;
DROP TABLE IF EXISTS user;

-- 1. 用户表（密码只存 SHA-256 哈希，不存明文）
CREATE TABLE user (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash CHAR(64) NOT NULL, -- SHA-256 十六进制串
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. 发行商表
CREATE TABLE publisher (
    pub_id INT PRIMARY KEY AUTO_INCREMENT,
    pub_name VARCHAR(100) NOT NULL UNIQUE,
    country VARCHAR(50)
);

-- 3. 游戏信息表
CREATE TABLE game (
    game_id INT PRIMARY KEY, -- 使用 Steam AppID 作为主键
    title VARCHAR(150) NOT NULL,
    genre VARCHAR(50) NOT NULL,
    base_price DECIMAL(8, 2) NOT NULL,
    release_date DATE,
    pub_id INT,
    FOREIGN KEY (pub_id) REFERENCES publisher(pub_id) ON DELETE SET NULL
);

-- 4. 价格历史波动表
CREATE TABLE price_history (
    record_id INT PRIMARY KEY AUTO_INCREMENT,
    game_id INT NOT NULL,
    current_price DECIMAL(8, 2) NOT NULL,
    discount_rate INT DEFAULT 0, -- 折扣百分比，如 75 代表 -75%
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (game_id) REFERENCES game(game_id) ON DELETE CASCADE
);

-- 5. 愿望单表：user 与 game 之间的多对多联系
CREATE TABLE wishlist (
    wish_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    game_id INT NOT NULL,
    target_price DECIMAL(8, 2) NOT NULL,
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE,
    FOREIGN KEY (game_id) REFERENCES game(game_id) ON DELETE CASCADE,
    UNIQUE KEY uk_user_game (user_id, game_id) -- 同一用户同一游戏只留一条心愿
);

-- 初始发行商与游戏数据
INSERT INTO publisher (pub_id, pub_name, country) VALUES
(1, 'Team Cherry', '澳大利亚'),
(2, 'ConcernedApe', '美国'),
(3, 'CD PROJEKT RED', '波兰'),
(4, 'Supergiant Games', '美国');

INSERT INTO game (game_id, title, genre, base_price, release_date, pub_id) VALUES
(367520, 'Hollow Knight (空洞骑士)', '类银河战士恶魔城', 58.00, '2017-02-25', 1),
(413150, 'Stardew Valley (星露谷物语)', '模拟经营', 48.00, '2016-02-27', 2),
(1091500, 'Cyberpunk 2077 (赛博朋克2077)', '开放世界RPG', 298.00, '2020-12-10', 3),
(1145360, 'Hades (黑帝斯)', '动作肉鸽', 92.00, '2020-09-17', 4);

-- 初始用户：密码均为 123456（哈希为 SHA-256，库里看不到明文）
-- 也可以在网页上点“注册”自己建账号
INSERT INTO user (username, password_hash) VALUES
('demo', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92'),
('阿响', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92'),
('小林', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92');

-- 示例愿望单（user_id 1 = demo，2 = 阿响）
-- 要让“达标提醒”有结果，需要先执行 python batch_import.py 导入价格历史
INSERT INTO wishlist (user_id, game_id, target_price) VALUES
(1, 367520, 20.00),
(1, 1145360, 20.00),
(2, 1091500, 90.00);

-- 查看建表结果（报告里可以截这几张图）
SHOW TABLES;
DESC user;
DESC publisher;
DESC game;
DESC price_history;
DESC wishlist;
