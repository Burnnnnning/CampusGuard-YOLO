USE yolo_detection;

DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS cameras;
DROP TABLE IF EXISTS system_config;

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

CREATE TABLE `system_config` (
    `id` INT(11) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
    `config_key` VARCHAR(100) NOT NULL COMMENT '配置键',
    `config_value` TEXT COMMENT '配置值',
    `description` VARCHAR(255) DEFAULT NULL COMMENT '配置描述',
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_config_key` (`config_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='系统配置表';

INSERT INTO `system_config` (`config_key`, `config_value`, `description`) VALUES
('confidence_threshold', '0.5', 'YOLO检测置信度阈值'),
('max_streams', '5', '最大并发视频流数量'),
('rtsp_timeout', '10', 'RTSP连接超时时间(秒)'),
('anomaly_classes', '{"fall": "摔倒", "crowd": "人群聚集"}', '异常行为分类');
