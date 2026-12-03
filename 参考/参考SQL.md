CREATE DATABASE IF NOT EXISTS steam_tracker DEFAULT CHARSET utf8mb4;
USE steam_tracker;

-- 1. 发行商表
CREATE TABLE publisher (
    pub_id INT PRIMARY KEY AUTO_INCREMENT,
    pub_name VARCHAR(100) NOT NULL UNIQUE,
    country VARCHAR(50)
);

-- 2. 游戏信息表
CREATE TABLE game (
    game_id INT PRIMARY KEY, -- 使用 Steam AppID 作为主键
    title VARCHAR(150) NOT NULL,
    genre VARCHAR(50) NOT NULL,
    base_price DECIMAL(8, 2) NOT NULL,
    release_date DATE,
    pub_id INT,
    FOREIGN KEY (pub_id) REFERENCES publisher(pub_id) ON DELETE SET NULL
);

-- 3. 价格历史波动表
CREATE TABLE price_history (
    record_id INT PRIMARY KEY AUTO_INCREMENT,
    game_id INT NOT NULL,
    current_price DECIMAL(8, 2) NOT NULL,
    discount_rate INT DEFAULT 0, -- 折扣百分比，如 75 代表 -75%
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (game_id) REFERENCES game(game_id) ON DELETE CASCADE
);

-- 4. 用户愿望单表
CREATE TABLE wishlist (
    wish_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    game_id INT NOT NULL,
    target_price DECIMAL(8, 2) NOT NULL,
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (game_id) REFERENCES game(game_id) ON DELETE CASCADE
);

-- 插入初始发行商与游戏基础数据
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