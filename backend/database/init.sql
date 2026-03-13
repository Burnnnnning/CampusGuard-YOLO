-- =====================================================
-- YOLO校园监控异常行为检测系统 - MySQL 数据库初始化脚本
-- =====================================================
-- 使用方法:
-- 1. 创建数据库: CREATE DATABASE yolo_detection CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- 2. 导入脚本: mysql -u root -p yolo_detection < database/init.sql
-- =====================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- -------------------------------------------------------------
-- 摄像头表
-- -------------------------------------------------------------
DROP TABLE IF EXISTS `events`;
DROP TABLE IF EXISTS `cameras`;
DROP TABLE IF EXISTS `system_config`;

CREATE TABLE `cameras` (
    `id` INT(11) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
    `camera_id` INT(11) NOT NULL COMMENT '摄像头ID',
    `rtsp_url` VARCHAR(512) NOT NULL COMMENT 'RTSP视频流地址',
    `location` VARCHAR(255) DEFAULT NULL COMMENT '摄像头位置',
    `status` VARCHAR(20) DEFAULT 'stopped' COMMENT '状态: running/stopped/error',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_camera_id` (`camera_id`),
    KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='摄像头信息表';


-- -------------------------------------------------------------
-- 异常事件表
-- -------------------------------------------------------------
CREATE TABLE `events` (
    `id` INT(11) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
    `camera_id` INT(11) NOT NULL COMMENT '摄像头ID',
    `anomaly_type` VARCHAR(50) NOT NULL COMMENT '异常类型: fall/crowd/fight/run',
    `confidence` FLOAT DEFAULT NULL COMMENT '置信度 0-1',
    `location` VARCHAR(255) DEFAULT NULL COMMENT '位置',
    `screenshot_path` VARCHAR(512) DEFAULT NULL COMMENT '截图路径',
    `video_clip_path` VARCHAR(512) DEFAULT NULL COMMENT '视频片段路径',
    `handled` TINYINT(1) DEFAULT 0 COMMENT '是否已处理: 0-未处理 1-已处理',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_camera_id` (`camera_id`),
    KEY `idx_anomaly_type` (`anomaly_type`),
    KEY `idx_handled` (`handled`),
    KEY `idx_created_at` (`created_at`),
    CONSTRAINT `fk_events_camera` FOREIGN KEY (`camera_id`) REFERENCES `cameras` (`camera_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='异常事件表';


-- -------------------------------------------------------------
-- 系统配置表
-- -------------------------------------------------------------
CREATE TABLE `system_config` (
    `id` INT(11) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
    `config_key` VARCHAR(100) NOT NULL COMMENT '配置键',
    `config_value` TEXT COMMENT '配置值',
    `description` VARCHAR(255) DEFAULT NULL COMMENT '配置描述',
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_config_key` (`config_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='系统配置表';


-- -------------------------------------------------------------
-- 插入初始配置
-- -------------------------------------------------------------
INSERT INTO `system_config` (`config_key`, `config_value`, `description`) VALUES
('confidence_threshold', '0.5', 'YOLO检测置信度阈值'),
('max_streams', '5', '最大并发视频流数量'),
('rtsp_timeout', '10', 'RTSP连接超时时间(秒)'),
('anomaly_classes', '{"fall": "摔倒", "crowd": "人群聚集", "fight": "打架", "run": "奔跑"}', '异常行为分类');


-- -------------------------------------------------------------
-- 创建视图 - 事件统计
-- -------------------------------------------------------------
CREATE OR REPLACE VIEW `v_event_statistics` AS
SELECT
    camera_id,
    anomaly_type,
    COUNT(*) as total_count,
    SUM(CASE WHEN handled = 0 THEN 1 ELSE 0 END) as unhandled_count,
    MAX(created_at) as last_event_time
FROM events
GROUP BY camera_id, anomaly_type;


-- -------------------------------------------------------------
-- 创建视图 - 摄像头概览
-- -------------------------------------------------------------
CREATE OR REPLACE VIEW `v_camera_overview` AS
SELECT
    c.camera_id,
    c.location,
    c.status,
    COUNT(e.id) as total_events,
    SUM(CASE WHEN e.handled = 0 THEN 1 ELSE 0 END) as unhandled_events,
    MAX(e.created_at) as last_event_time,
    c.updated_at
FROM cameras c
LEFT JOIN events e ON c.camera_id = e.camera_id
GROUP BY c.camera_id, c.location, c.status, c.updated_at;


-- -------------------------------------------------------------
-- 创建存储过程 - 清理旧事件
-- -------------------------------------------------------------
DELIMITER //
CREATE PROCEDURE `sp_cleanup_old_events`(IN days INT)
BEGIN
    DELETE FROM events
    WHERE created_at < DATE_SUB(NOW(), INTERVAL days DAY)
        AND handled = 1;

    SELECT ROW_COUNT() as deleted_count;
END //
DELIMITER ;


-- -------------------------------------------------------------
-- 创建存储过程 - 获取今日统计
-- -------------------------------------------------------------
DELIMITER //
CREATE PROCEDURE `sp_today_statistics`()
BEGIN
    SELECT
        anomaly_type,
        COUNT(*) as count,
        SUM(CASE WHEN handled = 0 THEN 1 ELSE 0 END) as unhandled
    FROM events
    WHERE DATE(created_at) = CURDATE()
    GROUP BY anomaly_type;
END //
DELIMITER ;


SET FOREIGN_KEY_CHECKS = 1;

-- =====================================================
-- 初始化完成
-- =====================================================
