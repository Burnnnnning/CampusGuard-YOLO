CREATE DATABASE yolo_detection;

USE yolo_detection;

DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS cameras;

-- 摄像头表
CREATE TABLE `cameras` (
    `id` INT(11) NOT NULL AUTO_INCREMENT,
    `camera_id` INT(11) NOT NULL,
    `rtsp_url` VARCHAR(512) NOT NULL,
    `location` VARCHAR(255),
    `status` VARCHAR(20) DEFAULT 'stopped',
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_camera_id` (`camera_id`)
);

-- 异常事件表
CREATE TABLE `events` (
    `id` INT(11) NOT NULL AUTO_INCREMENT,
    `camera_id` INT(11) NOT NULL,
    `anomaly_type` VARCHAR(50) NOT NULL,
    `confidence` FLOAT,
    `screenshot_path` VARCHAR(512),
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_camera_id` (`camera_id`),
    KEY `idx_created_at` (`created_at`),
    CONSTRAINT `fk_events_camera` FOREIGN KEY (`camera_id`) REFERENCES `cameras` (`camera_id`) ON DELETE CASCADE
);
